# Python
from __future__ import annotations

from typing import Any, ClassVar, Dict, Iterable, List, Mapping, Optional, Protocol, runtime_checkable

from pydantic import BaseModel, Field

# Assuming these are your Input API models
# If your import path differs, adjust accordingly.
from py_tana.models.nodes import FieldInstance, Node
# ... existing code ...
from py_tana.models.nodes import (
    TextValue,
    NumberValue,
    CheckboxValue,
    UrlValue,
    EmailValue,
    PhoneValue,
    CurrencyValue,
    DateValue,
    NodeRefValue,
    OptionsValue,
    OptionsFromSupertagValue,
)

@runtime_checkable
class FieldDescriptorProtocol(Protocol):
    """
    Minimal protocol expected from your field descriptor classes, e.g. TextField, DateField, FloatField, etc.

    Required:
      - attribute_id: str
      - to_field_instance(value: Any) -> FieldInstance   (preferred)
        If not provided, SuperTag falls back to a generic FieldInstance(field=attribute_id, value=value).
    """
    attribute_id: str

    def to_field_instance(self, value: Any) -> FieldInstance:
        ...

# ---------------------------
# Field descriptor classes
# ---------------------------

class _BaseField:
    """
    Base descriptor: subclass and implement to_field_instance for specific data types.
    """
    attribute_id: str

    def __init__(self, attribute_id: str):
        self.attribute_id = attribute_id
        self._name = None

    def __set_name__(self, owner, name):
        self._name = name

    def __get__(self, instance, owner):
        if instance is None:
            return self
        return instance.__dict__.get(self._name)

    def __set__(self, instance, value):
        instance.__dict__[self._name] = value

    def to_field_instance(self, value: Any) -> FieldInstance:  # pragma: no cover
        raise NotImplementedError

    def to_field_node(self, value: Any) -> dict:  # pragma: no cover
        raise NotImplementedError

    # --- NEW: field-node serialization helpers for "type: 'field'" shape ---
    def _wrap_field_node(self, children: List[dict]) -> dict:
        return {
            "type": "field",
            "attributeId": self.attribute_id,
            "children": children,
        }
    
    

# Text ------------------------------------------------------------

class TextField(_BaseField):
    def to_field_instance(self, value: Any) -> FieldInstance:
        return FieldInstance(field=self.attribute_id, variant=TextValue(value=str(value)))

    # NEW
    def to_field_node(self, value: Any) -> dict:
        # Represent text as a typed child. Using dataType:'text' keeps it explicit.
        return self._wrap_field_node([
            {"name": str(value)}
        ])

# Numeric ---------------------------------------------------------

class FloatField(_BaseField):
    def to_field_instance(self, value: Any) -> FieldInstance:
        # Accept int/float/str that can be coerced
        if isinstance(value, (int, float)):
            num = float(value)
        else:
            num = float(str(value))
        return FieldInstance(field=self.attribute_id, variant=NumberValue(value=num))

    # NEW
    def to_field_node(self, value: Any) -> dict:
        if isinstance(value, (int, float)):
            num = float(value)
        else:
            num = float(str(value))
        return self._wrap_field_node([
            {"dataType": "number", "value": num}
        ])

class IntField(_BaseField):
    def to_field_instance(self, value: Any) -> FieldInstance:
        # Accept int/float/str that can be coerced
        if isinstance(value, (int, float)):
            num = int(value)
        else:
            num = int(str(value))
        return FieldInstance(field=self.attribute_id, variant=NumberValue(value=num))

    # NEW
    def to_field_node(self, value: Any) -> dict:
        if isinstance(value, (int, float)):
            num = int(value)
        else:
            num = int(str(value))
        return self._wrap_field_node([
            {"dataType": "number", "value": num}
        ])

# Boolean ---------------------------------------------------------

class CheckboxField(_BaseField):
    def to_field_instance(self, value: Any) -> FieldInstance:
        return FieldInstance(field=self.attribute_id, variant=CheckboxValue(value=bool(value)))

    # NEW
    def to_field_node(self, value: Any) -> dict:
        return self._wrap_field_node([
            {"dataType": "boolean", "value": bool(value)}
        ])

# URL -------------------------------------------------------------

class UrlField(_BaseField):
    def to_field_instance(self, value: Any) -> FieldInstance:
        return FieldInstance(field=self.attribute_id, variant=UrlValue(value=str(value)))

    # NEW
    def to_field_node(self, value: Any) -> dict:
        return self._wrap_field_node([
            {"dataType": "url", "name": str(value)}
        ])

# Email -----------------------------------------------------------

class EmailField(_BaseField):
    def to_field_instance(self, value: Any) -> FieldInstance:
        return FieldInstance(field=self.attribute_id, variant=EmailValue(value=str(value)))

    # NEW
    def to_field_node(self, value: Any) -> dict:
        return self._wrap_field_node([
            {"name": str(value)}
        ])

# Date ------------------------------------------------------------

class DateField(_BaseField):
    """
    Accepts datetime.date, datetime.datetime, or ISO-8601 string.
    """
    def to_field_instance(self, value: Any) -> FieldInstance:
        return FieldInstance(field=self.attribute_id, variant=DateValue(value=value))

    # NEW
    def to_field_node(self, value: Any) -> dict:
        # Use ISO date string in "name" to match your TS example
        return self._wrap_field_node([
            {"dataType": "date", "name": str(value)}
        ])

# Node reference --------------------------------------------------

class NodeRefField(_BaseField):
    """
    Reference field for linking to other nodes.

    Accepts:
      - single nodeID (str)
      - list/tuple of nodeIDs (str)
    """
    def to_field_instance(self, value: Any) -> FieldInstance:
        if isinstance(value, (list, tuple)):
            node_ids = [str(v) for v in value]
            return FieldInstance(field=self.attribute_id, variant=NodeRefValue(node_ids=node_ids))
        return FieldInstance(field=self.attribute_id, variant=NodeRefValue(node_id=str(value)))

    # NEW
    def to_field_node(self, value: Any) -> dict:
        if isinstance(value, (list, tuple)):
            children = [{"dataType": "reference", "id": self._get_node_id(v)} for v in value]
        else:
            children = [{"dataType": "reference", "id": self._get_node_id(value)}]
        return self._wrap_field_node(children)

    @staticmethod
    def _get_node_id(value: Any) -> str:
        if isinstance(value, Node):
            return value.node_id
        elif isinstance(value, str):
            return value
        else:
            raise ValueError(f"Invalid node reference value: {value}")
