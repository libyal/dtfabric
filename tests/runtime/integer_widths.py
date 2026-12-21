"""Tests for 24-bit and 48-bit integer data types."""

import io
import sys
import unittest

from dtfabric import data_types
from dtfabric import definitions
from dtfabric import errors
from dtfabric import reader
from dtfabric import registry
from dtfabric.runtime import data_maps


class IntegerWidthsTest(unittest.TestCase):
    """Tests integer widths in primitive and composite maps."""

    def _CreateDefinition(self, size, byte_order, signed):
        """Creates an integer definition for testing."""
        definition = data_types.IntegerDefinition("number")
        definition.size = size
        definition.byte_order = byte_order
        if not signed:
            definition.format = definitions.FORMAT_UNSIGNED
        return definition

    def testReadDefinitions(self):
        """Tests loading supported integer widths from YAML."""
        for size in (1, 2, 3, 4, 6, 8):
            for signed in (False, True):
                with self.subTest(size=size, signed=signed):
                    value_format = "signed" if signed else "unsigned"
                    yaml_data = (
                        "name: number\ntype: integer\nattributes:\n"
                        f"  size: {size:d}\n  format: {value_format:s}\n"
                    )
                    definitions_registry = registry.DataTypeDefinitionsRegistry()
                    definitions_reader = reader.YAMLDataTypeDefinitionsFileReader()
                    definitions_reader.ReadFileObject(
                        definitions_registry, io.StringIO(yaml_data)
                    )
                    definition = definitions_registry.GetDefinitionByName("number")
                    self.assertEqual(definition.GetByteSize(), size)
                    self.assertEqual(definition.format, value_format)

    def testPrimitiveRoundTrip(self):
        """Tests values, byte order, offsets, and context sizes."""
        for size in (3, 6):
            for byte_order, python_order in (
                (definitions.BYTE_ORDER_LITTLE_ENDIAN, "little"),
                (definitions.BYTE_ORDER_BIG_ENDIAN, "big"),
                (definitions.BYTE_ORDER_NATIVE, sys.byteorder),
            ):
                for signed in (False, True):
                    definition = self._CreateDefinition(size, byte_order, signed)
                    data_type_map = data_maps.IntegerMap(definition)
                    maximum = (1 << (size * 8 - int(signed))) - 1
                    minimum = -(1 << (size * 8 - 1)) if signed else 0
                    for value in (minimum, 0, 42, maximum):
                        with self.subTest(
                            size=size, order=byte_order, signed=signed, value=value
                        ):
                            expected = value.to_bytes(size, python_order, signed=signed)
                            self.assertEqual(
                                data_type_map.FoldByteStream(value), expected
                            )
                            context = data_maps.DataTypeMapContext()
                            actual = data_type_map.MapByteStream(
                                b"\x00" + expected + b"\xff",
                                byte_offset=1,
                                context=context,
                            )
                            self.assertEqual(actual, value)
                            self.assertEqual(context.byte_size, size)
                            self.assertEqual(context.requested_size, size)

    def testInvalidValues(self):
        """Tests range and type errors and incomplete byte streams."""
        for size in (3, 6):
            for signed in (False, True):
                with self.subTest(size=size, signed=signed):
                    definition = self._CreateDefinition(
                        size, definitions.BYTE_ORDER_LITTLE_ENDIAN, signed
                    )
                    data_type_map = data_maps.IntegerMap(definition)
                    maximum = (1 << (size * 8 - int(signed))) - 1
                    minimum = -(1 << (size * 8 - 1)) if signed else 0
                    for value in (minimum - 1, maximum + 1, 1.5, "42", None):
                        with self.assertRaises(errors.FoldingError):
                            data_type_map.FoldByteStream(value)
                    with self.assertRaises(errors.ByteStreamTooSmallError):
                        data_type_map.MapByteStream(b"\x00" * (size - 1))
                    with self.assertRaises(errors.MappingError):
                        data_type_map.MapByteStream(None)

    def testFixedSequenceRoundTrip(self):
        """Tests fixed sequences specified by count or data size."""
        for size in (3, 6):
            for signed in (False, True):
                for use_data_size in (False, True):
                    with self.subTest(
                        size=size, signed=signed, data_size=use_data_size
                    ):
                        definition = self._CreateDefinition(
                            size, definitions.BYTE_ORDER_BIG_ENDIAN, signed
                        )
                        sequence = data_types.SequenceDefinition("numbers", definition)
                        if use_data_size:
                            sequence.elements_data_size = 2 * size
                        else:
                            sequence.number_of_elements = 2
                        data_type_map = data_maps.SequenceMap(sequence)
                        values = (-42, 42) if signed else (42, 84)
                        expected = b"".join(
                            value.to_bytes(size, "big", signed=signed)
                            for value in values
                        )
                        self.assertEqual(data_type_map.FoldByteStream(values), expected)
                        context = data_maps.DataTypeMapContext()
                        self.assertEqual(
                            data_type_map.MapByteStream(
                                b"\x00" + expected + b"\xff",
                                byte_offset=1,
                                context=context,
                            ),
                            values,
                        )
                        self.assertEqual(context.byte_size, 2 * size)
                        self.assertEqual(context.requested_size, 2 * size)
                        with self.assertRaises(errors.FoldingError):
                            data_type_map.FoldByteStream(values[:1])
                        with self.assertRaises(errors.ByteStreamTooSmallError):
                            data_type_map.MapByteStream(expected[:-1])

    def testStructureRoundTrip(self):
        """Tests mixed-width structure members and inherited byte order."""
        for byte_order, python_order in (
            (definitions.BYTE_ORDER_LITTLE_ENDIAN, "little"),
            (definitions.BYTE_ORDER_BIG_ENDIAN, "big"),
        ):
            with self.subTest(order=byte_order):
                structure = data_types.StructureDefinition("record")
                structure.byte_order = byte_order
                expected = []
                for size in (1, 3, 6, 2):
                    definition = self._CreateDefinition(
                        size, definitions.BYTE_ORDER_NATIVE, True
                    )
                    definition.name = f"value{size:d}"
                    structure.AddMemberDefinition(definition)
                    expected.append((-42).to_bytes(size, python_order, signed=True))
                data_type_map = data_maps.StructureMap(structure)
                values = data_type_map.CreateStructureValues(-42, -42, -42, -42)
                byte_stream = b"".join(expected)
                self.assertEqual(data_type_map.FoldByteStream(values), byte_stream)
                actual = data_type_map.MapByteStream(byte_stream)
                for size in (1, 3, 6, 2):
                    self.assertEqual(getattr(actual, f"value{size:d}"), -42)

    def testEmptySequenceMap(self):
        """Tests reading and writing empty integer sequences."""
        for size in (3, 6):
            with self.subTest(size=size):
                definition = self._CreateDefinition(
                    size, definitions.BYTE_ORDER_LITTLE_ENDIAN, True
                )
                sequence = data_types.SequenceDefinition("numbers", definition)
                sequence.number_of_elements = 0
                data_type_map = data_maps.SequenceMap(sequence)
                self.assertEqual(data_type_map.MapByteStream(b""), ())
                self.assertEqual(data_type_map.FoldByteStream(()), b"")

    def testDynamicSequenceMap(self):
        """Tests reading integers through the composite sequence path."""
        for size in (3, 6):
            with self.subTest(size=size):
                definition = self._CreateDefinition(
                    size, definitions.BYTE_ORDER_LITTLE_ENDIAN, True
                )
                sequence = data_types.SequenceDefinition("numbers", definition)
                sequence.number_of_elements_expression = "count"
                data_type_map = data_maps.SequenceMap(sequence)
                context = data_maps.DataTypeMapContext(values={"count": 2})
                byte_stream = (-42).to_bytes(size, "little", signed=True)
                byte_stream += (42).to_bytes(size, "little", signed=True)
                self.assertEqual(
                    data_type_map.MapByteStream(byte_stream, context=context), (-42, 42)
                )


if __name__ == "__main__":
    unittest.main()
