"""Data type definitions."""

import abc

from dtfabric import definitions


class DataTypeDefinition:
    """Data type definition interface.

    Attributes:
      aliases (list[str]): aliases.
      description (str): description.
      name (str): name.
      urls (list[str]): URLs.
    """

    # Note that redundant-returns-doc is broken for pylint 1.7.x for abstract
    # methods.
    # pylint: disable=redundant-returns-doc

    TYPE_INDICATOR = None

    _IS_COMPOSITE = False

    def __init__(self, name, aliases=None, description=None, urls=None):
        """Initializes a data type definition.

        Args:
          name (str): name.
          aliases (Optional[list[str]]): aliases.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__()
        self.aliases = aliases or []
        self.description = description
        self.name = name
        self.urls = urls

    @abc.abstractmethod
    def GetByteSize(self):
        """Retrieves the byte size of the data type definition.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """

    def IsComposite(self):
        """Determines if the data type is composite.

        A composite data type consists of other data types.

        Returns:
          bool: True if the data type is composite, False otherwise.
        """
        return self._IS_COMPOSITE


class StorageDataTypeDefinition(DataTypeDefinition):
    """Storage data type definition interface.

    Attributes:
      byte_order (str): byte-order the data type.
    """

    # Note that redundant-returns-doc is broken for pylint 1.7.x for abstract
    # methods.
    # pylint: disable=redundant-returns-doc

    def __init__(self, name, aliases=None, description=None, urls=None):
        """Initializes a storage data type definition.

        Args:
          name (str): name.
          aliases (Optional[list[str]]): aliases.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__(name, aliases=aliases, description=description, urls=urls)
        self.byte_order = definitions.BYTE_ORDER_NATIVE

    @abc.abstractmethod
    def GetByteSize(self):
        """Retrieves the byte size of the data type definition.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """


class FixedSizeDataTypeDefinition(StorageDataTypeDefinition):
    """Fixed-size data type definition.

    Attributes:
      size (int|str): size of the data type or SIZE_NATIVE.
      units (str): units of the size of the data type.
    """

    def __init__(self, name, aliases=None, description=None, urls=None):
        """Initializes a fixed-size data type definition.

        Args:
          name (str): name.
          aliases (Optional[list[str]]): aliases.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__(name, aliases=aliases, description=description, urls=urls)
        self.size = definitions.SIZE_NATIVE
        self.units = "bytes"

    def GetByteSize(self):
        """Retrieves the byte size of the data type definition.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """
        if self.size == definitions.SIZE_NATIVE or self.units != "bytes":
            return None

        return self.size


class BooleanDefinition(FixedSizeDataTypeDefinition):
    """Boolean data type definition.

    Attributes:
      false_value (int): value of False, None represents any value except that
          defined by true_value.
      true_value (int): value of True, None represents any value except that
          defined by false_value.
    """

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_BOOLEAN

    def __init__(self, name, aliases=None, description=None, false_value=0, urls=None):
        """Initializes a boolean data type definition.

        Args:
          name (str): name.
          aliases (Optional[list[str]]): aliases.
          description (Optional[str]): description.
          false_value (Optional[int]): value that represents false.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__(name, aliases=aliases, description=description, urls=urls)
        self.false_value = false_value
        self.true_value = None


class CharacterDefinition(FixedSizeDataTypeDefinition):
    """Character data type definition."""

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_CHARACTER


class FloatingPointDefinition(FixedSizeDataTypeDefinition):
    """Floating point data type definition."""

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_FLOATING_POINT


class IntegerDefinition(FixedSizeDataTypeDefinition):
    """Integer data type definition.

    Attributes:
      format (str): format of the data type.
    """

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_INTEGER

    def __init__(self, name, aliases=None, description=None, urls=None):
        """Initializes an integer data type definition.

        Args:
          name (str): name.
          aliases (Optional[list[str]]): aliases.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__(name, aliases=aliases, description=description, urls=urls)
        self.format = definitions.FORMAT_SIGNED


class UUIDDefinition(FixedSizeDataTypeDefinition):
    """UUID (or GUID) data type definition."""

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_UUID

    _IS_COMPOSITE = True

    def __init__(self, name, aliases=None, description=None, urls=None):
        """Initializes an UUID data type definition.

        Args:
          name (str): name.
          aliases (Optional[list[str]]): aliases.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__(name, aliases=aliases, description=description, urls=urls)
        self.size = 16


class PaddingDefinition(StorageDataTypeDefinition):
    """Padding data type definition.

    Attributes:
      alignment_size (int): alignment size.
    """

    # Note that redundant-returns-doc is broken for pylint 1.7.x for abstract
    # methods.
    # pylint: disable=redundant-returns-doc

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_PADDING

    def __init__(
        self, name, aliases=None, alignment_size=None, description=None, urls=None
    ):
        """Initializes a padding data type definition.

        Args:
          name (str): name.
          aliases (Optional[list[str]]): aliases.
          alignment_size (Optional[int]): alignment size.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__(name, aliases=aliases, description=description, urls=urls)
        self.alignment_size = alignment_size

    def GetByteSize(self):
        """Retrieves the byte size of the data type definition.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """
        return None


class ElementSequenceDataTypeDefinition(StorageDataTypeDefinition):
    """Element sequence data type definition.

    Attributes:
      byte_order (str): byte-order the data type.
      element_data_type (str): name of the sequence element data type.
      element_data_type_definition (DataTypeDefinition): sequence element
          data type definition.
      elements_data_size (int): data size of the sequence elements.
      elements_data_size_expression (str): expression to determine the data
          size of the sequence elements.
      elements_terminator (bytes|int): element value that indicates the
          end-of-sequence.
      number_of_elements (int): number of sequence elements.
      number_of_elements_expression (str): expression to determine the number
          of sequence elements.
    """

    _IS_COMPOSITE = True

    def __init__(
        self,
        name,
        data_type_definition,
        aliases=None,
        data_type=None,
        description=None,
        urls=None,
    ):
        """Initializes a sequence data type definition.

        Args:
          name (str): name.
          data_type_definition (DataTypeDefinition): sequence element data type
              definition.
          aliases (Optional[list[str]]): aliases.
          data_type (Optional[str]): name of the sequence element data type.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__(name, aliases=aliases, description=description, urls=urls)
        self.byte_order = getattr(
            data_type_definition, "byte_order", definitions.BYTE_ORDER_NATIVE
        )
        self.element_data_type = data_type
        self.element_data_type_definition = data_type_definition
        self.elements_data_size = None
        self.elements_data_size_expression = None
        self.elements_terminator = None
        self.number_of_elements = None
        self.number_of_elements_expression = None

    def GetByteSize(self):
        """Retrieves the byte size of the data type definition.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """
        if not self.element_data_type_definition:
            return None

        if self.elements_data_size:
            return self.elements_data_size

        if self.number_of_elements:
            element_byte_size = self.element_data_type_definition.GetByteSize()
            if not element_byte_size:
                return None

            return element_byte_size * self.number_of_elements

        if (self.elements_data_size == 0 and self.number_of_elements is None) or (
            self.number_of_elements == 0 and self.elements_data_size is None
        ):
            return 0

        return None


class SequenceDefinition(ElementSequenceDataTypeDefinition):
    """Sequence data type definition."""

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_SEQUENCE


class StreamDefinition(ElementSequenceDataTypeDefinition):
    """Stream data type definition."""

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_STREAM


class StringDefinition(ElementSequenceDataTypeDefinition):
    """String data type definition.

    Attributes:
      encoding (str): string encoding.
    """

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_STRING

    def __init__(
        self,
        name,
        data_type_definition,
        aliases=None,
        data_type=None,
        description=None,
        urls=None,
    ):
        """Initializes a string data type definition.

        Args:
          name (str): name.
          data_type_definition (DataTypeDefinition): string element data type
              definition.
          aliases (Optional[list[str]]): aliases.
          data_type (Optional[str]): name of the string element data type.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__(
            name,
            data_type_definition,
            aliases=aliases,
            data_type=data_type,
            description=description,
            urls=urls,
        )
        self.encoding = "ascii"


class DataTypeDefinitionWithMembers(StorageDataTypeDefinition):
    """Data type definition with members.

    Attributes:
      members (list[DataTypeDefinition]): member data type definitions.
      sections (list[MemberSectionDefinition]): member section definitions.
    """

    # Note that redundant-returns-doc is broken for pylint 1.7.x for abstract
    # methods.
    # pylint: disable=redundant-returns-doc

    _IS_COMPOSITE = True

    def __init__(self, name, aliases=None, description=None, urls=None):
        """Initializes a data type definition.

        Args:
          name (str): name.
          aliases (Optional[list[str]]): aliases.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__(name, aliases=aliases, description=description, urls=urls)
        self._byte_size = None
        self._members_by_name = {}
        self.sections = []

    @property
    def members(self):
        """List[DataTypeDefinition]: member data type definitions."""
        return list(self._members_by_name.values())

    def AddMemberDefinition(self, member_definition):
        """Adds a member definition.

        Args:
          member_definition (DataTypeDefinition): member data type definition.

        Raises:
          KeyError: if a member with the name already exists.
        """
        if member_definition.name in self._members_by_name:
            raise KeyError(f"Member: {member_definition.name:s} already set.")

        self._byte_size = None
        self._members_by_name[member_definition.name] = member_definition

        if self.sections:
            section_definition = self.sections[-1]
            section_definition.members.append(member_definition)

    def AddSectionDefinition(self, section_definition):
        """Adds a section definition.

        Args:
          section_definition (MemberSectionDefinition): member section definition.
        """
        self.sections.append(section_definition)

    @abc.abstractmethod
    def GetByteSize(self):
        """Retrieves the byte size of the data type definition.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """

    def GetMemberDefinitionByName(self, name):
        """Retrieves a specific member definition.

        Args:
          name (str): name of the member definition.

        Returns:
          DataTypeDefinition: member data type definition or None if not available.
        """
        return self._members_by_name.get(name)


class MemberDataTypeDefinition(StorageDataTypeDefinition):
    """Member data type definition.

    Attributes:
      byte_order (str): byte-order the data type.
      condition (str): condition under which the data type applies.
      member_data_type (str): member data type.
      member_data_type_definition (DataTypeDefinition): member data type
          definition.
      values (list[int|str]): supported values.
    """

    def __init__(
        self,
        name,
        data_type_definition,
        aliases=None,
        condition=None,
        data_type=None,
        description=None,
        urls=None,
        values=None,
    ):
        """Initializes a member data type definition.

        Args:
          name (str): name.
          data_type_definition (DataTypeDefinition): member data type definition.
          aliases (Optional[list[str]]): aliases.
          condition (Optional[str]): condition under which the member is considered
              present.
          data_type (Optional[str]): member data type.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
          values (Optional[list[int|str]]): supported values defined.
        """
        super().__init__(name, aliases=aliases, description=description, urls=urls)
        self.byte_order = getattr(
            data_type_definition, "byte_order", definitions.BYTE_ORDER_NATIVE
        )
        self.condition = condition
        self.member_data_type = data_type
        self.member_data_type_definition = data_type_definition
        self.values = values

    def GetByteSize(self):
        """Retrieves the byte size of the data type definition.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """
        if self.condition or not self.member_data_type_definition:
            return None

        return self.member_data_type_definition.GetByteSize()

    def IsComposite(self):
        """Determines if the data type is composite.

        A composite data type consists of other data types.

        Returns:
          bool: True if the data type is composite, False otherwise.
        """
        return bool(self.condition) or bool(
            self.member_data_type_definition
            and self.member_data_type_definition.IsComposite()
        )


class MemberSectionDefinition:
    """Member section definition.

    Attributes:
      members (list[DataTypeDefinition]): member data type definitions of
          the section.
      name (str): name of the section.
    """

    def __init__(self, name):
        """Initializes a member section definition.

        Args:
          name (str): name.
        """
        super().__init__()
        self.members = []
        self.name = name


class StructureDefinition(DataTypeDefinitionWithMembers):
    """Structure data type definition."""

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_STRUCTURE

    def GetByteSize(self):
        """Retrieves the byte size of the data type definition.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """
        if self._byte_size is None and self._members_by_name:
            self._byte_size = 0
            for member_definition in self._members_by_name.values():
                unwrapped_member = (
                    member_definition.member_data_type_definition
                    if isinstance(member_definition, MemberDataTypeDefinition)
                    and not member_definition.condition
                    else member_definition
                )
                if (
                    not isinstance(unwrapped_member, PaddingDefinition)
                    or not unwrapped_member.alignment_size
                ):
                    byte_size = member_definition.GetByteSize()
                    if byte_size is None:
                        self._byte_size = None
                        break

                else:
                    _, byte_size = divmod(
                        self._byte_size, unwrapped_member.alignment_size
                    )
                    if byte_size > 0:
                        byte_size = unwrapped_member.alignment_size - byte_size

                self._byte_size += byte_size

        return self._byte_size


class UnionDefinition(DataTypeDefinitionWithMembers):
    """Union data type definition."""

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_UNION

    def GetByteSize(self):
        """Retrieves the byte size of the data type definition.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """
        if self._byte_size is None and self._members_by_name:
            self._byte_size = 0
            for member_definition in self._members_by_name.values():
                byte_size = member_definition.GetByteSize()
                if byte_size is None:
                    self._byte_size = None
                    break

                self._byte_size = max(self._byte_size, byte_size)

        return self._byte_size


class SemanticDataTypeDefinition(DataTypeDefinition):
    """Semantic data type definition interface."""

    # Note that redundant-returns-doc is broken for pylint 1.7.x for abstract
    # methods.
    # pylint: disable=redundant-returns-doc

    def GetByteSize(self):
        """Retrieves the byte size of the data type definition.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """
        return None


class ConstantDefinition(SemanticDataTypeDefinition):
    """Constant data type definition.

    Attributes:
      value (int): constant value.
    """

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_CONSTANT

    def __init__(self, name, aliases=None, description=None, urls=None):
        """Initializes a constant data type definition.

        Args:
          name (str): name.
          aliases (Optional[list[str]]): aliases.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__(name, aliases=aliases, description=description, urls=urls)
        self.value = None


class EnumerationValue:
    """Enumeration value.

    Attributes:
      aliases (list[str]): aliases.
      description (str): description.
      name (str): name.
      number (int): number.
    """

    def __init__(self, name, number, aliases=None, description=None):
        """Initializes an enumeration value.

        Args:
          name (str): name.
          number (int): number.
          aliases (Optional[list[str]]): aliases.
          description (Optional[str]): description.
        """
        super().__init__()
        self.aliases = aliases or []
        self.description = description
        self.name = name
        self.number = number


class EnumerationDefinition(SemanticDataTypeDefinition):
    """Enumeration data type definition.

    Attributes:
      values (list[EnumerationValue]): enumeration values.
      values_per_alias (dict[str, EnumerationValue]): enumeration values per
          alias.
      values_per_name (dict[str, EnumerationValue]): enumeration values per name.
      values_per_number (dict[int, EnumerationValue]): enumeration values per
          number.
    """

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_ENUMERATION

    def __init__(self, name, aliases=None, description=None, urls=None):
        """Initializes an enumeration data type definition.

        Args:
          name (str): name.
          aliases (Optional[list[str]]): aliases.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__(name, aliases=aliases, description=description, urls=urls)
        self.values = []
        self.values_per_alias = {}
        self.values_per_name = {}
        self.values_per_number = {}

    def AddValue(self, name, number, aliases=None, description=None):
        """Adds an enumeration value.

        Args:
          name (str): name.
          number (int): number.
          aliases (Optional[list[str]]): aliases.
          description (Optional[str]): description.

        Raises:
          KeyError: if the enumeration value already exists.
        """
        if name in self.values_per_name:
            raise KeyError(f"Value with name: {name:s} already exists.")

        if number in self.values_per_number:
            raise KeyError(f"Value with number: {number!s} already exists.")

        for alias in aliases or []:
            if alias in self.values_per_alias:
                raise KeyError(f"Value with alias: {alias:s} already exists.")

        enumeration_value = EnumerationValue(
            name, number, aliases=aliases, description=description
        )

        self.values.append(enumeration_value)
        self.values_per_name[name] = enumeration_value
        self.values_per_number[number] = enumeration_value

        for alias in aliases or []:
            self.values_per_alias[alias] = enumeration_value


class LayoutDataTypeDefinition(DataTypeDefinition):
    """Layout data type definition interface."""

    # Note that redundant-returns-doc is broken for pylint 1.7.x for abstract
    # methods.
    # pylint: disable=redundant-returns-doc

    _IS_COMPOSITE = True

    def GetByteSize(self):
        """Retrieves the byte size of the data type definition.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """
        return None


class LayoutElementDefinition:
    """Layout element definition.

    Attributes:
      data_type (str): name of the data type definition of the layout element.
      offset (int): offset of the layout element.
    """

    def __init__(self, data_type, offset=None):
        """Initializes a layout element definition.

        Args:
          data_type (str): name of the data type of the layout element.
          offset (Optional[int]): offset of the layout element.
        """
        super().__init__()
        self.data_type = data_type
        self.offset = offset


class FormatDefinition(LayoutDataTypeDefinition):
    """Data format definition.

    Attributes:
      byte_order (str): byte-order of the data format.
      layout (list[LayoutElementDefinition]): layout element definitions.
      metadata (dict[str, object]): metadata.
    """

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_FORMAT

    def __init__(self, name, aliases=None, description=None, urls=None):
        """Initializes a format data type definition.

        Args:
          name (str): name.
          aliases (Optional[list[str]]): aliases.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__(name, aliases=aliases, description=description, urls=urls)
        self.byte_order = definitions.BYTE_ORDER_NATIVE
        self.layout = []
        self.metadata = {}


class StructureCollectionDefinition(LayoutDataTypeDefinition):
    """Layout definition that holds a base structure and named member structures.

    Attributes:
      base (DataTypeDefinition): base data type definition.
      members (list[DataTypeDefinition]): member data type definitions.
    """

    def __init__(
        self, name, base_definition, aliases=None, description=None, urls=None
    ):
        """Initializes a structure collection definition.

        Args:
          name (str): name.
          base_definition (StructureDefinition): base data type definition.
          aliases (Optional[list[str]]): aliases.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__(name, aliases=aliases, description=description, urls=urls)
        self._members_by_name = {}
        self.base = base_definition

    @property
    def members(self):
        """List[DataTypeDefinition]: member data type definitions."""
        return list(self._members_by_name.values())

    def AddMemberDefinition(self, member_definition):
        """Adds a member definition.

        Args:
          member_definition (StructureDefinition): member data type definition.

        Raises:
          KeyError: if a member with the name already exists.
        """
        if member_definition.name in self._members_by_name:
            raise KeyError(f"Member: {member_definition.name:s} already set.")

        self._members_by_name[member_definition.name] = member_definition


class StructureFamilyDefinition(StructureCollectionDefinition):
    """Structure family definition."""

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_STRUCTURE_FAMILY

    def SetBaseDefinition(self, base_definition):
        """Sets a base definition.

        Args:
          base_definition (StructureDefinition): base data type definition.
        """
        self.base = base_definition


class StructureGroupDefinition(StructureCollectionDefinition):
    """Structure group definition.

    Attributes:
      base (DataTypeDefinition): base data type definition.
      byte_order (str): byte-order the data type.
      default (DataTypeDefinition): default data type definition.
      identifier (str): name of the base structure member to identify the group
          members.
      members (list[DataTypeDefinition]): member data type definitions.
    """

    TYPE_INDICATOR = definitions.TYPE_INDICATOR_STRUCTURE_GROUP

    def __init__(
        self,
        name,
        base_definition,
        identifier,
        default_definition,
        aliases=None,
        description=None,
        urls=None,
    ):
        """Initializes a structure group data type definition.

        Args:
          name (str): name.
          base_definition (StructureDefinition): base data type definition.
          identifier (str): name of the base structure member to identify the group
              members.
          default_definition (StructureDefinition): default data type definition.
          aliases (Optional[list[str]]): aliases.
          description (Optional[str]): description.
          urls (Optional[list[str]]): URLs.
        """
        super().__init__(
            name,
            base_definition,
            aliases=aliases,
            description=description,
            urls=urls,
        )
        self.byte_order = getattr(
            base_definition, "byte_order", definitions.BYTE_ORDER_NATIVE
        )
        self.default = default_definition
        self.identifier = identifier
