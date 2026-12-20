#!/usr/bin/env python3
"""Tests for the dtFabric helper objects."""

import unittest

from dtfabric.runtime import fabric

from tests import test_lib


class DataTypeFabricTest(test_lib.BaseTestCase):
    """Data type fabric tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        self._SkipIfPathNotExists(definitions_file)

        with open(definitions_file, "rb") as file_object:
            yaml_definition = file_object.read()

        factory = fabric.DataTypeFabric(yaml_definition=yaml_definition)
        self.assertIsNotNone(factory)

        factory = fabric.DataTypeFabric()
        self.assertIsNotNone(factory)

    def testGetDefinitionByName(self):
        """Tests the GetDefinitionByName function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        self._SkipIfPathNotExists(definitions_file)

        with open(definitions_file, "rb") as file_object:
            yaml_definition = file_object.read()

        factory = fabric.DataTypeFabric(yaml_definition=yaml_definition)

        data_type_definition = factory.GetDefinitionByName("int32")
        self.assertIsNotNone(data_type_definition)

        data_type_definition = factory.GetDefinitionByName("bogus")
        self.assertIsNone(data_type_definition)


if __name__ == "__main__":
    unittest.main()
