"""Run-time objects."""

import dataclasses
import keyword
import sys

from dtfabric import data_types
from dtfabric import definitions


class StructureValuesClassFactory:
    """Structure values class factory."""

    _PYTHON_NATIVE_TYPES = {
        definitions.TYPE_INDICATOR_BOOLEAN: "bool",
        definitions.TYPE_INDICATOR_CHARACTER: "str",
        definitions.TYPE_INDICATOR_FLOATING_POINT: "float",
        definitions.TYPE_INDICATOR_INTEGER: "int",
        definitions.TYPE_INDICATOR_STREAM: "bytes",
        definitions.TYPE_INDICATOR_STRING: "str",
        definitions.TYPE_INDICATOR_UUID: "uuid.UUID",
    }

    @classmethod
    def _CreateClassDocstring(cls, data_type_definition):
        """Creates the class docstring.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.

        Returns:
          str: class docstring.
        """
        type_name = data_type_definition.name

        type_description = data_type_definition.description or type_name
        while type_description.endswith("."):
            type_description = type_description[:-1]

        class_attributes_description = []

        for member_definition in data_type_definition.members:
            attribute_name = member_definition.name

            description = member_definition.description or attribute_name
            while description.endswith("."):
                description = description[:-1]

            member_data_type = (
                getattr(member_definition, "member_data_type", None) or ""
            )
            if isinstance(member_definition, data_types.MemberDataTypeDefinition):
                member_definition = member_definition.member_data_type_definition

            member_type_indicator = member_definition.TYPE_INDICATOR
            if member_type_indicator == definitions.TYPE_INDICATOR_SEQUENCE:
                element_type_indicator = member_definition.element_data_type or ""
                member_type_indicator = f"tuple[{element_type_indicator:s}]"
            else:
                member_type_indicator = cls._PYTHON_NATIVE_TYPES.get(
                    member_type_indicator, member_data_type
                )

            description = (
                f"  {attribute_name:s} ({member_type_indicator:s}): {description:s}."
            )
            class_attributes_description.append(description)

        attributes_block = "\n".join(sorted(class_attributes_description))
        return f"{type_description:s}.\n\nAttributes:\n{attributes_block:s}\n"

    @classmethod
    def _ValidateDataTypeDefinition(cls, data_type_definition):
        """Validates the data type definition.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.

        Raises:
          ValueError: if the data type definition is not considered valid.
        """
        if (
            not isinstance(data_type_definition.name, str)
            or not data_type_definition.name.isidentifier()
        ):
            raise ValueError(
                f"Data type definition name: {data_type_definition.name!s} not "
                f"a valid identifier"
            )

        if keyword.iskeyword(data_type_definition.name):
            raise ValueError(
                f"Data type definition name: {data_type_definition.name!s} matches "
                f"keyword"
            )

        members = getattr(data_type_definition, "members", None)
        if not members:
            raise ValueError(
                f"Data type definition name: {data_type_definition.name!s} missing "
                f"members"
            )

        defined_attribute_names = set()

        for member_definition in members:
            attribute_name = member_definition.name

            if not isinstance(attribute_name, str) or not attribute_name.isidentifier():
                raise ValueError(
                    f"Attribute name: {attribute_name!s} not a valid identifier"
                )

            if attribute_name.startswith("_"):
                raise ValueError(
                    f"Attribute name: {attribute_name!s} starts with underscore"
                )

            if keyword.iskeyword(attribute_name):
                raise ValueError(f"Attribute name: {attribute_name!s} matches keyword")

            if attribute_name in defined_attribute_names:
                raise ValueError(f"Attribute name: {attribute_name!s} already defined")

            defined_attribute_names.add(attribute_name)

    @classmethod
    def CreateClass(cls, data_type_definition):
        """Creates a new structure values class.

        Args:
          data_type_definition (DataTypeDefinition): data type definition.

        Returns:
          class: structure values class.
        """
        cls._ValidateDataTypeDefinition(data_type_definition)

        fields = [
            (member_definition.name, object, None)
            for member_definition in data_type_definition.members
        ]
        if sys.version_info >= (3, 12):
            structure_values_class = dataclasses.make_dataclass(
                data_type_definition.name,
                fields,
                eq=False,
                repr=False,
                module=data_type_definition.name,
            )
        else:
            structure_values_class = dataclasses.make_dataclass(
                data_type_definition.name,
                fields,
                eq=False,
                repr=False,
            )
            structure_values_class.__module__ = data_type_definition.name
        structure_values_class.__doc__ = cls._CreateClassDocstring(data_type_definition)
        return structure_values_class
