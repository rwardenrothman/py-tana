# Python
from __future__ import annotations

from typing import Any, ClassVar, Dict, Iterable, List, Mapping, Optional

from pydantic import BaseModel, Field

from py_tana.models.fields import FieldDescriptorProtocol, _BaseField
# Assuming these are your Input API models
# If your import path differs, adjust accordingly.
from py_tana.models.nodes import FieldInstance, Node


class SuperTag(BaseModel):
    """
    Base class for defining Tana supertags as Python objects.

    Usage:

        class SimpleTag(SuperTag):
            supertag_id: str = "SUPERTAG_NODE_ID"

            name: str = TextField(attribute_id="FIELD_NODE_ID_name")
            tag_date = DateField(attribute_id="FIELD_NODE_ID_date")
            numeric = FloatField(attribute_id="FIELD_NODE_ID_number")

        st = SimpleTag(name="Hello", tag_date="2023-01-01", numeric=100.0)
        node = st.to_node_create(name="My Node")
        payload = node.to_api_node()

    How it works:
      - Any class attribute that exposes `attribute_id` (and optionally `to_field_instance`) is treated as a field descriptor.
      - Instance values are mapped to FieldInstance via descriptor.to_field_instance(value) if present,
        otherwise a generic FieldInstance(field=attribute_id, value=value) is created.
      - `to_node_create()` returns a Node with this supertag applied and field instances filled.
    """
    name: str = Field(default="")

    # Subclasses should override this with the nodeID of the supertag to apply
    supertag_id: ClassVar[Optional[str]] = None

    # Internal registry of field name -> descriptor
    __field_descriptors__: ClassVar[Dict[str, FieldDescriptorProtocol]] = {}

    # Optional: retain arbitrary extra data passed in init
    extra_data: Dict[str, Any] = Field(default_factory=dict)

    model_config = {
        "arbitrary_types_allowed": True,
        "extra": "allow",  # allow passing undeclared fields; they land in .extra_data if not recognized
        "populate_by_name": True,
    }

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        # Collect descriptors from class dict
        descriptors: Dict[str, FieldDescriptorProtocol] = {}
        for name, obj in cls.__dict__.items():
            # Detect field descriptors by the presence of attribute_id (and optional to_field_instance)
            if hasattr(obj, "attribute_id"):
                descriptors[name] = obj  # type: ignore[assignment]
        cls.__field_descriptors__ = descriptors

    def _iter_field_values(self) -> Iterable[tuple[str, FieldDescriptorProtocol, Any]]:
        """
        Yield (attr_name, descriptor, value) for all defined descriptors that have a non-None value on the instance.
        """
        for name, desc in self.__field_descriptors__.items():
            # If the attribute wasn't provided at init, getattr may raise; default to None
            value = getattr(self, name, None)
            if value is not None and not isinstance(value, _BaseField):
                yield name, desc, value

    def build_field_nodes(self) -> List[dict]:
        """
        Convert this object's data into node dictionaries, using each descriptor's to_field_node(value)
        if available, else a safe generic fallback.
        """
        instances: List[dict] = []
        for _, desc, value in self._iter_field_values():
            if hasattr(desc, "to_field_node"):
                instances.append(desc.to_field_node(value))  # type: ignore[attr-defined]
            else:
                # Fallback: simple single-value instance
                instances.append(dict(attributeId=desc.attribute_id, children=[dict(name=value)]))
        return instances

    def to_node(
            self,
            node_id: Optional[str] = None,
            parent_id: Optional[str] = None,
            children: Optional[List[Node]] = None,
            extra_fields: Optional[List[FieldInstance]] = None,
            apply_supertag: bool = True,
    ) -> Node:
        """
        Build a Node representing this supertag instance applied to a node.

        Parameters:
          - name: Optional node title
          - node_id: If provided, target a specific nodeID (upsert/attach)
          - parent_id: Optional parent to attach under
          - children: Optional template/content children
          - extra_fields: Additional FieldInstance(s) to include besides the descriptor-built ones
          - apply_supertag: If False, skip adding the supertag (useful for field-only nodes)

        Returns: Node
        """
        fields = self.build_field_nodes()
        if extra_fields:
            fields.extend(extra_fields)

        supertags: List[dict[str, str]] = []
        if apply_supertag:
            if not self.supertag_id:
                raise ValueError(
                    f"{self.__class__.__name__}.supertag_id must be set to apply the supertag."
                )
            supertags = [dict(id=self.supertag_id)]

        return Node(
            name=self.name,
            nodeID=node_id,  # alias handled by Node
            parent_id=parent_id,
            supertags=supertags,
            fields=fields,
            children=children or [],
        )

    @classmethod
    def fields_map(cls) -> Mapping[str, FieldDescriptorProtocol]:
        """
        Map of attribute name -> field descriptor for this SuperTag subclass.
        """
        return dict(cls.__field_descriptors__)

if __name__ == '__main__':
    from py_tana.models.fields import TextField, DateField, FloatField
    from py_tana.models.nodes import Node, TanaInputRequest
    from datetime import datetime

    class SimpleTag(SuperTag):
        supertag_id: str = '1HKK1zZJzBqQ'

        name_field: str = TextField(attribute_id='qkdXKuMixWrb')
        tag_date: datetime = DateField(attribute_id='wsNZ_cc4mdyD')
        numeric: float = FloatField(attribute_id='ZnGuBOXdp2wq')


    st = SimpleTag(
        name='Base Node',
        name_field='Hello',
        tag_date='2023-01-01',
        numeric=100.0,
    )

    node = st.to_node()
    payload = node.to_api_node()
    print(payload)
    print(node.get_size())

    req = TanaInputRequest(
        target_node_id='Inbox',
        nodes=[node]
    )
    api_payload = req.to_api_payload()
    print(api_payload)
