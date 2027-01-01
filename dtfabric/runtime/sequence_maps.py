"""Sequence, stream, and string data type maps."""

import abc
import copy
import struct
import sys

from dtfabric import data_types
from dtfabric import definitions
from dtfabric import errors
from dtfabric.runtime import byte_operations
from dtfabric.runtime import expressions
from dtfabric.runtime import primitive_maps

DataTypeMapContext = primitive_maps.DataTypeMapContext
DataTypeMapFactory = primitive_maps.DataTypeMapFactory
StorageDataTypeMap = primitive_maps.StorageDataTypeMap


class ElementSequenceDataTypeMap(StorageDataTypeMap):
    """Element sequence data type map."""

    def __init__(self, data_type_definition):
        """Initializes a sequence data type map.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.
        """
        super().__init__(data_type_definition)
        self._element_data_type_map = None
        self._element_data_type_definition = None
        self._elements_data_size_expression = None
        self._number_of_elements_expression = None

        self._GetElementDataTypeMap(data_type_definition)

        if data_type_definition.elements_data_size_expression:
            try:
                self._elements_data_size_expression = expressions.CompileExpression(
                    data_type_definition.elements_data_size_expression
                )
            except SyntaxError as exception:
                raise errors.FormatError(
                    f"Invalid elements data size expression with error: {exception!s}"
                )

        if data_type_definition.number_of_elements_expression:
            try:
                self._number_of_elements_expression = expressions.CompileExpression(
                    data_type_definition.number_of_elements_expression
                )
            except SyntaxError as exception:
                raise errors.FormatError(
                    f"Invalid number of elements expression with error: {exception!s}"
                )

    def _CalculateElementsDataSize(self, context):
        """Calculates the elements data size.

        Args:
          context (Optional[DataTypeMapContext]): data type map context, used to
              determine the size hint.

        Returns:
          int: the elements data size or None if not available.
        """
        context_state = context.state if context is not None else None

        elements_data_size = (
            context_state.get("elements_data_size") if context_state else None
        )
        if elements_data_size is not None:
            return elements_data_size

        if self._HasElementsDataSize():
            elements_data_size = self._EvaluateElementsDataSize(context)

        elif self._HasNumberOfElements():
            element_byte_size = self._element_data_type_definition.GetByteSize()
            if element_byte_size is not None:
                number_of_elements = (
                    context_state.get("number_of_elements") if context_state else None
                )
                if number_of_elements is None:
                    number_of_elements = self._EvaluateNumberOfElements(context)

                if number_of_elements is not None:
                    elements_data_size = number_of_elements * element_byte_size

        return elements_data_size

    def _EvaluateElementsDataSize(self, context):
        """Evaluates elements data size.

        Args:
          context (DataTypeMapContext): data type map context.

        Returns:
          int: elements data size.

        Raises:
          MappingError: if the elements data size cannot be determined.
        """
        return self._EvaluateSizeExpression(
            self._data_type_definition.elements_data_size,
            self._elements_data_size_expression,
            context,
            "elements data size",
        )

    def _EvaluateNumberOfElements(self, context):
        """Evaluates number of elements.

        Args:
          context (DataTypeMapContext): data type map context.

        Returns:
          int: number of elements.

        Raises:
          MappingError: if the number of elements cannot be determined.
        """
        return self._EvaluateSizeExpression(
            self._data_type_definition.number_of_elements,
            self._number_of_elements_expression,
            context,
            "number of elements",
        )

    def _EvaluateSizeExpression(
        self, static_value, expression_evaluator, context, value_name
    ):
        """Evaluates a static or expression-based non-negative size value.

        Args:
          static_value (Optional[int]): static size value.
          expression_evaluator (Optional[callable]): compiled expression evaluator.
          context (Optional[DataTypeMapContext]): data type map context.
          value_name (str): human-readable name for error messages.

        Returns:
          int: evaluated non-negative size value.

        Raises:
          MappingError: if the value cannot be determined or is invalid.
        """
        evaluated_value = None
        if static_value is not None:
            evaluated_value = static_value

        elif expression_evaluator is not None:
            namespace = context.values if context is not None and context.values else {}
            try:
                evaluated_value = expression_evaluator(namespace)
            except Exception as exception:
                raise errors.MappingError(
                    f"Unable to determine {value_name:s} with error: {exception!s}"
                )

        if (
            not isinstance(evaluated_value, int)
            or isinstance(evaluated_value, bool)
            or evaluated_value < 0
        ):
            raise errors.MappingError(f"Invalid {value_name:s}: {evaluated_value!s}")

        return evaluated_value

    def _GetElementDataTypeDefinition(self, data_type_definition):
        """Retrieves the element data type definition.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.

        Returns:
          DataTypeDefinition: element data type definition.

        Raises:
          FormatError: if the element data type cannot be determined from the data
              type definition.
        """
        if not data_type_definition:
            raise errors.FormatError("Missing data type definition")

        element_data_type_definition = getattr(
            data_type_definition, "element_data_type_definition", None
        )
        if not element_data_type_definition:
            raise errors.FormatError("Invalid data type definition missing element")

        return element_data_type_definition

    def _GetElementDataTypeMap(self, data_type_definition):
        """Retrieves the element data type map.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.

        Raises:
          FormatError: if the data type map cannot be determined from the data
              type definition.
        """
        element_data_type_definition = self._GetElementDataTypeDefinition(
            data_type_definition
        )

        element_byte_order = getattr(element_data_type_definition, "byte_order", None)
        if (
            data_type_definition.byte_order != definitions.BYTE_ORDER_NATIVE
            and element_byte_order == definitions.BYTE_ORDER_NATIVE
        ):
            # Make a copy of the data type definition where byte-order can be
            # safely changed.
            element_data_type_definition = copy.copy(element_data_type_definition)
            element_data_type_definition.byte_order = data_type_definition.byte_order

        self._element_data_type_map = DataTypeMapFactory.CreateDataTypeMapByType(
            element_data_type_definition
        )
        self._element_data_type_definition = element_data_type_definition

    def _HasElementsDataSize(self):
        """Checks if the data type defines an elements data size.

        Returns:
          bool: True if the data types defines an elements data size.
        """
        return (
            self._data_type_definition.elements_data_size is not None
            or self._data_type_definition.elements_data_size_expression is not None
        )

    def _HasElementsTerminator(self):
        """Checks if the data type defines an elements terminator.

        Returns:
          bool: True if the data types defines an elements terminator.
        """
        return self._data_type_definition.elements_terminator is not None

    def _HasNumberOfElements(self):
        """Checks if the data type defines a number of elements.

        Returns:
          bool: True if the data types defines a number of elements.
        """
        return (
            self._data_type_definition.number_of_elements is not None
            or self._data_type_definition.number_of_elements_expression is not None
        )

    @abc.abstractmethod
    def FoldByteStream(self, mapped_value, **unused_kwargs):
        """Folds the data type into a byte stream.

        Args:
          mapped_value (object): mapped value.

        Returns:
          bytes: byte stream.

        Raises:
          FoldingError: if the data type definition cannot be folded into
              the byte stream.
        """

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

        context_state = getattr(context, "state", {})

        elements_data_size = context_state.get("elements_data_size")
        if elements_data_size is not None:
            return elements_data_size

        if self._HasElementsDataSize():
            elements_data_size = self._data_type_definition.GetByteSize()
            if elements_data_size is None:
                try:
                    elements_data_size = self._EvaluateElementsDataSize(context)
                except errors.MappingError:
                    pass

        elif self._HasElementsTerminator():
            element_size_hint = self._element_data_type_definition.GetByteSize()
            if element_size_hint is None:
                subcontext = context_state.get("context")
                element_size_hint = self._element_data_type_map.GetSizeHint(
                    context=subcontext
                )

            if element_size_hint is not None:
                elements_data_size = context_state.get("elements_data_offset", 0)
                elements_data_size += element_size_hint

        elif self._HasNumberOfElements():
            number_of_elements = context_state.get("number_of_elements")
            if number_of_elements is None:
                try:
                    number_of_elements = self._EvaluateNumberOfElements(context)
                except errors.MappingError:
                    pass

            if number_of_elements is not None:
                element_byte_size = self._element_data_type_definition.GetByteSize()
                if element_byte_size:
                    elements_data_size = number_of_elements * element_byte_size
                else:
                    subcontext = context_state.get("context")
                    element_size_hint = self._element_data_type_map.GetSizeHint(
                        context=subcontext
                    )
                    if element_size_hint is not None:
                        elements_data_size = context_state.get(
                            "elements_data_offset", 0
                        )
                        elements_data_size += element_size_hint

        return elements_data_size

    def GetStructByteOrderString(self):
        """Retrieves the Python struct format string.

        Returns:
          str: format string as used by Python struct or None if format string
              cannot be determined.
        """
        if not self._element_data_type_map:
            return None

        return self._element_data_type_map.GetStructByteOrderString()

    @abc.abstractmethod
    def MapByteStream(self, byte_stream, **unused_kwargs):
        """Maps the data type on a byte stream.

        Args:
          byte_stream (bytes): byte stream.

        Returns:
          object: mapped value.

        Raises:
          MappingError: if the data type definition cannot be mapped on
              the byte stream.
        """


class SequenceMap(ElementSequenceDataTypeMap):
    """Sequence data type map."""

    def __init__(self, data_type_definition):
        """Initializes a sequence data type map.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.
        """
        super().__init__(data_type_definition)
        self._byte_size = None
        self._element_byte_order_string = None
        self._element_byte_size = None
        self._element_format_string = None
        self._element_identity_fold = getattr(
            self._element_data_type_map, "_HAS_IDENTITY_FOLD_VALUE", False
        )
        self._element_identity_map = getattr(
            self._element_data_type_map, "_HAS_IDENTITY_MAP_VALUE", False
        )
        self._fold_byte_stream = None
        self._map_byte_stream = None
        self._operation = None
        self._struct_pack = None
        self._struct_unpack_from = None

        if (
            self._element_data_type_definition.IsComposite()
            or data_type_definition.elements_data_size_expression is not None
            or data_type_definition.elements_terminator is not None
            or data_type_definition.number_of_elements_expression is not None
        ):
            self._fold_byte_stream = self._CompositeFoldByteStream
            self._map_byte_stream = self._CompositeMapByteStream
            if (
                not self._element_data_type_definition.IsComposite()
                and self._element_data_type_map is not None
            ):
                element_format_string = (
                    self._element_data_type_map.GetStructFormatString()
                )
                element_byte_order_string = (
                    self._element_data_type_map.GetStructByteOrderString()
                )
                element_byte_size = self._element_data_type_definition.GetByteSize()
                if (
                    element_format_string
                    and element_byte_order_string
                    and element_byte_size
                ):
                    self._element_byte_order_string = element_byte_order_string
                    self._element_byte_size = element_byte_size
                    self._element_format_string = element_format_string
        else:
            self._fold_byte_stream = self._LinearFoldByteStream
            self._map_byte_stream = self._LinearMapByteStream
            self._byte_size = data_type_definition.GetByteSize()
            self._operation = self._GetByteStreamOperation()
            if isinstance(self._operation, byte_operations.StructOperation):
                # pylint: disable=protected-access
                self._struct_pack = self._operation._struct.pack
                self._struct_unpack_from = self._operation._struct.unpack_from

        # pylint: disable=invalid-name
        self.FoldByteStream = self._fold_byte_stream
        self.MapByteStream = self._map_byte_stream

    def _GetByteStreamOperation(self):
        """Retrieves the byte stream operation.

        Returns:
          ByteStreamOperation: byte stream operation or None if undetermined.
        """
        element_definition = self._element_data_type_definition
        if isinstance(
            element_definition, data_types.IntegerDefinition
        ) and element_definition.size in (3, 6):
            data_size = self._byte_size
            if not data_size:
                return None
            number_of_values, _ = divmod(data_size, element_definition.size)
            return byte_operations.IntegerOperation(
                element_definition.size,
                self.GetStructByteOrderString(),
                element_definition.format != definitions.FORMAT_UNSIGNED,
                number_of_values=number_of_values,
            )
        return super()._GetByteStreamOperation()

    def _CompositeFoldByteStream(self, mapped_value, byte_offset=0, **unused_kwargs):
        """Folds the data type into a byte stream.

        Args:
          mapped_value (object): mapped value.
          byte_offset (Optional[int]): offset into the byte stream where to start.

        Returns:
          bytes: byte stream.

        Raises:
          FoldingError: if the data type definition cannot be folded into
              the byte stream.
        """
        raise errors.FoldingError(
            f"Folding composite sequence: {self._data_type_definition.name:s} "
            f"is not supported."
        )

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
          tuple[object, ...]: mapped values.

        Raises:
          ByteStreamTooSmallError: if the byte stream is too small.
          MappingError: if the data type definition cannot be mapped on
              the byte stream.
        """
        if recursion_depth > self._MAXIMUM_RECURSION_DEPTH:
            raise errors.MappingError("At maximum recursion depth")

        if byte_offset < 0:
            raise errors.MappingError(f"Invalid byte offset: {byte_offset:d}")

        elements_data_size = None
        elements_terminator = None
        number_of_elements = None

        if self._HasElementsDataSize():
            elements_data_size = self._EvaluateElementsDataSize(context)

            element_byte_size = self._element_data_type_definition.GetByteSize()
            if element_byte_size is not None:
                number_of_elements, _ = divmod(elements_data_size, element_byte_size)

        elif self._HasNumberOfElements():
            number_of_elements = self._EvaluateNumberOfElements(context)

        if self._HasElementsTerminator():
            elements_terminator = self._data_type_definition.elements_terminator

        if (
            elements_data_size is None
            and elements_terminator is None
            and number_of_elements is None
        ):
            raise errors.MappingError(
                "Unable to determine element terminator or number of elements"
            )

        context_state = context.state if context is not None else None

        initial_byte_offset = byte_offset
        if context_state:
            elements_data_offset = context_state.get("elements_data_offset", 0)
            element_index = context_state.get("element_index", 0)
            mapped_values = context_state.get("mapped_values")
            if mapped_values is None:
                mapped_values = []
            subcontext = context_state.get("context")
        else:
            elements_data_offset = 0
            element_index = 0
            mapped_values = []
            subcontext = None
        element_value = None

        if context is not None:
            context.byte_size = None
            context._chunk_byte_size = None  # pylint: disable=protected-access

        if (
            elements_terminator is None
            and element_index == 0
            and number_of_elements is not None
            and self._element_format_string is not None
        ):
            total_byte_size = number_of_elements * self._element_byte_size
            if elements_data_size is None or total_byte_size >= elements_data_size:
                try:
                    byte_stream_size = len(byte_stream)
                except Exception as exception:
                    raise errors.MappingError(exception)

                if byte_stream_size - byte_offset >= total_byte_size:
                    try:
                        if number_of_elements == 0:
                            bulk_values = ()
                        elif (
                            self._element_format_string == "B"
                            and self._element_identity_map
                            and isinstance(byte_stream, (bytes, bytearray, memoryview))
                        ):
                            bulk_values = tuple(
                                byte_stream[byte_offset : byte_offset + total_byte_size]
                            )
                        else:
                            struct_tuple = struct.unpack_from(
                                f"{self._element_byte_order_string:s}"
                                f"{number_of_elements:d}"
                                f"{self._element_format_string:s}",
                                byte_stream,
                                byte_offset,
                            )
                            if self._element_identity_map:
                                bulk_values = struct_tuple
                            else:
                                bulk_values = tuple(
                                    map(
                                        self._element_data_type_map.MapValue,
                                        struct_tuple,
                                    )
                                )
                    except Exception as exception:
                        raise errors.MappingError(exception)

                    if context is not None:
                        context.byte_size = total_byte_size
                        # pylint: disable=protected-access
                        context._chunk_byte_size = total_byte_size
                        if context.state:
                            context.state = {}

                    return bulk_values

        if not subcontext:
            subcontext = DataTypeMapContext()

        try:
            byte_stream_size = len(byte_stream)

            while byte_offset < byte_stream_size:
                if (
                    number_of_elements is not None
                    and element_index == number_of_elements
                ):
                    break

                if (
                    elements_data_size is not None
                    and elements_data_offset >= elements_data_size
                ):
                    break

                subcontext._chunk_byte_size = None  # pylint: disable=protected-access
                element_value = self._element_data_type_map.MapByteStream(
                    byte_stream,
                    byte_offset=byte_offset,
                    context=subcontext,
                    recursion_depth=recursion_depth + 1,
                )

                # pylint: disable=protected-access
                chunk_size = (
                    subcontext._chunk_byte_size
                    if subcontext._chunk_byte_size is not None
                    else subcontext.byte_size
                )
                byte_offset += chunk_size
                elements_data_offset += subcontext.byte_size
                element_index += 1
                mapped_values.append(element_value)

                if (
                    elements_terminator is not None
                    and element_value == elements_terminator
                ):
                    break

        except errors.ByteStreamTooSmallError:
            if context_state is not None:
                context_state["context"] = subcontext
                context_state["element_index"] = element_index
                context_state["elements_data_offset"] = elements_data_offset
                context_state["elements_data_size"] = elements_data_size
                context_state["mapped_values"] = mapped_values
                context_state["number_of_elements"] = number_of_elements

            requested_size = byte_offset + (subcontext.requested_size or 0)
            byte_stream_size = len(byte_stream)
            raise errors.ByteStreamTooSmallError(
                f"Byte stream too small requested: {requested_size:d} available: "
                f"{byte_stream_size:d}"
            )

        except Exception as exception:
            raise errors.MappingError(exception)

        found_terminator = (
            elements_terminator is not None and element_value == elements_terminator
        )

        if (
            number_of_elements is not None
            and element_index != number_of_elements
            and not found_terminator
        ):
            if context_state is not None:
                context_state["context"] = subcontext
                context_state["element_index"] = element_index
                context_state["elements_data_offset"] = elements_data_offset
                context_state["elements_data_size"] = elements_data_size
                context_state["mapped_values"] = mapped_values
                context_state["number_of_elements"] = number_of_elements

            error_element_index = element_index

            raise errors.ByteStreamTooSmallError(
                f"Unable to read: {self._data_type_definition.name:s} from byte "
                f"stream at offset: {byte_offset:d} with error: missing element: "
                f"{error_element_index:d}"
            )

        if (
            elements_data_size is not None
            and elements_data_offset < elements_data_size
            and not found_terminator
        ):
            if context_state is not None:
                context_state["context"] = subcontext
                context_state["element_index"] = element_index
                context_state["elements_data_offset"] = elements_data_offset
                context_state["elements_data_size"] = elements_data_size
                context_state["mapped_values"] = mapped_values
                context_state["number_of_elements"] = number_of_elements

            raise errors.ByteStreamTooSmallError(
                f"Unable to read: {self._data_type_definition.name:s} from byte "
                f"stream at offset: {byte_offset:d} with error: missing elements data"
            )

        if (
            elements_terminator is not None
            and not found_terminator
            and (
                elements_data_size is None or elements_data_offset < elements_data_size
            )
            and (number_of_elements is None or element_index < number_of_elements)
        ):
            if context_state is not None:
                context_state["context"] = subcontext
                context_state["element_index"] = element_index
                context_state["elements_data_offset"] = elements_data_offset
                context_state["elements_data_size"] = elements_data_size
                context_state["mapped_values"] = mapped_values
                context_state["number_of_elements"] = number_of_elements

            raise errors.ByteStreamTooSmallError(
                f"Unable to read: {self._data_type_definition.name:s} from byte "
                f"stream at offset: {byte_offset:d} with error: unable to find "
                f"elements terminator"
            )

        if context is not None:
            context.byte_size = elements_data_offset
            # pylint: disable=protected-access
            context._chunk_byte_size = byte_offset - initial_byte_offset
            if context.state:
                context.state = {}

        return tuple(mapped_values)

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
            if self._byte_size == 0:
                if len(mapped_value) != 0:
                    raise ValueError("Expected empty sequence")
                return b""

            if self._element_identity_fold:
                folded_values = mapped_value
            else:
                folded_values = tuple(
                    map(self._element_data_type_map.FoldValue, mapped_value)
                )
            if self._operation is not None and self._struct_pack is not None:
                return self._struct_pack(*folded_values)
            return self._operation.WriteTo(folded_values)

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
          tuple[object, ...]: mapped values.

        Raises:
          ByteStreamTooSmallError: if the byte stream is too small.
          MappingError: if the data type definition cannot be mapped on
              the byte stream.
        """
        elements_data_size = self._byte_size
        if elements_data_size is None:
            raise errors.MappingError(
                f"Unable to determine byte size of: {self._data_type_definition.name:s}"
            )

        if context is not None:
            context.byte_size = None
            context.requested_size = elements_data_size

        # Inlined bounds check on hot path; keep aligned with _CheckByteStreamSize.
        if byte_offset < 0:
            raise errors.MappingError(f"Invalid byte offset: {byte_offset:d}")

        try:
            byte_stream_size = len(byte_stream)

        except Exception as exception:
            raise errors.MappingError(exception)

        if byte_stream_size - byte_offset < elements_data_size:
            if context is not None:
                context.state["elements_data_size"] = elements_data_size

            raise errors.ByteStreamTooSmallError(
                f"Byte stream too small requested: {elements_data_size:d} "
                f"available: {byte_stream_size:d}"
            )

        if elements_data_size == 0:
            if context is not None:
                context.byte_size = 0
                if context.state:
                    context.state = {}
            return ()

        try:
            if self._operation is not None and self._struct_unpack_from is not None:
                struct_tuple = self._struct_unpack_from(byte_stream, byte_offset)
            else:
                struct_tuple = self._operation.ReadFrom(
                    byte_stream, byte_offset=byte_offset
                )

            if self._element_identity_map:
                mapped_values = struct_tuple
            else:
                mapped_values = tuple(
                    map(self._element_data_type_map.MapValue, struct_tuple)
                )

        except Exception as exception:
            raise errors.MappingError(
                f"Unable to read: {self._data_type_definition.name:s} from byte "
                f"stream at offset: {byte_offset:d} with error: {exception!s}"
            )

        if context is not None:
            context.byte_size = elements_data_size
            if context.state:
                context.state = {}

        return mapped_values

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

    def GetStructFormatString(self):
        """Retrieves the Python struct format string.

        Returns:
          str: format string as used by Python struct or None if format string
              cannot be determined.
        """
        if not self._element_data_type_map:
            return None

        number_of_elements = None
        if self._data_type_definition.elements_data_size:
            element_byte_size = self._element_data_type_definition.GetByteSize()
            if element_byte_size is None:
                return None

            number_of_elements, _ = divmod(
                self._data_type_definition.elements_data_size, element_byte_size
            )

        elif self._data_type_definition.number_of_elements:
            number_of_elements = self._data_type_definition.number_of_elements

        format_string = self._element_data_type_map.GetStructFormatString()
        if not number_of_elements or not format_string:
            return None

        return f"{number_of_elements:d}{format_string:s}"

    def MapByteStream(self, byte_stream, **kwargs):
        """Maps the data type on a byte stream.

        Args:
          byte_stream (bytes): byte stream.

        Returns:
          tuple[object, ...]: mapped values.

        Raises:
          MappingError: if the data type definition cannot be mapped on
              the byte stream.
        """
        return self._map_byte_stream(byte_stream, **kwargs)


class StreamMap(ElementSequenceDataTypeMap):
    """Stream data type map."""

    def __init__(self, data_type_definition):
        """Initializes a stream data type map.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.

        Raises:
          FormatError: if the data type map cannot be determined from the data
              type definition.
        """
        super().__init__(data_type_definition)

        if self._element_data_type_definition.IsComposite():
            raise errors.FormatError("Unsupported composite element data type")

        self._element_byte_size = self._element_data_type_definition.GetByteSize()
        self._elements_terminator = self._NormalizeElementsTerminator(
            data_type_definition.elements_terminator
        )
        self._has_dynamic_size = (
            self._elements_data_size_expression is not None
            or self._number_of_elements_expression is not None
        )
        static_size = None
        if not self._has_dynamic_size and (
            self._HasElementsDataSize() or self._HasNumberOfElements()
        ):
            candidate_size = data_type_definition.GetByteSize()
            if candidate_size is not None and candidate_size >= 0:
                static_size = candidate_size
        self._static_elements_data_size = static_size

    def _FindAlignedTerminator(
        self, byte_stream, byte_offset, element_byte_size, elements_terminator
    ):
        """Finds an element-aligned terminator offset in a byte stream.

        Args:
          byte_stream (bytes): byte stream.
          byte_offset (int): starting offset in the byte stream.
          element_byte_size (int): alignment step in bytes.
          elements_terminator (bytes): terminator byte sequence.

        Returns:
          int: offset of the terminator in byte_stream, or -1 if not found.
        """
        terminator_size = len(elements_terminator)
        if isinstance(byte_stream, (bytes, bytearray)):
            if element_byte_size == 1:
                return byte_stream.find(elements_terminator, byte_offset)

            search_offset = byte_offset
            while True:
                terminator_offset = byte_stream.find(elements_terminator, search_offset)
                if terminator_offset == -1:
                    return -1

                if (terminator_offset - byte_offset) % element_byte_size == 0:
                    return terminator_offset

                search_offset = terminator_offset + 1

        byte_stream_size = len(byte_stream)
        elements_data_offset = byte_offset
        while elements_data_offset + terminator_size <= byte_stream_size:
            next_offset = elements_data_offset + terminator_size
            if byte_stream[elements_data_offset:next_offset] == elements_terminator:
                return elements_data_offset
            elements_data_offset += element_byte_size

        return -1

    def _NormalizeElementsTerminator(self, elements_terminator):
        """Validates and converts elements_terminator into bytes.

        Args:
          elements_terminator (Optional[bytes|int]): raw terminator value.

        Returns:
          bytes: normalized terminator bytes or None if unset.

        Raises:
          FormatError: if the terminator is empty or cannot be converted to bytes.
        """
        if elements_terminator is None:
            return None

        if isinstance(elements_terminator, bytes):
            if not elements_terminator:
                raise errors.FormatError("Empty elements terminator")
            return elements_terminator

        if isinstance(elements_terminator, int) and not isinstance(
            elements_terminator, bool
        ):
            element_byte_size = self._element_data_type_definition.GetByteSize()
            if not element_byte_size:
                raise errors.FormatError(
                    "Unable to convert integer elements terminator without element size"
                )

            byte_order = self._element_data_type_definition.byte_order
            if byte_order == definitions.BYTE_ORDER_BIG_ENDIAN:
                endian = "big"
            elif byte_order == definitions.BYTE_ORDER_LITTLE_ENDIAN:
                endian = "little"
            else:
                endian = sys.byteorder

            try:
                return elements_terminator.to_bytes(
                    element_byte_size,
                    byteorder=endian,
                    signed=elements_terminator < 0,
                )
            except OverflowError as exception:
                raise errors.FormatError(
                    f"Unsupported elements terminator value: {elements_terminator!s} "
                    f"with error: {exception!s}"
                )

        raise errors.FormatError(
            f"Unsupported elements terminator: {elements_terminator!r}"
        )

    def FoldByteStream(self, mapped_value, context=None, **unused_kwargs):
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
        if not isinstance(mapped_value, (bytes, bytearray)):
            raise errors.FoldingError(
                f"Unable to write: {self._data_type_definition.name:s} to byte "
                f"stream with unsupported value type: {type(mapped_value).__name__:s}"
            )

        try:
            elements_data_size = self._CalculateElementsDataSize(context)
        except errors.MappingError as exception:
            raise errors.FoldingError(
                f"Unable to determine elements data size with error: {exception!s}"
            )
        if elements_data_size is not None:
            if elements_data_size != len(mapped_value):
                raise errors.FoldingError(
                    "Mismatch between elements data size and mapped value size"
                )

        elif not self._HasElementsTerminator():
            raise errors.FoldingError("Unable to determine elements data size")

        else:
            elements_terminator = self._elements_terminator
            elements_terminator_size = len(elements_terminator)
            if mapped_value[-elements_terminator_size:] != elements_terminator:
                mapped_value = b"".join([mapped_value, elements_terminator])

        return (
            bytes(mapped_value) if isinstance(mapped_value, bytearray) else mapped_value
        )

    def GetStructFormatString(self):
        """Retrieves the Python struct format string.

        Returns:
          str: format string as used by Python struct or None if format string
              cannot be determined.
        """
        byte_size = self._data_type_definition.GetByteSize()
        if not byte_size:
            return None

        return f"{byte_size:d}B"

    def MapByteStream(self, byte_stream, byte_offset=0, context=None, **unused_kwargs):
        """Maps the data type on a byte stream.

        Args:
          byte_stream (bytes): byte stream.
          byte_offset (Optional[int]): offset into the byte stream where to start.
          context (Optional[DataTypeMapContext]): data type map context.

        Returns:
          tuple[object, ...]: mapped values.

        Raises:
          ByteStreamTooSmallError: if the byte stream is too small.
          MappingError: if the data type definition cannot be mapped on
              the byte stream.
        """
        if self._static_elements_data_size is not None and (
            context is None or not context.state
        ):
            elements_data_size = self._static_elements_data_size
        elif (
            not self._has_dynamic_size
            and self._elements_terminator is not None
            and (context is None or not context.state)
            and not self._HasElementsDataSize()
            and not self._HasNumberOfElements()
        ):
            elements_data_size = None
        else:
            elements_data_size = self._CalculateElementsDataSize(context)

        if context is not None:
            context.byte_size = None
            context.requested_size = elements_data_size

        if elements_data_size is not None:
            if byte_offset < 0:
                raise errors.MappingError(f"Invalid byte offset: {byte_offset:d}")
            try:
                byte_stream_size = len(byte_stream)
            except Exception as exception:
                raise errors.MappingError(exception)
            if byte_stream_size - byte_offset < elements_data_size:
                if context is not None:
                    context.state["elements_data_size"] = elements_data_size
                raise errors.ByteStreamTooSmallError(
                    f"Byte stream too small requested: {elements_data_size:d} "
                    f"available: {byte_stream_size:d}"
                )

        elif self._elements_terminator is None:
            raise errors.MappingError(
                "Unable to determine elements data size and missing elements "
                "terminator"
            )

        else:
            byte_stream_size = self._CheckByteStreamSize(byte_stream, byte_offset, 0)

            element_byte_size = self._element_byte_size
            if not element_byte_size:
                raise errors.MappingError(
                    f"Unable to determine element byte size of: "
                    f"{self._data_type_definition.name:s}"
                )

            terminator_offset = self._FindAlignedTerminator(
                byte_stream,
                byte_offset,
                element_byte_size,
                self._elements_terminator,
            )
            if terminator_offset == -1:
                if context is not None:
                    context.state["elements_data_offset"] = (
                        byte_stream_size - byte_offset
                    )

                raise errors.ByteStreamTooSmallError(
                    f"Unable to read: {self._data_type_definition.name:s} from byte "
                    f"stream at offset: {byte_offset:d} with error: unable to find "
                    f"elements terminator"
                )

            elements_data_size = (
                terminator_offset - byte_offset + len(self._elements_terminator)
            )

        if context is not None:
            context.byte_size = elements_data_size
            if context.state:
                context.state = {}

        return byte_stream[byte_offset : byte_offset + elements_data_size]


class StringMap(StreamMap):
    """String data type map."""

    def FoldByteStream(
        self, mapped_value, context=None, **unused_kwargs
    ):  # pylint: disable=arguments-differ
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
        try:
            byte_stream = mapped_value.encode(self._data_type_definition.encoding)

        except Exception as exception:
            raise errors.FoldingError(
                f"Unable to write: {self._data_type_definition.name:s} to byte "
                f"stream with error: {exception!s}"
            )

        return super().FoldByteStream(byte_stream, context=context)

    def MapByteStream(
        self, byte_stream, byte_offset=0, context=None, **unused_kwargs
    ):  # pylint: disable=arguments-differ
        """Maps the data type on a byte stream.

        Args:
          byte_stream (bytes): byte stream.
          byte_offset (Optional[int]): offset into the byte stream where to start.
          context (Optional[DataTypeMapContext]): data type map context.

        Returns:
          str: mapped values.

        Raises:
          ByteStreamTooSmallError: if the byte stream is too small.
          MappingError: if the data type definition cannot be mapped on
              the byte stream.
        """
        byte_stream = super().MapByteStream(
            byte_stream, byte_offset=byte_offset, context=context
        )

        elements_terminator = self._elements_terminator
        if elements_terminator is not None:
            terminator_size = len(elements_terminator)
            element_byte_size = self._element_byte_size or terminator_size
            if (
                self._static_elements_data_size is None
                and not self._has_dynamic_size
                and terminator_size == element_byte_size
            ):
                # StreamMap.MapByteStream already sliced right after the first
                # aligned terminator.
                byte_stream = byte_stream[:-terminator_size]
            else:
                # Remove the elements terminator and any trailing data from
                # the byte stream.
                terminator_offset = self._FindAlignedTerminator(
                    byte_stream,
                    0,
                    element_byte_size,
                    elements_terminator,
                )
                if terminator_offset != -1:
                    byte_stream = byte_stream[:terminator_offset]

        try:
            if isinstance(byte_stream, memoryview):
                byte_stream = byte_stream.tobytes()
            return byte_stream.decode(self._data_type_definition.encoding)

        except Exception as exception:
            raise errors.MappingError(
                f"Unable to read: {self._data_type_definition.name:s} from byte "
                f"stream at offset: {byte_offset:d} with error: {exception!s}"
            )
