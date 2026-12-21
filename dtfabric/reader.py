"""The data type definition reader objects."""

import abc

import yaml

from dtfabric import data_types
from dtfabric import definitions
from dtfabric import errors

_YamlLoader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


class DataTypeDefinitionsReader:
    """Data type definitions reader."""

    _DATA_TYPE_CALLBACKS = {
        definitions.TYPE_INDICATOR_BOOLEAN: "_ReadBooleanDataTypeDefinition",
        definitions.TYPE_INDICATOR_CHARACTER: "_ReadCharacterDataTypeDefinition",
        definitions.TYPE_INDICATOR_CONSTANT: "_ReadConstantDataTypeDefinition",
        definitions.TYPE_INDICATOR_ENUMERATION: ("_ReadEnumerationDataTypeDefinition"),
        definitions.TYPE_INDICATOR_FLOATING_POINT: (
            "_ReadFloatingPointDataTypeDefinition"
        ),
        definitions.TYPE_INDICATOR_FORMAT: "_ReadFormatDataTypeDefinition",
        definitions.TYPE_INDICATOR_INTEGER: "_ReadIntegerDataTypeDefinition",
        definitions.TYPE_INDICATOR_PADDING: "_ReadPaddingDataTypeDefinition",
        definitions.TYPE_INDICATOR_SEQUENCE: "_ReadSequenceDataTypeDefinition",
        definitions.TYPE_INDICATOR_STREAM: "_ReadStreamDataTypeDefinition",
        definitions.TYPE_INDICATOR_STRING: "_ReadStringDataTypeDefinition",
        definitions.TYPE_INDICATOR_STRUCTURE: "_ReadStructureDataTypeDefinition",
        definitions.TYPE_INDICATOR_STRUCTURE_FAMILY: (
            "_ReadStructureFamilyDataTypeDefinition"
        ),
        definitions.TYPE_INDICATOR_STRUCTURE_GROUP: (
            "_ReadStructureGroupDataTypeDefinition"
        ),
        definitions.TYPE_INDICATOR_UNION: "_ReadUnionDataTypeDefinition",
        definitions.TYPE_INDICATOR_UUID: "_ReadUUIDDataTypeDefinition",
    }

    _INTEGER_FORMAT_ATTRIBUTES = frozenset(
        [definitions.FORMAT_SIGNED, definitions.FORMAT_UNSIGNED]
    )

    _SUPPORTED_DEFINITION_VALUES_DATA_TYPE = frozenset(
        ["aliases", "description", "name", "type", "urls"]
    )

    _SUPPORTED_DEFINITION_VALUES_LAYOUT_ELEMENT = frozenset(["data_type", "offset"])

    _SUPPORTED_DEFINITION_VALUES_MEMBER_DATA_TYPE = frozenset(
        [
            "aliases",
            "condition",
            "data_type",
            "description",
            "name",
            "type",
            "value",
            "values",
        ]
    )

    _SUPPORTED_DEFINITION_VALUES_STORAGE_DATA_TYPE = frozenset(["attributes"]).union(
        _SUPPORTED_DEFINITION_VALUES_DATA_TYPE
    )

    _SUPPORTED_DEFINITION_VALUES_STORAGE_DATA_TYPE_WITH_MEMBERS = frozenset(
        ["members"]
    ).union(_SUPPORTED_DEFINITION_VALUES_STORAGE_DATA_TYPE)

    _SUPPORTED_DEFINITION_VALUES_CONSTANT = frozenset(["value"]).union(
        _SUPPORTED_DEFINITION_VALUES_DATA_TYPE
    )

    _SUPPORTED_DEFINITION_VALUES_ENUMERATION = frozenset(["values"]).union(
        _SUPPORTED_DEFINITION_VALUES_DATA_TYPE
    )

    _SUPPORTED_DEFINITION_VALUES_ELEMENTS_DATA_TYPE = frozenset(
        [
            "element_data_type",
            "elements_data_size",
            "elements_terminator",
            "number_of_elements",
        ]
    ).union(_SUPPORTED_DEFINITION_VALUES_DATA_TYPE)

    _SUPPORTED_DEFINITION_VALUES_ELEMENTS_MEMBER_DATA_TYPE = frozenset(
        [
            "element_data_type",
            "elements_data_size",
            "elements_terminator",
            "number_of_elements",
        ]
    ).union(_SUPPORTED_DEFINITION_VALUES_MEMBER_DATA_TYPE)

    _SUPPORTED_DEFINITION_VALUES_FORMAT = frozenset(
        ["attributes", "layout", "metadata"]
    ).union(_SUPPORTED_DEFINITION_VALUES_DATA_TYPE)

    _SUPPORTED_DEFINITION_VALUES_PADDING = frozenset(["alignment_size"]).union(
        _SUPPORTED_DEFINITION_VALUES_MEMBER_DATA_TYPE
    )

    _SUPPORTED_DEFINITION_VALUES_STRING = frozenset(["encoding"]).union(
        _SUPPORTED_DEFINITION_VALUES_ELEMENTS_DATA_TYPE
    )

    _SUPPORTED_DEFINITION_VALUES_STRING_MEMBER = frozenset(["encoding"]).union(
        _SUPPORTED_DEFINITION_VALUES_ELEMENTS_MEMBER_DATA_TYPE
    )

    _SUPPORTED_DEFINITION_VALUES_STRUCTURE_FAMILY = frozenset(
        ["base", "members"]
    ).union(_SUPPORTED_DEFINITION_VALUES_DATA_TYPE)

    _SUPPORTED_DEFINITION_VALUES_STRUCTURE_GROUP = frozenset(
        ["base", "default", "identifier", "members"]
    ).union(_SUPPORTED_DEFINITION_VALUES_DATA_TYPE)

    _SUPPORTED_ATTRIBUTES_STORAGE_DATA_TYPE = frozenset(["byte_order"])

    _SUPPORTED_ATTRIBUTES_FIXED_SIZE_DATA_TYPE = frozenset(["size", "units"]).union(
        _SUPPORTED_ATTRIBUTES_STORAGE_DATA_TYPE
    )

    _SUPPORTED_ATTRIBUTES_BOOLEAN = frozenset(["false_value", "true_value"]).union(
        _SUPPORTED_ATTRIBUTES_FIXED_SIZE_DATA_TYPE
    )

    _SUPPORTED_ATTRIBUTES_FORMAT = frozenset(["byte_order"])

    _SUPPORTED_ATTRIBUTES_INTEGER = frozenset(["format"]).union(
        _SUPPORTED_ATTRIBUTES_FIXED_SIZE_DATA_TYPE
    )

    def _CheckAliases(self, aliases, definition_name):
        """Validates an aliases definition value.

        Args:
          aliases (Optional[object]): aliases value to validate.
          definition_name (str): name of the definition.

        Returns:
          Optional[list[str]]: validated aliases list or None.

        Raises:
          DefinitionReaderError: if aliases is not a list of strings.
        """
        if aliases is None:
            return None

        if not isinstance(aliases, list) or not all(
            isinstance(alias, str) for alias in aliases
        ):
            raise errors.DefinitionReaderError(
                definition_name, "invalid aliases, expected list of strings"
            )

        return aliases

    def _CheckSupportedValues(
        self, definition_values, supported_definition_values, definition_name
    ):
        """Validates that all keys in definition_values are supported.

        Args:
          definition_values (dict[str, object]): definition values.
          supported_definition_values (frozenset[str]): supported keys.
          definition_name (str): name of the definition.

        Raises:
          DefinitionReaderError: if unsupported keys are present.
        """
        if not definition_values.keys() <= supported_definition_values:
            unsupported_definition_values = (
                definition_values.keys() - supported_definition_values
            )
            values_string = ", ".join(unsupported_definition_values)
            raise errors.DefinitionReaderError(
                definition_name, f"unsupported definition values: {values_string:s}"
            )

    def _GetDataTypeCallback(self, type_indicator, definition_name):
        """Retrieves the reader callback for a data type indicator.

        Args:
          type_indicator (object): data type indicator.
          definition_name (str): name of the definition.

        Returns:
          callable: reader callback method.

        Raises:
          DefinitionReaderError: if the data type indicator is unsupported.
        """
        data_type_callback = None
        if isinstance(type_indicator, str):
            callback_name = self._DATA_TYPE_CALLBACKS.get(type_indicator)
            if callback_name:
                data_type_callback = getattr(self, callback_name, None)

        if not data_type_callback:
            raise errors.DefinitionReaderError(
                definition_name,
                f"unsupported data type definition: {type_indicator!s}",
            )

        return data_type_callback

    def _ReadBooleanDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads a boolean data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          BooleanDefinition: boolean data type definition.
        """
        definition_object = self._ReadFixedSizeDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_types.BooleanDefinition,
            definition_name,
            self._SUPPORTED_ATTRIBUTES_BOOLEAN,
            is_member=is_member,
            supported_size_values=(1, 2, 4),
        )

        attributes = definition_values.get("attributes")
        if attributes:
            if "false_value" in attributes:
                false_value = attributes["false_value"]
                if false_value is not None and (
                    not isinstance(false_value, int) or isinstance(false_value, bool)
                ):
                    raise errors.DefinitionReaderError(
                        definition_name,
                        f"unsupported false_value attribute: {false_value!s}",
                    )
                definition_object.false_value = false_value
            if "true_value" in attributes:
                true_value = attributes["true_value"]
                if true_value is not None and (
                    not isinstance(true_value, int) or isinstance(true_value, bool)
                ):
                    raise errors.DefinitionReaderError(
                        definition_name,
                        f"unsupported true_value attribute: {true_value!s}",
                    )
                definition_object.true_value = true_value

        return definition_object

    def _ReadByteOrderAttribute(
        self, definition_values, definition_name, supported_attributes
    ):
        """Validates attributes and reads the byte_order attribute if present.

        Args:
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          supported_attributes (set[str]): names of the supported attributes.

        Returns:
          str: byte-order value or None if attributes are not set.

        Raises:
          DefinitionReaderError: if attributes contain unsupported keys or an
              unsupported byte-order value.
        """
        attributes = definition_values.get("attributes")
        if not attributes:
            return None

        if not isinstance(attributes, dict):
            raise errors.DefinitionReaderError(
                definition_name, "invalid attributes, expected mapping"
            )

        if not attributes.keys() <= supported_attributes:
            unsupported_attributes = attributes.keys() - supported_attributes
            attributes_string = ", ".join(unsupported_attributes)
            raise errors.DefinitionReaderError(
                definition_name, f"unsupported attributes: {attributes_string:s}"
            )

        byte_order = attributes.get("byte_order", definitions.BYTE_ORDER_NATIVE)
        if byte_order not in definitions.BYTE_ORDERS:
            raise errors.DefinitionReaderError(
                definition_name,
                f"unsupported byte-order attribute: {byte_order!s}",
            )

        return byte_order

    def _ReadCharacterDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads a character data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          CharacterDataTypeDefinition: character data type definition.
        """
        return self._ReadFixedSizeDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_types.CharacterDefinition,
            definition_name,
            self._SUPPORTED_ATTRIBUTES_FIXED_SIZE_DATA_TYPE,
            is_member=is_member,
            supported_size_values=(1, 2, 4),
        )

    def _ReadConstantDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads a constant data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          ConstantDataTypeDefinition: constant data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        if is_member:
            raise errors.DefinitionReaderError(
                definition_name, ("data type not supported as member")
            )

        value = definition_values.get("value")
        if value is None:
            raise errors.DefinitionReaderError(definition_name, "missing value")

        definition_object = self._ReadDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_types.ConstantDefinition,
            definition_name,
            self._SUPPORTED_DEFINITION_VALUES_CONSTANT,
        )
        definition_object.value = value

        return definition_object

    # pylint: disable=unused-argument

    def _ReadDataTypeDefinition(
        self,
        definitions_registry,
        definition_values,
        data_type_definition_class,
        definition_name,
        supported_definition_values,
    ):
        """Reads a data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          data_type_definition_class (str): data type definition class.
          definition_name (str): name of the definition.
          supported_definition_values (set[str]): names of the supported definition
              values.

        Returns:
          DataTypeDefinition: data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        self._CheckSupportedValues(
            definition_values, supported_definition_values, definition_name
        )

        aliases = self._CheckAliases(definition_values.get("aliases"), definition_name)
        description = definition_values.get("description")
        urls = definition_values.get("urls")

        return data_type_definition_class(
            definition_name, aliases=aliases, description=description, urls=urls
        )

    def _ReadDataTypeDefinitionWithMembers(
        self,
        definitions_registry,
        definition_values,
        data_type_definition_class,
        definition_name,
        supports_conditions=False,
    ):
        """Reads a data type definition with members.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          data_type_definition_class (str): data type definition class.
          definition_name (str): name of the definition.
          supports_conditions (Optional[bool]): True if conditions are supported
              by the data type definition.

        Returns:
          StringDefinition: string data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        members = definition_values.get("members")
        if not members:
            raise errors.DefinitionReaderError(definition_name, "missing members")

        supported_definition_values = (
            self._SUPPORTED_DEFINITION_VALUES_STORAGE_DATA_TYPE_WITH_MEMBERS
        )
        definition_object = self._ReadDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_type_definition_class,
            definition_name,
            supported_definition_values,
        )
        byte_order = self._ReadByteOrderAttribute(
            definition_values,
            definition_name,
            self._SUPPORTED_ATTRIBUTES_STORAGE_DATA_TYPE,
        )
        if byte_order is not None:
            definition_object.byte_order = byte_order

        if not isinstance(members, list):
            raise errors.DefinitionReaderError(
                definition_name, "invalid members, expected list"
            )

        for member in members:
            if not isinstance(member, dict):
                raise errors.DefinitionReaderError(
                    definition_name, "invalid member, expected mapping"
                )

            section = member.get("section")
            if section:
                member_section_definition = data_types.MemberSectionDefinition(section)
                definition_object.AddSectionDefinition(member_section_definition)
            else:
                member_data_type_definition = self._ReadMemberDataTypeDefinitionMember(
                    definitions_registry,
                    member,
                    definition_object.name,
                    supports_conditions=supports_conditions,
                )

                try:
                    definition_object.AddMemberDefinition(member_data_type_definition)
                except KeyError as exception:
                    raise errors.DefinitionReaderError(
                        definition_name, f"{exception!s}"
                    )

        return definition_object

    def _ReadElementSequenceDataTypeDefinition(
        self,
        definitions_registry,
        definition_values,
        data_type_definition_class,
        definition_name,
        supported_definition_values,
    ):
        """Reads an element sequence data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          data_type_definition_class (str): data type definition class.
          definition_name (str): name of the definition.
          supported_definition_values (set[str]): names of the supported definition
              values.

        Returns:
          SequenceDefinition: sequence data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        self._CheckSupportedValues(
            definition_values, supported_definition_values, definition_name
        )

        element_data_type = definition_values.get("element_data_type")
        if not element_data_type or not isinstance(element_data_type, str):
            raise errors.DefinitionReaderError(
                definition_name, ("missing element data type")
            )

        elements_data_size = definition_values.get("elements_data_size")
        elements_terminator = definition_values.get("elements_terminator")
        number_of_elements = definition_values.get("number_of_elements")

        size_values = (elements_data_size, elements_terminator, number_of_elements)
        size_values = [value for value in size_values if value is not None]

        if not size_values:
            message = (
                "missing element data size, elements terminator and number of elements"
            )
            raise errors.DefinitionReaderError(
                definition_name,
                message,
            )

        if elements_data_size is not None and number_of_elements is not None:
            message = (
                "element data size and number of elements not allowed to be set "
                "at the same time"
            )
            raise errors.DefinitionReaderError(
                definition_name,
                message,
            )

        element_data_type_definition = definitions_registry.GetDefinitionByName(
            element_data_type
        )
        if not element_data_type_definition:
            message = f"undefined element data type: {element_data_type:s}"
            raise errors.DefinitionReaderError(
                definition_name,
                message,
            )

        aliases = self._CheckAliases(definition_values.get("aliases"), definition_name)
        description = definition_values.get("description")
        urls = definition_values.get("urls")

        definition_object = data_type_definition_class(
            definition_name,
            element_data_type_definition,
            aliases=aliases,
            data_type=element_data_type,
            description=description,
            urls=urls,
        )

        if elements_data_size is not None:
            if isinstance(elements_data_size, bool):
                raise errors.DefinitionReaderError(
                    definition_name,
                    f"unsupported elements data size: {elements_data_size!s}",
                )
            try:
                definition_object.elements_data_size = int(elements_data_size)
            except (TypeError, ValueError):
                if not isinstance(elements_data_size, str):
                    raise errors.DefinitionReaderError(
                        definition_name,
                        f"unsupported elements data size: {elements_data_size!s}",
                    )
                definition_object.elements_data_size_expression = elements_data_size

        elif number_of_elements is not None:
            if isinstance(number_of_elements, bool):
                raise errors.DefinitionReaderError(
                    definition_name,
                    f"unsupported number of elements: {number_of_elements!s}",
                )
            try:
                definition_object.number_of_elements = int(number_of_elements)
            except (TypeError, ValueError):
                if not isinstance(number_of_elements, str):
                    raise errors.DefinitionReaderError(
                        definition_name,
                        f"unsupported number of elements: {number_of_elements!s}",
                    )
                definition_object.number_of_elements_expression = number_of_elements

        if elements_terminator is not None:
            if isinstance(elements_terminator, str):
                try:
                    elements_terminator = elements_terminator.encode("ascii")
                except UnicodeEncodeError as exception:
                    raise errors.DefinitionReaderError(
                        definition_name,
                        f"unsupported elements terminator: {exception!s}",
                    )

            definition_object.elements_terminator = elements_terminator

        return definition_object

    def _ReadEnumerationDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads an enumeration data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          EnumerationDataTypeDefinition: enumeration data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        if is_member:
            raise errors.DefinitionReaderError(
                definition_name, ("data type not supported as member")
            )

        values = definition_values.get("values")
        if not values:
            raise errors.DefinitionReaderError(definition_name, "missing values")

        definition_object = self._ReadDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_types.EnumerationDefinition,
            definition_name,
            self._SUPPORTED_DEFINITION_VALUES_ENUMERATION,
        )

        if not isinstance(values, list):
            raise errors.DefinitionReaderError(
                definition_name, "invalid values, expected list"
            )

        last_name = None
        for enumeration_value in values:
            if not isinstance(enumeration_value, dict):
                raise errors.DefinitionReaderError(
                    definition_name, "invalid enumeration value, expected mapping"
                )

            aliases = self._CheckAliases(
                enumeration_value.get("aliases"), definition_name
            )
            description = enumeration_value.get("description")
            name = enumeration_value.get("name")
            number = enumeration_value.get("number")

            if not name or not isinstance(name, str) or number is None:
                if last_name:
                    error_location = f"after: {last_name:s}"
                else:
                    error_location = "at start"

                raise errors.DefinitionReaderError(
                    definition_name, (f"{error_location:s} missing name or number")
                )

            try:
                definition_object.AddValue(
                    name, number, aliases=aliases, description=description
                )
            except KeyError as exception:
                raise errors.DefinitionReaderError(definition_name, f"{exception!s}")

            last_name = name

        return definition_object

    def _ReadFixedSizeDataTypeDefinition(
        self,
        definitions_registry,
        definition_values,
        data_type_definition_class,
        definition_name,
        supported_attributes,
        default_size=definitions.SIZE_NATIVE,
        default_units="bytes",
        is_member=False,
        supported_size_values=None,
    ):
        """Reads a fixed-size data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          data_type_definition_class (str): data type definition class.
          definition_name (str): name of the definition.
          supported_attributes (set[str]): names of the supported attributes.
          default_size (Optional[int]): default size.
          default_units (Optional[str]): default units.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.
          supported_size_values (Optional[tuple[int]]): supported size values,
              or None if not set.

        Returns:
          FixedSizeDataTypeDefinition: fixed-size data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        definition_object = self._ReadStorageDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_type_definition_class,
            definition_name,
            supported_attributes,
            is_member=is_member,
        )

        attributes = definition_values.get("attributes")
        if attributes:
            size = attributes.get("size", default_size)
            if size != definitions.SIZE_NATIVE:
                if isinstance(size, bool):
                    raise errors.DefinitionReaderError(
                        definition_name,
                        f"unsupported size attribute: {size!s}",
                    )

                try:
                    size = int(size)
                except (TypeError, ValueError):
                    raise errors.DefinitionReaderError(
                        definition_name,
                        f"unsupported size attribute: {size!s}",
                    )

                if supported_size_values and size not in supported_size_values:
                    raise errors.DefinitionReaderError(
                        definition_name,
                        f"unsupported size value: {size!s}",
                    )

            definition_object.size = size
            definition_object.units = attributes.get("units", default_units)

        return definition_object

    def _ReadFloatingPointDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads a floating-point data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          FloatingPointDefinition: floating-point data type definition.
        """
        return self._ReadFixedSizeDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_types.FloatingPointDefinition,
            definition_name,
            self._SUPPORTED_ATTRIBUTES_FIXED_SIZE_DATA_TYPE,
            is_member=is_member,
            supported_size_values=(4, 8),
        )

    def _ReadFormatDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads a format data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          FormatDefinition: format definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        if is_member:
            raise errors.DefinitionReaderError(
                definition_name, ("data type not supported as member")
            )

        definition_object = self._ReadDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_types.FormatDefinition,
            definition_name,
            self._SUPPORTED_DEFINITION_VALUES_FORMAT,
        )

        layout = definition_values.get("layout", [])
        definition_object.layout = self._ReadFormatLayout(
            definitions_registry, layout, definition_name
        )

        definition_object.metadata = definition_values.get("metadata", {})

        byte_order = self._ReadByteOrderAttribute(
            definition_values, definition_name, self._SUPPORTED_ATTRIBUTES_FORMAT
        )
        if byte_order is not None:
            definition_object.byte_order = byte_order

        return definition_object

    def _ReadFormatLayout(
        self, definitions_registry, definition_values, definition_name
    ):
        """Reads the layout of a format data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          FormatDefinition: format definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        if not isinstance(definition_values, list):
            raise errors.DefinitionReaderError(
                definition_name, "invalid layout, expected list"
            )

        layout_elements = []
        for index, layout_element in enumerate(definition_values):
            if not isinstance(layout_element, dict):
                raise errors.DefinitionReaderError(
                    definition_name,
                    f"invalid layout element: {index:d} expected mapping",
                )

            data_type = layout_element.get("data_type")
            offset = layout_element.get("offset")

            if not data_type:
                raise errors.DefinitionReaderError(
                    definition_name,
                    f"invalid layout element: {index:d} missing data type",
                )

            self._CheckSupportedValues(
                layout_element,
                self._SUPPORTED_DEFINITION_VALUES_LAYOUT_ELEMENT,
                definition_name,
            )

            definition_object = data_types.LayoutElementDefinition(
                data_type=data_type, offset=offset
            )
            layout_elements.append(definition_object)

        return layout_elements

    def _ReadIntegerDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads an integer data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          IntegerDataTypeDefinition: integer data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        definition_object = self._ReadFixedSizeDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_types.IntegerDefinition,
            definition_name,
            self._SUPPORTED_ATTRIBUTES_INTEGER,
            is_member=is_member,
            supported_size_values=(1, 2, 3, 4, 6, 8),
        )

        attributes = definition_values.get("attributes")
        if attributes:
            format_attribute = attributes.get("format", definitions.FORMAT_SIGNED)
            if format_attribute not in self._INTEGER_FORMAT_ATTRIBUTES:
                raise errors.DefinitionReaderError(
                    definition_name,
                    f"unsupported format attribute: {format_attribute!s}",
                )

            definition_object.format = format_attribute

        return definition_object

    def _ReadMemberDataTypeDefinitionMember(
        self,
        definitions_registry,
        definition_values,
        definition_name,
        supports_conditions=False,
    ):
        """Reads a member data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          supports_conditions (Optional[bool]): True if conditions are supported
              by the data type definition.

        Returns:
          DataTypeDefinition: structure member data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        if not definition_values:
            raise errors.DefinitionReaderError(
                definition_name, ("invalid structure member missing definition values")
            )

        name = definition_values.get("name")
        type_indicator = definition_values.get("type")

        if name is not None and not isinstance(name, str):
            raise errors.DefinitionReaderError(
                definition_name, "invalid structure member name, expected string"
            )

        if not name and type_indicator != definitions.TYPE_INDICATOR_UNION:
            raise errors.DefinitionReaderError(
                definition_name, ("invalid structure member missing name")
            )

        # TODO: detect duplicate names.

        data_type = definition_values.get("data_type")

        type_values = (data_type, type_indicator)
        type_values = [value for value in type_values if value is not None]

        if not type_values:
            name = name or "<NAMELESS>"
            message = (
                f"invalid structure member: {name:s} both data type and type are "
                f"missing"
            )
            raise errors.DefinitionReaderError(
                definition_name,
                message,
            )

        if len(type_values) > 1:
            name = name or "<NAMELESS>"
            raise errors.DefinitionReaderError(
                definition_name,
                f"invalid structure member: {name:s} data type and type not allowed "
                f"to be set at the same time",
            )

        condition = definition_values.get("condition")
        if not supports_conditions and condition:
            name = name or "<NAMELESS>"
            raise errors.DefinitionReaderError(
                definition_name,
                (f"invalid structure member: {name:s} unsupported condition"),
            )

        value = definition_values.get("value")
        values = definition_values.get("values")

        if None not in (value, values):
            name = name or "<NAMELESS>"
            message = (
                f"invalid structure member: {name:s} value and values not allowed to "
                f"be set at the same time"
            )
            raise errors.DefinitionReaderError(
                definition_name,
                message,
            )

        if value is not None and values is None:
            values = [value]

        if values is not None and not isinstance(values, list):
            raise errors.DefinitionReaderError(
                definition_name, "invalid values, expected list"
            )

        supported_values = None
        if values:
            supported_values = []
            for value in values:
                if isinstance(value, str):
                    # Note that latin1 is used here since the ascii encoding is limited
                    # to 127 characters.
                    try:
                        value = value.encode("latin1")
                    except UnicodeEncodeError as exception:
                        raise errors.DefinitionReaderError(
                            definition_name, f"unsupported value: {exception!s}"
                        )

                supported_values.append(value)

        definition_object = None

        if type_indicator is not None:
            data_type_callback = self._GetDataTypeCallback(type_indicator, name)

            try:
                data_type_definition = data_type_callback(
                    definitions_registry, definition_values, name, is_member=True
                )
            except errors.DefinitionReaderError as exception:
                exception_name = exception.name or "<NAMELESS>"
                raise errors.DefinitionReaderError(
                    definition_name, (f"in: {exception_name:s} {exception.message:s}")
                )

            if condition or supported_values:
                definition_object = data_types.MemberDataTypeDefinition(
                    name,
                    data_type_definition,
                    aliases=data_type_definition.aliases,
                    condition=condition,
                    description=data_type_definition.description,
                    values=supported_values,
                )
            else:
                definition_object = data_type_definition

        elif data_type is not None:
            if not isinstance(data_type, str):
                name = name or "<NAMELESS>"
                raise errors.DefinitionReaderError(
                    definition_name,
                    f"invalid structure member: {name:s} invalid data type: "
                    f"{data_type!s}",
                )

            data_type_definition = definitions_registry.GetDefinitionByName(data_type)
            if not data_type_definition:
                name = name or "<NAMELESS>"
                message = (
                    f"invalid structure member: {name:s} undefined data type: "
                    f"{data_type:s}"
                )
                raise errors.DefinitionReaderError(
                    definition_name,
                    message,
                )

            self._CheckSupportedValues(
                definition_values,
                self._SUPPORTED_DEFINITION_VALUES_MEMBER_DATA_TYPE,
                definition_name,
            )

            aliases = self._CheckAliases(
                definition_values.get("aliases"), definition_name
            )
            description = definition_values.get("description")

            definition_object = data_types.MemberDataTypeDefinition(
                name,
                data_type_definition,
                aliases=aliases,
                condition=condition,
                data_type=data_type,
                description=description,
                values=supported_values,
            )

        return definition_object

    def _ReadPaddingDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads a padding data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          PaddingtDefinition: padding definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        if not is_member:
            raise errors.DefinitionReaderError(
                definition_name, ("data type only supported as member")
            )

        definition_object = self._ReadDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_types.PaddingDefinition,
            definition_name,
            self._SUPPORTED_DEFINITION_VALUES_PADDING,
        )

        alignment_size = definition_values.get("alignment_size")
        if alignment_size is None or alignment_size == "":
            raise errors.DefinitionReaderError(
                definition_name, ("missing alignment_size")
            )

        if isinstance(alignment_size, bool):
            raise errors.DefinitionReaderError(
                definition_name,
                f"unsupported alignment size attribute: {alignment_size!s}",
            )

        try:
            alignment_size = int(alignment_size)
        except (TypeError, ValueError):
            raise errors.DefinitionReaderError(
                definition_name,
                f"unsupported alignment size attribute: {alignment_size!s}",
            )

        if alignment_size not in (2, 4, 8, 16):
            raise errors.DefinitionReaderError(
                definition_name,
                f"unsupported alignment size value: {alignment_size!s}",
            )

        definition_object.alignment_size = alignment_size

        return definition_object

    def _ReadSequenceDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads a sequence data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          SequenceDefinition: sequence data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        if is_member:
            supported_definition_values = (
                self._SUPPORTED_DEFINITION_VALUES_ELEMENTS_MEMBER_DATA_TYPE
            )
        else:
            supported_definition_values = (
                self._SUPPORTED_DEFINITION_VALUES_ELEMENTS_DATA_TYPE
            )

        return self._ReadElementSequenceDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_types.SequenceDefinition,
            definition_name,
            supported_definition_values,
        )

    def _ReadStorageDataTypeDefinition(
        self,
        definitions_registry,
        definition_values,
        data_type_definition_class,
        definition_name,
        supported_attributes,
        is_member=False,
    ):
        """Reads a storage data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          data_type_definition_class (str): data type definition class.
          definition_name (str): name of the definition.
          supported_attributes (set[str]): names of the supported attributes.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          StorageDataTypeDefinition: storage data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        if is_member:
            supported_definition_values = (
                self._SUPPORTED_DEFINITION_VALUES_MEMBER_DATA_TYPE
            )
        else:
            supported_definition_values = (
                self._SUPPORTED_DEFINITION_VALUES_STORAGE_DATA_TYPE
            )

        definition_object = self._ReadDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_type_definition_class,
            definition_name,
            supported_definition_values,
        )

        byte_order = self._ReadByteOrderAttribute(
            definition_values, definition_name, supported_attributes
        )
        if byte_order is not None:
            definition_object.byte_order = byte_order

        return definition_object

    def _ReadStreamDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads a stream data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          StreamDefinition: stream data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        if is_member:
            supported_definition_values = (
                self._SUPPORTED_DEFINITION_VALUES_ELEMENTS_MEMBER_DATA_TYPE
            )
        else:
            supported_definition_values = (
                self._SUPPORTED_DEFINITION_VALUES_ELEMENTS_DATA_TYPE
            )

        return self._ReadElementSequenceDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_types.StreamDefinition,
            definition_name,
            supported_definition_values,
        )

    def _ReadStringDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads a string data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          StringDefinition: string data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        if is_member:
            supported_definition_values = (
                self._SUPPORTED_DEFINITION_VALUES_STRING_MEMBER
            )
        else:
            supported_definition_values = self._SUPPORTED_DEFINITION_VALUES_STRING

        definition_object = self._ReadElementSequenceDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_types.StringDefinition,
            definition_name,
            supported_definition_values,
        )

        encoding = definition_values.get("encoding")
        if not encoding:
            raise errors.DefinitionReaderError(definition_name, "missing encoding")

        definition_object.encoding = encoding

        return definition_object

    def _ReadStructureDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads a structure data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          StructureDefinition: structure data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        if is_member:
            raise errors.DefinitionReaderError(
                definition_name, ("data type not supported as member")
            )

        return self._ReadDataTypeDefinitionWithMembers(
            definitions_registry,
            definition_values,
            data_types.StructureDefinition,
            definition_name,
            supports_conditions=True,
        )

    def _ReadStructureFamilyDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads a structure family data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          StructureDefinition: structure data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        if is_member:
            raise errors.DefinitionReaderError(
                definition_name, ("data type not supported as member")
            )

        self._CheckSupportedValues(
            definition_values,
            self._SUPPORTED_DEFINITION_VALUES_STRUCTURE_FAMILY,
            definition_name,
        )

        base = definition_values.get("base")
        if not base or not isinstance(base, str):
            raise errors.DefinitionReaderError(definition_name, "missing base")

        base_data_type_definition = definitions_registry.GetDefinitionByName(base)
        if not base_data_type_definition:
            raise errors.DefinitionReaderError(
                definition_name, (f"undefined base: {base:s}")
            )

        aliases = self._CheckAliases(definition_values.get("aliases"), definition_name)
        description = definition_values.get("description")
        urls = definition_values.get("urls")

        definition_object = data_types.StructureFamilyDefinition(
            definition_name,
            base_data_type_definition,
            aliases=aliases,
            description=description,
            urls=urls,
        )

        members = definition_values.get("members")
        if not members:
            raise errors.DefinitionReaderError(definition_name, "missing members")

        if not isinstance(members, list):
            raise errors.DefinitionReaderError(
                definition_name, "invalid members, expected list"
            )

        for member in members:
            if not isinstance(member, str):
                raise errors.DefinitionReaderError(
                    definition_name, "invalid member, expected string"
                )
            member_data_type_definition = definitions_registry.GetDefinitionByName(
                member
            )
            if not member_data_type_definition:
                raise errors.DefinitionReaderError(
                    definition_name, (f"undefined member: {member:s}")
                )

            try:
                definition_object.AddMemberDefinition(member_data_type_definition)
            except KeyError as exception:
                raise errors.DefinitionReaderError(definition_name, f"{exception!s}")

        return definition_object

    def _ReadStructureGroupDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads a structure group data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          StructureDefinition: structure data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        if is_member:
            raise errors.DefinitionReaderError(
                definition_name, ("data type not supported as member")
            )

        self._CheckSupportedValues(
            definition_values,
            self._SUPPORTED_DEFINITION_VALUES_STRUCTURE_GROUP,
            definition_name,
        )

        base = definition_values.get("base")
        if not base or not isinstance(base, str):
            raise errors.DefinitionReaderError(definition_name, "missing base")

        base_data_type_definition = definitions_registry.GetDefinitionByName(base)
        if not base_data_type_definition:
            raise errors.DefinitionReaderError(
                definition_name, (f"undefined base: {base:s}")
            )

        identifier = definition_values.get("identifier")
        if not identifier or not isinstance(identifier, str):
            raise errors.DefinitionReaderError(definition_name, "missing identifier")

        default = definition_values.get("default")
        if not default:
            default_data_type_definition = None
        else:
            if not isinstance(default, str):
                raise errors.DefinitionReaderError(
                    definition_name, f"invalid default: {default!s}"
                )
            default_data_type_definition = definitions_registry.GetDefinitionByName(
                default
            )
            if not default_data_type_definition:
                raise errors.DefinitionReaderError(
                    definition_name, (f"undefined default: {default:s}")
                )

        aliases = self._CheckAliases(definition_values.get("aliases"), definition_name)
        description = definition_values.get("description")
        urls = definition_values.get("urls")

        definition_object = data_types.StructureGroupDefinition(
            definition_name,
            base_data_type_definition,
            identifier,
            default_data_type_definition,
            aliases=aliases,
            description=description,
            urls=urls,
        )

        members = definition_values.get("members")
        if not members:
            raise errors.DefinitionReaderError(definition_name, "missing members")

        if not isinstance(members, list):
            raise errors.DefinitionReaderError(
                definition_name, "invalid members, expected list"
            )

        for member in members:
            if not isinstance(member, str):
                raise errors.DefinitionReaderError(
                    definition_name, "invalid member, expected string"
                )
            member_data_type_definition = definitions_registry.GetDefinitionByName(
                member
            )
            if not member_data_type_definition:
                raise errors.DefinitionReaderError(
                    definition_name, (f"undefined member: {member:s}")
                )

            if not isinstance(
                member_data_type_definition, data_types.StructureDefinition
            ):
                raise errors.DefinitionReaderError(
                    definition_name, f"member: {member:s} is not a structure"
                )

            if not member_data_type_definition.GetMemberDefinitionByName(
                definition_object.identifier
            ):
                message = (
                    f"member: {member:s} has no identifier: "
                    f"{definition_object.identifier:s}"
                )
                raise errors.DefinitionReaderError(
                    definition_name,
                    message,
                )

            try:
                definition_object.AddMemberDefinition(member_data_type_definition)
            except KeyError as exception:
                raise errors.DefinitionReaderError(definition_name, f"{exception!s}")

        return definition_object

    def _ReadUnionDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads an union data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          UnionDefinition: union data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        return self._ReadDataTypeDefinitionWithMembers(
            definitions_registry,
            definition_values,
            data_types.UnionDefinition,
            definition_name,
            supports_conditions=False,
        )

    def _ReadUUIDDataTypeDefinition(
        self, definitions_registry, definition_values, definition_name, is_member=False
    ):
        """Reads an UUID data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.
          definition_name (str): name of the definition.
          is_member (Optional[bool]): True if the data type definition is a member
              data type definition.

        Returns:
          UUIDDataTypeDefinition: UUID data type definition.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        return self._ReadFixedSizeDataTypeDefinition(
            definitions_registry,
            definition_values,
            data_types.UUIDDefinition,
            definition_name,
            self._SUPPORTED_ATTRIBUTES_FIXED_SIZE_DATA_TYPE,
            default_size=16,
            is_member=is_member,
            supported_size_values=(16,),
        )


class DataTypeDefinitionsFileReader(DataTypeDefinitionsReader):
    """Data type definitions file reader."""

    def _ReadDefinition(self, definitions_registry, definition_values):
        """Reads a data type definition.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          definition_values (dict[str, object]): definition values.

        Returns:
          DataTypeDefinition: data type definition or None.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
        """
        if not definition_values:
            raise errors.DefinitionReaderError(None, "missing definition values")

        if not isinstance(definition_values, dict):
            raise errors.DefinitionReaderError(
                None, "invalid definition values, expected mapping"
            )

        name = definition_values.get("name")
        if not name or not isinstance(name, str):
            raise errors.DefinitionReaderError(None, "missing name")

        type_indicator = definition_values.get("type")
        if not type_indicator:
            raise errors.DefinitionReaderError(
                name, ("invalid definition missing type")
            )

        data_type_callback = self._GetDataTypeCallback(type_indicator, name)

        return data_type_callback(definitions_registry, definition_values, name)

    def ReadFile(self, definitions_registry, path):
        """Reads data type definitions from a file into the registry.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          path (str): path of the file to read from.
        """
        with open(path, "r", encoding="utf-8") as file_object:
            self.ReadFileObject(definitions_registry, file_object)

    @abc.abstractmethod
    def ReadFileObject(self, definitions_registry, file_object):
        """Reads data type definitions from a file-like object into the registry.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          file_object (file): file-like object to read from.
        """


class YAMLDataTypeDefinitionsFileReader(DataTypeDefinitionsFileReader):
    """YAML data type definitions file reader."""

    def _GetFormatErrorLocation(self, yaml_definition, last_definition_object):
        """Retrieves a format error location.

        Args:
          yaml_definition (dict[str, object]): current YAML definition.
          last_definition_object (DataTypeDefinition): previous data type
              definition.

        Returns:
          str: format error location.
        """
        name = yaml_definition.get("name")
        if name:
            name = name or "<NAMELESS>"
            error_location = f"in: {name:s}"
        elif last_definition_object:
            error_location = f"after: {last_definition_object.name:s}"
        else:
            error_location = "at start"

        return error_location

    def ReadFileObject(self, definitions_registry, file_object):
        """Reads data type definitions from a file-like object into the registry.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
          file_object (file): file-like object to read from.

        Raises:
          DefinitionReaderError: if the definitions values are missing or if
              the format is incorrect.
          FormatError: if the definitions values are missing or if the format is
              incorrect.
        """
        last_definition_object = None
        error_location = None

        try:
            yaml_generator = yaml.load_all(file_object, Loader=_YamlLoader)

            for yaml_definition in yaml_generator:
                definition_object = self._ReadDefinition(
                    definitions_registry, yaml_definition
                )
                if not definition_object:
                    error_location = self._GetFormatErrorLocation(
                        yaml_definition, last_definition_object
                    )
                    raise errors.FormatError(
                        f"{error_location:s} missing definition object"
                    )

                definitions_registry.RegisterDefinition(definition_object)
                last_definition_object = definition_object

        except errors.DefinitionReaderError as exception:
            exception_name = exception.name or "<NAMELESS>"
            raise errors.FormatError(f"in: {exception_name:s} {exception.message:s}")

        except yaml.YAMLError as exception:
            error_location = self._GetFormatErrorLocation({}, last_definition_object)
            raise errors.FormatError(f"{error_location:s} {exception!s}")
