#!/usr/bin/env python3
"""Tests for the data type definitions."""

import unittest

from dtfabric import data_types
from dtfabric import definitions

from tests import test_lib


class DataTypeDefinitionTest(test_lib.BaseTestCase):
    """Data type definition tests."""

    def testIsComposite(self):
        """Tests the IsComposite function."""
        data_type_definition = data_types.DataTypeDefinition(
            "int32", aliases=["LONG", "LONG32"], description="signed 32-bit integer"
        )

        result = data_type_definition.IsComposite()
        self.assertFalse(result)


class StorageDataTypeDefinitionTest(test_lib.BaseTestCase):
    """Storage data type definition tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        data_type_definition = data_types.StorageDataTypeDefinition(
            "int32", aliases=["LONG", "LONG32"], description="signed 32-bit integer"
        )
        self.assertIsNotNone(data_type_definition)


class FixedSizeDataTypeDefinitionTest(test_lib.BaseTestCase):
    """Fixed-size data type definition tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        data_type_definition = data_types.FixedSizeDataTypeDefinition(
            "int32", aliases=["LONG", "LONG32"], description="signed 32-bit integer"
        )
        self.assertIsNotNone(data_type_definition)

    def testGetByteSize(self):
        """Tests the GetByteSize function."""
        data_type_definition = data_types.FixedSizeDataTypeDefinition(
            "int32", aliases=["LONG", "LONG32"], description="signed 32-bit integer"
        )

        byte_size = data_type_definition.GetByteSize()
        self.assertIsNone(byte_size)

        data_type_definition.size = 4
        byte_size = data_type_definition.GetByteSize()
        self.assertEqual(byte_size, 4)


class BooleanDefinitionTest(test_lib.BaseTestCase):
    """Boolean data type definition tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        data_type_definition = data_types.BooleanDefinition(
            "bool32", aliases=["BOOL"], description="boolean"
        )
        self.assertIsNotNone(data_type_definition)


class CharacterDefinitionTest(test_lib.BaseTestCase):
    """Character data type definition tests."""


class FloatingPointDefinitionTest(test_lib.BaseTestCase):
    """Floating-point data type definition tests."""


class IntegerDefinitionTest(test_lib.BaseTestCase):
    """Integer data type definition tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        data_type_definition = data_types.IntegerDefinition(
            "int32", aliases=["LONG", "LONG32"], description="signed 32-bit integer"
        )
        self.assertIsNotNone(data_type_definition)


class UUIDDefinitionTest(test_lib.BaseTestCase):
    """UUID data type definition tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        data_type_definition = data_types.UUIDDefinition(
            "guid", aliases=["GUID"], description="GUID"
        )
        self.assertIsNotNone(data_type_definition)

    def testIsComposite(self):
        """Tests the IsComposite function."""
        data_type_definition = data_types.UUIDDefinition(
            "guid", aliases=["GUID"], description="GUID"
        )

        result = data_type_definition.IsComposite()
        self.assertTrue(result)


class ElementSequenceDataTypeDefinitionTest(test_lib.BaseTestCase):
    """Element sequence data type definition tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        element_definition = data_types.IntegerDefinition("int32")
        data_type_definition = data_types.ElementSequenceDataTypeDefinition(
            "offsets", element_definition, description="offsets array"
        )
        self.assertIsNotNone(data_type_definition)

    def testGetByteSize(self):
        """Tests the GetByteSize function."""
        data_type_definition = data_types.ElementSequenceDataTypeDefinition(
            "offsets", None, description="offsets array"
        )

        byte_size = data_type_definition.GetByteSize()
        self.assertIsNone(byte_size)

        element_definition = data_types.IntegerDefinition("int32")
        element_definition.format = definitions.FORMAT_SIGNED
        element_definition.size = 4
        data_type_definition.element_data_type_definition = element_definition

        byte_size = data_type_definition.GetByteSize()
        self.assertIsNone(byte_size)

        data_type_definition.elements_data_size = 0
        data_type_definition.number_of_elements = 32
        byte_size = data_type_definition.GetByteSize()
        self.assertEqual(byte_size, 128)

        data_type_definition.elements_data_size = 128
        data_type_definition.number_of_elements = 0
        byte_size = data_type_definition.GetByteSize()
        self.assertEqual(byte_size, 128)

        data_type_definition.elements_data_size = 0
        data_type_definition.number_of_elements = 32
        element_definition.size = None
        byte_size = data_type_definition.GetByteSize()
        self.assertIsNone(byte_size)

        element_definition.size = 4
        data_type_definition.elements_data_size = 0
        data_type_definition.number_of_elements = None
        self.assertEqual(data_type_definition.GetByteSize(), 0)

        data_type_definition.elements_data_size = None
        data_type_definition.number_of_elements = 0
        self.assertEqual(data_type_definition.GetByteSize(), 0)


class SequenceDefinitionTest(test_lib.BaseTestCase):
    """Sequence data type definition tests."""


class StreamDefinitionTest(test_lib.BaseTestCase):
    """Stream data type definition tests."""


class StringDefinitionTest(test_lib.BaseTestCase):
    """String data type definition tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        element_definition = data_types.IntegerDefinition("wchar16")
        data_type_definition = data_types.StringDefinition(
            "utf16", element_definition, description="UTF-16 formatted string"
        )
        self.assertIsNotNone(data_type_definition)

    def testGetByteSize(self):
        """Tests the GetByteSize function."""
        data_type_definition = data_types.StringDefinition(
            "utf16", None, description="UTF-16 formatted string"
        )

        byte_size = data_type_definition.GetByteSize()
        self.assertIsNone(byte_size)

        element_definition = data_types.IntegerDefinition("wchar16")
        element_definition.format = definitions.FORMAT_SIGNED
        element_definition.size = 2
        data_type_definition.element_data_type_definition = element_definition

        byte_size = data_type_definition.GetByteSize()
        self.assertIsNone(byte_size)

        data_type_definition.number_of_elements = 32
        byte_size = data_type_definition.GetByteSize()
        self.assertEqual(byte_size, 64)

    def testIsComposite(self):
        """Tests the IsComposite function."""
        data_type_definition = data_types.StringDefinition(
            "utf16", None, description="UTF-16 formatted string"
        )

        result = data_type_definition.IsComposite()
        self.assertTrue(result)


class DataTypeDefinitionWithMembersTest(test_lib.BaseTestCase):
    """Data type definition with members tests."""

    def testAddMemberDefinition(self):
        """Tests the AddMemberDefinition function."""
        data_type_definition = data_types.DataTypeDefinitionWithMembers(
            "my_type_with_member",
            aliases=["MY_TYPE_WITH_MEMBERS"],
            description="my type with members",
        )

        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        member_definition = definitions_registry.GetDefinitionByName("int32")

        structure_member_definition = data_types.MemberDataTypeDefinition(
            "my_struct_member",
            member_definition,
            aliases=["MY_STRUCT_MEMBER"],
            data_type="int32",
            description="my structure member",
        )

        data_type_definition.AddMemberDefinition(structure_member_definition)

        with self.assertRaises(KeyError):
            data_type_definition.AddMemberDefinition(structure_member_definition)

    # TODO: add tests for AddSectionDefinition

    def testGetMemberDefinitionByName(self):
        """Tests the GetMemberDefinitionByName function."""
        data_type_definition = data_types.DataTypeDefinitionWithMembers(
            "my_type_with_member",
            aliases=["MY_TYPE_WITH_MEMBERS"],
            description="my type with members",
        )

        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        member_definition = definitions_registry.GetDefinitionByName("int32")

        structure_member_definition = data_types.MemberDataTypeDefinition(
            "my_struct_member",
            member_definition,
            aliases=["MY_STRUCT_MEMBER"],
            data_type="int32",
            description="my structure member",
        )

        data_type_definition.AddMemberDefinition(structure_member_definition)

        test_member_definition = data_type_definition.GetMemberDefinitionByName(
            "my_struct_member"
        )
        self.assertIsNotNone(test_member_definition)

        test_member_definition = data_type_definition.GetMemberDefinitionByName("bogus")
        self.assertIsNone(test_member_definition)


class MemberDataTypeDefinitionTest(test_lib.BaseTestCase):
    """Member data type definition tests."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests the __init__ function."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        member_definition = definitions_registry.GetDefinitionByName("int32")

        data_type_definition = data_types.MemberDataTypeDefinition(
            "my_struct_member",
            member_definition,
            aliases=["MY_STRUCT_MEMBER"],
            data_type="int32",
            description="my structure member",
        )
        self.assertIsNotNone(data_type_definition)

    def testGetByteSize(self):
        """Tests the GetByteSize function."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        member_definition = definitions_registry.GetDefinitionByName("int32")

        data_type_definition = data_types.MemberDataTypeDefinition(
            "my_struct_member",
            None,
            aliases=["MY_STRUCT_MEMBER"],
            data_type="int32",
            description="my structure member",
        )

        byte_size = data_type_definition.GetByteSize()
        self.assertIsNone(byte_size)

        data_type_definition.member_data_type_definition = member_definition
        byte_size = data_type_definition.GetByteSize()
        self.assertEqual(byte_size, 4)

        data_type_definition.condition = "bogus"
        byte_size = data_type_definition.GetByteSize()
        self.assertIsNone(byte_size)

    def testIsComposite(self):
        """Tests the IsComposite function."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        member_definition = definitions_registry.GetDefinitionByName("int32")

        data_type_definition = data_types.MemberDataTypeDefinition(
            "my_struct_member",
            None,
            aliases=["MY_STRUCT_MEMBER"],
            data_type="int32",
            description="my structure member",
        )

        result = data_type_definition.IsComposite()
        self.assertFalse(result)

        data_type_definition.member_data_type_definition = member_definition
        result = data_type_definition.IsComposite()
        self.assertFalse(result)

        data_type_definition.condition = "bogus"
        result = data_type_definition.IsComposite()
        self.assertTrue(result)


class MemberSectionDefinitionTest(test_lib.BaseTestCase):
    """Member section definition tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        section_definition = data_types.MemberSectionDefinition("my_struct_section")
        self.assertIsNotNone(section_definition)


class StructureDefinitionTest(test_lib.BaseTestCase):
    """Structure data type definition tests."""

    def testGetByteSize(self):
        """Tests the GetByteSize function."""
        data_type_definition = data_types.StructureDefinition(
            "my_struct_type",
            aliases=["MY_STRUCT_TYPE"],
            description="my structure type",
        )

        byte_size = data_type_definition.GetByteSize()
        self.assertIsNone(byte_size)

        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        member_definition = definitions_registry.GetDefinitionByName("int32")

        structure_member_definition = data_types.MemberDataTypeDefinition(
            "my_struct_member",
            member_definition,
            aliases=["MY_STRUCT_MEMBER"],
            data_type="int32",
            description="my structure member",
        )

        data_type_definition.AddMemberDefinition(structure_member_definition)

        byte_size = data_type_definition.GetByteSize()
        self.assertEqual(byte_size, 4)

        # Wrapped value-checked padding without condition preserves fixed size.
        padded_struct = data_types.StructureDefinition("padded_struct")
        uint16_def = data_types.IntegerDefinition("uint16")
        uint16_def.size = 2
        padded_struct.AddMemberDefinition(
            data_types.MemberDataTypeDefinition("size", uint16_def, data_type="uint16")
        )
        padded_struct.AddMemberDefinition(
            data_types.MemberDataTypeDefinition(
                "pad",
                data_types.PaddingDefinition("pad", alignment_size=4),
                values=[b"\x00\x00"],
            )
        )
        self.assertEqual(padded_struct.GetByteSize(), 4)

    def testIsComposite(self):
        """Tests the IsComposite function."""
        data_type_definition = data_types.StructureDefinition(
            "my_struct_type",
            aliases=["MY_STRUCT_TYPE"],
            description="my structure type",
        )

        result = data_type_definition.IsComposite()
        self.assertTrue(result)


class PaddingDefinitionTest(test_lib.BaseTestCase):
    """Padding data type definition tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        data_type_definition = data_types.PaddingDefinition(
            "padding", alignment_size=4, description="alignment_padding"
        )
        self.assertIsNotNone(data_type_definition)

    def testGetByteSize(self):
        """Tests the GetByteSize function."""
        data_type_definition = data_types.PaddingDefinition(
            "padding", alignment_size=4, description="alignment_padding"
        )

        byte_size = data_type_definition.GetByteSize()
        self.assertIsNone(byte_size)


class UnionDefinitionTest(test_lib.BaseTestCase):
    """Union data type definition tests."""

    def testGetByteSize(self):
        """Tests the GetByteSize function."""
        data_type_definition = data_types.UnionDefinition(
            "my_union_type", aliases=["MY_UNION_TYPE"], description="my union type"
        )

        byte_size = data_type_definition.GetByteSize()
        self.assertIsNone(byte_size)

        definitions_file = self._GetTestFilePath(["union.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)
        member_definition = definitions_registry.GetDefinitionByName("int32")

        union_member_definition = data_types.MemberDataTypeDefinition(
            "my_union_member",
            member_definition,
            aliases=["MY_UNION_MEMBER"],
            data_type="int32",
            description="my union member",
        )

        data_type_definition.AddMemberDefinition(union_member_definition)

        byte_size = data_type_definition.GetByteSize()
        self.assertEqual(byte_size, 4)

        data_type_definition = data_types.UnionDefinition(
            "my_union_type", aliases=["MY_UNION_TYPE"], description="my union type"
        )
        unsized_member_definition = data_types.MemberDataTypeDefinition(
            "my_unsized_member",
            None,
            data_type="int32",
            description="my unsized member",
        )
        data_type_definition.AddMemberDefinition(unsized_member_definition)

        byte_size = data_type_definition.GetByteSize()
        self.assertIsNone(byte_size)

    def testIsComposite(self):
        """Tests the IsComposite function."""
        data_type_definition = data_types.UnionDefinition(
            "my_union_type", aliases=["MY_UNION_TYPE"], description="my union type"
        )

        result = data_type_definition.IsComposite()
        self.assertTrue(result)


class SemanticDataTypeDefinitionTest(test_lib.BaseTestCase):
    """Semantic data type definition tests."""

    # pylint: disable=assignment-from-none

    def testGetByteSize(self):
        """Tests the GetByteSize function."""
        data_type_definition = data_types.SemanticDataTypeDefinition(
            "enum", description="enumeration"
        )

        byte_size = data_type_definition.GetByteSize()
        self.assertIsNone(byte_size)


class ConstantDefinitionTest(test_lib.BaseTestCase):
    """Constant data type definition tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        data_type_definition = data_types.ConstantDefinition(
            "const", description="constant"
        )
        self.assertIsNotNone(data_type_definition)


class EnumerationValueTest(test_lib.BaseTestCase):
    """Enumeration value tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        enumeration_value = data_types.EnumerationValue("enum_value", 5)
        self.assertIsNotNone(enumeration_value)


class EnumerationDefinitionTest(test_lib.BaseTestCase):
    """Enumeration data type definition tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        data_type_definition = data_types.EnumerationDefinition(
            "enum", description="enumeration"
        )
        self.assertIsNotNone(data_type_definition)

    def testAddValue(self):
        """Tests the AddValue function."""
        data_type_definition = data_types.EnumerationDefinition(
            "enum", description="enumeration"
        )

        data_type_definition.AddValue("enum_value", 5, aliases=["value5"])

        with self.assertRaises(KeyError):
            data_type_definition.AddValue("enum_value", 7, aliases=["value7"])

        with self.assertRaises(KeyError):
            data_type_definition.AddValue("myenum", 5, aliases=["value7"])

        with self.assertRaises(KeyError):
            data_type_definition.AddValue("myenum", 7, aliases=["value5"])


class LayoutDataTypeDefinitionTest(test_lib.BaseTestCase):
    """Layout data type definition tests."""

    # pylint: disable=assignment-from-none

    def testGetByteSize(self):
        """Tests the GetByteSize function."""
        data_type_definition = data_types.LayoutDataTypeDefinition(
            "format", description="data format"
        )

        byte_size = data_type_definition.GetByteSize()
        self.assertIsNone(byte_size)

    def testIsComposite(self):
        """Tests the IsComposite function."""
        data_type_definition = data_types.FormatDefinition(
            "format", description="data format"
        )

        result = data_type_definition.IsComposite()
        self.assertTrue(result)


class FormatDefinitionTest(test_lib.BaseTestCase):
    """Data format definition tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        data_type_definition = data_types.FormatDefinition(
            "format", description="data format"
        )
        self.assertIsNotNone(data_type_definition)
        self.assertEqual(data_type_definition.byte_order, definitions.BYTE_ORDER_NATIVE)


class StructureFamilyDefinitionTest(test_lib.BaseTestCase):
    """Structure family definition tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        base_definition = data_types.StructureDefinition(
            "base", description="my base structure type"
        )

        data_type_definition = data_types.StructureFamilyDefinition(
            "family", base_definition, description="structure family"
        )
        self.assertIsNotNone(data_type_definition)

    def testAddMemberDefinition(self):
        """Tests the AddMemberDefinition function."""
        base_definition = data_types.StructureDefinition(
            "base", description="my base structure type"
        )

        data_type_definition = data_types.StructureFamilyDefinition(
            "family", base_definition, description="structure family"
        )
        self.assertIsNotNone(data_type_definition)

        group_member_definition = data_types.StructureDefinition(
            "member", description="my member structure type"
        )

        data_type_definition.AddMemberDefinition(group_member_definition)

        with self.assertRaises(KeyError):
            data_type_definition.AddMemberDefinition(group_member_definition)

    def testSetBaseDefinition(self):
        """Tests the SetBaseDefinition function."""
        base_definition = data_types.StructureDefinition(
            "base", description="my base structure type"
        )
        data_type_definition = data_types.StructureFamilyDefinition(
            "family", None, description="structure family"
        )
        self.assertIsNone(data_type_definition.base)

        data_type_definition.SetBaseDefinition(base_definition)
        self.assertEqual(data_type_definition.base, base_definition)


class StructureGroupDefinitionTest(test_lib.BaseTestCase):
    """Structure group definition tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        base_definition = data_types.StructureDefinition(
            "base", description="my base structure type"
        )

        data_type_definition = data_types.StructureGroupDefinition(
            "group", base_definition, "identifier", None, description="structure group"
        )
        self.assertIsNotNone(data_type_definition)

    def testAddMemberDefinition(self):
        """Tests the AddMemberDefinition function."""
        base_definition = data_types.StructureDefinition(
            "base", description="my base structure type"
        )

        data_type_definition = data_types.StructureGroupDefinition(
            "group", base_definition, "identifier", None, description="structure group"
        )
        self.assertIsNotNone(data_type_definition)

        group_member_definition = data_types.StructureDefinition(
            "member", description="my member structure type"
        )

        data_type_definition.AddMemberDefinition(group_member_definition)

        with self.assertRaises(KeyError):
            data_type_definition.AddMemberDefinition(group_member_definition)


if __name__ == "__main__":
    unittest.main()
