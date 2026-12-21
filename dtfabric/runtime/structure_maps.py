"""Structure and structure-group data type maps."""

import copy
import operator

from dtfabric import data_types
from dtfabric import decorators
from dtfabric import definitions
from dtfabric import errors
from dtfabric.runtime import byte_operations
from dtfabric.runtime import expressions
from dtfabric.runtime import primitive_maps
from dtfabric.runtime import runtime

DataTypeMapContext = primitive_maps.DataTypeMapContext
DataTypeMapFactory = primitive_maps.DataTypeMapFactory
LayoutDataTypeMap = primitive_maps.LayoutDataTypeMap
StorageDataTypeMap = primitive_maps.StorageDataTypeMap


class _MappedFieldsProxy:
    """Proxy exposing only already-mapped attributes of a structure values object."""

    def __init__(self, target, mapped_names):
        """Initializes a mapped fields proxy.

        Args:
          target (object): structure values object.
          mapped_names (frozenset[str]): names of attributes already mapped.
        """
        self._mapped_names = mapped_names
        self._target = target

    def __getattr__(self, name):
        """Retrieves an attribute if it has already been mapped.

        Args:
          name (str): attribute name.

        Returns:
          object: attribute value.

        Raises:
          AttributeError: if the attribute has not been mapped yet.
        """
        if name not in self._mapped_names:
            raise AttributeError(name)
        return getattr(self._target, name)


class StructureMap(StorageDataTypeMap):
    """Structure data type map."""

    def __init__(self, data_type_definition):
        """Initializes a structure data type map.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.
        """
        super().__init__(data_type_definition)
        self._attr_getter = None
        self._attribute_names = None
        self._byte_size = None
        self._data_type_maps = None
        self._fold_byte_stream = None
        self._format_string = None
        self._has_conditions = False
        self._has_identity_fold_values = False
        self._has_identity_map_values = False
        self._has_member_value_validators = False
        self._map_byte_stream = None
        self._member_allowed_values = None
        self._member_condition_evaluators = None
        self._member_definitions = None
        self._member_map_values = None
        self._number_of_attributes = None
        self._operation = None
        self._struct_pack = None
        self._struct_unpack_from = None
        self._structure_values_class = runtime.StructureValuesClassFactory.CreateClass(
            data_type_definition
        )
        self._structure_values_class_name = self._structure_values_class.__name__

        self._GetMemberDataTypeMaps(data_type_definition)

        if self._CheckLinearMap(data_type_definition):
            self._fold_byte_stream = self._LinearFoldByteStream
            self._map_byte_stream = self._LinearMapByteStream
            self._byte_size = data_type_definition.GetByteSize()
            self._operation = self._GetByteStreamOperation()
            if isinstance(self._operation, byte_operations.StructOperation):
                # pylint: disable=protected-access
                self._struct_pack = self._operation._struct.pack
                self._struct_unpack_from = self._operation._struct.unpack_from
        else:
            self._fold_byte_stream = self._CompositeFoldByteStream
            self._map_byte_stream = self._CompositeMapByteStream

        # pylint: disable=invalid-name
        self.FoldByteStream = self._fold_byte_stream
        self.MapByteStream = self._map_byte_stream

    def _CheckLinearMap(self, data_type_definition):
        """Determines if the data type definition supports using a linear map.

        Args:
          data_type_definition (DataTypeDefinition): structure data type definition.

        Returns:
          bool: True if a composite map is needed, False otherwise.

        Raises:
          FormatError: if a composite map is needed cannot be determined from the
              data type definition.
        """
        if not data_type_definition:
            raise errors.FormatError("Missing data type definition")

        members = getattr(data_type_definition, "members", None)
        if not members:
            raise errors.FormatError("Invalid data type definition missing members")

        for member_definition in members:
            unwrapped_member = (
                member_definition.member_data_type_definition
                if isinstance(member_definition, data_types.MemberDataTypeDefinition)
                else member_definition
            )
            if member_definition.IsComposite() or isinstance(
                unwrapped_member, data_types.PaddingDefinition
            ):
                return False

            if member_definition.byte_order not in (
                definitions.BYTE_ORDER_NATIVE,
                data_type_definition.byte_order,
            ):
                return False

        return self.GetStructFormatString() is not None

    def _CompositeFoldByteStream(self, mapped_value, context=None, **unused_kwargs):
        """Folds the data type into a byte stream.

        Args:
          mapped_value (object): mapped value.
          context (Optional[DataTypeMapContext]): data type map context.

        Returns:
          bytes: byte stream.

        Raises:
          FoldingError: if the data type definition cannot be folded into
              the byte stream.
        """
        context_state = context.state if context is not None else None

        attribute_index = (
            context_state.get("attribute_index", 0) if context_state else 0
        )
        subcontext = context_state.get("context") if context_state else None

        if not subcontext:
            subcontext_values = (
                dict(context.values) if context is not None and context.values else {}
            )
            subcontext_values[self._structure_values_class_name] = mapped_value
            subcontext = DataTypeMapContext(values=subcontext_values)

        data_attributes = []

        for attribute_index in range(attribute_index, self._number_of_attributes):
            attribute_name = self._attribute_names[attribute_index]
            data_type_map = self._data_type_maps[attribute_index]

            member_value = getattr(mapped_value, attribute_name, None)
            if member_value is None:
                continue

            if data_type_map is None:
                raise errors.FoldingError(
                    f"Missing data type map for attribute: {attribute_name:s}"
                )

            member_data = data_type_map.FoldByteStream(member_value, context=subcontext)
            if member_data is None:
                return None

            data_attributes.append(member_data)

        if context is not None:
            context.state = {}

        return b"".join(data_attributes)

    def _CompositeMapByteStream(
        self,
        byte_stream,
        byte_offset=0,
        context=None,
        recursion_depth=0,
        **unused_kwargs,
    ):
        """Maps a sequence of composite data types on a byte stream.

        Args:
          byte_stream (bytes): byte stream.
          byte_offset (Optional[int]): offset into the byte stream where to start.
          context (Optional[DataTypeMapContext]): data type map context.
          recursion_depth (Optional[int]): recursion depth.

        Returns:
          object: mapped value.

        Raises:
          ByteStreamTooSmallError: if the byte stream is too small.
          MappingError: if the data type definition cannot be mapped on
              the byte stream.
        """
        if recursion_depth > self._MAXIMUM_RECURSION_DEPTH:
            raise errors.MappingError("At maximum recursion depth")

        if byte_offset < 0:
            raise errors.MappingError(f"Invalid byte offset: {byte_offset:d}")

        if context is not None:
            context_state = context.state
            context_values = context.values
            if context_state:
                attribute_index = context_state.get("attribute_index", 0)
                mapped_values = context_state.get("mapped_values")
                subcontext = context_state.get("context")
                members_data_size = context_state.get("members_data_size", 0)
            else:
                attribute_index = 0
                mapped_values = None
                subcontext = None
                members_data_size = 0
            context.byte_size = None
            context._chunk_byte_size = None  # pylint: disable=protected-access
        else:
            context_state = None
            context_values = None
            attribute_index = 0
            mapped_values = None
            subcontext = None
            members_data_size = 0

        if not mapped_values:
            mapped_values = self._structure_values_class()
        if not subcontext:
            subcontext_values = dict(context_values) if context_values else {}
            subcontext_values[self._structure_values_class_name] = mapped_values
            subcontext = DataTypeMapContext(values=subcontext_values)

        initial_byte_offset = byte_offset
        attribute_names = self._attribute_names
        data_type_maps = self._data_type_maps
        member_allowed_values = self._member_allowed_values
        member_condition_evaluators = self._member_condition_evaluators
        has_conditions = self._has_conditions
        has_validators = self._has_member_value_validators

        for attribute_index in range(attribute_index, self._number_of_attributes):
            attribute_name = attribute_names[attribute_index]
            data_type_map = data_type_maps[attribute_index]

            if has_conditions:
                condition_evaluator = member_condition_evaluators[attribute_index]
                if condition_evaluator is not None:
                    try:
                        condition_result = condition_evaluator(subcontext.values)
                    except Exception as exception:
                        raise errors.MappingError(
                            f"Unable to evaluate condition with error: {exception!s}"
                        )

                    if not isinstance(condition_result, bool):
                        raise errors.MappingError(
                            "Condition does not result in a boolean value"
                        )

                    if not condition_result:
                        continue

            try:
                subcontext._chunk_byte_size = None  # pylint: disable=protected-access
                value = data_type_map.MapByteStream(
                    byte_stream,
                    byte_offset=byte_offset,
                    context=subcontext,
                    recursion_depth=recursion_depth + 1,
                    structure_offset=members_data_size,
                )
                setattr(mapped_values, attribute_name, value)

            except errors.ByteStreamTooSmallError:
                if context_state is not None:
                    context_state["attribute_index"] = attribute_index
                    context_state["context"] = subcontext
                    context_state["mapped_values"] = mapped_values
                    context_state["members_data_size"] = members_data_size

                requested_size = byte_offset + (subcontext.requested_size or 0)
                byte_stream_size = len(byte_stream)

                raise errors.ByteStreamTooSmallError(
                    f"Byte stream too small requested: {requested_size:d} available: "
                    f"{byte_stream_size:d}"
                )

            except Exception as exception:
                raise errors.MappingError(exception)

            if has_validators:
                allowed_values = member_allowed_values[attribute_index]
                if allowed_values is not None and value not in allowed_values:
                    self._RaiseUnsupportedValueError(
                        self._member_definitions[attribute_index], value
                    )

            # pylint: disable=protected-access
            chunk_size = (
                subcontext._chunk_byte_size
                if subcontext._chunk_byte_size is not None
                else subcontext.byte_size
            )
            byte_offset += chunk_size
            members_data_size += subcontext.byte_size

        if attribute_index != (self._number_of_attributes - 1):
            if context_state is not None:
                context_state["attribute_index"] = attribute_index
                context_state["context"] = subcontext
                context_state["mapped_values"] = mapped_values
                context_state["members_data_size"] = members_data_size

            raise errors.ByteStreamTooSmallError(
                f"Unable to read: {self._data_type_definition.name:s} from byte "
                f"stream at offset: {byte_offset:d} with error: missing attribute: "
                f"{attribute_index:d}"
            )

        if context is not None:
            context.byte_size = members_data_size
            # pylint: disable=protected-access
            context._chunk_byte_size = byte_offset - initial_byte_offset
            if context.state:
                context.state = {}

        return mapped_values

    def _GetMemberDataTypeMaps(self, data_type_definition):
        """Retrieves the member data type maps.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.

        Raises:
          FormatError: if the data type maps cannot be determined from the data
              type definition.
        """
        if not data_type_definition:
            raise errors.FormatError("Missing data type definition")

        members = getattr(data_type_definition, "members", None)
        if not members:
            raise errors.FormatError("Invalid data type definition missing members")

        self._attribute_names = []
        self._data_type_maps = []
        member_allowed_values = []
        member_condition_evaluators = []
        member_map_values = []
        self._member_definitions = tuple(members)
        self._number_of_attributes = 0

        data_type_map_cache = {}
        struct_byte_order = data_type_definition.byte_order
        has_conditions = False
        has_identity_fold = True
        has_identity_map = True
        has_validators = False

        for member_definition in self._member_definitions:
            member_name = member_definition.name
            condition = getattr(member_definition, "condition", None)
            if condition:
                has_conditions = True
                try:
                    condition_evaluator = expressions.CompileExpression(condition)
                except SyntaxError as exception:
                    raise errors.FormatError(
                        f"Invalid condition expression with error: {exception!s}"
                    )
            else:
                condition_evaluator = None
            member_condition_evaluators.append(condition_evaluator)

            supported_values = getattr(member_definition, "values", None)
            if supported_values:
                has_validators = True
                try:
                    member_allowed_values.append(frozenset(supported_values))
                except TypeError:
                    member_allowed_values.append(tuple(supported_values))
            else:
                member_allowed_values.append(None)

            if isinstance(member_definition, data_types.MemberDataTypeDefinition):
                member_definition = member_definition.member_data_type_definition

            member_byte_order = getattr(member_definition, "byte_order", None)
            needs_byte_order_copy = (
                struct_byte_order != definitions.BYTE_ORDER_NATIVE
                and member_byte_order == definitions.BYTE_ORDER_NATIVE
            )
            cache_key = (id(member_definition), needs_byte_order_copy)

            data_type_map = data_type_map_cache.get(cache_key)
            if data_type_map is None:
                if needs_byte_order_copy:
                    # Make a copy of the data type definition where byte-order can be
                    # safely changed.
                    member_definition = copy.copy(member_definition)
                    member_definition.byte_order = struct_byte_order

                data_type_map = DataTypeMapFactory.CreateDataTypeMapByType(
                    member_definition
                )
                data_type_map_cache[cache_key] = data_type_map

            if not getattr(data_type_map, "_HAS_IDENTITY_FOLD_VALUE", False):
                has_identity_fold = False
            if getattr(data_type_map, "_HAS_IDENTITY_MAP_VALUE", False):
                member_map_values.append(None)
            else:
                has_identity_map = False
                member_map_values.append(getattr(data_type_map, "MapValue", None))

            self._attribute_names.append(member_name)
            self._data_type_maps.append(data_type_map)
            self._number_of_attributes += 1

        self._attr_getter = operator.attrgetter(*self._attribute_names)
        self._has_conditions = has_conditions
        self._has_identity_fold_values = has_identity_fold
        self._has_identity_map_values = has_identity_map
        self._has_member_value_validators = has_validators
        self._member_allowed_values = tuple(member_allowed_values)
        self._member_condition_evaluators = tuple(member_condition_evaluators)
        self._member_map_values = tuple(member_map_values)

    def _LinearFoldByteStream(self, mapped_value, **unused_kwargs):
        """Folds the data type into a byte stream.

        Args:
          mapped_value (object): mapped value.

        Returns:
          bytes: byte stream.

        Raises:
          FoldingError: if the data type definition cannot be folded into
              the byte stream.
        """
        try:
            if (
                self._has_identity_fold_values
                and self._operation is not None
                and self._struct_pack is not None
            ):
                values = self._attr_getter(mapped_value)
                if self._number_of_attributes == 1:
                    return self._struct_pack(values)
                return self._struct_pack(*values)

            attribute_values = []
            for attribute_index, attribute_name in enumerate(self._attribute_names):
                value = getattr(mapped_value, attribute_name, None)
                if value is not None:
                    data_type_map = self._data_type_maps[attribute_index]
                    value = data_type_map.FoldValue(value)
                    attribute_values.append(value)

            if self._operation is not None and self._struct_pack is not None:
                return self._struct_pack(*attribute_values)
            return self._operation.WriteTo(tuple(attribute_values))

        except Exception as exception:
            raise errors.FoldingError(
                f"Unable to write: {self._data_type_definition.name:s} to byte "
                f"stream with error: {exception!s}"
            )

    def _LinearMapByteStream(
        self, byte_stream, byte_offset=0, context=None, **unused_kwargs
    ):
        """Maps a data type sequence on a byte stream.

        Args:
          byte_stream (bytes): byte stream.
          byte_offset (Optional[int]): offset into the byte stream where to start.
          context (Optional[DataTypeMapContext]): data type map context.

        Returns:
          object: mapped value.

        Raises:
          ByteStreamTooSmallError: if the byte stream is too small.
          MappingError: if the data type definition cannot be mapped on
              the byte stream.
        """
        members_data_size = self._byte_size
        if members_data_size is None:
            raise errors.MappingError(
                f"Unable to determine byte size of: {self._data_type_definition.name:s}"
            )

        if context is not None:
            context.byte_size = None
            context.requested_size = members_data_size

        # Inlined bounds check on hot path; keep aligned with _CheckByteStreamSize.
        if byte_offset < 0:
            raise errors.MappingError(f"Invalid byte offset: {byte_offset:d}")

        try:
            byte_stream_size = len(byte_stream)

        except Exception as exception:
            raise errors.MappingError(exception)

        if byte_stream_size - byte_offset < members_data_size:
            if context is not None:
                context.state["attribute_index"] = self._number_of_attributes
                context.state["members_data_size"] = members_data_size

            raise errors.ByteStreamTooSmallError(
                f"Byte stream too small requested: {members_data_size:d} available: "
                f"{byte_stream_size:d}"
            )

        try:
            if self._operation is not None and self._struct_unpack_from is not None:
                struct_tuple = self._struct_unpack_from(byte_stream, byte_offset)
            else:
                struct_tuple = self._operation.ReadFrom(
                    byte_stream, byte_offset=byte_offset
                )

            if self._has_identity_map_values and not self._has_member_value_validators:
                mapped_value = self._structure_values_class(*struct_tuple)
            elif self._has_identity_map_values:
                for index, (value, allowed_values) in enumerate(
                    zip(struct_tuple, self._member_allowed_values)
                ):
                    if allowed_values is not None and value not in allowed_values:
                        self._RaiseUnsupportedValueError(
                            self._member_definitions[index], value
                        )
                mapped_value = self._structure_values_class(*struct_tuple)
            else:
                struct_values = []
                for index, (value, map_value, allowed_values) in enumerate(
                    zip(
                        struct_tuple,
                        self._member_map_values,
                        self._member_allowed_values,
                    )
                ):
                    if map_value is not None:
                        value = map_value(value)

                    if allowed_values is not None and value not in allowed_values:
                        self._RaiseUnsupportedValueError(
                            self._member_definitions[index], value
                        )

                    struct_values.append(value)

                mapped_value = self._structure_values_class(*struct_values)

        except Exception as exception:
            raise errors.MappingError(
                f"Unable to read: {self._data_type_definition.name:s} from byte "
                f"stream at offset: {byte_offset:d} with error: {exception!s}"
            )

        if context is not None:
            context.byte_size = members_data_size
            if context.state:
                context.state = {}

        return mapped_value

    def _RaiseUnsupportedValueError(self, member_definition, value):
        """Raises a MappingError when a mapped member value is not supported.

        Args:
          member_definition (DataTypeDefinition): member data type definition.
          value (object): mapped member value.

        Raises:
          MappingError: always.
        """
        supported_values = getattr(member_definition, "values", ()) or ()
        supported_values_string = ", ".join(
            f"{supported_value!s}" for supported_value in supported_values
        )
        raise errors.MappingError(
            f"Value: {value!s} not in supported values: {supported_values_string:s}"
        )

    def CreateStructureValues(self, *args, **kwargs):
        """Creates a structure values object.

        Returns:
          object: structure values.
        """
        return self._structure_values_class(*args, **kwargs)

    def FoldByteStream(self, mapped_value, **kwargs):
        """Folds the data type into a byte stream.

        Args:
          mapped_value (object): mapped value.

        Returns:
          bytes: byte stream.

        Raises:
          FoldingError: if the data type definition cannot be folded into
              the byte stream.
        """
        return self._fold_byte_stream(mapped_value, **kwargs)

    def GetSizeHint(self, context=None, **unused_kwargs):
        """Retrieves a hint about the size.

        Args:
          context (Optional[DataTypeMapContext]): data type map context, used to
              determine the size hint.

        Returns:
          int: hint of the number of bytes needed from the byte stream or None.
        """
        size_hint = getattr(context, "byte_size", None)
        if size_hint is not None:
            return size_hint

        if self._byte_size is not None:
            return self._byte_size

        context_state = getattr(context, "state", {})

        start_attribute_index = context_state.get("attribute_index", 0)
        mapped_values = context_state.get("mapped_values")
        subcontext = context_state.get("context")

        if not mapped_values:
            mapped_values = self._structure_values_class()
        if not subcontext:
            subcontext_values = (
                dict(context.values) if context is not None and context.values else {}
            )
            subcontext_values[self._structure_values_class_name] = mapped_values
            subcontext = DataTypeMapContext(values=subcontext_values)
        else:
            subcontext_values = subcontext.values

        condition_namespace = None
        if self._has_conditions:
            mapped_names = frozenset(self._attribute_names[:start_attribute_index])
            condition_namespace = dict(subcontext_values)
            condition_namespace[self._structure_values_class_name] = _MappedFieldsProxy(
                mapped_values, mapped_names
            )

        size_hint = context_state.get("members_data_size", 0)
        for attribute_index in range(start_attribute_index, self._number_of_attributes):
            if self._has_conditions:
                condition_evaluator = self._member_condition_evaluators[attribute_index]
                if condition_evaluator is not None:
                    try:
                        condition_result = condition_evaluator(condition_namespace)
                    except (
                        ArithmeticError,
                        AttributeError,
                        LookupError,
                        NameError,
                        TypeError,
                        ValueError,
                    ):
                        break
                    if not isinstance(condition_result, bool):
                        break
                    if not condition_result:
                        continue

            data_type_map = self._data_type_maps[attribute_index]
            if data_type_map is None:
                break

            attribute_size_hint = data_type_map.GetSizeHint(
                byte_offset=size_hint, context=subcontext
            )

            if attribute_size_hint is None:
                break

            size_hint += attribute_size_hint

            # Reset subcontext if the child populated state, while keeping
            # evaluated structure values available.
            if subcontext.state or subcontext.byte_size is not None:
                subcontext = DataTypeMapContext(values=subcontext_values)

        return size_hint

    def GetStructFormatString(self):
        """Retrieves the Python struct format string.

        Returns:
          str: format string as used by Python struct or None if format string
              cannot be determined.
        """
        if self._format_string is None and self._data_type_maps:
            format_strings = []
            for member_data_type_map in self._data_type_maps:
                if member_data_type_map is None:
                    return None

                member_format_string = member_data_type_map.GetStructFormatString()
                if member_format_string is None:
                    return None

                format_strings.append(member_format_string)

            self._format_string = "".join(format_strings)

        return self._format_string

    def MapByteStream(self, byte_stream, **kwargs):
        """Maps the data type on a byte stream.

        Args:
          byte_stream (bytes): byte stream.

        Returns:
          object: mapped value.

        Raises:
          MappingError: if the data type definition cannot be mapped on
              the byte stream.
        """
        return self._map_byte_stream(byte_stream, **kwargs)


class StructureGroupMap(LayoutDataTypeMap):
    """Structure group data type map."""

    def __init__(self, data_type_definition):
        """Initializes a data type map.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.

        Raises:
          FormatError: if the data type map cannot be determined from the data
              type definition.
        """
        default_data_type_map = None
        if data_type_definition.default:
            default_data_type_map = DataTypeMapFactory.CreateDataTypeMapByType(
                data_type_definition.default
            )

        super().__init__(data_type_definition)
        self._base_data_type_map = DataTypeMapFactory.CreateDataTypeMapByType(
            data_type_definition.base
        )
        self._base_identifier_name = None
        self._base_identifier_size = None
        self._base_identifier_unpack_from = None
        # pylint: disable=protected-access
        if (
            isinstance(self._base_data_type_map, StructureMap)
            and self._base_data_type_map._byte_size is not None
            and self._base_data_type_map._number_of_attributes == 1
            and self._base_data_type_map._has_identity_map_values
            and not self._base_data_type_map._has_member_value_validators
            and self._base_data_type_map._struct_unpack_from is not None
        ):
            self._base_identifier_name = self._base_data_type_map._attribute_names[0]
            self._base_identifier_size = self._base_data_type_map._byte_size
            self._base_identifier_unpack_from = (
                self._base_data_type_map._struct_unpack_from
            )

        self._data_type_maps = None
        self._default_data_type_map = default_data_type_map

        self._GetMemberDataTypeMaps(data_type_definition)

    def _GetMemberDataTypeMaps(self, data_type_definition):
        """Retrieves the member data type maps.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.

        Raises:
          FormatError: if the data type maps cannot be determined from the data
              type definition.
        """
        if not data_type_definition:
            raise errors.FormatError("Missing data type definition")

        members = getattr(data_type_definition, "members", None)
        if not members:
            raise errors.FormatError("Invalid data type definition missing members")

        self._data_type_maps = {}

        for group_member_definition in members:
            struct_member_definition = (
                group_member_definition.GetMemberDefinitionByName(
                    data_type_definition.identifier
                )
            )

            if not struct_member_definition:
                raise errors.FormatError(
                    f"No such member: {data_type_definition.identifier:s} of: "
                    f"{group_member_definition.name:s}"
                )

            if struct_member_definition.values is None:
                raise errors.FormatError(
                    f"No values defined for member: "
                    f"{data_type_definition.identifier:s} of: "
                    f"{group_member_definition.name:s}"
                )

            data_type_map = DataTypeMapFactory.CreateDataTypeMapByType(
                group_member_definition
            )

            for value in struct_member_definition.values:
                if value in self._data_type_maps:
                    raise errors.FormatError(
                        f"Duplicate value: {value!s} for member: "
                        f"{data_type_definition.identifier:s} of: "
                        f"{group_member_definition.name:s}"
                    )

                self._data_type_maps[value] = data_type_map

    @decorators.deprecated
    def GetByteSize(self):  # pylint: disable=redundant-returns-doc
        """Retrieves the byte size of the data type map.

        This method is deprecated use GetSizeHint instead.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """
        return None

    def GetSizeHint(self, context=None, **kwargs):
        """Retrieves a hint about the size.

        Args:
          context (Optional[DataTypeMapContext]): data type map context, used to
              determine the size hint.

        Returns:
          int: hint of the number of bytes needed from the byte stream or None.
        """
        size_hint = getattr(context, "byte_size", None)
        if size_hint is not None:
            return size_hint

        context_state = getattr(context, "state", {})

        member_identifier = context_state.get("member_identifier")
        subcontext = context_state.get("context")

        if not subcontext:
            subcontext_values = (
                dict(context.values) if context is not None and context.values else None
            )
            subcontext = DataTypeMapContext(values=subcontext_values)

        member_data_type_map = None
        if member_identifier is not None:
            member_data_type_map = self._data_type_maps.get(
                member_identifier, self._default_data_type_map
            )
        if member_data_type_map:
            return member_data_type_map.GetSizeHint(context=subcontext, **kwargs)

        return self._base_data_type_map.GetSizeHint(context=subcontext, **kwargs)

    def MapByteStream(
        self, byte_stream, byte_offset=0, context=None, recursion_depth=0, **kwargs
    ):
        """Maps the data type on a byte stream.

        Args:
          byte_stream (bytes): byte stream.
          byte_offset (Optional[int]): offset into the byte stream where to start.
          context (Optional[DataTypeMapContext]): data type map context.
          recursion_depth (Optional[int]): recursion depth.

        Returns:
          object: mapped value.

        Raises:
          ByteStreamTooSmallError: if the byte stream is too small.
          MappingError: if the data type definition cannot be mapped on
              the byte stream.
        """
        context_state = context.state if context is not None else None
        context_values = context.values if context is not None else None

        member_identifier = (
            context_state.get("member_identifier") if context_state else None
        )
        subcontext = context_state.get("context") if context_state else None

        if member_identifier is None:
            if (
                subcontext is None
                and self._base_identifier_unpack_from is not None
                and self._base_identifier_name == self._data_type_definition.identifier
            ):
                base_size = self._base_identifier_size
                if byte_offset < 0:
                    raise errors.MappingError(f"Invalid byte offset: {byte_offset:d}")
                try:
                    byte_stream_size = len(byte_stream)
                except Exception as exception:
                    raise errors.MappingError(exception)
                if byte_stream_size - byte_offset < base_size:
                    if context is not None:
                        context.requested_size = base_size
                    raise errors.ByteStreamTooSmallError(
                        f"Byte stream too small requested: {base_size:d} available: "
                        f"{byte_stream_size:d}"
                    )
                try:
                    member_identifier = self._base_identifier_unpack_from(
                        byte_stream, byte_offset
                    )[0]
                except Exception as exception:
                    raise errors.MappingError(exception)
            else:
                if not subcontext:
                    subcontext = DataTypeMapContext(
                        values=dict(context_values) if context_values else None
                    )

                try:
                    mapped_base_value = self._base_data_type_map.MapByteStream(
                        byte_stream,
                        byte_offset=byte_offset,
                        context=subcontext,
                        recursion_depth=recursion_depth,
                        **kwargs,
                    )

                except errors.ByteStreamTooSmallError as exception:
                    if context is not None:
                        context.requested_size = subcontext.requested_size
                        context.state["context"] = subcontext
                    raise exception

                except Exception as exception:
                    raise errors.MappingError(exception)

                member_identifier = getattr(
                    mapped_base_value, self._data_type_definition.identifier, None
                )
                if member_identifier is None:
                    raise errors.MappingError(
                        f"Unable to determine value of "
                        f"{self._data_type_definition.identifier:s}"
                    )

                subcontext = None

            if context_state is not None:
                context_state["member_identifier"] = member_identifier

        member_data_type_map = self._data_type_maps.get(
            member_identifier, self._default_data_type_map
        )
        if member_data_type_map is None:
            raise errors.MappingError(
                f"Missing member data type map for "
                f"{self._data_type_definition.identifier:s}: "
                f"{member_identifier!s}"
            )

        if context is not None:
            if not subcontext:
                subcontext = DataTypeMapContext(
                    values=dict(context_values) if context_values else None
                )
            context.byte_size = None
            context._chunk_byte_size = None  # pylint: disable=protected-access

        try:
            value = member_data_type_map.MapByteStream(
                byte_stream,
                byte_offset=byte_offset,
                context=subcontext,
                recursion_depth=recursion_depth,
                **kwargs,
            )

        except errors.ByteStreamTooSmallError as exception:
            if context is not None:
                context.requested_size = subcontext.requested_size
                context.state["context"] = subcontext
            raise exception

        except Exception as exception:
            raise errors.MappingError(exception)

        if context is not None:
            context.byte_size = subcontext.byte_size
            # pylint: disable=protected-access
            context._chunk_byte_size = subcontext._chunk_byte_size
            if context.state:
                context.state = {}

        return value
