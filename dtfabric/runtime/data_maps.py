"""Data type maps."""

from dtfabric import definitions
from dtfabric.runtime.primitive_maps import (
    BooleanMap,
    CharacterMap,
    ConstantMap,
    DataTypeMap,
    DataTypeMapContext,
    DataTypeMapFactory,
    EnumerationMap,
    FloatingPointMap,
    FormatMap,
    IntegerMap,
    LayoutDataTypeMap,
    PaddingMap,
    PrimitiveDataTypeMap,
    SemanticDataTypeMap,
    StorageDataTypeMap,
    UUIDMap,
)
from dtfabric.runtime.sequence_maps import (
    ElementSequenceDataTypeMap,
    SequenceMap,
    StreamMap,
    StringMap,
)
from dtfabric.runtime.structure_maps import (
    StructureGroupMap,
    StructureMap,
)

# pylint: disable=protected-access
DataTypeMapFactory._MAP_PER_DEFINITION = {
    definitions.TYPE_INDICATOR_BOOLEAN: BooleanMap,
    definitions.TYPE_INDICATOR_CHARACTER: CharacterMap,
    definitions.TYPE_INDICATOR_CONSTANT: ConstantMap,
    definitions.TYPE_INDICATOR_ENUMERATION: EnumerationMap,
    definitions.TYPE_INDICATOR_FLOATING_POINT: FloatingPointMap,
    definitions.TYPE_INDICATOR_FORMAT: FormatMap,
    definitions.TYPE_INDICATOR_INTEGER: IntegerMap,
    definitions.TYPE_INDICATOR_PADDING: PaddingMap,
    definitions.TYPE_INDICATOR_SEQUENCE: SequenceMap,
    definitions.TYPE_INDICATOR_STREAM: StreamMap,
    definitions.TYPE_INDICATOR_STRING: StringMap,
    definitions.TYPE_INDICATOR_STRUCTURE: StructureMap,
    definitions.TYPE_INDICATOR_STRUCTURE_GROUP: StructureGroupMap,
    definitions.TYPE_INDICATOR_UUID: UUIDMap,
}

__all__ = [
    "BooleanMap",
    "CharacterMap",
    "ConstantMap",
    "DataTypeMap",
    "DataTypeMapContext",
    "DataTypeMapFactory",
    "ElementSequenceDataTypeMap",
    "EnumerationMap",
    "FloatingPointMap",
    "FormatMap",
    "IntegerMap",
    "LayoutDataTypeMap",
    "PaddingMap",
    "PrimitiveDataTypeMap",
    "SemanticDataTypeMap",
    "SequenceMap",
    "StorageDataTypeMap",
    "StreamMap",
    "StringMap",
    "StructureGroupMap",
    "StructureMap",
    "UUIDMap",
]
