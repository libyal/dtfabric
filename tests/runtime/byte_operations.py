#!/usr/bin/env python3
"""Tests for the byte stream operations."""

import unittest

from dtfabric import errors
from dtfabric.runtime import byte_operations

from tests import test_lib


class IntegerOperationTest(test_lib.BaseTestCase):
    """Integer byte stream operation tests."""

    def testReadFrom(self):
        """Tests reading integer values from buffers."""
        operation = byte_operations.IntegerOperation(3, "<", False, number_of_values=2)
        byte_stream = b"\x12\x34\x56\x78\x9a\xbc\xff"
        self.assertEqual(operation.ReadFrom(byte_stream), (0x563412, 0xBC9A78))
        self.assertEqual(
            operation.ReadFrom(bytearray(byte_stream)), (0x563412, 0xBC9A78)
        )
        for byte_offset in (1, -6):
            with self.subTest(byte_offset=byte_offset):
                self.assertEqual(
                    operation.ReadFrom(byte_stream, byte_offset=byte_offset),
                    (0x785634, 0xFFBC9A),
                )
        for byte_offset in (2, -8):
            with self.subTest(byte_offset=byte_offset):
                with self.assertRaises(OSError):
                    operation.ReadFrom(byte_stream, byte_offset=byte_offset)
        for value in (None, b"\x00" * 5, [0] * 6, memoryview(byte_stream)[::2]):
            with self.subTest(value=value):
                with self.assertRaises(OSError):
                    operation.ReadFrom(value)

    def testWriteTo(self):
        """Tests writing integer values and rejecting invalid inputs."""
        operation = byte_operations.IntegerOperation(6, ">", True)
        self.assertEqual(operation.WriteTo((-42,)), b"\xff\xff\xff\xff\xff\xd6")
        for values in (None, 42, (), (42, 84), (1.5,), (1 << 47,)):
            with self.subTest(values=values):
                with self.assertRaises(OSError):
                    operation.WriteTo(values)


class StructOperationTest(test_lib.BaseTestCase):
    """Python struct-base byte stream operation tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        byte_stream_operation = byte_operations.StructOperation("b")
        self.assertIsNotNone(byte_stream_operation)

        with self.assertRaises(errors.FormatError):
            byte_operations.StructOperation(None)

        with self.assertRaises(errors.FormatError):
            byte_operations.StructOperation("z")

    def testReadFrom(self):
        """Tests the ReadFrom function."""
        byte_stream_operation = byte_operations.StructOperation("<i")

        value = byte_stream_operation.ReadFrom(b"\x12\x34\x56\x78")
        self.assertEqual(value, tuple([0x78563412]))

        value = byte_stream_operation.ReadFrom(
            b"\x00\x00\x12\x34\x56\x78", byte_offset=2
        )
        self.assertEqual(value, tuple([0x78563412]))

        with self.assertRaises(OSError):
            byte_stream_operation.ReadFrom(None)

        with self.assertRaises(OSError):
            byte_stream_operation.ReadFrom(b"\x12\x34\x56")

    def testWriteTo(self):
        """Tests the WriteTo function."""
        byte_stream_operation = byte_operations.StructOperation("<i")

        byte_stream = byte_stream_operation.WriteTo(tuple([0x78563412]))
        self.assertEqual(byte_stream, b"\x12\x34\x56\x78")

        with self.assertRaises(OSError):
            byte_stream_operation.WriteTo(None)

        with self.assertRaises(OSError):
            byte_stream_operation.WriteTo(0x78563412)

        with self.assertRaises(OSError):
            byte_stream_operation.WriteTo(tuple([0x9078563412]))


if __name__ == "__main__":
    unittest.main()
