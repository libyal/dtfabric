"""The data type definitions registry."""


class DataTypeDefinitionsRegistry:
    """Data type definitions registry."""

    def __init__(self):
        """Initializes a data type definitions registry."""
        super().__init__()
        self._aliases = {}
        self._definitions = {}

    def DeregisterDefinition(self, data_type_definition):
        """Deregisters a data type definition.

        The data type definitions are identified based on their lower case name.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.

        Raises:
          KeyError: if a data type definition is not set for the corresponding
              name.
        """
        name = data_type_definition.name.lower()
        if name not in self._definitions:
            raise KeyError(
                f"Definition not set for name: {data_type_definition.name:s}."
            )

        del self._definitions[name]

        for alias in data_type_definition.aliases:
            alias_lower = alias.lower()
            if self._aliases.get(alias_lower) == name:
                del self._aliases[alias_lower]

    def GetDefinitionByName(self, name):
        """Retrieves a specific data type definition by name.

        Args:
          name (str): name of the data type definition.

        Returns:
          DataTypeDefinition: data type definition or None if not available.
        """
        lookup_name = name.lower()
        definition = self._definitions.get(lookup_name)
        if definition is None:
            alias_name = self._aliases.get(lookup_name)
            if alias_name is not None:
                definition = self._definitions.get(alias_name)

        return definition

    def GetDefinitions(self):
        """Retrieves the data type definitions.

        Returns:
          list[DataTypeDefinition]: data type definitions.
        """
        return list(self._definitions.values())

    def RegisterDefinition(self, data_type_definition):
        """Registers a data type definition.

        The data type definitions are identified based on their lower case name.

        Args:
          data_type_definition (DataTypeDefinition): data type definitions.

        Raises:
          KeyError: if data type definition is already set for the corresponding
              name.
        """
        name_lower = data_type_definition.name.lower()
        if name_lower in self._definitions:
            raise KeyError(
                f"Definition already set for name: {data_type_definition.name:s}."
            )

        if name_lower in self._aliases:
            raise KeyError(
                f"Alias already set for name: {data_type_definition.name:s}."
            )

        for alias in data_type_definition.aliases:
            alias_lower = alias.lower()
            if alias_lower in self._definitions and alias_lower != name_lower:
                raise KeyError(f"Definition already set for alias: {alias:s}.")
            if (
                alias_lower in self._aliases
                and self._aliases[alias_lower] != name_lower
            ):
                raise KeyError(f"Alias already set for name: {alias:s}.")

        self._definitions[name_lower] = data_type_definition

        for alias in data_type_definition.aliases:
            alias_lower = alias.lower()
            if alias_lower != name_lower:
                self._aliases[alias_lower] = name_lower
