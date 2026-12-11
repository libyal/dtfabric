"""Byte stream operations."""

import abc
import operator
import struct
import sys

from dtfabric import errors


class ByteStreamOperation:
    """Byte stream operation."""

    # Note that redundant-returns-doc is broken for pylint 1.7.x for abstract
    # methods.
    # pylint: disable=redundant-returns-doc

    @abc.abstractmethod
    def ReadFrom(self, byte_stream):
        """Read values from a byte stream.

        Args:
          byte_stream (bytes): byte stream.

        Returns:
          tuple[object, ...]: values copies from the byte stream.
        """

    @abc.abstractmethod
    def WriteTo(self, values):
        """Writes values to a byte stream.

        Args:
          values (tuple[object, ...]): values to copy to the byte stream.

        Returns:
          bytes: byte stream.
        """


class IntegerOperation(ByteStreamOperation):
    """Byte stream operation for integers without a Python struct format."""

    def __init__(self, byte_size, byte_order, is_signed, number_of_values=1):
        """Initializes an integer byte stream operation.

        Args:
          byte_size (int): byte size of an integer.
          byte_order (str): byte order as used by Python struct.
          is_signed (bool): True if the integers are signed.
          number_of_values (Optional[int]): number of integers.
        """
        super().__init__()
        self._byte_size = byte_size
        self._byte_order = {"<": "little", ">": "big", "=": sys.byteorder}[byte_order]
        self._is_signed = is_signed
        self._number_of_values = number_of_values

    def ReadFrom(self, byte_stream):
        """Reads integers from a byte stream.

        Args:
          byte_stream (bytes): byte stream.

        Returns:
          tuple[int, ...]: integer values.

        Raises:
          OSError: if the byte stream cannot be read.
        """
        try:
            byte_stream = memoryview(byte_stream).cast("B")
            data_size = self._byte_size * self._number_of_values
            if len(byte_stream) < data_size:
                raise ValueError("Byte stream too small")
            return tuple(
                int.from_bytes(
                    byte_stream[offset : offset + self._byte_size],
                    self._byte_order,
                    signed=self._is_signed,
                )
                for offset in range(0, data_size, self._byte_size)
            )
        except (TypeError, ValueError) as exception:
            raise OSError(f"Unable to read byte stream with error: {exception!s}")

    def WriteTo(self, values):
        """Writes integers to a byte stream.

        Args:
          values (tuple[int, ...]): integer values.

        Returns:
          bytes: byte stream.

        Raises:
          OSError: if the byte stream cannot be written.
        """
        try:
            values = tuple(values)
            if len(values) != self._number_of_values:
                raise ValueError("Incorrect number of integer values")
            return b"".join(
                operator.index(value).to_bytes(
                    self._byte_size, self._byte_order, signed=self._is_signed
                )
                for value in values
            )
        except (TypeError, ValueError, OverflowError) as exception:
            raise OSError(f"Unable to write byte stream with error: {exception!s}")


class StructOperation(ByteStreamOperation):
    """Python struct-base byte stream operation."""

    def __init__(self, format_string):
        """Initializes a Python struct-base byte stream operation.

        Args:
          format_string (str): format string as used by Python struct.

        Raises:
          FormatError: if the struct operation cannot be determined from the data
              type definition.
        """
        try:
            struct_object = struct.Struct(format_string)
        except (TypeError, struct.error) as exception:
            raise errors.FormatError(
                f"Unable to create struct object from data type definition "
                f"with error: {exception!s}"
            )

        super().__init__()
        self._struct = struct_object
        self._struct_format_string = format_string

    def ReadFrom(self, byte_stream):
        """Read values from a byte stream.

        Args:
          byte_stream (bytes): byte stream.

        Returns:
          tuple[object, ...]: values copies from the byte stream.

        Raises:
          OSError: if byte stream cannot be read.
        """
        try:
            return self._struct.unpack_from(byte_stream)
        except (TypeError, struct.error) as exception:
            raise OSError(f"Unable to read byte stream with error: {exception!s}")

    def WriteTo(self, values):
        """Writes values to a byte stream.

        Args:
          values (tuple[object, ...]): values to copy to the byte stream.

        Returns:
          bytes: byte stream.

        Raises:
          OSError: if byte stream cannot be read.
        """
        try:
            return self._struct.pack(*values)
        except (TypeError, struct.error) as exception:
            raise OSError(f"Unable to write stream with error: {exception!s}")
