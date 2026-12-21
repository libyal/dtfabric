"""The error objects."""


class Error(Exception):
    """The error interface."""


class ByteStreamTooSmallError(Error):
    """Error that is raised when the byte stream is too small."""


class DefinitionReaderError(Error):
    """Error that is raised by the definition reader.

    Attributes:
      message (str): error message.
      name (str): name of the definition.
    """

    def __init__(self, name, message):
        """Initializes an error.

        Args:
          name (str): name of the definition.
          message (str): error message.
        """
        error_name = name or "<NAMELESS>"
        super().__init__(f"{error_name:s}: {message:s}")
        self.message = message
        self.name = name


class FoldingError(Error):
    """Error that is raised when the definition cannot be folded."""


class FormatError(Error):
    """Error that is raised when the definition format is incorrect."""


class MappingError(Error):
    """Error that is raised when the definition cannot be mapped."""
