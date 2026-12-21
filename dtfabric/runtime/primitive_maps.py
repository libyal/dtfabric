"""Base, primitive, semantic, and layout data type maps."""

import abc
import importlib
import sys
import uuid

from dtfabric import decorators
from dtfabric import definitions
from dtfabric import errors
from dtfabric.runtime import byte_operations


class DataTypeMapContext:
    """Data type map context.

    Attributes:
      byte_size (int): byte size.
      requested_size (int): requested size.
      state (dict[str, object]): state values per name.
      values (dict[str, object]): values per name.
    """

    __slots__ = ("_chunk_byte_size", "byte_size", "requested_size", "state", "values")

    def __init__(self, values=None):
        """Initializes a data type map context.

        Args:
          values (dict[str, object]): values per name.
        """
        super().__init__()
        self._chunk_byte_size = None
        self.byte_size = None
        self.requested_size = None
        self.state = {}
        self.values = values or {}


class DataTypeMap:
    """Data type map."""

    _MAXIMUM_RECURSION_DEPTH = 10

    def __init__(self, data_type_definition):
        """Initializes a data type map.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.

        Raises:
          FormatError: if the data type map cannot be determined from the data
              type definition.
        """
        super().__init__()
        self._data_type_definition = data_type_definition

    @property
    def name(self):
        """str: name of the data type definition or None if not available."""
        return getattr(self._data_type_definition, "name", None)

    def _CheckByteStreamSize(self, byte_stream, byte_offset, data_type_size):
        """Checks if the byte stream is large enough for the data type.

        Args:
          byte_stream (bytes): byte stream.
          byte_offset (int): offset into the byte stream where to start.
          data_type_size (int): data type size.

        Returns:
          int: size of the byte stream in bytes.

        Raises:
          ByteStreamTooSmallError: if the byte stream is too small.
          MappingError: if the byte offset is negative or the size of the byte
              stream cannot be determined.
        """
        if byte_offset < 0:
            raise errors.MappingError(f"Invalid byte offset: {byte_offset:d}")

        try:
            byte_stream_size = len(byte_stream)

        except Exception as exception:
            raise errors.MappingError(exception)

        if byte_stream_size - byte_offset < data_type_size:
            raise errors.ByteStreamTooSmallError(
                f"Byte stream too small requested: {data_type_size:d} available: "
                f"{byte_stream_size:d}"
            )

        return byte_stream_size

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

    @decorators.deprecated
    def GetByteSize(self):
        """Retrieves the byte size of the data type map.

        This method is deprecated use GetSizeHint instead.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """
        if not self._data_type_definition:
            return None

        return self._data_type_definition.GetByteSize()

    def GetSizeHint(self, **unused_kwargs):
        """Retrieves a hint about the size.

        Returns:
          int: hint of the number of bytes needed from the byte stream or None.
        """
        if not self._data_type_definition:
            return None

        return self._data_type_definition.GetByteSize()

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


class StorageDataTypeMap(DataTypeMap):
    """Storage data type map."""

    _BYTE_ORDER_STRINGS = {
        definitions.BYTE_ORDER_BIG_ENDIAN: ">",
        definitions.BYTE_ORDER_LITTLE_ENDIAN: "<",
        definitions.BYTE_ORDER_NATIVE: "=",
    }

    def _GetByteStreamOperation(self):
        """Retrieves the byte stream operation.

        Returns:
          ByteStreamOperation: byte stream operation or None if unable to determine.
        """
        byte_order_string = self.GetStructByteOrderString()
        format_string = self.GetStructFormatString()
        if not format_string:
            return None

        format_string = "".join([byte_order_string, format_string])
        return byte_operations.StructOperation(format_string)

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

    def GetStructByteOrderString(self):
        """Retrieves the Python struct format string.

        Returns:
          str: format string as used by Python struct or None if format string
              cannot be determined.
        """
        if not self._data_type_definition:
            return None

        return self._BYTE_ORDER_STRINGS.get(self._data_type_definition.byte_order, None)

    def GetStructFormatString(self):  # pylint: disable=redundant-returns-doc
        """Retrieves the Python struct format string.

        Returns:
          str: format string as used by Python struct or None if format string
              cannot be determined.
        """
        return None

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


class PrimitiveDataTypeMap(StorageDataTypeMap):
    """Primitive data type map."""

    _HAS_IDENTITY_FOLD_VALUE = True
    _HAS_IDENTITY_MAP_VALUE = True

    def __init__(self, data_type_definition):
        """Initializes a primitive data type map.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.
        """
        super().__init__(data_type_definition)
        self._byte_size = (
            data_type_definition.GetByteSize() if data_type_definition else None
        )
        self._operation = self._GetByteStreamOperation()
        if isinstance(self._operation, byte_operations.StructOperation):
            # pylint: disable=protected-access
            self._struct_pack = self._operation._struct.pack
            self._struct_unpack_from = self._operation._struct.unpack_from
        else:
            self._struct_pack = None
            self._struct_unpack_from = None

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
        try:
            value = (
                mapped_value
                if self._HAS_IDENTITY_FOLD_VALUE
                else self.FoldValue(mapped_value)
            )
            if self._operation is not None and self._struct_pack is not None:
                return self._struct_pack(value)
            return self._operation.WriteTo((value,))

        except Exception as exception:
            raise errors.FoldingError(
                f"Unable to write: {self._data_type_definition.name:s} to byte "
                f"stream with error: {exception!s}"
            )

    def FoldValue(self, value):
        """Folds the data type into a value.

        Args:
          value (object): value.

        Returns:
          object: folded value.

        Raises:
          ValueError: if the data type definition cannot be folded into the value.
        """
        return value

    def MapByteStream(self, byte_stream, byte_offset=0, context=None, **unused_kwargs):
        """Maps the data type on a byte stream.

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
        data_type_size = self._byte_size
        if data_type_size is None:
            raise errors.MappingError(
                f"Unable to determine byte size of: {self._data_type_definition.name:s}"
            )

        # Inlined bounds check on hot path; keep aligned with _CheckByteStreamSize.
        if byte_offset < 0:
            raise errors.MappingError(f"Invalid byte offset: {byte_offset:d}")

        try:
            byte_stream_size = len(byte_stream)

        except Exception as exception:
            raise errors.MappingError(exception)

        if byte_stream_size - byte_offset < data_type_size:
            raise errors.ByteStreamTooSmallError(
                f"Byte stream too small requested: {data_type_size:d} available: "
                f"{byte_stream_size:d}"
            )

        if context is not None:
            context.byte_size = None
            context.requested_size = data_type_size

        try:
            if self._operation is not None and self._struct_unpack_from is not None:
                raw_value = self._struct_unpack_from(byte_stream, byte_offset)[0]
            else:
                raw_value = self._operation.ReadFrom(
                    byte_stream, byte_offset=byte_offset
                )[0]

            mapped_value = (
                raw_value if self._HAS_IDENTITY_MAP_VALUE else self.MapValue(raw_value)
            )

        except Exception as exception:
            raise errors.MappingError(
                f"Unable to read: {self._data_type_definition.name:s} from byte "
                f"stream at offset: {byte_offset:d} with error: {exception!s}"
            )

        if context is not None:
            context.byte_size = data_type_size

        return mapped_value

    def MapValue(self, value):
        """Maps the data type on a value.

        Args:
          value (object): value.

        Returns:
          object: mapped value.

        Raises:
          ValueError: if the data type definition cannot be mapped on the value.
        """
        return value


class BooleanMap(PrimitiveDataTypeMap):
    """Boolean data type map."""

    _HAS_IDENTITY_FOLD_VALUE = False
    _HAS_IDENTITY_MAP_VALUE = False

    # We use 'I' here instead of 'L' because 'L' behaves architecture dependent.

    _FORMAT_STRINGS_UNSIGNED = {
        1: "B",
        2: "H",
        4: "I",
    }

    def __init__(self, data_type_definition):
        """Initializes a boolean data type map.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.

        Raises:
          FormatError: if the data type map cannot be determined from the data
              type definition.
        """
        if (
            data_type_definition.false_value is None
            and data_type_definition.true_value is None
        ):
            raise errors.FormatError("Boolean data type has no True or False values.")

        super().__init__(data_type_definition)

    def FoldValue(self, value):
        """Folds the data type into a value.

        Args:
          value (object): value.

        Returns:
          object: folded value.

        Raises:
          ValueError: if the data type definition cannot be folded into the value.
        """
        if value is False and self._data_type_definition.false_value is not None:
            return self._data_type_definition.false_value

        if value is True and self._data_type_definition.true_value is not None:
            return self._data_type_definition.true_value

        raise ValueError("No matching True and False values")

    def GetStructFormatString(self):
        """Retrieves the Python struct format string.

        Returns:
          str: format string as used by Python struct or None if format string
              cannot be determined.
        """
        return self._FORMAT_STRINGS_UNSIGNED.get(self._data_type_definition.size, None)

    def MapValue(self, value):
        """Maps the data type on a value.

        Args:
          value (object): value.

        Returns:
          bool: mapped value.

        Raises:
          ValueError: if the data type definition cannot be mapped on the value.
        """
        if self._data_type_definition.false_value == value:
            return False

        if self._data_type_definition.true_value == value:
            return True

        if self._data_type_definition.false_value is None:
            return False

        if self._data_type_definition.true_value is None:
            return True

        raise ValueError("No matching True and False values")


class CharacterMap(PrimitiveDataTypeMap):
    """Character data type map."""

    _HAS_IDENTITY_FOLD_VALUE = False
    _HAS_IDENTITY_MAP_VALUE = False

    # We use 'I' here instead of 'L' because 'L' behaves architecture dependent.

    _FORMAT_STRINGS = {
        1: "B",
        2: "H",
        4: "I",
    }

    def FoldValue(self, value):
        """Folds the data type into a value.

        Args:
          value (object): value.

        Returns:
          object: folded value.

        Raises:
          ValueError: if the data type definition cannot be folded into the value.
        """
        return ord(value)

    def GetStructFormatString(self):
        """Retrieves the Python struct format string.

        Returns:
          str: format string as used by Python struct or None if format string
              cannot be determined.
        """
        return self._FORMAT_STRINGS.get(self._data_type_definition.size, None)

    def MapValue(self, value):
        """Maps the data type on a value.

        Args:
          value (object): value.

        Returns:
          str: mapped value.

        Raises:
          ValueError: if the data type definition cannot be mapped on the value.
        """
        return chr(value)


class FloatingPointMap(PrimitiveDataTypeMap):
    """Floating-point data type map."""

    _FORMAT_STRINGS = {
        4: "f",
        8: "d",
    }

    def GetStructFormatString(self):
        """Retrieves the Python struct format string.

        Returns:
          str: format string as used by Python struct or None if format string
              cannot be determined.
        """
        return self._FORMAT_STRINGS.get(self._data_type_definition.size, None)


class IntegerMap(PrimitiveDataTypeMap):
    """Integer data type map."""

    # We use 'i' here instead of 'l' because 'l' behaves architecture dependent.

    _FORMAT_STRINGS_SIGNED = {
        1: "b",
        2: "h",
        4: "i",
        8: "q",
    }

    # We use 'I' here instead of 'L' because 'L' behaves architecture dependent.

    _FORMAT_STRINGS_UNSIGNED = {
        1: "B",
        2: "H",
        4: "I",
        8: "Q",
    }

    def _GetByteStreamOperation(self):
        """Retrieves the byte stream operation.

        Returns:
          ByteStreamOperation: byte stream operation or None if undetermined.
        """
        if self._data_type_definition.size in (3, 6):
            return byte_operations.IntegerOperation(
                self._data_type_definition.size,
                self.GetStructByteOrderString(),
                self._data_type_definition.format != definitions.FORMAT_UNSIGNED,
            )
        return super()._GetByteStreamOperation()

    def GetStructFormatString(self):
        """Retrieves the Python struct format string.

        Returns:
          str: format string as used by Python struct or None if format string
              cannot be determined.
        """
        if self._data_type_definition.format == definitions.FORMAT_UNSIGNED:
            return self._FORMAT_STRINGS_UNSIGNED.get(
                self._data_type_definition.size, None
            )

        return self._FORMAT_STRINGS_SIGNED.get(self._data_type_definition.size, None)


class UUIDMap(StorageDataTypeMap):
    """UUID (or GUID) data type map."""

    def __init__(self, data_type_definition):
        """Initializes an UUID (or GUID) data type map.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.

        Raises:
          FormatError: if the byte-order is not supported.
        """
        super().__init__(data_type_definition)
        byte_order = data_type_definition.byte_order
        if byte_order == definitions.BYTE_ORDER_NATIVE:
            if sys.byteorder == "big":
                byte_order = definitions.BYTE_ORDER_BIG_ENDIAN
            else:
                byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        elif byte_order not in (
            definitions.BYTE_ORDER_BIG_ENDIAN,
            definitions.BYTE_ORDER_LITTLE_ENDIAN,
        ):
            raise errors.FormatError(f"Unsupported byte-order: {byte_order!s}")

        self._byte_order = byte_order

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
        value = None

        try:
            if self._byte_order == definitions.BYTE_ORDER_BIG_ENDIAN:
                value = mapped_value.bytes
            elif self._byte_order == definitions.BYTE_ORDER_LITTLE_ENDIAN:
                value = mapped_value.bytes_le

        except Exception as exception:
            raise errors.FoldingError(
                f"Unable to write: {self._data_type_definition.name:s} to byte "
                f"stream with error: {exception!s}"
            )

        return value

    def MapByteStream(self, byte_stream, byte_offset=0, context=None, **unused_kwargs):
        """Maps the data type on a byte stream.

        Args:
          byte_stream (bytes): byte stream.
          byte_offset (Optional[int]): offset into the byte stream where to start.
          context (Optional[DataTypeMapContext]): data type map context.

        Returns:
          uuid.UUID: mapped value.

        Raises:
          MappingError: if the data type definition cannot be mapped on
              the byte stream.
        """
        data_type_size = self._data_type_definition.GetByteSize()
        if data_type_size is None:
            raise errors.MappingError(
                f"Unable to determine byte size of: {self._data_type_definition.name:s}"
            )

        self._CheckByteStreamSize(byte_stream, byte_offset, data_type_size)

        if context:
            context.byte_size = None
            context.requested_size = data_type_size

        mapped_value = None

        try:
            if self._byte_order == definitions.BYTE_ORDER_BIG_ENDIAN:
                mapped_value = uuid.UUID(
                    bytes=byte_stream[byte_offset : byte_offset + 16]
                )
            elif self._byte_order == definitions.BYTE_ORDER_LITTLE_ENDIAN:
                mapped_value = uuid.UUID(
                    bytes_le=byte_stream[byte_offset : byte_offset + 16]
                )

        except Exception as exception:
            raise errors.MappingError(
                f"Unable to read: {self._data_type_definition.name:s} from byte "
                f"stream at offset: {byte_offset:d} with error: {exception!s}"
            )

        if context:
            context.byte_size = data_type_size

        return mapped_value


class PaddingMap(DataTypeMap):
    """Padding data type map."""

    def _CalculatePaddingSize(self, byte_offset):
        """Calculates the padding size.

        Args:
          byte_offset (int): offset into the byte stream where to start.

        Returns:
          int: size of the padding in number of bytes.
        """
        alignment_size = self._data_type_definition.alignment_size

        _, byte_size = divmod(byte_offset, alignment_size)
        if byte_size > 0:
            byte_size = alignment_size - byte_size

        return byte_size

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
        return mapped_value

    def FoldValue(self, value):
        """Folds the data type into a value.

        Args:
          value (object): value.

        Returns:
          object: folded value.

        Raises:
          ValueError: if the data type definition cannot be folded into the value.
        """
        return value

    def GetSizeHint(self, byte_offset=0, context=None, **unused_kwargs):
        """Retrieves a hint about the size.

        Args:
          byte_offset (Optional[int]): offset into the byte stream where to start.
          context (Optional[DataTypeMapContext]): data type map context, used to
              determine the size hint.

        Returns:
          int: hint of the number of bytes needed from the byte stream or None.
        """
        size_hint = getattr(context, "byte_size", None)
        if size_hint is not None:
            return size_hint

        return self._CalculatePaddingSize(byte_offset)

    def GetStructFormatString(self):  # pylint: disable=redundant-returns-doc
        """Retrieves the Python struct format string.

        Returns:
          str: format string as used by Python struct or None if format string
              cannot be determined.
        """
        return None

    def MapByteStream(
        self,
        byte_stream,
        byte_offset=0,
        context=None,
        structure_offset=None,
        **unused_kwargs,
    ):
        """Maps the data type on a byte stream.

        Args:
          byte_stream (bytes): byte stream.
          byte_offset (Optional[int]): offset into the byte stream where to start.
          context (Optional[DataTypeMapContext]): data type map context.
          structure_offset (Optional[int]): offset relative to the start of the
              enclosing structure. Defaults to byte_offset if not set.

        Returns:
          object: mapped value.

        Raises:
          ByteStreamTooSmallError: if the byte stream is too small.
        """
        alignment_offset = byte_offset if structure_offset is None else structure_offset
        padding_size = self._CalculatePaddingSize(alignment_offset)

        if context:
            context.byte_size = None
            context.requested_size = padding_size

        self._CheckByteStreamSize(byte_stream, byte_offset, padding_size)

        mapped_value = byte_stream[byte_offset : byte_offset + padding_size]

        if context:
            context.byte_size = padding_size

        return mapped_value

    def MapValue(self, value):
        """Maps the data type on a value.

        Args:
          value (object): value.

        Returns:
          object: mapped value.

        Raises:
          ValueError: if the data type definition cannot be mapped on the value.
        """
        return value


class SemanticDataTypeMap(DataTypeMap):
    """Semantic data type map."""

    def FoldByteStream(
        self, mapped_value, **unused_kwargs
    ):  # pylint: disable=redundant-returns-doc
        """Folds the data type into a byte stream.

        Args:
          mapped_value (object): mapped value.

        Returns:
          bytes: byte stream.

        Raises:
          FoldingError: if the data type definition cannot be folded into
              the byte stream.
        """
        raise errors.FoldingError(
            f"Unable to fold {self._data_type_definition.TYPE_INDICATOR:s} data "
            f"type into byte stream"
        )

    def MapByteStream(
        self, byte_stream, **unused_kwargs
    ):  # pylint: disable=redundant-returns-doc
        """Maps the data type on a byte stream.

        Args:
          byte_stream (bytes): byte stream.

        Returns:
          object: mapped value.

        Raises:
          MappingError: if the data type definition cannot be mapped on
              the byte stream.
        """
        raise errors.MappingError(
            f"Unable to map {self._data_type_definition.TYPE_INDICATOR:s} data "
            f"type to byte stream"
        )


class ConstantMap(SemanticDataTypeMap):
    """Constant data type map."""


class EnumerationMap(SemanticDataTypeMap):
    """Enumeration data type map."""

    def GetName(self, number):
        """Retrieves the name of an enumeration value by number.

        Args:
          number (int): number.

        Returns:
          str: name of the enumeration value or None if no corresponding
              enumeration value was found.
        """
        value = self._data_type_definition.values_per_number.get(number)
        if not value:
            return None

        return value.name


class LayoutDataTypeMap(DataTypeMap):
    """Layout data type map."""

    def FoldByteStream(
        self, mapped_value, **unused_kwargs
    ):  # pylint: disable=redundant-returns-doc
        """Folds the data type into a byte stream.

        Args:
          mapped_value (object): mapped value.

        Returns:
          bytes: byte stream.

        Raises:
          FoldingError: if the data type definition cannot be folded into
              the byte stream.
        """
        raise errors.FoldingError(
            f"Unable to fold {self._data_type_definition.TYPE_INDICATOR:s} data "
            f"type into byte stream"
        )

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


class FormatMap(LayoutDataTypeMap):
    """Format data type map."""

    @property
    def layout(self):
        """Retrieves the layout element definitions.

        Returns:
          list[LayoutElementDefinition]: layout element definitions.
        """
        return getattr(self._data_type_definition, "layout", [])

    def MapByteStream(
        self, byte_stream, **unused_kwargs
    ):  # pylint: disable=redundant-returns-doc
        """Maps the data type on a byte stream.

        Args:
          byte_stream (bytes): byte stream.

        Returns:
          object: mapped value.

        Raises:
          MappingError: if the data type definition cannot be mapped on
              the byte stream.
        """
        raise errors.MappingError(
            f"Unable to map {self._data_type_definition.TYPE_INDICATOR:s} data "
            f"type to byte stream"
        )


class DataTypeMapFactory:
    """Factory for data type maps."""

    # TODO: add support for definitions.TYPE_INDICATOR_FORMAT
    # TODO: add support for definitions.TYPE_INDICATOR_STRUCTURE_FAMILY

    _MAP_PER_DEFINITION = {}

    def __init__(self, definitions_registry):
        """Initializes a data type maps factory.

        Args:
          definitions_registry (DataTypeDefinitionsRegistry): data type definitions
              registry.
        """
        super().__init__()
        self._definitions_registry = definitions_registry

    def CreateDataTypeMap(self, definition_name):
        """Creates a specific data type map by name.

        Args:
          definition_name (str): name of the data type definition.

        Returns:
          DataTypeMap: data type map or None if the date type definition
              is not available.
        """
        data_type_map = None

        data_type_definition = self.GetDataTypeDefinition(definition_name)
        if data_type_definition:
            data_type_map = DataTypeMapFactory.CreateDataTypeMapByType(
                data_type_definition
            )

        return data_type_map

    @classmethod
    def CreateDataTypeMapByType(cls, data_type_definition):
        """Creates a specific data type map by type indicator.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.

        Returns:
          DataTypeMap: data type map or None if the date type definition
              is not available.
        """
        if not cls._MAP_PER_DEFINITION:
            importlib.import_module("dtfabric.runtime.data_maps")

        data_type_map_class = cls._MAP_PER_DEFINITION.get(
            data_type_definition.TYPE_INDICATOR, None
        )
        if not data_type_map_class:
            return None

        return data_type_map_class(data_type_definition)

    def GetDataTypeDefinition(self, definition_name):
        """Retrieves a specific data type definition by name.

        Args:
          definition_name (str): name of the data type definition.

        Returns:
          DataTypeDefinition: data type definition or None if the date type
              definition is not available.
        """
        return self._definitions_registry.GetDefinitionByName(definition_name)
