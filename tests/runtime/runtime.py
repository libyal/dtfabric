#!/usr/bin/env python3
"""Tests for the run-time object."""

import sys
import types
import unittest
from unittest import mock

from dtfabric import data_types
from dtfabric.runtime import runtime

from tests import test_lib


class StructureValuesClassFactoryTest(test_lib.BaseTestCase):
    """Structure values class factory tests."""

    # pylint: disable=protected-access

    def testCreateClassDocstring(self):
        """Tests the _CreateClassDocstring function."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("point3d")

        class_docstring = runtime.StructureValuesClassFactory._CreateClassDocstring(
            data_type_definition
        )
        self.assertIsNotNone(class_docstring)

        structure_definition = data_types.StructureDefinition(
            "test_struct", description="test structure."
        )
        member_definition = data_types.MemberDataTypeDefinition(
            "member",
            definitions_registry.GetDefinitionByName("int32"),
            data_type="int32",
            description="test member.",
        )
        structure_definition.AddMemberDefinition(member_definition)

        class_docstring = runtime.StructureValuesClassFactory._CreateClassDocstring(
            structure_definition
        )
        self.assertIn("member (int): test member.", class_docstring)

        # Wrapped padding member with member_data_type=None must not fail.
        padded_structure = data_types.StructureDefinition("padded_struct")
        padded_structure.AddMemberDefinition(
            data_types.MemberDataTypeDefinition(
                "pad",
                data_types.PaddingDefinition("pad", alignment_size=4),
                values=[b"\x00\x00"],
            )
        )
        padded_docstring = runtime.StructureValuesClassFactory._CreateClassDocstring(
            padded_structure
        )
        self.assertIn("pad (): pad.", padded_docstring)

    def testValidateDataTypeDefinition(self):
        """Tests the _ValidateDataTypeDefinition function."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("point3d")

        runtime.StructureValuesClassFactory._ValidateDataTypeDefinition(
            data_type_definition
        )

        invalid_name_definition = data_types.StructureDefinition("0invalid")
        with self.assertRaises(ValueError):
            runtime.StructureValuesClassFactory._ValidateDataTypeDefinition(
                invalid_name_definition
            )

        keyword_name_definition = data_types.StructureDefinition("class")
        with self.assertRaises(ValueError):
            runtime.StructureValuesClassFactory._ValidateDataTypeDefinition(
                keyword_name_definition
            )

        empty_definition = data_types.StructureDefinition("empty_struct")
        with self.assertRaises(ValueError):
            runtime.StructureValuesClassFactory._ValidateDataTypeDefinition(
                empty_definition
            )

        int32_definition = definitions_registry.GetDefinitionByName("int32")

        for invalid_member_name in ("0invalid", "_private", "class"):
            struct_definition = data_types.StructureDefinition("test_struct")
            member_definition = data_types.MemberDataTypeDefinition(
                invalid_member_name, int32_definition, data_type="int32"
            )
            struct_definition.AddMemberDefinition(member_definition)
            with self.assertRaises(ValueError):
                runtime.StructureValuesClassFactory._ValidateDataTypeDefinition(
                    struct_definition
                )

        member_definition = data_types.MemberDataTypeDefinition(
            "duplicate", int32_definition, data_type="int32"
        )
        duplicate_definition = types.SimpleNamespace(
            name="test_struct", members=[member_definition, member_definition]
        )
        with self.assertRaises(ValueError):
            runtime.StructureValuesClassFactory._ValidateDataTypeDefinition(
                duplicate_definition
            )

    def testCreateClass(self):
        """Tests the CreateClass function."""
        definitions_file = self._GetTestFilePath(["structure.yaml"])
        definitions_registry = self._CreateDefinitionRegistryFromFile(definitions_file)

        data_type_definition = definitions_registry.GetDefinitionByName("point3d")

        structure_values_class = runtime.StructureValuesClassFactory.CreateClass(
            data_type_definition
        )
        self.assertIsNotNone(structure_values_class)
        self.assertEqual(structure_values_class.__module__, "point3d")

        # Verify Python 3.10/3.11 fallback path sets __module__ without module=.
        with mock.patch.object(sys, "version_info", (3, 11, 0)):
            fallback_class = runtime.StructureValuesClassFactory.CreateClass(
                data_type_definition
            )
        self.assertEqual(fallback_class.__module__, "point3d")

        # Ensure descriptions with triple quotes or backslashes cannot inject code
        # or cause syntax errors.
        tricky_definition = data_types.StructureDefinition(
            "tricky_struct",
            description='"""; raise RuntimeError("injected"); """\\',
        )
        member_definition = data_types.MemberDataTypeDefinition(
            "value",
            definitions_registry.GetDefinitionByName("int32"),
            data_type="int32",
            description='member """ description \\',
        )
        tricky_definition.AddMemberDefinition(member_definition)

        tricky_class = runtime.StructureValuesClassFactory.CreateClass(
            tricky_definition
        )
        instance = tricky_class(value=42)
        self.assertEqual(instance.value, 42)
        self.assertIn('"""', tricky_class.__doc__)


if __name__ == "__main__":
    unittest.main()
