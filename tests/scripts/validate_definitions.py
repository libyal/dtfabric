#!/usr/bin/env python3
"""Tests for the validate_definitions script."""

import contextlib
import io
import os
import sys
import tempfile
import unittest

from dtfabric.scripts import validate_definitions

from tests import test_lib


class DefinitionsValidatorTest(test_lib.BaseTestCase):
    """dtFabric definitions validator tests."""

    def testCheckDirectory(self):
        """Tests the CheckDirectory function."""
        validator = validate_definitions.DefinitionsValidator()

        definitions_path = self._GetTestFilePath(["definitions"])
        self._SkipIfPathNotExists(definitions_path)

        with contextlib.redirect_stdout(io.StringIO()):
            result = validator.CheckDirectory(definitions_path)
        self.assertTrue(result)

        with tempfile.TemporaryDirectory() as temp_dir:
            valid_file = os.path.join(temp_dir, "valid.yaml")
            with open(valid_file, "w", encoding="utf-8") as file_object:
                file_object.write("name: uint8\ntype: integer\n")

            with contextlib.redirect_stdout(io.StringIO()):
                result = validator.CheckDirectory(temp_dir, extension=None)
            self.assertTrue(result)

            # Subdirectories matching *.yaml should be skipped cleanly.
            os.mkdir(os.path.join(temp_dir, "subdir.yaml"))
            with contextlib.redirect_stdout(io.StringIO()):
                result = validator.CheckDirectory(temp_dir)
            self.assertTrue(result)

            invalid_file = os.path.join(temp_dir, "invalid.yaml")
            with open(invalid_file, "w", encoding="utf-8") as file_object:
                file_object.write("name: bad\ntype: bogus\n")

            with (
                contextlib.redirect_stdout(io.StringIO()),
                self.assertLogs(level="WARNING"),
            ):
                result = validator.CheckDirectory(temp_dir)
            self.assertFalse(result)

    def testCheckFile(self):
        """Tests the CheckFile function."""
        validator = validate_definitions.DefinitionsValidator()

        definitions_file = self._GetTestFilePath(["integer.yaml"])
        self._SkipIfPathNotExists(definitions_file)

        with contextlib.redirect_stdout(io.StringIO()):
            result = validator.CheckFile(definitions_file)
        self.assertTrue(result)

        with tempfile.TemporaryDirectory() as temp_dir:
            duplicate_file = os.path.join(temp_dir, "duplicate.yaml")
            with open(duplicate_file, "w", encoding="utf-8") as file_object:
                file_object.write(
                    "name: uint8\ntype: integer\n---\nname: uint8\ntype: integer\n"
                )

            with (
                contextlib.redirect_stdout(io.StringIO()),
                self.assertLogs(level="WARNING"),
            ):
                result = validator.CheckFile(duplicate_file)
            self.assertFalse(result)

            format_error_file = os.path.join(temp_dir, "format_error.yaml")
            with open(format_error_file, "w", encoding="utf-8") as file_object:
                file_object.write("name: bad\ntype: bogus\n")

            with (
                contextlib.redirect_stdout(io.StringIO()),
                self.assertLogs(level="WARNING"),
            ):
                result = validator.CheckFile(format_error_file)
            self.assertFalse(result)

            # Non-UTF-8 files should log a warning and return False.
            binary_file = os.path.join(temp_dir, "binary.yaml")
            with open(binary_file, "wb") as file_object:
                file_object.write(b"\xff\xfe\x00\x01")

            with (
                contextlib.redirect_stdout(io.StringIO()),
                self.assertLogs(level="WARNING"),
            ):
                result = validator.CheckFile(binary_file)
            self.assertFalse(result)

            # Passing a directory to CheckFile should log a warning and return False.
            with (
                contextlib.redirect_stdout(io.StringIO()),
                self.assertLogs(level="WARNING"),
            ):
                result = validator.CheckFile(temp_dir)
            self.assertFalse(result)


class ValidateDefinitionsScriptTest(test_lib.BaseTestCase):
    """Tests for the validate_definitions script Main function."""

    def testMain(self):
        """Tests the Main function."""
        definitions_file = self._GetTestFilePath(["integer.yaml"])
        self._SkipIfPathNotExists(definitions_file)

        definitions_path = self._GetTestFilePath(["definitions"])
        self._SkipIfPathNotExists(definitions_path)

        original_argv = sys.argv
        try:
            sys.argv = ["validate_definitions"]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(validate_definitions.Main(), 1)

            sys.argv = ["validate_definitions", "/nonexistent/path"]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(validate_definitions.Main(), 1)

            sys.argv = ["validate_definitions", definitions_file]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(validate_definitions.Main(), 0)

            sys.argv = ["validate_definitions", definitions_path]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(validate_definitions.Main(), 0)

            with tempfile.TemporaryDirectory() as temp_dir:
                invalid_file = os.path.join(temp_dir, "invalid.yaml")
                with open(invalid_file, "w", encoding="utf-8") as file_object:
                    file_object.write("name: bad\ntype: bogus\n")

                sys.argv = ["validate_definitions", invalid_file]
                with (
                    contextlib.redirect_stdout(io.StringIO()),
                    self.assertLogs(level="WARNING"),
                ):
                    self.assertEqual(validate_definitions.Main(), 1)
        finally:
            sys.argv = original_argv


if __name__ == "__main__":
    unittest.main()
