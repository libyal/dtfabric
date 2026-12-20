#!/usr/bin/env python3
"""Tests for the data type maps."""

import unittest
from unittest import mock
import uuid
import warnings

from dtfabric import data_types
from dtfabric import definitions
from dtfabric import errors
from dtfabric.runtime import byte_operations
from dtfabric.runtime import data_maps
from dtfabric.runtime import fabric

from tests import test_lib


class EmptyDataTypeDefinition(data_types.DataTypeDefinition):
    """Empty data type definition for testing."""

    def GetByteSize(self):  # pylint: disable=redundant-returns-doc
        """Determines the byte size of the data type definition.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """
        return None


class TestDataTypeDefinition(data_types.DataTypeDefinition):
    """Data type definition for testing."""

    def GetByteSize(self):  # pylint: disable=redundant-returns-doc
        """Determines the byte size of the data type definition.

        Returns:
          int: data type size in bytes or None if size cannot be determined.
        """
        return None


class DataTypeMapContextTest(test_lib.BaseTestCase):
    """Data type map context tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        data_type_map_context = data_maps.DataTypeMapContext()
        self.assertIsNotNone(data_type_map_context)


class DataTypeMapTest(test_lib.BaseTestCase):
    """Data type map tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        data_type_definition = definitions_registry.GetDefinitionByName("int32le")

        data_type_map = data_maps.DataTypeMap(data_type_definition)
        self.assertIsNotNone(data_type_map)

    def testName(self):
        """Tests the name property."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        data_type_definition = definitions_registry.GetDefinitionByName("int32le")

        data_type_map = data_maps.DataTypeMap(data_type_definition)

        self.assertEqual(data_type_map.name, "int32le")

    # TODO: remove GetByteSize is deprecated.
    def testGetByteSize(self):
        """Tests the GetByteSize function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        data_type_definition = definitions_registry.GetDefinitionByName("int32le")

        data_type_map = data_maps.DataTypeMap(data_type_definition)

        original_filters = list(warnings.filters)
        with warnings.catch_warnings(record=True):
            byte_size = data_type_map.GetByteSize()
        self.assertEqual(byte_size, 4)
        self.assertEqual(warnings.filters, original_filters)

        data_type_map = data_maps.DataTypeMap(None)
        byte_size = data_type_map.GetByteSize()
        self.assertIsNone(byte_size)

    def testGetSizeHint(self):
        """Tests the GetSizeHint function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        data_type_definition = definitions_registry.GetDefinitionByName("int32le")

        data_type_map = data_maps.DataTypeMap(data_type_definition)

        size_hint = data_type_map.GetSizeHint()
        self.assertEqual(size_hint, 4)

        data_type_map = data_maps.DataTypeMap(None)
        size_hint = data_type_map.GetSizeHint()
        self.assertIsNone(size_hint)


class StorageDataTypeMapTest(test_lib.BaseTestCase):
    """Storage data type map tests."""

    # pylint: disable=assignment-from-none,protected-access

    def testCheckByteStreamSize(self):
        """Tests the _CheckByteStreamSize function."""
        data_type_map = data_maps.StorageDataTypeMap(None)

        data_type_map._CheckByteStreamSize(b"\x01\x02\x03\x04", 0, 4)

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map._CheckByteStreamSize(b"\x01\x02", 0, 4)

        with self.assertRaises(errors.MappingError):
            data_type_map._CheckByteStreamSize(None, 0, 4)

    def testGetByteStreamOperation(self):
        """Tests the _GetByteStreamOperation function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("int32le")
        data_type_map = data_maps.StorageDataTypeMap(data_type_definition)
        map_operation = data_type_map._GetByteStreamOperation()
        self.assertIsNone(map_operation)

    def testGetStructByteOrderString(self):
        """Tests the GetStructByteOrderString function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("int32")
        data_type_map = data_maps.StorageDataTypeMap(data_type_definition)
        byte_order_string = data_type_map.GetStructByteOrderString()
        self.assertEqual(byte_order_string, "=")

        data_type_definition = definitions_registry.GetDefinitionByName("int32be")
        data_type_map = data_maps.StorageDataTypeMap(data_type_definition)
        byte_order_string = data_type_map.GetStructByteOrderString()
        self.assertEqual(byte_order_string, ">")

        data_type_definition = definitions_registry.GetDefinitionByName("int32le")
        data_type_map = data_maps.StorageDataTypeMap(data_type_definition)
        byte_order_string = data_type_map.GetStructByteOrderString()
        self.assertEqual(byte_order_string, "<")

        data_type_map = data_maps.StorageDataTypeMap(None)
        byte_order_string = data_type_map.GetStructByteOrderString()
        self.assertIsNone(byte_order_string)

    def testGetStructFormatString(self):
        """Tests the GetStructFormatString function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("int32le")
        data_type_map = data_maps.StorageDataTypeMap(data_type_definition)
        format_string = data_type_map.GetStructFormatString()
        self.assertIsNone(format_string)


class PrimitiveDataTypeMapTest(test_lib.BaseTestCase):
    """Primitive data type map tests."""

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("int32le")
        data_type_map = data_maps.PrimitiveDataTypeMap(data_type_definition)

        with self.assertRaises(errors.FoldingError):
            data_type_map.FoldByteStream(1)

    def testFoldValue(self):
        """Tests the FoldValue function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("int32le")
        data_type_map = data_maps.PrimitiveDataTypeMap(data_type_definition)

        integer_value = data_type_map.FoldValue(1)
        self.assertEqual(integer_value, 1)

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("int32le")
        data_type_map = data_maps.PrimitiveDataTypeMap(data_type_definition)

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(b"\x01\x00\x00\x00")

        # Unsized (native) primitive must raise MappingError, not TypeError.
        unsized_int = data_types.IntegerDefinition("int_native")
        unsized_map = data_maps.IntegerMap(unsized_int)
        with self.assertRaises(errors.MappingError):
            unsized_map.MapByteStream(b"\x01\x00\x00\x00")

    def testMapValue(self):
        """Tests the MapValue function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("int32le")
        data_type_map = data_maps.PrimitiveDataTypeMap(data_type_definition)

        integer_value = data_type_map.MapValue(1)
        self.assertEqual(integer_value, 1)


class BooleanMapTest(test_lib.BaseTestCase):
    """Boolean map tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        definitions_file = self._GetTestFilePath(["definitions", "booleans.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        data_type_definition = definitions_registry.GetDefinitionByName("bool32")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN

        data_type_definition.false_value = None
        data_type_definition.true_value = None
        with self.assertRaises(errors.FormatError):
            data_maps.BooleanMap(data_type_definition)

    def testGetStructFormatString(self):
        """Tests the GetStructFormatString function."""
        definitions_file = self._GetTestFilePath(["definitions", "booleans.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("bool8")
        data_type_map = data_maps.BooleanMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "B")

        data_type_definition = definitions_registry.GetDefinitionByName("bool16")
        data_type_map = data_maps.BooleanMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "H")

        data_type_definition = definitions_registry.GetDefinitionByName("bool32")
        data_type_map = data_maps.BooleanMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "I")

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(["definitions", "booleans.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("bool8")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.BooleanMap(data_type_definition)
        data_type_definition.false_value = 0
        data_type_definition.true_value = 1

        byte_stream = data_type_map.FoldByteStream(False)
        self.assertEqual(byte_stream, b"\x00")

        byte_stream = data_type_map.FoldByteStream(True)
        self.assertEqual(byte_stream, b"\x01")

        with self.assertRaises(errors.FoldingError):
            data_type_map.FoldByteStream(None)

        data_type_definition = definitions_registry.GetDefinitionByName("bool16")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_definition.false_value = 0xFFFF
        data_type_definition.true_value = 1
        data_type_map = data_maps.BooleanMap(data_type_definition)

        byte_stream = data_type_map.FoldByteStream(False)
        self.assertEqual(byte_stream, b"\xff\xff")

        byte_stream = data_type_map.FoldByteStream(True)
        self.assertEqual(byte_stream, b"\x01\x00")

        data_type_definition = definitions_registry.GetDefinitionByName("bool32")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_definition.false_value = 0
        data_type_definition.true_value = None
        data_type_map = data_maps.BooleanMap(data_type_definition)

        byte_stream = data_type_map.FoldByteStream(False)
        self.assertEqual(byte_stream, b"\x00\x00\x00\x00")

        with self.assertRaises(errors.FoldingError):
            data_type_map.FoldByteStream(True)

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(["definitions", "booleans.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("bool8")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.BooleanMap(data_type_definition)
        data_type_definition.true_value = 1

        bool_value = data_type_map.MapByteStream(b"\x00")
        self.assertFalse(bool_value)

        bool_value = data_type_map.MapByteStream(b"\x01")
        self.assertTrue(bool_value)

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(b"\xff")

        data_type_definition = definitions_registry.GetDefinitionByName("bool16")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_definition.false_value = None
        data_type_definition.true_value = 1
        data_type_map = data_maps.BooleanMap(data_type_definition)

        bool_value = data_type_map.MapByteStream(b"\xff\xff")
        self.assertFalse(bool_value)

        bool_value = data_type_map.MapByteStream(b"\x01\x00")
        self.assertTrue(bool_value)

        data_type_definition = definitions_registry.GetDefinitionByName("bool32")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_definition.true_value = None
        data_type_map = data_maps.BooleanMap(data_type_definition)

        bool_value = data_type_map.MapByteStream(b"\x00\x00\x00\x00")
        self.assertFalse(bool_value)

        bool_value = data_type_map.MapByteStream(b"\xff\xff\xff\xff")
        self.assertTrue(bool_value)

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(b"\x01\x00")


class CharacterMapTest(test_lib.BaseTestCase):
    """Character map tests."""

    def testGetStructFormatString(self):
        """Tests the GetStructFormatString function."""
        definitions_file = self._GetTestFilePath(["definitions", "characters.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("char")
        data_type_map = data_maps.CharacterMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "B")

        data_type_definition = definitions_registry.GetDefinitionByName("wchar16")
        data_type_map = data_maps.CharacterMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "H")

        data_type_definition = definitions_registry.GetDefinitionByName("wchar32")
        data_type_map = data_maps.CharacterMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "I")

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(["definitions", "characters.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("char")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.CharacterMap(data_type_definition)

        byte_stream = data_type_map.FoldByteStream("A")
        self.assertEqual(byte_stream, b"\x41")

        byte_stream = data_type_map.FoldByteStream("\u00e9")
        self.assertEqual(byte_stream, b"\xe9")

        data_type_definition = definitions_registry.GetDefinitionByName("wchar16")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.CharacterMap(data_type_definition)

        byte_stream = data_type_map.FoldByteStream("\u24b6")
        self.assertEqual(byte_stream, b"\xb6\x24")

        byte_stream = data_type_map.FoldByteStream("\u8000")
        self.assertEqual(byte_stream, b"\x00\x80")

        data_type_definition = definitions_registry.GetDefinitionByName("wchar32")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.CharacterMap(data_type_definition)

        byte_stream = data_type_map.FoldByteStream("\u24b6")
        self.assertEqual(byte_stream, b"\xb6\x24\x00\x00")

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(["definitions", "characters.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("char")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.CharacterMap(data_type_definition)

        string_value = data_type_map.MapByteStream(b"\x41")
        self.assertEqual(string_value, "A")

        string_value = data_type_map.MapByteStream(b"\xe9")
        self.assertEqual(string_value, "\u00e9")

        data_type_definition = definitions_registry.GetDefinitionByName("wchar16")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.CharacterMap(data_type_definition)

        string_value = data_type_map.MapByteStream(b"\xb6\x24")
        self.assertEqual(string_value, "\u24b6")

        string_value = data_type_map.MapByteStream(b"\x00\x80")
        self.assertEqual(string_value, "\u8000")

        data_type_definition = definitions_registry.GetDefinitionByName("wchar32")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.CharacterMap(data_type_definition)

        string_value = data_type_map.MapByteStream(b"\xb6\x24\x00\x00")
        self.assertEqual(string_value, "\u24b6")

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(b"\xb6\x24")


class FloatingPointMapTest(test_lib.BaseTestCase):
    """Floating-point map tests."""

    def testGetStructFormatString(self):
        """Tests the GetStructFormatString function."""
        definitions_file = self._GetTestFilePath(
            ["definitions", "floating-points.yaml"]
        )
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("float32")
        data_type_map = data_maps.FloatingPointMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "f")

        data_type_definition = definitions_registry.GetDefinitionByName("float64")
        data_type_map = data_maps.FloatingPointMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "d")

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(
            ["definitions", "floating-points.yaml"]
        )
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("float32")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.FloatingPointMap(data_type_definition)

        byte_stream = data_type_map.FoldByteStream(12.34000015258789)
        self.assertEqual(byte_stream, b"\xa4\x70\x45\x41")

        data_type_definition = definitions_registry.GetDefinitionByName("float64")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.FloatingPointMap(data_type_definition)

        byte_stream = data_type_map.FoldByteStream(12.34)
        self.assertEqual(byte_stream, b"\xae\x47\xe1\x7a\x14\xae\x28\x40")

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(
            ["definitions", "floating-points.yaml"]
        )
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("float32")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.FloatingPointMap(data_type_definition)

        float_value = data_type_map.MapByteStream(b"\xa4\x70\x45\x41")
        self.assertEqual(float_value, 12.34000015258789)

        data_type_definition = definitions_registry.GetDefinitionByName("float64")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.FloatingPointMap(data_type_definition)

        float_value = data_type_map.MapByteStream(b"\xae\x47\xe1\x7a\x14\xae\x28\x40")
        self.assertEqual(float_value, 12.34)

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(b"\xa4\x70\x45\x41")


class IntegerMapTest(test_lib.BaseTestCase):
    """Integer map tests."""

    # pylint: disable=protected-access

    def testGetByteStreamOperation(self):
        """Tests the _GetByteStreamOperation function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("int32le")
        data_type_map = data_maps.IntegerMap(data_type_definition)
        map_operation = data_type_map._GetByteStreamOperation()
        self.assertIsInstance(map_operation, byte_operations.StructOperation)

    def testGetStructFormatString(self):
        """Tests the GetStructFormatString function."""
        definitions_file = self._GetTestFilePath(["definitions", "integers.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("int8")
        data_type_map = data_maps.IntegerMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "b")

        data_type_definition = definitions_registry.GetDefinitionByName("int16")
        data_type_map = data_maps.IntegerMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "h")

        data_type_definition = definitions_registry.GetDefinitionByName("int32")
        data_type_map = data_maps.IntegerMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "i")

        data_type_definition = definitions_registry.GetDefinitionByName("int64")
        data_type_map = data_maps.IntegerMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "q")

        data_type_definition = definitions_registry.GetDefinitionByName("uint8")
        data_type_map = data_maps.IntegerMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "B")

        data_type_definition = definitions_registry.GetDefinitionByName("uint16")
        data_type_map = data_maps.IntegerMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "H")

        data_type_definition = definitions_registry.GetDefinitionByName("uint32")
        data_type_map = data_maps.IntegerMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "I")

        data_type_definition = definitions_registry.GetDefinitionByName("uint64")
        data_type_map = data_maps.IntegerMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "Q")

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(["definitions", "integers.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("uint8")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.IntegerMap(data_type_definition)

        byte_stream = data_type_map.FoldByteStream(0x12)
        self.assertEqual(byte_stream, b"\x12")

        data_type_definition = definitions_registry.GetDefinitionByName("uint16")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.IntegerMap(data_type_definition)

        byte_stream = data_type_map.FoldByteStream(0x3412)
        self.assertEqual(byte_stream, b"\x12\x34")

        data_type_definition = definitions_registry.GetDefinitionByName("uint32")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.IntegerMap(data_type_definition)

        byte_stream = data_type_map.FoldByteStream(0x78563412)
        self.assertEqual(byte_stream, b"\x12\x34\x56\x78")

        data_type_definition = definitions_registry.GetDefinitionByName("uint32")
        data_type_definition.byte_order = definitions.BYTE_ORDER_BIG_ENDIAN
        data_type_map = data_maps.IntegerMap(data_type_definition)

        byte_stream = data_type_map.FoldByteStream(0x12345678)
        self.assertEqual(byte_stream, b"\x12\x34\x56\x78")

        data_type_definition = definitions_registry.GetDefinitionByName("uint64")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.IntegerMap(data_type_definition)

        byte_stream = data_type_map.FoldByteStream(0xF0DEBC9A78563412)
        self.assertEqual(byte_stream, b"\x12\x34\x56\x78\x9a\xbc\xde\xf0")

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(["definitions", "integers.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("uint8")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.IntegerMap(data_type_definition)

        integer_value = data_type_map.MapByteStream(b"\x12")
        self.assertEqual(integer_value, 0x12)

        data_type_definition = definitions_registry.GetDefinitionByName("uint16")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.IntegerMap(data_type_definition)

        integer_value = data_type_map.MapByteStream(b"\x12\x34")
        self.assertEqual(integer_value, 0x3412)

        data_type_definition = definitions_registry.GetDefinitionByName("uint32")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.IntegerMap(data_type_definition)

        integer_value = data_type_map.MapByteStream(b"\x12\x34\x56\x78")
        self.assertEqual(integer_value, 0x78563412)

        data_type_definition = definitions_registry.GetDefinitionByName("uint32")
        data_type_definition.byte_order = definitions.BYTE_ORDER_BIG_ENDIAN
        data_type_map = data_maps.IntegerMap(data_type_definition)

        integer_value = data_type_map.MapByteStream(b"\x12\x34\x56\x78")
        self.assertEqual(integer_value, 0x12345678)

        data_type_definition = definitions_registry.GetDefinitionByName("uint64")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.IntegerMap(data_type_definition)

        integer_value = data_type_map.MapByteStream(b"\x12\x34\x56\x78\x9a\xbc\xde\xf0")
        self.assertEqual(integer_value, 0xF0DEBC9A78563412)

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(b"\x12\x34\x56\x78")

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(None)


class UUIDMapTest(test_lib.BaseTestCase):
    """UUID map tests."""

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(["uuid.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("uuid")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.UUIDMap(data_type_definition)

        uuid_value = uuid.UUID("{00021401-0000-0000-c000-000000000046}")
        byte_stream = data_type_map.FoldByteStream(uuid_value)
        expected_byte_stream = (
            b"\x01\x14\x02\x00\x00\x00\x00\x00\xc0\x00\x00\x00\x00\x00\x00\x46"
        )
        self.assertEqual(byte_stream, expected_byte_stream)

        with self.assertRaises(errors.FoldingError):
            data_type_map.FoldByteStream(None)

        data_type_definition.byte_order = definitions.BYTE_ORDER_BIG_ENDIAN
        data_type_map = data_maps.UUIDMap(data_type_definition)
        byte_stream = data_type_map.FoldByteStream(uuid_value)
        expected_byte_stream = (
            b"\x00\x02\x14\x01\x00\x00\x00\x00\xc0\x00\x00\x00\x00\x00\x00\x46"
        )
        self.assertEqual(byte_stream, expected_byte_stream)

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(["uuid.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("uuid")
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.UUIDMap(data_type_definition)

        context = data_maps.DataTypeMapContext()
        expected_uuid_value = uuid.UUID("{00021401-0000-0000-c000-000000000046}")
        uuid_value = data_type_map.MapByteStream(
            b"\x01\x14\x02\x00\x00\x00\x00\x00\xc0\x00\x00\x00\x00\x00\x00\x46",
            context=context,
        )
        self.assertEqual(uuid_value, expected_uuid_value)
        self.assertEqual(context.byte_size, 16)

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(list(range(16)))

        data_type_definition.byte_order = definitions.BYTE_ORDER_BIG_ENDIAN
        data_type_map = data_maps.UUIDMap(data_type_definition)
        uuid_value = data_type_map.MapByteStream(
            b"\x00\x02\x14\x01\x00\x00\x00\x00\xc0\x00\x00\x00\x00\x00\x00\x46"
        )
        self.assertEqual(uuid_value, expected_uuid_value)

        data_type_definition.byte_order = definitions.BYTE_ORDER_NATIVE
        data_type_map = data_maps.UUIDMap(data_type_definition)
        folded = data_type_map.FoldByteStream(expected_uuid_value)
        self.assertIsNotNone(folded)
        self.assertEqual(data_type_map.MapByteStream(folded), expected_uuid_value)

        with mock.patch("sys.byteorder", "big"):
            big_native_map = data_maps.UUIDMap(data_type_definition)
            self.assertEqual(
                big_native_map.FoldByteStream(expected_uuid_value),
                b"\x00\x02\x14\x01\x00\x00\x00\x00\xc0\x00\x00\x00\x00\x00\x00\x46",
            )

        unsized_uuid = data_types.UUIDDefinition("unsized_uuid")
        unsized_uuid.size = None
        unsized_uuid_map = data_maps.UUIDMap(unsized_uuid)
        with self.assertRaises(errors.MappingError):
            unsized_uuid_map.MapByteStream(b"\x00" * 16)

        data_type_definition.byte_order = "bogus"
        with self.assertRaises(errors.FormatError):
            data_maps.UUIDMap(data_type_definition)


class ElementSequenceDataTypeMapTest(test_lib.BaseTestCase):
    """Element sequence data type map tests."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests the __init__ function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("vector4")
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)
        self.assertIsNotNone(data_type_map)

        int32_def = definitions_registry.GetDefinitionByName("int32")
        bad_count_seq = data_types.SequenceDefinition("bad_count_seq", int32_def)
        bad_count_seq.number_of_elements_expression = "1 +"
        with self.assertRaises(errors.FormatError):
            data_maps.ElementSequenceDataTypeMap(bad_count_seq)

    def testCalculateElementsDataSize(self):
        """Tests the _CalculateElementsDataSize function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("triangle4")
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)

        context = data_maps.DataTypeMapContext()

        elements_data_size = data_type_map._CalculateElementsDataSize(context)
        self.assertEqual(elements_data_size, 48)

        definitions_file = self._GetTestFilePath(["sequence_with_context.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("nvector")
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)

        context = data_maps.DataTypeMapContext(values={"n": 99})

        elements_data_size = data_type_map._CalculateElementsDataSize(context)
        self.assertEqual(elements_data_size, 396)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "variable_size_vector"
        )
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)

        context = data_maps.DataTypeMapContext(values={"vector_size": 404})

        elements_data_size = data_type_map._CalculateElementsDataSize(context)
        self.assertEqual(elements_data_size, 404)

        context.state["elements_data_size"] = 128
        elements_data_size = data_type_map._CalculateElementsDataSize(context)
        self.assertEqual(elements_data_size, 128)

    def testEvaluateElementsDataSize(self):
        """Tests the _EvaluateElementsDataSize function."""
        definitions_file = self._GetTestFilePath(["sequence_with_context.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "fixed_size_vector"
        )
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)

        context = data_maps.DataTypeMapContext()

        elements_data_size = data_type_map._EvaluateElementsDataSize(context)
        self.assertEqual(elements_data_size, 32)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "variable_size_vector"
        )
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)

        context = data_maps.DataTypeMapContext(values={"vector_size": 404})

        elements_data_size = data_type_map._EvaluateElementsDataSize(context)
        self.assertEqual(elements_data_size, 404)

        with self.assertRaises(errors.MappingError):
            context = data_maps.DataTypeMapContext()

            data_type_map._EvaluateElementsDataSize(context)

        with self.assertRaises(errors.MappingError):
            context = data_maps.DataTypeMapContext(values={"vector_size": -404})

            data_type_map._EvaluateElementsDataSize(context)

        with self.assertRaises(errors.MappingError):
            context = data_maps.DataTypeMapContext(values={"vector_size": "bogus"})

            data_type_map._EvaluateElementsDataSize(context)

    def testEvaluateNumberOfElements(self):
        """Tests the _EvaluateNumberOfElements function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("triangle4")
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)

        context = data_maps.DataTypeMapContext()

        number_of_elements = data_type_map._EvaluateNumberOfElements(context)
        self.assertEqual(number_of_elements, 3)

        definitions_file = self._GetTestFilePath(["sequence_with_context.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("nvector")
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)

        context_values = {"n": 99}
        context = data_maps.DataTypeMapContext(values=context_values)

        number_of_elements = data_type_map._EvaluateNumberOfElements(context)
        self.assertEqual(number_of_elements, 99)
        self.assertNotIn("__builtins__", context_values)

        # Unsafe expressions must be rejected instead of executed.
        unsafe_definition = data_types.SequenceDefinition(
            "unsafe_seq", definitions_registry.GetDefinitionByName("int32")
        )
        unsafe_definition.number_of_elements_expression = (
            "().__class__.__bases__[0].__subclasses__()"
        )
        unsafe_map = data_maps.ElementSequenceDataTypeMap(unsafe_definition)
        with self.assertRaises(errors.MappingError):
            unsafe_map._EvaluateNumberOfElements(data_maps.DataTypeMapContext())

        # Unbounded shifts and sequence repetition must be rejected.
        for dos_expression in ("1 << 1000000", "'a' * 1000000"):
            dos_definition = data_types.SequenceDefinition(
                "dos_seq", definitions_registry.GetDefinitionByName("int32")
            )
            dos_definition.number_of_elements_expression = dos_expression
            dos_map = data_maps.ElementSequenceDataTypeMap(dos_definition)
            with self.assertRaises(errors.MappingError):
                dos_map._EvaluateNumberOfElements(data_maps.DataTypeMapContext())

        # Syntax error in size expression must raise FormatError.
        syntax_definition = data_types.SequenceDefinition(
            "syntax_seq", definitions_registry.GetDefinitionByName("int32")
        )
        syntax_definition.elements_data_size_expression = "a +"
        with self.assertRaises(errors.FormatError):
            data_maps.ElementSequenceDataTypeMap(syntax_definition)

        with self.assertRaises(errors.MappingError):
            context = data_maps.DataTypeMapContext()

            data_type_map._EvaluateNumberOfElements(context)

        with self.assertRaises(errors.MappingError):
            context = data_maps.DataTypeMapContext(values={"n": -99})

            data_type_map._EvaluateNumberOfElements(context)

        with self.assertRaises(errors.MappingError):
            context = data_maps.DataTypeMapContext(values={"n": "bogus"})

            data_type_map._EvaluateNumberOfElements(context)

        # Compiled expression evaluator covers unary, chained compare, bool,
        # conditional, tuple/list, and nested attribute access.
        int32_def = definitions_registry.GetDefinitionByName("int32")
        for expr, expected in (
            ("(+n) if (0 < n < 10 and n in (1, 5, 9)) else 0", 5),
            ("0 if (not n or n in [1, 2]) else (n - 1)", 4),
            ("-(~n) - 1", 5),
        ):
            expr_def = data_types.SequenceDefinition("expr_seq", int32_def)
            expr_def.number_of_elements_expression = expr
            expr_map = data_maps.ElementSequenceDataTypeMap(expr_def)
            self.assertEqual(
                expr_map._EvaluateNumberOfElements(
                    data_maps.DataTypeMapContext(values={"n": 5})
                ),
                expected,
            )

    def testGetElementDataTypeDefinition(self):
        """Tests the _GetElementDataTypeDefinition function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("vector4")
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)

        element_data_type_definition = data_type_map._GetElementDataTypeDefinition(
            data_type_definition
        )
        self.assertIsNotNone(element_data_type_definition)

        with self.assertRaises(errors.FormatError):
            data_type_map._GetElementDataTypeDefinition(None)

        with self.assertRaises(errors.FormatError):
            data_type_definition = EmptyDataTypeDefinition("empty")
            data_type_map._GetElementDataTypeDefinition(data_type_definition)

    def testHasElementsDataSize(self):
        """Tests the _HasElementsDataSize function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("vector4")
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)

        result = data_type_map._HasElementsDataSize()
        self.assertFalse(result)

    def testHasElementsTerminator(self):
        """Tests the _HasElementsTerminator function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("vector4")
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)

        result = data_type_map._HasElementsTerminator()
        self.assertFalse(result)

    def testHasNumberOfElements(self):
        """Tests the _HasNumberOfElements function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("vector4")
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)

        result = data_type_map._HasNumberOfElements()
        self.assertTrue(result)

    def testGetSizeHint(self):
        """Tests the GetSizeHint function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("vector4")
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)

        size_hint = data_type_map.GetSizeHint()
        self.assertEqual(size_hint, 16)

        definitions_file = self._GetTestFilePath(["sequence_with_structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("vectors")
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)

        size_hint = data_type_map.GetSizeHint()
        self.assertEqual(size_hint, 4)

        context = data_maps.DataTypeMapContext()
        context.byte_size = 32
        size_hint = data_type_map.GetSizeHint(context=context)
        self.assertEqual(size_hint, 32)

        # Test with elements terminator and fixed-size element.
        definitions_file = self._GetTestFilePath(["string.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        data_type_definition = definitions_registry.GetDefinitionByName("utf8_string")
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)

        size_hint = data_type_map.GetSizeHint()
        self.assertEqual(size_hint, 1)

        # Test with elements terminator and composite (unsized) element.
        sequence_definition = data_types.SequenceDefinition(
            "terminated_strings", data_type_definition
        )
        sequence_definition.elements_terminator = ""
        data_type_map = data_maps.ElementSequenceDataTypeMap(sequence_definition)

        size_hint = data_type_map.GetSizeHint()
        self.assertEqual(size_hint, 1)

    def testGetStructByteOrderString(self):
        """Tests the GetStructByteOrderString function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("vector4")
        data_type_map = data_maps.ElementSequenceDataTypeMap(data_type_definition)
        byte_order_string = data_type_map.GetStructByteOrderString()
        self.assertEqual(byte_order_string, "<")

        data_type_map._element_data_type_map = None
        byte_order_string = data_type_map.GetStructByteOrderString()
        self.assertIsNone(byte_order_string)


class SequenceMapTest(test_lib.BaseTestCase):
    """Sequence map tests."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests the __init__ function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("vector4")
        data_type_map = data_maps.SequenceMap(data_type_definition)
        self.assertIsNotNone(data_type_map)

    # TODO: add tests for _CompositeFoldByteStream once implemented.

    def testCompositeMapByteStream(self):
        """Tests the _CompositeMapByteStream function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("triangle4")
        data_type_map = data_maps.SequenceMap(data_type_definition)

        byte_values = [value.to_bytes(4, byteorder="little") for value in range(1, 13)]

        byte_stream = b"".join(byte_values)

        sequence_value = data_type_map._CompositeMapByteStream(byte_stream)
        self.assertEqual(sequence_value, ((1, 2, 3, 4), (5, 6, 7, 8), (9, 10, 11, 12)))

        with self.assertRaises(errors.MappingError):
            data_type_map._CompositeMapByteStream(None)

        with self.assertRaises(errors.MappingError):
            data_type_map._CompositeMapByteStream(byte_stream, recursion_depth=999)

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map._CompositeMapByteStream(b"\x12\x34\x56")

        # Test with elements_data_size on fixed-size element.
        definitions_file = self._GetTestFilePath(["sequence_with_context.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        data_type_definition = definitions_registry.GetDefinitionByName(
            "variable_size_vector"
        )
        data_type_map = data_maps.SequenceMap(data_type_definition)

        context = data_maps.DataTypeMapContext(values={"vector_size": 8})
        sequence_value = data_type_map._CompositeMapByteStream(
            b"\x01\x00\x00\x00\x02\x00\x00\x00\x03\x00\x00\x00", context=context
        )
        self.assertEqual(sequence_value, (1, 2))

        # Test elements_data_size break when elements_data_offset >= elements_data_size
        # for unsized elements.
        definitions_file = self._GetTestFilePath(["string.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        utf8_string_def = definitions_registry.GetDefinitionByName("utf8_string")
        sized_strings_def = data_types.SequenceDefinition(
            "sized_strings", utf8_string_def
        )
        sized_strings_def.elements_data_size = 4
        sized_strings_map = data_maps.SequenceMap(sized_strings_def)
        sequence_value = sized_strings_map._CompositeMapByteStream(b"abc\x00extra\x00")
        self.assertEqual(sequence_value, ("abc",))

        # Test with elements_terminator.
        int32_def = data_types.IntegerDefinition("int32le")
        int32_def.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        int32_def.size = 4
        int32_def.format = definitions.FORMAT_SIGNED
        terminated_def = data_types.SequenceDefinition("terminated", int32_def)
        terminated_def.elements_terminator = 0
        terminated_map = data_maps.SequenceMap(terminated_def)

        sequence_value = terminated_map._CompositeMapByteStream(
            b"\x01\x00\x00\x00\x00\x00\x00\x00\x02\x00\x00\x00"
        )
        self.assertEqual(sequence_value, (1, 0))

        # Test without elements_terminator or number_of_elements.
        invalid_def = data_types.SequenceDefinition("invalid", int32_def)
        invalid_map = data_maps.SequenceMap(invalid_def)
        with self.assertRaises(errors.MappingError):
            invalid_map._CompositeMapByteStream(b"\x01\x00\x00\x00")

        # Test elements_data_size with variable-sized structure elements.
        struct_file = self._GetTestFilePath(["structure_with_string.yaml"])
        struct_registry = self._CreateDefinitionRegistryFromFile(struct_file)
        utf16_struct_def = struct_registry.GetDefinitionByName("utf16_string")
        var_seq_def = data_types.SequenceDefinition("var_structs", utf16_struct_def)
        var_seq_def.elements_data_size = 12
        var_seq_map = data_maps.SequenceMap(var_seq_def)
        item_bytes = b"\x04\x00" + "ab".encode("utf-16-le")
        mapped_items = var_seq_map._CompositeMapByteStream(item_bytes * 2)
        self.assertEqual(len(mapped_items), 2)
        self.assertEqual(mapped_items[0].text, "ab")
        self.assertEqual(mapped_items[1].text, "ab")

        # Test combined number_of_elements and elements_terminator.
        bounded_term_def = data_types.SequenceDefinition("bounded_term", int32_def)
        bounded_term_def.number_of_elements = 4
        bounded_term_def.elements_terminator = 0
        bounded_term_map = data_maps.SequenceMap(bounded_term_def)
        sequence_value = bounded_term_map._CompositeMapByteStream(
            b"\x01\x00\x00\x00\x00\x00\x00\x00\x02\x00\x00\x00\x03\x00\x00\x00"
        )
        self.assertEqual(sequence_value, (1, 0))

        # Test dynamic primitive sequence bulk fast paths: empty, non-identity
        # MapValue (char), unaligned elements_data_size, and incremental resume.
        dyn_int_def = data_types.SequenceDefinition("dyn_int", int32_def)
        dyn_int_def.number_of_elements_expression = "n"
        dyn_int_map = data_maps.SequenceMap(dyn_int_def)
        self.assertEqual(
            dyn_int_map._CompositeMapByteStream(
                b"", context=data_maps.DataTypeMapContext(values={"n": 0})
            ),
            (),
        )

        resume_ctx = data_maps.DataTypeMapContext(values={"n": 2})
        with self.assertRaises(errors.ByteStreamTooSmallError):
            dyn_int_map._CompositeMapByteStream(
                b"\x01\x00\x00\x00\x02\x00", context=resume_ctx
            )
        self.assertEqual(
            dyn_int_map._CompositeMapByteStream(
                b"\x02\x00\x00\x00", context=resume_ctx
            ),
            (1, 2),
        )

        char_def = data_types.CharacterDefinition("char")
        char_def.size = 1
        dyn_char_def = data_types.SequenceDefinition("dyn_char", char_def)
        dyn_char_def.number_of_elements_expression = "n"
        dyn_char_map = data_maps.SequenceMap(dyn_char_def)
        self.assertEqual(
            dyn_char_map._CompositeMapByteStream(
                b"AB", context=data_maps.DataTypeMapContext(values={"n": 2})
            ),
            ("A", "B"),
        )

        unaligned_def = data_types.SequenceDefinition("unaligned", int32_def)
        unaligned_def.elements_data_size_expression = "sz"
        unaligned_map = data_maps.SequenceMap(unaligned_def)
        with self.assertRaises(errors.ByteStreamTooSmallError):
            unaligned_map._CompositeMapByteStream(
                b"\x01\x00\x00\x00\x02\x00\x00\x00",
                context=data_maps.DataTypeMapContext(values={"sz": 7}),
            )

        with self.assertRaises(errors.MappingError):
            dyn_int_map._CompositeMapByteStream(
                b"\x01\x00\x00\x00",
                byte_offset=-1,
                context=data_maps.DataTypeMapContext(values={"n": 1}),
            )

        with self.assertRaises(errors.MappingError):
            dyn_int_map._CompositeMapByteStream(
                None, context=data_maps.DataTypeMapContext(values={"n": 1})
            )

        with self.assertRaises(errors.MappingError):
            dyn_int_map._CompositeMapByteStream(
                [1, 2, 3, 4], context=data_maps.DataTypeMapContext(values={"n": 1})
            )

        stale_ctx = data_maps.DataTypeMapContext(values={"n": 1})
        stale_ctx.state["elements_data_offset"] = 0
        self.assertEqual(
            dyn_int_map._CompositeMapByteStream(b"\x01\x00\x00\x00", context=stale_ctx),
            (1,),
        )
        self.assertEqual(stale_ctx.state, {})

        term_only_def = data_types.SequenceDefinition("term_only", int32_def)
        term_only_def.elements_terminator = 0
        term_only_map = data_maps.SequenceMap(term_only_def)
        term_ctx = data_maps.DataTypeMapContext()
        with self.assertRaises(errors.ByteStreamTooSmallError):
            term_only_map._CompositeMapByteStream(b"\x01\x00\x00\x00", context=term_ctx)
        self.assertEqual(
            term_only_map._CompositeMapByteStream(
                b"\x00\x00\x00\x00", context=term_ctx
            ),
            (1, 0),
        )

    def testLinearFoldByteStream(self):
        """Tests the _LinearFoldByteStream function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("vector4")
        data_type_map = data_maps.SequenceMap(data_type_definition)

        byte_stream = data_type_map._LinearFoldByteStream((1, 2, 3, 4))
        expected_sequence_value = (
            b"\x01\x00\x00\x00\x02\x00\x00\x00\x03\x00\x00\x00\x04\x00\x00\x00"
        )
        self.assertEqual(byte_stream, expected_sequence_value)

        with self.assertRaises(errors.FoldingError):
            data_type_map._LinearFoldByteStream((1, 2))

        # Test linear folding invokes FoldValue for characters and booleans.
        char_def = data_types.CharacterDefinition("char")
        char_def.size = 1
        char_seq_def = data_types.SequenceDefinition("chars2", char_def)
        char_seq_def.number_of_elements = 2
        char_seq_map = data_maps.SequenceMap(char_seq_def)
        self.assertEqual(char_seq_map.FoldByteStream(("A", "\u00e9")), b"A\xe9")

        # Fallback to _operation.WriteTo when _struct_pack is absent.
        data_type_map._struct_pack = None
        self.assertEqual(
            data_type_map._LinearFoldByteStream((1, 2, 3, 4)), expected_sequence_value
        )

    def testLinearMapByteStream(self):
        """Tests the _LinearMapByteStream function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("vector4")
        data_type_map = data_maps.SequenceMap(data_type_definition)

        sequence_value = data_type_map._LinearMapByteStream(
            b"\x01\x00\x00\x00\x02\x00\x00\x00\x03\x00\x00\x00\x04\x00\x00\x00"
        )
        self.assertEqual(sequence_value, (1, 2, 3, 4))

        with self.assertRaises(errors.MappingError):
            data_type_map._LinearMapByteStream(None)

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map._LinearMapByteStream(b"\x12\x34\x56")

        with self.assertRaises(errors.MappingError):
            data_type_map._LinearMapByteStream(b"\x01\x00\x00\x00" * 4, byte_offset=-1)

        retry_ctx = data_maps.DataTypeMapContext()
        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map._LinearMapByteStream(b"\x12\x34\x56", context=retry_ctx)
        self.assertEqual(
            data_type_map._LinearMapByteStream(
                b"\x01\x00\x00\x00\x02\x00\x00\x00\x03\x00\x00\x00\x04\x00\x00\x00",
                context=retry_ctx,
            ),
            (1, 2, 3, 4),
        )
        self.assertEqual(retry_ctx.state, {})

        # Non-identity linear sequence (character) maps via MapValue.
        char_def = data_types.CharacterDefinition("char")
        char_def.size = 1
        char_seq_def = data_types.SequenceDefinition("chars2", char_def)
        char_seq_def.number_of_elements = 2
        char_seq_map = data_maps.SequenceMap(char_seq_def)
        self.assertEqual(char_seq_map._LinearMapByteStream(b"AB"), ("A", "B"))

        # Zero-element linear sequence with context resets state and byte_size.
        empty_seq_def = data_types.SequenceDefinition("empty_chars", char_def)
        empty_seq_def.number_of_elements = 0
        empty_seq_map = data_maps.SequenceMap(empty_seq_def)
        empty_ctx = data_maps.DataTypeMapContext()
        empty_ctx.state["stale"] = 1
        self.assertEqual(empty_seq_map._LinearMapByteStream(b"", context=empty_ctx), ())
        self.assertEqual(empty_ctx.byte_size, 0)
        self.assertEqual(empty_ctx.state, {})

        # Unsized linear sequence raises MappingError.
        unsized_seq_def = data_types.SequenceDefinition("unsized_chars", char_def)
        unsized_seq_map = data_maps.SequenceMap(unsized_seq_def)
        with self.assertRaises(errors.MappingError):
            unsized_seq_map._LinearMapByteStream(b"AB")

        data_type_map._operation = None
        with self.assertRaises(errors.MappingError):
            data_type_map._LinearMapByteStream(
                b"\x01\x00\x00\x00\x02\x00\x00\x00\x03\x00\x00\x00\x04\x00\x00\x00"
            )

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("vector4")
        data_type_map = data_maps.SequenceMap(data_type_definition)

        byte_stream = data_type_map.FoldByteStream((1, 2, 3, 4))
        expected_sequence_value = (
            b"\x01\x00\x00\x00\x02\x00\x00\x00\x03\x00\x00\x00\x04\x00\x00\x00"
        )
        self.assertEqual(byte_stream, expected_sequence_value)
        self.assertEqual(
            data_maps.SequenceMap.FoldByteStream(data_type_map, (1, 2, 3, 4)),
            expected_sequence_value,
        )

    def testGetStructFormatString(self):
        """Tests the GetStructFormatString function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("vector4")
        data_type_map = data_maps.SequenceMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "4i")

        data_type_definition.elements_data_size = 16
        data_type_definition.number_of_elements = 0
        data_type_map = data_maps.SequenceMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "4i")

        data_type_definition.elements_data_size = 0
        data_type_definition.number_of_elements = 0
        data_type_map = data_maps.SequenceMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertIsNone(struct_format_string)

        data_type_map._element_data_type_map = None
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertIsNone(struct_format_string)

        unsized_element = data_types.IntegerDefinition("int_unsized")
        unsized_seq = data_types.SequenceDefinition("unsized_seq", unsized_element)
        unsized_seq.elements_data_size = 16
        unsized_seq_map = data_maps.SequenceMap(unsized_seq)
        self.assertIsNone(unsized_seq_map.GetStructFormatString())

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(["sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("vector4")
        data_type_map = data_maps.SequenceMap(data_type_definition)

        sequence_value = data_type_map.MapByteStream(
            b"\x01\x00\x00\x00\x02\x00\x00\x00\x03\x00\x00\x00\x04\x00\x00\x00"
        )
        self.assertEqual(sequence_value, (1, 2, 3, 4))
        self.assertEqual(
            data_maps.SequenceMap.MapByteStream(
                data_type_map,
                b"\x01\x00\x00\x00\x02\x00\x00\x00\x03\x00\x00\x00\x04\x00\x00\x00",
            ),
            (1, 2, 3, 4),
        )


class StreamMapTest(test_lib.BaseTestCase):
    """Stream map tests."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests the __init__ function."""
        definitions_file = self._GetTestFilePath(["stream.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "utf16le_stream"
        )
        data_type_map = data_maps.StreamMap(data_type_definition)
        self.assertIsNotNone(data_type_map)

        composite_element = data_types.UUIDDefinition("uuid")
        stream_definition = data_types.StreamDefinition("bad_stream", composite_element)
        with self.assertRaises(errors.FormatError):
            data_maps.StreamMap(stream_definition)

        # Empty or invalid terminators must raise FormatError.
        element_definition = definitions_registry.GetDefinitionByName("wchar16")
        empty_term_stream = data_types.StreamDefinition(
            "empty_term_stream", element_definition
        )
        empty_term_stream.elements_terminator = b""
        with self.assertRaises(errors.FormatError):
            data_maps.StreamMap(empty_term_stream)

        bad_term_stream = data_types.StreamDefinition(
            "bad_term_stream", element_definition
        )
        bad_term_stream.elements_terminator = []
        with self.assertRaises(errors.FormatError):
            data_maps.StreamMap(bad_term_stream)

        # Integer terminator is converted to bytes matching element size.
        int_term_stream = data_types.StreamDefinition(
            "int_term_stream", element_definition
        )
        int_term_stream.elements_terminator = 0
        int_term_map = data_maps.StreamMap(int_term_stream)
        self.assertEqual(
            int_term_map.MapByteStream(b"a\x00b\x00\x00\x00rest"),
            b"a\x00b\x00\x00\x00",
        )
        self.assertEqual(
            int_term_map.FoldByteStream(b"a\x00"),
            b"a\x00\x00\x00",
        )

        # Big-endian, unsized, and overflowing integer terminators.
        be_elem = data_types.IntegerDefinition("uint16be")
        be_elem.byte_order = definitions.BYTE_ORDER_BIG_ENDIAN
        be_elem.size = 2
        be_elem.format = definitions.FORMAT_UNSIGNED
        be_term_stream = data_types.StreamDefinition("be_term_stream", be_elem)
        be_term_stream.elements_terminator = 1
        be_term_map = data_maps.StreamMap(be_term_stream)
        self.assertEqual(
            be_term_map.MapByteStream(b"\x00\x02\x00\x01rest"), b"\x00\x02\x00\x01"
        )

        overflow_term_stream = data_types.StreamDefinition("overflow_term", be_elem)
        overflow_term_stream.elements_terminator = 0x100000
        with self.assertRaises(errors.FormatError):
            data_maps.StreamMap(overflow_term_stream)

        unsized_elem = data_types.IntegerDefinition("unsized_int")
        unsized_int_term_stream = data_types.StreamDefinition(
            "unsized_int_term", unsized_elem
        )
        unsized_int_term_stream.elements_terminator = 0
        with self.assertRaises(errors.FormatError):
            data_maps.StreamMap(unsized_int_term_stream)

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(["stream.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "utf16le_stream"
        )
        data_type_map = data_maps.StreamMap(data_type_definition)

        expected_byte_stream = b"d\x00t\x00F\x00a\x00b\x00r\x00i\x00c\x00"
        byte_stream = data_type_map.FoldByteStream(expected_byte_stream)
        self.assertEqual(byte_stream, expected_byte_stream)

        # Test with data type definition with elements date size.
        data_type_definition = definitions_registry.GetDefinitionByName(
            "utf16le_stream_with_size"
        )

        data_type_map = data_maps.StreamMap(data_type_definition)

        context = data_maps.DataTypeMapContext({"size": 16})

        expected_byte_stream = b"d\x00t\x00F\x00a\x00b\x00r\x00i\x00c\x00"
        byte_stream = data_type_map.FoldByteStream(
            expected_byte_stream, context=context
        )
        self.assertEqual(byte_stream, expected_byte_stream)

        context = data_maps.DataTypeMapContext({"size": 8})

        with self.assertRaises(errors.FoldingError):
            data_type_map.FoldByteStream(expected_byte_stream, context=context)

        # Missing expression context variable during FoldByteStream must raise
        # FoldingError.
        with self.assertRaises(errors.FoldingError):
            data_type_map.FoldByteStream(
                expected_byte_stream, context=data_maps.DataTypeMapContext()
            )

        # Test with data type definition with elements terminator.
        data_type_definition = definitions_registry.GetDefinitionByName(
            "utf16le_stream_with_terminator"
        )

        data_type_map = data_maps.StreamMap(data_type_definition)

        expected_byte_stream = b"d\x00t\x00F\x00a\x00b\x00r\x00i\x00c\x00\x00\x00"
        byte_stream = data_type_map.FoldByteStream(expected_byte_stream)
        self.assertEqual(byte_stream, expected_byte_stream)

        byte_stream = data_type_map.FoldByteStream(expected_byte_stream[:-2])
        self.assertEqual(byte_stream, expected_byte_stream)

        # Test without elements_data_size, number_of_elements or terminator.
        element_definition = definitions_registry.GetDefinitionByName("wchar16")
        unsized_stream = data_types.StreamDefinition(
            "unsized_stream", element_definition
        )
        unsized_stream_map = data_maps.StreamMap(unsized_stream)
        with self.assertRaises(errors.FoldingError):
            unsized_stream_map.FoldByteStream(b"\x00\x00")

    def testGetStructFormatString(self):
        """Tests the GetStructFormatString function."""
        definitions_file = self._GetTestFilePath(["stream.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "utf16le_stream"
        )
        data_type_map = data_maps.StreamMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "16B")

        data_type_definition.elements_data_size = 16
        data_type_definition.number_of_elements = 0
        data_type_map = data_maps.StreamMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "16B")

        data_type_definition.elements_data_size = 0
        data_type_definition.number_of_elements = 0
        data_type_map = data_maps.StreamMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertIsNone(struct_format_string)

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(["stream.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "utf16le_stream"
        )
        data_type_map = data_maps.StreamMap(data_type_definition)

        byte_stream = "dtFabric".encode("utf-16-le")
        stream_value = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(stream_value, b"d\x00t\x00F\x00a\x00b\x00r\x00i\x00c\x00")

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(None)

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(b"\x12\x34\x56")

        element_definition = definitions_registry.GetDefinitionByName("wchar16")
        unsized_stream = data_types.StreamDefinition(
            "unsized_stream", element_definition
        )
        unsized_stream_map = data_maps.StreamMap(unsized_stream)
        with self.assertRaises(errors.MappingError):
            unsized_stream_map.MapByteStream(b"\x00\x00")

        # Terminated stream with unsized element type must raise MappingError,
        # not TypeError.
        unsized_elem = data_types.IntegerDefinition("native_byte")
        unsized_term_stream = data_types.StreamDefinition(
            "unsized_term_stream", unsized_elem
        )
        unsized_term_stream.elements_terminator = b"\x00"
        unsized_term_map = data_maps.StreamMap(unsized_term_stream)
        with self.assertRaises(errors.MappingError):
            unsized_term_map.MapByteStream(b"abc\x00")

        # Missing aligned terminator in bytes and memoryview records offset in context.
        term_def = definitions_registry.GetDefinitionByName(
            "utf16le_stream_with_terminator"
        )
        term_map = data_maps.StreamMap(term_def)
        term_ctx = data_maps.DataTypeMapContext()
        with self.assertRaises(errors.ByteStreamTooSmallError):
            term_map.MapByteStream(b"a\x00b\x00", context=term_ctx)
        self.assertEqual(term_ctx.state.get("elements_data_offset"), 4)

        with self.assertRaises(errors.ByteStreamTooSmallError):
            term_map.MapByteStream(memoryview(b"a\x00b\x00"))


class StringMapTest(test_lib.BaseTestCase):
    """String map tests."""

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(["string.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("utf16_string")
        data_type_map = data_maps.StringMap(data_type_definition)

        expected_byte_stream = "dtFabric".encode("utf-16-le")
        byte_stream = data_type_map.FoldByteStream("dtFabric")
        self.assertEqual(byte_stream, expected_byte_stream)

        with self.assertRaises(errors.FoldingError):
            data_type_map.FoldByteStream(None)

    def testGetStructFormatString(self):
        """Tests the GetStructFormatString function."""
        definitions_file = self._GetTestFilePath(["string.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("utf16_string")
        data_type_map = data_maps.StreamMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "16B")

        data_type_definition.elements_data_size = 16
        data_type_definition.number_of_elements = 0
        data_type_map = data_maps.StringMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "16B")

        data_type_definition.elements_data_size = 0
        data_type_definition.number_of_elements = 0
        data_type_map = data_maps.StringMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertIsNone(struct_format_string)

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(["string.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("utf16_string")
        data_type_map = data_maps.StringMap(data_type_definition)

        byte_stream = "dtFabric".encode("utf-16-le")
        string_value = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(string_value, "dtFabric")

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(None)

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(b"\x12\x34\x56")

        data_type_definition = definitions_registry.GetDefinitionByName("utf8_string")
        data_type_map = data_maps.StringMap(data_type_definition)

        byte_stream = "dtFabric\x00and more".encode("utf8")
        string_value = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(string_value, "dtFabric")

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(byte_stream[:7])

        data_type_definition = definitions_registry.GetDefinitionByName(
            "utf8_string_fixed_size"
        )
        data_type_map = data_maps.StringMap(data_type_definition)

        byte_stream = "dtFabric\x00and so.".encode("utf8")
        string_value = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(string_value, "dtFabric")

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(byte_stream[:15])

        # StringMap with integer terminator works without TypeError.
        byte_def = data_types.IntegerDefinition("byte")
        byte_def.size = 1
        byte_def.format = definitions.FORMAT_UNSIGNED
        int_term_string = data_types.StringDefinition("int_term_string", byte_def)
        int_term_string.encoding = "utf-8"
        int_term_string.elements_terminator = 0
        int_term_string_map = data_maps.StringMap(int_term_string)
        self.assertEqual(int_term_string_map.MapByteStream(b"hello\x00world"), "hello")

        # Purely terminated UTF-16 string strips aligned 2-byte terminator.
        wchar_def = data_types.CharacterDefinition("wchar16")
        wchar_def.size = 2
        utf16_term_def = data_types.StringDefinition("utf16_term", wchar_def)
        utf16_term_def.encoding = "utf-16-le"
        utf16_term_def.elements_terminator = b"\x00\x00"
        utf16_term_map = data_maps.StringMap(utf16_term_def)
        utf16_bytes = "hi".encode("utf-16-le") + b"\x00\x00" + "no".encode("utf-16-le")
        self.assertEqual(utf16_term_map.MapByteStream(utf16_bytes), "hi")


class StructureMapTest(test_lib.BaseTestCase):
    """Structure map tests."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests the __init__ function."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("point3d")
        data_type_map = data_maps.StructureMap(data_type_definition)
        self.assertIsNotNone(data_type_map)

    def testCheckLinearMap(self):
        """Tests the _CheckLinearMap function."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("point3d")
        data_type_map = data_maps.StructureMap(data_type_definition)

        result = data_type_map._CheckLinearMap(data_type_definition)
        self.assertTrue(result)

        with self.assertRaises(errors.FormatError):
            data_type_map._CheckLinearMap(None)

        with self.assertRaises(errors.FormatError):
            data_type_definition = EmptyDataTypeDefinition("empty")
            data_type_map._CheckLinearMap(data_type_definition)

        data_type_definition = definitions_registry.GetDefinitionByName("triangle3d")
        data_type_map = data_maps.StructureMap(data_type_definition)

        result = data_type_map._CheckLinearMap(data_type_definition)
        self.assertFalse(result)

        data_type_definition = definitions_registry.GetDefinitionByName("box3d")
        data_type_map = data_maps.StructureMap(data_type_definition)

        result = data_type_map._CheckLinearMap(data_type_definition)
        self.assertFalse(result)

        data_type_definition = definitions_registry.GetDefinitionByName("sphere3d")
        data_type_map = data_maps.StructureMap(data_type_definition)

        result = data_type_map._CheckLinearMap(data_type_definition)
        self.assertFalse(result)

        # Test members with mixed non-native byte orders.
        mixed_struct = data_types.StructureDefinition("mixed_struct")
        int32le = data_types.IntegerDefinition("int32le")
        int32le.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        int32le.size = 4
        int32le.format = definitions.FORMAT_SIGNED
        int32be = data_types.IntegerDefinition("int32be")
        int32be.byte_order = definitions.BYTE_ORDER_BIG_ENDIAN
        int32be.size = 4
        int32be.format = definitions.FORMAT_SIGNED
        mixed_struct.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("a", int32le, data_type="int32le")
        )
        mixed_struct.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("b", int32be, data_type="int32be")
        )
        mixed_map = data_maps.StructureMap(mixed_struct)
        self.assertFalse(mixed_map._CheckLinearMap(mixed_struct))

        # Native structure containing big-endian member must not use native linear map.
        native_with_be = data_types.StructureDefinition("native_with_be")
        native_with_be.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("a", int32be, data_type="int32be")
        )
        native_with_be_map = data_maps.StructureMap(native_with_be)
        self.assertFalse(native_with_be_map._CheckLinearMap(native_with_be))
        mapped_be = native_with_be_map.MapByteStream(b"\x00\x00\x00\x01")
        self.assertEqual(mapped_be.a, 1)

    def testCompositeFoldByteStream(self):
        """Tests the _CompositeFoldByteStream function."""
        definitions_file = self._GetTestFilePath(["structure_with_string.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("utf16_string")
        data_type_map = data_maps.StructureMap(data_type_definition)

        text_stream = "dtFabric".encode("utf-16-le")
        expected_byte_stream = b"".join(
            [bytes(bytearray([len(text_stream), 0])), text_stream]
        )

        utf16_string = data_type_map.CreateStructureValues(
            size=len(text_stream), text="dtFabric"
        )
        context = data_maps.DataTypeMapContext()
        byte_stream = data_type_map._CompositeFoldByteStream(
            utf16_string, context=context
        )
        self.assertEqual(byte_stream, expected_byte_stream)

        # Test with None member value skipped.
        utf16_string_partial = data_type_map.CreateStructureValues(
            size=len(text_stream), text=None
        )
        byte_stream = data_type_map._CompositeFoldByteStream(utf16_string_partial)
        self.assertEqual(byte_stream, bytes(bytearray([len(text_stream), 0])))

        # Test when a composite sequence member cannot be folded.
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        box_definition = definitions_registry.GetDefinitionByName("box3d")
        box_map = data_maps.StructureMap(box_definition)
        box_value = box_map.CreateStructureValues(triangles=())
        with self.assertRaises(errors.FoldingError):
            box_map._CompositeFoldByteStream(box_value)

        # Test when a child map's FoldByteStream returns None.
        with mock.patch.object(
            data_type_map._data_type_maps[0], "FoldByteStream", return_value=None
        ):
            self.assertIsNone(data_type_map._CompositeFoldByteStream(utf16_string))

    def testCompositeMapByteStream(self):
        """Tests the _CompositeMapByteStream function."""
        definitions_file = self._GetTestFilePath(["structure_with_string.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("utf16_string")
        data_type_map = data_maps.StructureMap(data_type_definition)

        text_stream = "dtFabric".encode("utf-16-le")
        byte_stream = b"".join([bytes(bytearray([len(text_stream), 0])), text_stream])

        utf16_string = data_type_map._CompositeMapByteStream(byte_stream)
        self.assertEqual(utf16_string.size, len(text_stream))
        self.assertEqual(utf16_string.text, "dtFabric")

        with self.assertRaises(errors.MappingError):
            data_type_map._CompositeMapByteStream(byte_stream, recursion_depth=999)

        byte_stream = b"".join([bytes(bytearray([3, 0])), text_stream])

        with self.assertRaises(errors.MappingError):
            data_type_map._CompositeMapByteStream(byte_stream)

        definitions_file = self._GetTestFilePath(["structure_with_context.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "instance_block_header"
        )
        data_type_map = data_maps.StructureMap(data_type_definition)

        context = data_maps.DataTypeMapContext(values={"number_of_properties": 3})

        byte_stream = bytes(
            bytearray([10, 0, 0, 0, 128, 1, 0, 0, 0, 2, 0, 0, 0, 3, 0, 0, 0])
        )

        instance_block_header = data_type_map._CompositeMapByteStream(
            byte_stream, context=context
        )
        self.assertEqual(instance_block_header.name_offset, 10)
        self.assertEqual(instance_block_header.unknown1, 0x80)
        self.assertEqual(instance_block_header.property_value_offsets, (1, 2, 3))

        # Test invalid condition expression and non-boolean condition result.
        int32_def = data_types.IntegerDefinition("int32le")
        int32_def.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        int32_def.size = 4
        int32_def.format = definitions.FORMAT_SIGNED

        bad_cond_struct = data_types.StructureDefinition("bad_cond_struct")
        bad_cond_struct.AddMemberDefinition(
            data_types.MemberDataTypeDefinition(
                "x", int32_def, condition="unknown_var == 1", data_type="int32le"
            )
        )
        bad_cond_map = data_maps.StructureMap(bad_cond_struct)
        with self.assertRaises(errors.MappingError):
            bad_cond_map._CompositeMapByteStream(b"\x01\x00\x00\x00")

        non_bool_struct = data_types.StructureDefinition("non_bool_struct")
        non_bool_struct.AddMemberDefinition(
            data_types.MemberDataTypeDefinition(
                "x", int32_def, condition="1 + 1", data_type="int32le"
            )
        )
        non_bool_map = data_maps.StructureMap(non_bool_struct)
        with self.assertRaises(errors.MappingError):
            non_bool_map._CompositeMapByteStream(b"\x01\x00\x00\x00")

        # Unsafe condition expression must be rejected.
        unsafe_cond_struct = data_types.StructureDefinition("unsafe_cond_struct")
        unsafe_cond_struct.AddMemberDefinition(
            data_types.MemberDataTypeDefinition(
                "x",
                int32_def,
                condition="().__class__.__bases__[0].__subclasses__()",
                data_type="int32le",
            )
        )
        unsafe_cond_map = data_maps.StructureMap(unsafe_cond_struct)
        with self.assertRaises(errors.MappingError):
            unsafe_cond_map._CompositeMapByteStream(b"\x01\x00\x00\x00")

        # Test missing attribute state at end of loop.
        context = data_maps.DataTypeMapContext()
        context.state["attribute_index"] = data_type_map._number_of_attributes
        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map._CompositeMapByteStream(byte_stream, context=context)

    def testGetMemberDataTypeMaps(self):
        """Tests the _GetMemberDataTypeMaps function."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("point3d")
        data_type_map = data_maps.StructureMap(data_type_definition)

        data_type_map._attribute_names = None
        data_type_map._data_type_maps = None
        data_type_map._number_of_attributes = None

        data_type_map._GetMemberDataTypeMaps(data_type_definition)
        self.assertIsNotNone(data_type_map._data_type_maps)
        self.assertEqual(data_type_map._number_of_attributes, 3)
        self.assertEqual(data_type_map._attribute_names, ["x", "y", "z"])

        with self.assertRaises(errors.FormatError):
            data_type_map._GetMemberDataTypeMaps(None)

        with self.assertRaises(errors.FormatError):
            data_type_definition = EmptyDataTypeDefinition("empty")
            data_type_map._GetMemberDataTypeMaps(data_type_definition)

        # Unhashable supported values fall back from frozenset to tuple.
        unhashable_struct = data_types.StructureDefinition("unhashable_struct")
        unhashable_struct.AddMemberDefinition(
            data_types.MemberDataTypeDefinition(
                "x",
                definitions_registry.GetDefinitionByName("int32"),
                values=[[1]],
            )
        )
        unhashable_map = data_maps.StructureMap(unhashable_struct)
        self.assertEqual(unhashable_map._member_allowed_values, (([1],),))

    def testLinearFoldByteStream(self):
        """Tests the _LinearFoldByteStream function."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("point3d")
        data_type_map = data_maps.StructureMap(data_type_definition)

        expected_byte_values = [
            value.to_bytes(4, byteorder="little") for value in range(1, 4)
        ]

        expected_byte_stream = b"".join(expected_byte_values)

        point3d = data_type_map.CreateStructureValues(x=1, y=2, z=3)

        byte_stream = data_type_map._LinearFoldByteStream(point3d)
        self.assertEqual(byte_stream, expected_byte_stream)

        byte_stream = data_type_map.FoldByteStream(point3d)
        self.assertEqual(byte_stream, expected_byte_stream)

        with self.assertRaises(errors.FoldingError):
            data_type_map._LinearFoldByteStream(None)

        # Linear structure folding must invoke FoldValue on char and bool members.
        char_def = data_types.CharacterDefinition("char")
        char_def.size = 1
        bool_def = data_types.BooleanDefinition("bool8", false_value=0xFF)
        bool_def.size = 1
        bool_def.true_value = 0xAA
        custom_struct = data_types.StructureDefinition("custom_struct")
        custom_struct.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        custom_struct.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("ch", char_def, data_type="char")
        )
        custom_struct.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("flag", bool_def, data_type="bool8")
        )
        custom_map = data_maps.StructureMap(custom_struct)
        self.assertEqual(
            custom_map.FoldByteStream(
                custom_map.CreateStructureValues(ch="A", flag=False)
            ),
            b"A\xff",
        )
        self.assertEqual(
            custom_map.FoldByteStream(
                custom_map.CreateStructureValues(ch="\u00e9", flag=True)
            ),
            b"\xe9\xaa",
        )

        # Single-member linear structure folding.
        single_struct = data_types.StructureDefinition("single_struct")
        single_struct.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        single_struct.AddMemberDefinition(
            data_types.MemberDataTypeDefinition(
                "value", definitions_registry.GetDefinitionByName("int32")
            )
        )
        single_map = data_maps.StructureMap(single_struct)
        self.assertEqual(
            single_map.FoldByteStream(single_map.CreateStructureValues(value=42)),
            b"\x2a\x00\x00\x00",
        )
        self.assertEqual(
            data_maps.StructureMap.FoldByteStream(
                single_map, single_map.CreateStructureValues(value=42)
            ),
            b"\x2a\x00\x00\x00",
        )

        # Fallback to _operation.WriteTo when _struct_pack is absent.
        data_type_map._struct_pack = None
        self.assertEqual(
            data_type_map._LinearFoldByteStream(point3d), expected_byte_stream
        )

    def testLinearMapByteStream(self):
        """Tests the _LinearMapByteStream function."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("point3d")
        data_type_map = data_maps.StructureMap(data_type_definition)

        byte_values = [value.to_bytes(4, byteorder="little") for value in range(1, 4)]

        byte_stream = b"".join(byte_values)

        point3d = data_type_map._LinearMapByteStream(byte_stream)
        self.assertEqual(point3d.x, 1)
        self.assertEqual(point3d.y, 2)
        self.assertEqual(point3d.z, 3)

        with self.assertRaises(errors.MappingError):
            data_type_map._LinearMapByteStream(None)

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map._LinearMapByteStream(b"\x01\x02")

        data_type_definition = definitions_registry.GetDefinitionByName("point3d")
        data_type_definition.byte_order = definitions.BYTE_ORDER_BIG_ENDIAN
        data_type_map = data_maps.StructureMap(data_type_definition)

        point3d = data_type_map._LinearMapByteStream(byte_stream)
        self.assertEqual(point3d.x, 0x01000000)
        self.assertEqual(point3d.y, 0x02000000)
        self.assertEqual(point3d.z, 0x03000000)

        with self.assertRaises(errors.MappingError):
            data_type_map._LinearMapByteStream(byte_stream, byte_offset=-1)

        # Fallback to _operation.ReadFrom when _struct_unpack_from is absent.
        data_type_map._struct_unpack_from = None
        point3d = data_type_map._LinearMapByteStream(byte_stream)
        self.assertEqual(point3d.x, 0x01000000)

        # Missing _byte_size raises MappingError.
        data_type_map._byte_size = None
        with self.assertRaises(errors.MappingError):
            data_type_map._LinearMapByteStream(byte_stream)

        # Non-identity linear structure (char + int) with allowed value validation.
        char_def = data_types.CharacterDefinition("char")
        char_def.size = 1
        int32_def = definitions_registry.GetDefinitionByName("int32")
        mixed_linear = data_types.StructureDefinition("mixed_linear")
        mixed_linear.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        mixed_linear.AddMemberDefinition(
            data_types.MemberDataTypeDefinition(
                "ch", char_def, data_type="char", values=["A"]
            )
        )
        mixed_linear.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("num", int32_def, data_type="int32")
        )
        mixed_linear_map = data_maps.StructureMap(mixed_linear)
        mapped_mixed = mixed_linear_map._LinearMapByteStream(b"A\x05\x00\x00\x00")
        self.assertEqual(mapped_mixed.ch, "A")
        self.assertEqual(mapped_mixed.num, 5)

        with self.assertRaises(errors.MappingError):
            mixed_linear_map._LinearMapByteStream(b"B\x05\x00\x00\x00")

    # TODO: add tests for CreateStructureValues.

    def testGetStructFormatString(self):
        """Tests the GetStructFormatString function."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("point3d")
        data_type_map = data_maps.StructureMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertEqual(struct_format_string, "iii")

        # Test with member without a struct format string.

        data_type_definition = data_types.StructureDefinition(
            "my_struct_type",
            aliases=["MY_STRUCT_TYPE"],
            description="my structure type",
        )

        member_definition = TestDataTypeDefinition("test")

        structure_member_definition = data_types.MemberDataTypeDefinition(
            "my_struct_member",
            member_definition,
            aliases=["MY_STRUCT_MEMBER"],
            data_type="test",
            description="my structure member",
        )

        data_type_definition.AddMemberDefinition(structure_member_definition)

        data_type_map = data_maps.StructureMap(data_type_definition)
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertIsNone(struct_format_string)

        # Test with member data type map whose GetStructFormatString returns None.
        data_type_definition = definitions_registry.GetDefinitionByName("sphere3d")
        data_type_map = data_maps.StructureMap(data_type_definition)
        data_type_map._format_string = None
        struct_format_string = data_type_map.GetStructFormatString()
        self.assertIsNone(struct_format_string)

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("point3d")
        data_type_map = data_maps.StructureMap(data_type_definition)

        byte_values = [value.to_bytes(4, byteorder="little") for value in range(1, 4)]

        byte_stream = b"".join(byte_values)

        point3d = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(point3d.x, 1)
        self.assertEqual(point3d.y, 2)
        self.assertEqual(point3d.z, 3)

        data_type_definition = definitions_registry.GetDefinitionByName("point3d")
        data_type_definition.byte_order = definitions.BYTE_ORDER_BIG_ENDIAN
        data_type_map = data_maps.StructureMap(data_type_definition)

        point3d = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(point3d.x, 0x01000000)
        self.assertEqual(point3d.y, 0x02000000)
        self.assertEqual(point3d.z, 0x03000000)
        point3d = data_maps.StructureMap.MapByteStream(data_type_map, byte_stream)
        self.assertEqual(point3d.x, 0x01000000)

    def testMapByteStreamWithSequence(self):
        """Tests the MapByteStream function with a sequence."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("box3d")
        data_type_map = data_maps.StructureMap(data_type_definition)

        byte_values = [value.to_bytes(4, byteorder="little") for value in range(1, 433)]

        byte_stream = b"".join(byte_values)

        box = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(box.triangles[0].a.x, 1)
        self.assertEqual(box.triangles[0].a.y, 2)
        self.assertEqual(box.triangles[0].a.z, 3)

    def testMapByteStreamWithSequenceWithCondition(self):
        """Tests the MapByteStream function with a sequence with condition."""
        definitions_file = self._GetTestFilePath(["structure_with_condition.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "structure_with_condition"
        )
        data_type_map = data_maps.StructureMap(data_type_definition)

        byte_values = [0x8001.to_bytes(2, byteorder="little")]
        byte_values.extend(
            [value.to_bytes(4, byteorder="little") for value in range(1, 6)]
        )

        byte_stream = b"".join(byte_values)

        structure_with_condition = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(structure_with_condition.flags, 0x8001)

        self.assertEqual(structure_with_condition.data1, 1)
        self.assertEqual(structure_with_condition.conditional_data1, 2)
        self.assertEqual(structure_with_condition.data2, 3)
        self.assertEqual(structure_with_condition.conditional_data2, 4)
        self.assertEqual(structure_with_condition.data3, 5)

        byte_values = [0x0001.to_bytes(2, byteorder="little")]
        byte_values.extend(
            [value.to_bytes(4, byteorder="little") for value in range(1, 6)]
        )

        byte_stream = b"".join(byte_values)

        structure_with_condition = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(structure_with_condition.flags, 0x0001)

        self.assertEqual(structure_with_condition.data1, 1)
        self.assertEqual(structure_with_condition.conditional_data1, 2)
        self.assertEqual(structure_with_condition.data2, 3)
        self.assertIsNone(structure_with_condition.conditional_data2)
        self.assertEqual(structure_with_condition.data3, 4)

    def testMapByteStreamWithSequenceWithValues(self):
        """Tests the MapByteStream function with a sequence with values."""
        definitions_file = self._GetTestFilePath(["structure_with_values.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "structure_with_values"
        )
        data_type_map = data_maps.StructureMap(data_type_definition)

        byte_values = [0x02, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]
        byte_stream = bytes(bytearray(byte_values))

        structure_with_values = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(structure_with_values.format_version, 2)
        self.assertEqual(structure_with_values.data_size, 0)

        byte_values = [0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]
        byte_stream = bytes(bytearray(byte_values))

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(byte_stream)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "structure_with_value"
        )
        data_type_map = data_maps.StructureMap(data_type_definition)

        byte_values = [0x74, 0x65, 0x73, 0x74, 0x00, 0x00, 0x00, 0x00]
        byte_stream = bytes(bytearray(byte_values))

        structure_with_values = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(structure_with_values.signature, b"test")
        self.assertEqual(structure_with_values.data_size, 0)
        self.assertEqual(structure_with_values.data, b"")

        byte_values = [0x54, 0x45, 0x53, 0x54, 0x00, 0x00, 0x00, 0x00]
        byte_stream = bytes(bytearray(byte_values))

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(byte_stream)

    def testMapByteStreamWithSequenceWithExpression(self):
        """Tests the MapByteStream function with a sequence with expression."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("sphere3d")
        data_type_map = data_maps.StructureMap(data_type_definition)

        # Note that 3.to_bytes() is not supported as syntax.
        byte_values = [0x3.to_bytes(4, byteorder="little")]
        byte_values.extend(
            [value.to_bytes(4, byteorder="little") for value in range(1, 113)]
        )

        byte_stream = b"".join(byte_values)

        sphere = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(sphere.number_of_triangles, 3)

        self.assertEqual(sphere.triangles[0].a.x, 1)
        self.assertEqual(sphere.triangles[0].a.y, 2)
        self.assertEqual(sphere.triangles[0].a.z, 3)

        self.assertEqual(sphere.triangles[0].b.x, 4)
        self.assertEqual(sphere.triangles[0].b.y, 5)
        self.assertEqual(sphere.triangles[0].b.z, 6)

        self.assertEqual(sphere.triangles[0].c.x, 7)
        self.assertEqual(sphere.triangles[0].c.y, 8)
        self.assertEqual(sphere.triangles[0].c.z, 9)

        self.assertEqual(sphere.triangles[2].c.x, 25)
        self.assertEqual(sphere.triangles[2].c.y, 26)
        self.assertEqual(sphere.triangles[2].c.z, 27)

        # Test incremental map.
        context = data_maps.DataTypeMapContext()

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(byte_stream[:64], context=context)

        sphere = data_type_map.MapByteStream(byte_stream[64:], context=context)
        self.assertEqual(sphere.number_of_triangles, 3)
        self.assertEqual(context.byte_size, 112)

        self.assertEqual(sphere.triangles[0].a.x, 1)
        self.assertEqual(sphere.triangles[0].a.y, 2)
        self.assertEqual(sphere.triangles[0].a.z, 3)

        self.assertEqual(sphere.triangles[2].c.x, 25)
        self.assertEqual(sphere.triangles[2].c.y, 26)
        self.assertEqual(sphere.triangles[2].c.z, 27)

    def testMapByteStreamWithPadding(self):
        """Tests the MapByteStream function with padding."""
        definitions_file = self._GetTestFilePath(["structure_with_padding.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "structure_with_padding"
        )
        data_type_map = data_maps.StructureMap(data_type_definition)

        byte_values = [0, 1, 2, 3, 4, 5, 6, 7]
        byte_stream = bytes(bytearray(byte_values))

        structure = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(structure.data_size, 256)
        self.assertEqual(structure.padding, b"\x02\x03\x04\x05\x06\x07")

        # Padding alignment must be relative to the structure start, not byte_offset.
        padded_buffer = b"\xaa" * 6 + byte_stream
        context = data_maps.DataTypeMapContext()
        structure = data_type_map.MapByteStream(
            padded_buffer, byte_offset=6, context=context
        )
        self.assertEqual(structure.data_size, 256)
        self.assertEqual(structure.padding, b"\x02\x03\x04\x05\x06\x07")
        self.assertEqual(context.byte_size, 8)

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(byte_stream[:7])

        data_type_definition = definitions_registry.GetDefinitionByName(
            "structure_with_padding_and_stream"
        )
        data_type_map = data_maps.StructureMap(data_type_definition)

        byte_values = [1, 0, 2, 3, 4, 5, 6, 7]
        byte_stream = bytes(bytearray(byte_values))

        structure = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(structure.data_size, 1)
        self.assertEqual(structure.data, b"\x02")
        self.assertEqual(structure.padding, b"\x03\x04\x05\x06\x07")

    def testMapByteStreamWithSequenceWithExpression2(self):
        """Tests the MapByteStream function with a sequence with expression."""
        definitions_file = self._GetTestFilePath(["structure_with_sequence.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "extension_block"
        )
        data_type_map = data_maps.StructureMap(data_type_definition)

        byte_values = [4, 1, 0, 0]
        for byte_value in range(0, 256):
            byte_values.extend([byte_value])

        byte_stream = bytes(bytearray(byte_values))

        extension_block = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(extension_block.size, 260)
        self.assertEqual(extension_block.data[0], 0)
        self.assertEqual(extension_block.data[-1], 255)

        byte_values = [3, 0, 0, 0]
        for byte_value in range(0, 256):
            byte_values.extend([byte_value])

        byte_stream = bytes(bytearray(byte_values))

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(byte_stream)

    def testMapByteStreamWithStream(self):
        """Tests the MapByteStream function with a stream."""
        definitions_file = self._GetTestFilePath(["structure_with_stream.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "extension_block"
        )
        data_type_map = data_maps.StructureMap(data_type_definition)

        byte_values = [4, 1, 0, 0]
        for byte_value in range(0, 256):
            byte_values.extend([byte_value])

        byte_stream = bytes(bytearray(byte_values))

        extension_block = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(extension_block.size, 260)
        self.assertEqual(extension_block.data, byte_stream[4:])

        byte_values = [3, 0, 0, 0]
        for byte_value in range(0, 256):
            byte_values.extend([byte_value])

        byte_stream = bytes(bytearray(byte_values))

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(byte_stream)

    def testMapByteStreamWithString(self):
        """Tests the MapByteStream function with a string."""
        definitions_file = self._GetTestFilePath(["structure_with_string.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("utf16_string")
        data_type_map = data_maps.StructureMap(data_type_definition)

        text_stream = "dtFabric".encode("utf-16-le")
        byte_stream = b"".join([bytes(bytearray([len(text_stream), 0])), text_stream])

        utf16_string = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(utf16_string.size, len(text_stream))
        self.assertEqual(utf16_string.text, "dtFabric")

        byte_stream = b"".join([bytes(bytearray([3, 0])), text_stream])

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(byte_stream)

    def testMapByteStreamWithStringArray(self):
        """Tests the MapByteStream function with a string array."""
        definitions_file = self._GetTestFilePath(["string_array.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("string_array")
        data_type_map = data_maps.StructureMap(data_type_definition)

        text_stream1 = "dtFabric\x00".encode("ascii")
        text_stream2 = "supports\x00".encode("ascii")
        text_stream3 = "a string array\x00".encode("ascii")
        byte_stream = b"".join(
            [bytes(bytearray([3, 0, 0, 0])), text_stream1, text_stream2, text_stream3]
        )

        string_array = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(string_array.number_of_strings, 3)
        self.assertEqual(string_array.strings[0], "dtFabric")
        self.assertEqual(string_array.strings[1], "supports")
        self.assertEqual(string_array.strings[2], "a string array")

        byte_stream = b"".join(
            [bytes(bytearray([3, 0, 0, 0])), text_stream1, text_stream2]
        )

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(byte_stream)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "string_array_with_size"
        )
        data_type_map = data_maps.StructureMap(data_type_definition)

        text_stream1 = "dtFabric\x00".encode("ascii")
        text_stream2 = "supports\x00".encode("ascii")
        text_stream3 = "a string array\x00".encode("ascii")
        byte_stream = b"".join(
            [bytes(bytearray([33, 0, 0, 0])), text_stream1, text_stream2, text_stream3]
        )

        string_array = data_type_map.MapByteStream(byte_stream)
        self.assertEqual(string_array.strings_data_size, 33)
        self.assertEqual(string_array.strings[0], "dtFabric")
        self.assertEqual(string_array.strings[1], "supports")
        self.assertEqual(string_array.strings[2], "a string array")

        byte_stream = b"".join(
            [bytes(bytearray([33, 0, 0, 0])), text_stream1, text_stream2]
        )

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(byte_stream)

    def testGetSizeHint(self):
        """Tests the GetSizeHint function."""
        definitions_file = self._GetTestFilePath(["structure_with_string.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("utf16_string")
        data_type_map = data_maps.StructureMap(data_type_definition)

        context = data_maps.DataTypeMapContext()

        text_stream = "dtFabric".encode("utf-16-le")
        byte_stream = b"".join([bytes(bytearray([len(text_stream), 0])), text_stream])

        size_hint = data_type_map.GetSizeHint(context=context)
        self.assertEqual(size_hint, 2)

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(byte_stream[:size_hint], context=context)

        size_hint = data_type_map.GetSizeHint(context=context)
        self.assertEqual(size_hint, 18)

        utf16_string = data_type_map.MapByteStream(byte_stream[2:], context=context)
        self.assertEqual(utf16_string.text, "dtFabric")
        self.assertEqual(context.byte_size, 18)

        context.byte_size = 18
        size_hint = data_type_map.GetSizeHint(context=context)
        self.assertEqual(size_hint, 18)

        # GetSizeHint must preserve subcontext.values across fixed members.
        uint16_def = definitions_registry.GetDefinitionByName("uint16")
        byte_def = data_types.IntegerDefinition("byte")
        byte_def.size = 1
        byte_def.format = definitions.FORMAT_UNSIGNED
        three_field = data_types.StructureDefinition("three_field")
        three_field.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        three_field.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("size", uint16_def, data_type="uint16")
        )
        three_field.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("flags", uint16_def, data_type="uint16")
        )
        payload_def = data_types.StreamDefinition("data", byte_def)
        payload_def.elements_data_size_expression = "three_field.size"
        three_field.AddMemberDefinition(payload_def)
        three_field_map = data_maps.StructureMap(three_field)

        hint_context = data_maps.DataTypeMapContext()
        with self.assertRaises(errors.ByteStreamTooSmallError):
            three_field_map.MapByteStream(b"\x06\x00", context=hint_context)

        self.assertEqual(three_field_map.GetSizeHint(context=hint_context), 10)

        # GetSizeHint must respect conditions and forward external context values.
        cond_file = self._GetTestFilePath(["structure_with_condition.yaml"])
        cond_registry = self._CreateDefinitionRegistryFromFile(cond_file)
        cond_map = data_maps.StructureMap(
            cond_registry.GetDefinitionByName("structure_with_condition")
        )
        # Before flags is mapped, stop at the first conditional member (2 + 4 = 6).
        self.assertEqual(cond_map.GetSizeHint(), 6)

        cond_context = data_maps.DataTypeMapContext()
        with self.assertRaises(errors.ByteStreamTooSmallError):
            cond_map.MapByteStream(b"\x01\x00", context=cond_context)
        # With flags=0x0001, conditional_data1 is included and conditional_data2
        # is skipped: 2 + 4 + 4 + 4 + 4 = 18.
        self.assertEqual(cond_map.GetSizeHint(context=cond_context), 18)

        ctx_file = self._GetTestFilePath(["structure_with_context.yaml"])
        ctx_registry = self._CreateDefinitionRegistryFromFile(ctx_file)
        ctx_map = data_maps.StructureMap(
            ctx_registry.GetDefinitionByName("instance_block_header")
        )
        self.assertEqual(
            ctx_map.GetSizeHint(
                context=data_maps.DataTypeMapContext(values={"number_of_properties": 3})
            ),
            17,
        )

        # Non-boolean condition in GetSizeHint stops cleanly.
        non_bool_cond = data_types.StructureDefinition("non_bool_hint")
        non_bool_cond.AddMemberDefinition(
            data_types.MemberDataTypeDefinition(
                "x", byte_def, condition="1 + 1", data_type="byte"
            )
        )
        self.assertEqual(data_maps.StructureMap(non_bool_cond).GetSizeHint(), 0)

    def testAuditRegressions(self):
        """Tests regressions for cache, byte order, padding, sizes, and scoping."""
        # 1 & 2: Cache collision by name and byte-order copy renaming nested struct.
        nested_yaml = (
            b"name: uint16\ntype: integer\nattributes: {format: unsigned, size: 2}\n"
            b"---\nname: uint32\ntype: integer\n"
            b"attributes: {format: unsigned, size: 4, byte_order: little-endian}\n"
            b"---\nname: byte\ntype: integer\nattributes: {format: unsigned, size: 1}\n"
            b"---\nname: inner\ntype: structure\nmembers:\n"
            b"- name: size\n  data_type: uint16\n"
            b"- name: data\n  type: stream\n  element_data_type: byte\n"
            b"  elements_data_size: inner.size\n"
            b"---\nname: outer\ntype: structure\n"
            b"attributes: {byte_order: little-endian}\nmembers:\n"
            b"- name: item\n  data_type: inner\n"
            b"---\nname: collide\ntype: structure\nmembers:\n"
            b"- name: count\n  data_type: uint32\n"
            b"- name: uint32\n  type: string\n  encoding: ascii\n"
            b"  element_data_type: byte\n  elements_data_size: 4\n"
        )
        nested_fabric = fabric.DataTypeFabric(yaml_definition=nested_yaml)
        outer_val = nested_fabric.CreateDataTypeMap("outer").MapByteStream(
            b"\x03\x00abc"
        )
        self.assertEqual(outer_val.item.data, b"abc")

        collide_val = nested_fabric.CreateDataTypeMap("collide").MapByteStream(
            b"\x01\x00\x00\x00test"
        )
        self.assertEqual(collide_val.count, 1)
        self.assertEqual(collide_val.uint32, "test")

        # 3: Padding member with value maps and validates via composite path.
        pad_yaml = (
            b"name: uint16\ntype: integer\n"
            b"attributes: {format: unsigned, size: 2, byte_order: little-endian}\n"
            b"---\nname: padded\ntype: structure\nmembers:\n"
            b"- name: size\n  data_type: uint16\n"
            b"- name: pad\n  type: padding\n  alignment_size: 4\n"
            b'  value: "\\x00\\x00"\n'
        )
        pad_fabric = fabric.DataTypeFabric(yaml_definition=pad_yaml)
        pad_map = pad_fabric.CreateDataTypeMap("padded")
        self.assertEqual(pad_map.MapByteStream(b"\x01\x00\x00\x00").pad, b"\x00\x00")
        with self.assertRaises(errors.MappingError):
            pad_map.MapByteStream(b"\x01\x00\xff\xff")

        # 4 & 5: Float division rejected as MappingError; static zero sizes succeed.
        size_yaml = (
            b"name: byte\ntype: integer\nattributes: {format: unsigned, size: 1}\n"
            b"---\nname: empty_stream\ntype: stream\nelement_data_type: byte\n"
            b"elements_data_size: 0\n"
            b"---\nname: empty_seq\ntype: sequence\nelement_data_type: byte\n"
            b"number_of_elements: 0\n"
            b"---\nname: div_stream\ntype: stream\nelement_data_type: byte\n"
            b"elements_data_size: total / 2\n"
        )
        size_fabric = fabric.DataTypeFabric(yaml_definition=size_yaml)
        self.assertEqual(
            size_fabric.CreateDataTypeMap("empty_stream").MapByteStream(b""), b""
        )
        empty_seq_map = size_fabric.CreateDataTypeMap("empty_seq")
        self.assertEqual(empty_seq_map.MapByteStream(b""), ())
        self.assertEqual(empty_seq_map.FoldByteStream(()), b"")
        with self.assertRaises(errors.FoldingError):
            empty_seq_map.FoldByteStream((1,))
        with self.assertRaises(errors.MappingError):
            size_fabric.CreateDataTypeMap("div_stream").MapByteStream(
                b"abcd", context=data_maps.DataTypeMapContext(values={"total": 4})
            )

        # 6: Parent byte order propagates to composite elements in sequences.
        be_yaml = (
            b"name: int32\ntype: integer\nattributes: {format: signed, size: 4}\n"
            b"---\nname: pt\ntype: structure\nmembers:\n- name: x\n  data_type: int32\n"
            b"---\nname: be_container\ntype: structure\n"
            b"attributes: {byte_order: big-endian}\nmembers:\n"
            b"- name: pts\n  type: sequence\n  element_data_type: pt\n"
            b"  number_of_elements: 1\n"
        )
        be_fabric = fabric.DataTypeFabric(yaml_definition=be_yaml)
        be_val = be_fabric.CreateDataTypeMap("be_container").MapByteStream(
            b"\x00\x00\x00\x01"
        )
        self.assertEqual(be_val.pts[0].x, 1)

        # 7: Multi-byte terminator on byte stream, UTF-16 alignment, and memoryview.
        term_yaml = (
            b"name: byte\ntype: integer\nattributes: {format: unsigned, size: 1}\n"
            b"---\nname: wchar16\ntype: character\n"
            b"attributes: {size: 2, byte_order: little-endian}\n"
            b"---\nname: crlf_stream\ntype: stream\nelement_data_type: byte\n"
            b'elements_terminator: "\\r\\n"\n'
            b"---\nname: utf16_fixed\ntype: string\nencoding: utf-16-le\n"
            b"element_data_type: wchar16\nelements_data_size: 8\n"
            b'elements_terminator: "\\x00"\n'
        )
        term_fabric = fabric.DataTypeFabric(yaml_definition=term_yaml)
        self.assertEqual(
            term_fabric.CreateDataTypeMap("crlf_stream").MapByteStream(
                b"hello\r\nworld"
            ),
            b"hello\r\n",
        )
        utf16_map = term_fabric.CreateDataTypeMap("utf16_fixed")
        utf16_bytes = "AB\x00\x00".encode("utf-16-le")
        self.assertEqual(utf16_map.MapByteStream(utf16_bytes), "AB")
        self.assertEqual(utf16_map.MapByteStream(memoryview(utf16_bytes)), "AB")

        # 8 & 10 & 11 & 14: Recursive same-name scoping, sized sequence of
        # terminated streams, composite fold external context, condition syntax error.
        u16 = data_types.IntegerDefinition("uint16")
        u16.size = 2
        u16.format = definitions.FORMAT_UNSIGNED
        u16.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        byte_def = data_types.IntegerDefinition("byte")
        byte_def.size = 1
        byte_def.format = definitions.FORMAT_UNSIGNED

        inner_node = data_types.StructureDefinition("node")
        inner_node.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("size", u16, data_type="uint16")
        )
        inner_data = data_types.StreamDefinition("data", byte_def)
        inner_data.elements_data_size_expression = "node.size"
        inner_node.AddMemberDefinition(inner_data)

        outer_node = data_types.StructureDefinition("node")
        outer_node.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("size", u16, data_type="uint16")
        )
        outer_node.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("child", inner_node, data_type="node")
        )
        mapped_node = data_maps.StructureMap(outer_node).MapByteStream(
            b"\x01\x00\x03\x00xyz"
        )
        self.assertEqual(mapped_node.child.data, b"xyz")

        zstream = data_types.StreamDefinition("zstream", byte_def)
        zstream.elements_terminator = b"\x00"
        zseq = data_types.SequenceDefinition("zseq", zstream)
        zseq.elements_data_size = 4
        self.assertEqual(
            data_maps.SequenceMap(zseq).MapByteStream(b"\x00ab\x00"),
            (b"\x00", b"ab\x00"),
        )

        ext_struct = data_types.StructureDefinition("ext_struct")
        ext_struct.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("tag", byte_def, data_type="byte")
        )
        ext_data = data_types.StreamDefinition("data", byte_def)
        ext_data.elements_data_size_expression = "ext_len"
        ext_struct.AddMemberDefinition(ext_data)
        ext_map = data_maps.StructureMap(ext_struct)
        self.assertEqual(
            ext_map.FoldByteStream(
                ext_map.CreateStructureValues(tag=1, data=b"abc"),
                context=data_maps.DataTypeMapContext(values={"ext_len": 3}),
            ),
            b"\x01abc",
        )

        bad_syntax_struct = data_types.StructureDefinition("bad_syntax")
        bad_syntax_struct.AddMemberDefinition(
            data_types.MemberDataTypeDefinition(
                "x", byte_def, condition="a +", data_type="byte"
            )
        )
        with self.assertRaises(errors.FormatError):
            data_maps.StructureMap(bad_syntax_struct)

        # Pass-2 regressions: chunked StructureGroupMap in a sequence, negative
        # byte_offset, StreamMap.FoldByteStream type validation, None child map,
        # and PaddingMap.MapByteStream(None).
        group_seq_yaml = (
            b"name: uint8\ntype: integer\nattributes: {format: unsigned, size: 1}\n"
            b"---\nname: tok_base\ntype: structure\nmembers:\n"
            b"- name: kind\n  data_type: uint8\n"
            b"---\nname: tok_a\ntype: structure\nmembers:\n"
            b"- name: kind\n  data_type: uint8\n  value: 1\n"
            b"- name: size\n  data_type: uint8\n"
            b"- name: data\n  type: stream\n  element_data_type: uint8\n"
            b"  elements_data_size: tok_a.size\n"
            b"---\nname: tok\ntype: structure-group\nbase: tok_base\n"
            b"identifier: kind\nmembers: [tok_a]\n"
            b"---\nname: toks\ntype: sequence\nelement_data_type: tok\n"
            b"number_of_elements: 2\n"
        )
        group_seq_map = fabric.DataTypeFabric(
            yaml_definition=group_seq_yaml
        ).CreateDataTypeMap("toks")
        chunk_ctx = data_maps.DataTypeMapContext()
        with self.assertRaises(errors.ByteStreamTooSmallError):
            group_seq_map.MapByteStream(b"\x01\x02", context=chunk_ctx)
        tokens = group_seq_map.MapByteStream(b"AB\x01\x02CD", context=chunk_ctx)
        self.assertEqual([t.data for t in tokens], [b"AB", b"CD"])
        self.assertEqual(chunk_ctx.byte_size, 8)

        # Negative byte_offset rejected across map types.
        s4_def = data_types.StreamDefinition("s4", byte_def)
        s4_def.elements_data_size = 4
        s4_map = data_maps.StreamMap(s4_def)
        with self.assertRaises(errors.MappingError):
            s4_map.MapByteStream(b"abcd", byte_offset=-2)
        with self.assertRaises(errors.MappingError):
            data_maps.IntegerMap(u16).MapByteStream(b"\x01\x00", byte_offset=-1)
        with self.assertRaises(errors.MappingError):
            ext_map.MapByteStream(b"\x01abc", byte_offset=-1)

        # StreamMap.FoldByteStream rejects non-bytes values as FoldingError.
        for bad_stream_value in ("abcd", None, 123):
            with self.assertRaises(errors.FoldingError):
                s4_map.FoldByteStream(bad_stream_value)
        self.assertEqual(s4_map.FoldByteStream(bytearray(b"abcd")), b"abcd")

        # StructureMap with unmapped child handles GetSizeHint and FoldByteStream.
        union_def = data_types.UnionDefinition("u")
        union_def.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("a", u16, data_type="uint16")
        )
        struct_with_union = data_types.StructureDefinition("s_union")
        struct_with_union.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("u", union_def, data_type="u")
        )
        struct_with_union_map = data_maps.StructureMap(struct_with_union)
        self.assertEqual(struct_with_union_map.GetSizeHint(), 0)
        with self.assertRaises(errors.FoldingError):
            struct_with_union_map.FoldByteStream(
                struct_with_union_map.CreateStructureValues(u=1)
            )

        # PaddingMap.MapByteStream(None) raises MappingError.
        pad_only_map = data_maps.PaddingMap(
            data_types.PaddingDefinition("pad", alignment_size=4)
        )
        with self.assertRaises(errors.MappingError):
            pad_only_map.MapByteStream(None)
        with self.assertRaises(errors.MappingError):
            pad_only_map.MapByteStream(b"\x00\x00\x00\x00", byte_offset=-1)


class PaddingMapTest(test_lib.BaseTestCase):
    """Padding map tests."""

    # pylint: disable=assignment-from-none

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        data_type_definition = data_types.PaddingDefinition(
            "padding", alignment_size=4, description="alignment_padding"
        )
        data_type_map = data_maps.PaddingMap(data_type_definition)

        byte_stream = data_type_map.FoldByteStream(b"\x11\x22\x33")
        self.assertEqual(byte_stream, b"\x11\x22\x33")

    def testFoldValue(self):
        """Tests the FoldValue function."""
        data_type_definition = data_types.PaddingDefinition(
            "padding", alignment_size=4, description="alignment_padding"
        )
        data_type_map = data_maps.PaddingMap(data_type_definition)

        value = data_type_map.FoldValue(b"\x11\x22\x33")
        self.assertEqual(value, b"\x11\x22\x33")

    def testGetSizeHint(self):
        """Tests the GetSizeHint function."""
        data_type_definition = data_types.PaddingDefinition(
            "padding", alignment_size=4, description="alignment_padding"
        )
        data_type_map = data_maps.PaddingMap(data_type_definition)

        self.assertEqual(data_type_map.GetSizeHint(byte_offset=1), 3)

        context = data_maps.DataTypeMapContext()
        context.byte_size = 2
        self.assertEqual(data_type_map.GetSizeHint(byte_offset=1, context=context), 2)

    def testGetStructFormatString(self):
        """Tests the GetStructFormatString function."""
        data_type_definition = data_types.PaddingDefinition(
            "padding", alignment_size=4, description="alignment_padding"
        )
        data_type_map = data_maps.PaddingMap(data_type_definition)

        self.assertIsNone(data_type_map.GetStructFormatString())

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        data_type_definition = data_types.PaddingDefinition(
            "padding", alignment_size=4, description="alignment_padding"
        )
        data_type_map = data_maps.PaddingMap(data_type_definition)
        data_type_map.byte_size = 3

        padding_value = data_type_map.MapByteStream(b"\x00\x11\x22\x33")
        self.assertEqual(padding_value, b"")

        padding_value = data_type_map.MapByteStream(b"\x00\x11\x22\x33", byte_offset=1)
        self.assertEqual(padding_value, b"\x11\x22\x33")

    def testMapValue(self):
        """Tests the MapValue function."""
        data_type_definition = data_types.PaddingDefinition(
            "padding", alignment_size=4, description="alignment_padding"
        )
        data_type_map = data_maps.PaddingMap(data_type_definition)

        value = data_type_map.MapValue(b"\x11\x22\x33")
        self.assertEqual(value, b"\x11\x22\x33")


class SemanticDataTypeMapTest(test_lib.BaseTestCase):
    """Semantic data type map tests."""

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(["constant.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "maximum_number_of_back_traces"
        )
        data_type_map = data_maps.SemanticDataTypeMap(data_type_definition)

        with self.assertRaises(errors.FoldingError):
            data_type_map.FoldByteStream(1)

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(["constant.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "maximum_number_of_back_traces"
        )
        data_type_map = data_maps.SemanticDataTypeMap(data_type_definition)

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(b"\x01\x00\x00\x00")


class ConstantMapTest(test_lib.BaseTestCase):
    """Constant map tests."""

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(["constant.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "maximum_number_of_back_traces"
        )
        data_type_map = data_maps.ConstantMap(data_type_definition)

        with self.assertRaises(errors.FoldingError):
            data_type_map.FoldByteStream(1)

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(["constant.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "maximum_number_of_back_traces"
        )
        data_type_map = data_maps.ConstantMap(data_type_definition)

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(b"\x01\x00\x00\x00")


class EnumerationMapTest(test_lib.BaseTestCase):
    """Enumeration map tests."""

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(["enumeration.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "object_information_type"
        )
        data_type_map = data_maps.EnumerationMap(data_type_definition)

        with self.assertRaises(errors.FoldingError):
            data_type_map.FoldByteStream(1)

    def testGetName(self):
        """Tests the GetName function."""
        definitions_file = self._GetTestFilePath(["enumeration.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "object_information_type"
        )
        data_type_definition.byte_order = definitions.BYTE_ORDER_LITTLE_ENDIAN
        data_type_map = data_maps.EnumerationMap(data_type_definition)

        name = data_type_map.GetName(2)
        self.assertEqual(name, "MiniMutantInformation1")

        name = data_type_map.GetName(-1)
        self.assertIsNone(name)

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(["enumeration.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "object_information_type"
        )
        data_type_map = data_maps.EnumerationMap(data_type_definition)

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(b"\x01\x00\x00\x00")


class LayoutDataTypeMapTest(test_lib.BaseTestCase):
    """Layout data type map tests."""

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(["structure_group.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("bsm_token")
        data_type_map = data_maps.LayoutDataTypeMap(data_type_definition)

        with self.assertRaises(errors.FoldingError):
            data_type_map.FoldByteStream(None)


class FormatMapTest(test_lib.BaseTestCase):
    """Format map tests."""

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(["format.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "format_with_layout"
        )
        data_type_map = data_maps.FormatMap(data_type_definition)

        with self.assertRaises(errors.FoldingError):
            data_type_map.FoldByteStream(None)

    def testLayout(self):
        """Tests the layout property."""
        definitions_file = self._GetTestFilePath(["format.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "format_with_layout"
        )
        data_type_map = data_maps.FormatMap(data_type_definition)

        self.assertEqual(len(data_type_map.layout), 1)

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(["format.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName(
            "format_with_layout"
        )
        data_type_map = data_maps.FormatMap(data_type_definition)

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(b"\x01\x00\x00\x00")


# TODO: add tests for StructureFamilyMap


class StructureGroupMapTest(test_lib.BaseTestCase):
    """Structure group data type map tests."""

    # pylint: disable=protected-access

    def testFoldByteStream(self):
        """Tests the FoldByteStream function."""
        definitions_file = self._GetTestFilePath(["structure_group.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("bsm_token")
        data_type_map = data_maps.StructureGroupMap(data_type_definition)

        with self.assertRaises(errors.FoldingError):
            data_type_map.FoldByteStream(None)

    def testGetMemberDataTypeMaps(self):
        """Tests the _GetMemberDataTypeMaps function."""
        definitions_file = self._GetTestFilePath(["structure_group.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("bsm_token")
        data_type_map = data_maps.StructureGroupMap(data_type_definition)

        data_type_map._data_type_maps = None

        data_type_map._GetMemberDataTypeMaps(data_type_definition)
        self.assertIsNotNone(data_type_map._data_type_maps)

        with self.assertRaises(errors.FormatError):
            data_type_map._GetMemberDataTypeMaps(None)

        with self.assertRaises(errors.FormatError):
            data_type_definition = EmptyDataTypeDefinition("empty")
            data_type_map._GetMemberDataTypeMaps(data_type_definition)

        # Test group member without identifier member.
        data_type_definition = definitions_registry.GetDefinitionByName("bsm_token")
        missing_id_group = data_types.StructureGroupDefinition(
            "missing_id_group",
            data_type_definition.base,
            "nonexistent_id",
            None,
        )
        missing_id_group.AddMemberDefinition(
            definitions_registry.GetDefinitionByName("bsm_token_arg32")
        )
        with self.assertRaises(errors.FormatError):
            data_type_map._GetMemberDataTypeMaps(missing_id_group)

        # Test group members with duplicate identifier value.
        dup_member = data_types.StructureDefinition("dup_member")
        uint8_def = definitions_registry.GetDefinitionByName("uint8")
        dup_member.AddMemberDefinition(
            data_types.MemberDataTypeDefinition(
                "token_type", uint8_def, data_type="uint8", values=[0x2D]
            )
        )
        dup_group = data_types.StructureGroupDefinition(
            "dup_group",
            data_type_definition.base,
            "token_type",
            None,
        )
        dup_group.AddMemberDefinition(
            definitions_registry.GetDefinitionByName("bsm_token_arg32")
        )
        dup_group.AddMemberDefinition(dup_member)
        with self.assertRaises(errors.FormatError):
            data_type_map._GetMemberDataTypeMaps(dup_group)

        # Test multiple identifier values reuse the same member map.
        multi_member = data_types.StructureDefinition("multi_member")
        multi_member.AddMemberDefinition(
            data_types.MemberDataTypeDefinition(
                "token_type", uint8_def, data_type="uint8", values=[0x30, 0x31]
            )
        )
        multi_group = data_types.StructureGroupDefinition(
            "multi_group",
            data_type_definition.base,
            "token_type",
            None,
        )
        multi_group.AddMemberDefinition(multi_member)
        multi_group_map = data_maps.StructureGroupMap(multi_group)
        self.assertIs(
            multi_group_map._data_type_maps[0x30],
            multi_group_map._data_type_maps[0x31],
        )

        # Test group member without identifier value.
        data_type_definition = definitions_registry.GetDefinitionByName("bsm_token")

        test_definition1 = definitions_registry.GetDefinitionByName("bsm_token_arg32")
        self.assertIsNotNone(test_definition1)

        test_definition2 = test_definition1.GetMemberDefinitionByName(
            data_type_definition.identifier
        )
        self.assertIsNotNone(test_definition2)

        test_definition2.values = None

        data_type_map._data_type_maps = None

        with self.assertRaises(errors.FormatError):
            data_type_map._GetMemberDataTypeMaps(data_type_definition)

    # TODO: remove GetByteSize is deprecated.
    def testGetByteSize(self):
        """Tests the GetByteSize function."""
        definitions_file = self._GetTestFilePath(["structure_group.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("bsm_token")
        data_type_map = data_maps.StructureGroupMap(data_type_definition)

        byte_size = data_type_map.GetByteSize()
        self.assertIsNone(byte_size)

    def testGetSizeHint(self):
        """Tests the GetSizeHint function."""
        definitions_file = self._GetTestFilePath(["structure_group.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("bsm_token")
        data_type_map = data_maps.StructureGroupMap(data_type_definition)

        size_hint = data_type_map.GetSizeHint()
        self.assertEqual(size_hint, 1)

        context = data_maps.DataTypeMapContext()
        context.byte_size = 10
        self.assertEqual(data_type_map.GetSizeHint(context=context), 10)

        context = data_maps.DataTypeMapContext()
        context.state["member_identifier"] = 0x2D
        self.assertEqual(data_type_map.GetSizeHint(context=context), 8)

        # Unknown member_identifier should fall back to default map size hint.
        data_type_definition.default = definitions_registry.GetDefinitionByName(
            "bsm_token_arg32"
        )
        default_group_map = data_maps.StructureGroupMap(data_type_definition)
        context = data_maps.DataTypeMapContext()
        context.state["member_identifier"] = 0xFF
        self.assertEqual(default_group_map.GetSizeHint(context=context), 8)

    def testMapByteStream(self):
        """Tests the MapByteStream function."""
        definitions_file = self._GetTestFilePath(["structure_group.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("bsm_token")
        data_type_map = data_maps.StructureGroupMap(data_type_definition)

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(b"\x01\x00\x00\x00")

        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(b"")

        small_ctx = data_maps.DataTypeMapContext()
        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(b"", context=small_ctx)
        self.assertEqual(small_ctx.requested_size, 1)

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(b"\x01", byte_offset=-1)

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream([1])

        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(None)

        # Test member map raising ByteStreamTooSmallError, MappingError, and
        # succeeding for a non-default group member.
        context = data_maps.DataTypeMapContext()
        with self.assertRaises(errors.ByteStreamTooSmallError):
            data_type_map.MapByteStream(b"\x2d\x00", context=context)

        # Invalid UTF-8/ASCII payload triggers MappingError in member map.
        with self.assertRaises(errors.MappingError):
            data_type_map.MapByteStream(b"\x2d\x01\x00\x00\x00\x02\x00\x02\xff\xfe")

        context = data_maps.DataTypeMapContext()
        mapped_token = data_type_map.MapByteStream(
            b"\x2d\x01\x00\x00\x00\x02\x00\x02hi", context=context
        )
        self.assertEqual(mapped_token.token_type, 0x2D)
        self.assertEqual(mapped_token.argument_index, 1)
        self.assertEqual(mapped_token.argument_name, 2)
        self.assertEqual(mapped_token.argument_value_size, 2)
        self.assertEqual(mapped_token.argument_value, "hi")
        self.assertEqual(context.byte_size, 10)

        # Test external context values are forwarded to group members.
        group_yaml = (
            b"name: uint8\ntype: integer\nattributes: {format: unsigned, size: 1}\n"
            b"---\nname: tok_base\ntype: structure\nmembers:\n"
            b"- name: kind\n  data_type: uint8\n"
            b"---\nname: tok_a\ntype: structure\nmembers:\n"
            b"- name: kind\n  data_type: uint8\n  value: 1\n"
            b"- name: payload\n  type: stream\n  element_data_type: uint8\n"
            b"  elements_data_size: ext_len\n"
            b"---\nname: tok_group\ntype: structure-group\nbase: tok_base\n"
            b"identifier: kind\nmembers: [tok_a]\n"
        )
        group_fabric = fabric.DataTypeFabric(yaml_definition=group_yaml)
        tok_group_map = group_fabric.CreateDataTypeMap("tok_group")
        ext_context = data_maps.DataTypeMapContext(values={"ext_len": 3})
        mapped_ext = tok_group_map.MapByteStream(b"\x01abc", context=ext_context)
        self.assertEqual(mapped_ext.payload, b"abc")
        self.assertEqual(ext_context.byte_size, 4)

        # Test with default data type definition.
        data_type_definition.default = data_type_definition.base
        data_type_map_with_default = data_maps.StructureGroupMap(data_type_definition)

        context = data_maps.DataTypeMapContext()
        mapped_value = data_type_map_with_default.MapByteStream(
            b"\x01", context=context
        )
        self.assertEqual(mapped_value.token_type, 1)
        self.assertEqual(context.byte_size, 1)

        # Test missing identifier attribute on mapped base value.
        data_type_definition.identifier = "missing_attribute"
        with self.assertRaises(errors.MappingError):
            data_type_map_with_default.MapByteStream(b"\x01")

        # Multi-member base structure uses non-fast-path base mapping and resume.
        multi_base_yaml = (
            b"name: uint8\ntype: integer\nattributes: {format: unsigned, size: 1}\n"
            b"---\nname: multi_base\ntype: structure\nmembers:\n"
            b"- name: flags\n  data_type: uint8\n"
            b"- name: kind\n  data_type: uint8\n"
            b"---\nname: multi_a\ntype: structure\nmembers:\n"
            b"- name: flags\n  data_type: uint8\n"
            b"- name: kind\n  data_type: uint8\n  value: 1\n"
            b"- name: value\n  data_type: uint8\n"
            b"---\nname: multi_group\ntype: structure-group\nbase: multi_base\n"
            b"identifier: kind\nmembers: [multi_a]\n"
        )
        multi_group_map = fabric.DataTypeFabric(
            yaml_definition=multi_base_yaml
        ).CreateDataTypeMap("multi_group")

        with self.assertRaises(errors.MappingError):
            multi_group_map.MapByteStream(None)

        multi_ctx = data_maps.DataTypeMapContext()
        with self.assertRaises(errors.ByteStreamTooSmallError):
            multi_group_map.MapByteStream(b"\x05", context=multi_ctx)
        self.assertEqual(multi_ctx.requested_size, 2)

        mapped_multi = multi_group_map.MapByteStream(b"\x05\x01\x2a", context=multi_ctx)
        self.assertEqual(mapped_multi.flags, 5)
        self.assertEqual(mapped_multi.kind, 1)
        self.assertEqual(mapped_multi.value, 0x2A)
        self.assertEqual(multi_ctx.byte_size, 3)


class DataTypeMapFactoryTest(test_lib.BaseTestCase):
    """Data type map factory tests."""

    def testCreateDataTypeMap(self):
        """Tests the CreateDataTypeMap function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = EmptyDataTypeDefinition("empty")
        definitions_registry.RegisterDefinition(data_type_definition)

        factory = data_maps.DataTypeMapFactory(definitions_registry)

        data_type_map = factory.CreateDataTypeMap("int32le")
        self.assertIsNotNone(data_type_map)

        data_type_map = factory.CreateDataTypeMap("empty")
        self.assertIsNone(data_type_map)

        data_type_map = factory.CreateDataTypeMap("bogus")
        self.assertIsNone(data_type_map)

    def testCreateDataTypeMapByType(self):
        """Tests the CreateDataTypeMapByType function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("int32le")
        data_type_map = data_maps.DataTypeMapFactory.CreateDataTypeMapByType(
            data_type_definition
        )
        self.assertIsNotNone(data_type_map)

        data_type_definition = EmptyDataTypeDefinition("empty")
        data_type_map = data_maps.DataTypeMapFactory.CreateDataTypeMapByType(
            data_type_definition
        )
        self.assertIsNone(data_type_map)

        with (
            mock.patch.object(data_maps.DataTypeMapFactory, "_MAP_PER_DEFINITION", {}),
            mock.patch("importlib.import_module") as mock_import,
        ):
            self.assertIsNone(
                data_maps.DataTypeMapFactory.CreateDataTypeMapByType(
                    data_type_definition
                )
            )
            mock_import.assert_called_once_with("dtfabric.runtime.data_maps")

    def testGetDataTypeDefinition(self):
        """Tests the GetDataTypeDefinition function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = EmptyDataTypeDefinition("empty")
        definitions_registry.RegisterDefinition(data_type_definition)

        factory = data_maps.DataTypeMapFactory(definitions_registry)

        data_type_definition = factory.GetDataTypeDefinition("int32le")
        self.assertIsNotNone(data_type_definition)

        data_type_definition = factory.GetDataTypeDefinition("empty")
        self.assertIsNotNone(data_type_definition)

        data_type_definition = factory.GetDataTypeDefinition("bogus")
        self.assertIsNone(data_type_definition)


if __name__ == "__main__":
    unittest.main()
