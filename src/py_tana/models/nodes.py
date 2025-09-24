from __future__ import annotations

import os
import time
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from itertools import chain
from typing import Any, Literal, Optional, Union, ClassVar, NamedTuple, TypeVar, TypedDict
from collections import deque, defaultdict
from uuid import uuid4, UUID

import requests
from tqdm import tqdm
from pydantic import BaseModel, Field, HttpUrl, EmailStr, field_validator
import asyncio
import json
import math
from datetime import datetime, timedelta
import aiohttp
from random import shuffle

# ---------------------------
# Core ID types
# ---------------------------

NodeID = str  # Tana nodeID for nodes, fields, and supertags
FieldID = str  # Alias of NodeID used for clarity in field instances
SupertagID = dict[Literal['id'], str]  # Alias of NodeID used for clarity in supertag references


# ---------------------------
# Field types and definitions
# ---------------------------

class FieldType(str, Enum):
    TEXT = "text"
    NUMBER = "number"
    DATE = "date"
    CHECKBOX = "checkbox"
    OPTIONS = "options"  # list of fixed options
    OPTIONS_FROM_SUPERTAG = "options_from_supertag"  # values are nodes having a given supertag
    NODE = "node"  # node reference(s)
    URL = "url"
    EMAIL = "email"
    PHONE = "phone"
    CURRENCY = "currency"


class FieldCardinality(str, Enum):
    SINGLE = "single"
    MULTI = "multi"


class FieldDefinition(BaseModel):
    """
    Describes a field definition in Tana.
    Note: In the Input API you create field definitions by creating a node with a special 'Field' supertag (SYS_T02)
    and attach configuration via its fields. This model captures the same concept in Python.
    """
    name: str
    field_type: FieldType = Field(alias="type")
    cardinality: FieldCardinality = Field(default=FieldCardinality.SINGLE)
    description: Optional[str] = None
    is_required: bool = False
    is_hidden: bool = False

    # Options field config
    options: Optional[list[str]] = None  # for FieldType.OPTIONS

    # Options-from-supertag config
    options_from_supertag_id: Optional[SupertagID] = None  # for FieldType.OPTIONS_FROM_SUPERTAG

    # Defaults / auto-initialize like behavior (kept generic; map to proper SYS fields when constructing the API node)
    default_value: Optional[Any] = None

    class Config:
        populate_by_name = True


class SupertagTemplateField(BaseModel):
    """
    Template field for a supertag, referring to a field definition by its nodeID.
    """
    field_id: FieldID
    is_required: bool = False
    is_hidden: bool = False
    # You can extend with per-template default values, ordering, etc.


class SupertagDefinition(BaseModel):
    """
    Describes a supertag and its template (fields and template nodes).
    Creating an actual supertag in Tana is done by sending a node with the proper system supertag.
    This class lets you express supertag intent in Python first.
    """
    name: str
    description: Optional[str] = None
    template_fields: list[SupertagTemplateField] = Field(default_factory=list)
    template_nodes: list["Node"] = Field(default_factory=list)


# ---------------------------
# Field value instances
# ---------------------------

class TextValue(BaseModel):
    kind: Literal["text"] = "text"
    value: str


class NumberValue(BaseModel):
    kind: Literal["number"] = "number"
    value: float


class CheckboxValue(BaseModel):
    kind: Literal["checkbox"] = "checkbox"
    value: bool


class UrlValue(BaseModel):
    kind: Literal["url"] = "url"
    value: HttpUrl


class EmailValue(BaseModel):
    kind: Literal["email"] = "email"
    value: EmailStr


class PhoneValue(BaseModel):
    kind: Literal["phone"] = "phone"
    value: str  # keep lenient; validate/normalize downstream if needed


class CurrencyValue(BaseModel):
    kind: Literal["currency"] = "currency"
    value: float
    currency_code: Optional[str] = None  # e.g., "USD"


class DateValue(BaseModel):
    kind: Literal["date"] = "date"
    value: Union[date, datetime, str]

    @field_validator("value")
    @classmethod
    def _ensure_date(cls, v: Union[date, datetime, str]) -> Union[date, datetime, str]:
        # accept date, datetime, or an ISO-8601 string; leave as-is (serializer can format)
        return v


class NodeRefValue(BaseModel):
    """
    Reference one or more existing nodes by nodeID.
    """
    kind: Literal["node"] = "node"
    node_id: Optional[NodeID] = None
    node_ids: Optional[list[NodeID]] = None

    @field_validator("node_ids")
    @classmethod
    def _non_empty(cls, v):
        if v is not None and len(v) == 0:
            raise ValueError("node_ids cannot be empty")
        return v

    @field_validator("node_id")
    @classmethod
    def _mutual_exclusion(cls, v, info):
        node_ids = info.data.get("node_ids")
        if v and node_ids:
            raise ValueError("Provide either node_id or node_ids, not both")
        return v


class OptionsValue(BaseModel):
    """
    For fixed options-type fields: store selected option labels or IDs as strings.
    """
    kind: Literal["options"] = "options"
    values: list[str] = Field(default_factory=list)


class OptionsFromSupertagValue(BaseModel):
    """
    For options_from_supertag fields: references are nodeIDs (nodes that have the source supertag).
    """
    kind: Literal["options_from_supertag"] = "options_from_supertag"
    node_ids: list[NodeID] = Field(default_factory=list)


FieldValueVariant = Union[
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
]


class FieldInstance(BaseModel):
    """
    One field assignment on a node.
    The Input API commonly accepts either 'value' (single) or 'values' (multi).
    Here we allow a structured variant or raw forms; serializers can normalize to API shape.
    """
    field_id: FieldID = Field(alias="field")
    # Either structured variant, or raw value(s)
    variant: Optional[FieldValueVariant] = None
    value: Optional[Any] = None
    values: Optional[list[Any]] = None

    class Config:
        populate_by_name = True

    @field_validator("values")
    @classmethod
    def _values_non_empty(cls, v):
        if v is not None and len(v) == 0:
            raise ValueError("values cannot be empty")
        return v

    def to_api_value(self) -> dict[str, Any]:
        """
        Normalize this instance to a dict that matches typical Input API expectations:
        - If variant.kind is multi-select -> {'field': id, 'values': [...]}
        - Else -> {'field': id, 'value': ...}
        """
        if self.variant:
            k = self.variant.kind
            if k in {"options", "options_from_supertag"}:
                if isinstance(self.variant, OptionsValue):
                    return {"field": self.field_id, "values": self.variant.values}
                if isinstance(self.variant, OptionsFromSupertagValue):
                    return {"field": self.field_id, "values": self.variant.node_ids}
            elif k == "node":
                # single or multi form
                if isinstance(self.variant, NodeRefValue):
                    if self.variant.node_id is not None:
                        return {"field": self.field_id, "value": self.variant.node_id}
                    if self.variant.node_ids is not None:
                        return {"field": self.field_id, "values": self.variant.node_ids}
            elif k == "date":
                v = self.variant.value
                if isinstance(v, (date, datetime)):
                    return {"field": self.field_id, "value": v.isoformat()}
                return {"field": self.field_id, "value": v}
            elif k in {"text", "number", "checkbox", "url", "email", "phone", "currency"}:
                # flatten to value; include currency_code if present
                raw = self.variant.model_dump()
                raw.pop("kind", None)
                if "value" in raw and len(raw) == 1:
                    return {"field": self.field_id, "value": raw["value"]}
                return {"field": self.field_id, **raw}
        # Fallback to raw value(s)
        if self.values is not None:
            return {"field": self.field_id, "values": self.values}
        return {"field": self.field_id, "value": self.value}


# ---------------------------
# Node creation and operations
# ---------------------------

class DataPayload(NamedTuple):
    nodes: int
    chars: int

T = TypeVar("T")
def safe_popleft(q: deque[T]) -> bool | T:
    try:
        return q.popleft()
    except IndexError:
        return False

UUID_STORE: dict[UUID, str] = {}

class Node(BaseModel):
    """
    Represents a node to create or upsert via the Input API.
    """
    name: Optional[str] = None
    node_id: Optional[NodeID] = Field(default=None, alias="nodeID")  # if you want to set a specific nodeID or refer to one
    supertags: list[SupertagID] = Field(default_factory=list)
    fields: list[dict] = Field(default_factory=list)
    children: list["Node"] = Field(default_factory=list)

    # When targeting a specific parent; alternatively, use the top-level payload target/inbox flags.
    parent_id: Optional[NodeID] = None

    def __init__(self, /, **data: Any) -> None:
        super().__init__(**data)
        self._uuid = uuid4()

    def __hash__(self):
        return hash(self._uuid)

    class Config:
        populate_by_name = True

    def to_api_node(self) -> dict[str, Any]:
        """
        Serialize to a typical Tana Input API node dict.
        """
        data: dict[str, Any] = {"children": []}
        if self.name is not None:
            data["name"] = self.name
        if self.node_id is not None:
            data["nodeID"] = self.node_id
        if self.supertags:
            data["supertags"] = self.supertags
        if self.fields:
            data["children"] += self.fields
        if self.children:
            data["children"] += [c.to_api_node() for c in self.children]
        # parent is typically specified via the request's target; include if your transport supports it
        if self.parent_id is not None:
            data["parent"] = self.parent_id
        return data

    @staticmethod
    def _count_payload_nodes(payload: dict) -> int:
        """Count the total number of payload nodes including all children recursively using deque."""
        total = 1
        queue = deque(payload.get("children", []))
        while child := safe_popleft(queue):
            total += 1
            queue.extend(child.get("children", []))
        return total

    @staticmethod
    def _count_payload_chars(payload: dict) -> int:
        """Count the total number of payload characters including all children recursively."""
        total = len(json.dumps(payload))
        return total


    def get_size(self) -> DataPayload:
        payload = self.to_api_node()
        return DataPayload(
            nodes=Node._count_payload_nodes(payload),
            chars=Node._count_payload_chars(payload),
        )

    def all_children(self) -> set["Node"]:
        out_set = set(self.children)
        for c in self.children:
            out_set.update(c.all_children())
        return out_set

    def set_node_id(self, node_id: NodeID) -> None:
        self.node_id = node_id
        UUID_STORE[self._uuid] = node_id

    def get_node_id(self) -> Optional[NodeID]:
        self.node_id = UUID_STORE.get(self._uuid)
        return self.node_id

INBOX_NODE = Node(name="Inbox", node_id="INBOX")


class SupertagApply(BaseModel):
    """
    Apply an existing supertag to an existing node.
    """
    supertag_id: SupertagID
    node_id: NodeID


class SupertagOperationType(str, Enum):
    CREATE_SUPERTAG = "create_supertag"
    CREATE_FIELD = "create_field"
    APPLY_SUPERTAG = "apply_supertag"


class SupertagOperation(BaseModel):
    """
    Represents supertag-related operations that commonly appear alongside nodes in Input API payloads.
    In practice, creation of supertags and fields is done by sending special system-tagged nodes.
    This model allows you to capture intent in Python and translate it to nodes later.
    """
    op: SupertagOperationType
    supertag: Optional[SupertagDefinition] = None
    field: Optional[FieldDefinition] = None
    apply: Optional[SupertagApply] = None


# ---------------------------
# Top-level request payload
# ---------------------------

class GraphChunk(NamedTuple):
    root_parent: Node
    root_nodes: list[Node]
    node_count: int

    def __hash__(self):
        return hash(tuple(self.root_nodes))

    def with_node_count(self, node_count: int) -> "GraphChunk":
        return GraphChunk(self.root_parent, self.root_nodes, node_count)

class MergeResult(NamedTuple):
    chunks: set[GraphChunk]
    request_count: int

class TooManyNodesError(Exception):
    pass

class TooManyCharsError(Exception):
    pass

class NodeTooLargeError(Exception):
    pass

class TanaInputRequest(BaseModel):
    """
    Represents a full Input API request body.
    You will typically send either:
    - nodes (for creating nodes/fields on nodes)
    - supertags operations (for creating/applying supertags/fields)
    The actual HTTP payload and target node handling may be handled by your service client.
    """
    target_node: Node = INBOX_NODE  # e.g., inbox node or a specific parent
    nodes: list[Node] = Field(default_factory=list)

    # API configuration
    MAX_NODES_PER_REQUEST: ClassVar[int] = 100
    MAX_PAYLOAD_SIZE: ClassVar[int] = 4_500
    MIN_REQUEST_INTERVAL: ClassVar[timedelta] = timedelta(seconds=1)
    RANDOM_MERGE_TRYS: ClassVar[int] = 100
    _last_request_time: datetime = datetime.min
    API_ENDPOINT: ClassVar[str] = 'https://europe-west1-tagr-prod.cloudfunctions.net/addToNodeV2'
    API_KEY_ENVIRONMENT_VARIABLE: ClassVar[str] = "TANA_API_KEY"

    def _check_payload(self, *test_nodes: Node, error=False) -> bool:
        """
        Checks whether the given nodes in the payload exceed allowed size or count limits.

        :param test_nodes: The list of nodes to be checked.
        :type test_nodes: list[Node]
        :return: A boolean indicating whether the payload adheres to the allowed limits.
        :rtype: bool
        :raises TooManyNodesError: If the number of nodes exceeds the maximum allowed.
        :raises TooManyCharsError: If the total size of characters exceeds the maximum allowed.
        """
        node_count, node_size = zip(*(n.get_size() for n in test_nodes))
        if sum(node_count) > self.MAX_NODES_PER_REQUEST:
            if error:
                raise TooManyNodesError(f"Too many nodes in payload: {node_count} > {self.MAX_NODES_PER_REQUEST}")
            return False
        if sum(node_size) > self.MAX_PAYLOAD_SIZE:
            if sum(node_count) == 1:
                raise NodeTooLargeError(f"Node too large: {node_size} > {self.MAX_PAYLOAD_SIZE}")
            if error:
                raise TooManyCharsError(f"Too many characters in payload: {node_size} > {self.MAX_PAYLOAD_SIZE}")
            return False
        return True

    def _get_chunks(self, parent_node: Node = None) -> list[GraphChunk]:
        parent_node = parent_node or self.target_node

        node_to_chunk = Node(children=self.nodes) if parent_node == self.target_node else parent_node

        if len(node_to_chunk.children) == 0:  # leaf node
            return []

        out_chunks: list[GraphChunk] = []
        if self._check_payload(node_to_chunk): # payload is valid, no further processing needed
            return [GraphChunk(parent_node, node_to_chunk.children, node_to_chunk.get_size().nodes)]


        # node is too large, needs to be broken down

        # build out a graph of chunks where leaves are valid nodes
        for cur_node in node_to_chunk.children:
            out_chunks.append(GraphChunk(parent_node, [cur_node], 1))
            out_chunks.extend(self._get_chunks(cur_node))

        return out_chunks
    
    def _merge_chunks(self, chunks: list[GraphChunk]) -> list[GraphChunk]:
        if len(chunks) == 1:  # nothing to merge
            return chunks

        all_chunks = set(chunks)

        # first, prune the single node skeleton
        singlets = {c for c in chunks if c.node_count == 1}
        singlet_nodes = {self.target_node}
        singlet_nodes.update(*chain(s.root_nodes for s in singlets))

        multiples = all_chunks - singlets
        for s in singlets:
            singlet_children = set(s.root_nodes[0].children) & singlet_nodes
            s.root_nodes[0].children = list(singlet_children)

        # merge chunks
        root_chunk = list(filter(lambda c: c.root_parent == self.target_node, singlets))[0]
        non_root_chunks = all_chunks - {root_chunk}
        merged_chunks = self._random_merge(root_chunk, non_root_chunks)
        min_requests = (sum(c.node_count for c in all_chunks) // self.MAX_NODES_PER_REQUEST) + 1
        for _ in range(self.RANDOM_MERGE_TRYS-1):
            if merged_chunks.request_count <= min_requests:
                break
            merged_chunks = self._random_merge(root_chunk, non_root_chunks, merged_chunks)

        # break root links
        merged_root_nodes = set(chain(*(c.root_nodes for c in merged_chunks.chunks)))
        for c_node in chain(*(c.root_nodes for c in all_chunks)):
            c_node.children = list(set(c_node.children) - merged_root_nodes)

        return list(merged_chunks.chunks)

    def _random_merge(self, root: GraphChunk, chunks: set[GraphChunk], prev_best: MergeResult = None) -> MergeResult:
        max_requests = prev_best.request_count if prev_best is not None else 750_000
        chunk_list = list(GraphChunk(c.root_parent, c.root_nodes, c.node_count) for c in chunks) # makes copies of the chunks
        shuffle(chunk_list)
        queue = deque(chunk_list)
        request_count = 1
        cur_node_count = root.node_count
        output_chunks = {root}
        output_roots = set(root.root_nodes)
        cur_root = root
        while cur_chunk := safe_popleft(queue):
            next_node_count = cur_node_count + cur_chunk.node_count
            if ((next_node_count <= self.MAX_NODES_PER_REQUEST) and
                    (cur_chunk.root_parent in cur_root.root_nodes + [cur_root.root_parent])):
                cur_node_count = next_node_count
            else:
                request_count += 1
                if request_count >= max_requests: # already found something as good or better. no need to continue
                    return prev_best

                cur_root = cur_root.with_node_count(cur_node_count)

                cur_root = cur_chunk
                cur_node_count = cur_chunk.node_count
                output_chunks.add(cur_chunk)
                output_roots.update(cur_chunk.root_nodes)

        cur_root = cur_root.with_node_count(cur_node_count)

        return MergeResult(output_chunks, request_count)

    def _sort_chunks(self, chunks: list[GraphChunk]) -> list[GraphChunk]:
        remaining_chunks = set(chunks)
        existing_roots = {self.target_node}
        ordered_chunks: list[GraphChunk] = []
        while remaining_chunks:
            matched_chunks = set()
            for cur_chunk in remaining_chunks:
                if cur_chunk.root_parent in existing_roots:
                    ordered_chunks.append(cur_chunk)
                    matched_chunks.add(cur_chunk)
                    existing_roots.update(cur_chunk.root_nodes)
                    for cur_root_node in cur_chunk.root_nodes:
                        existing_roots.update(cur_root_node.all_children())
            remaining_chunks -= matched_chunks
        return ordered_chunks


    @staticmethod
    def _to_api_payload(chunk: GraphChunk) -> dict[str, Any]:
        """
        Convert to a dictionary intended to match the Input API structure as typically used:
        {
          "targetNode": "<nodeID>", # optional
          "nodes": [...],
          "supertags": [...] # often represented as special nodes; this is an intent layer
        }
        """
        payload: dict[str, Any] = {}
        payload["targetNodeId"] = chunk.root_parent.node_id or chunk.root_parent.get_node_id()
        payload["nodes"] = [n.to_api_node() for n in chunk.root_nodes]
        return payload

    def _make_headers(self) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {os.environ.get(self.API_KEY_ENVIRONMENT_VARIABLE)}"
        }

    def _make_request(self, payload: dict[str, Any]) -> requests.Response:
        if (datetime.now() - self._last_request_time) < self.MIN_REQUEST_INTERVAL:
            time.sleep((self.MIN_REQUEST_INTERVAL - (datetime.now() - self._last_request_time)).total_seconds())
        resp = requests.post(self.API_ENDPOINT, headers=self._make_headers(), json=payload)
        self._last_request_time = datetime.now()
        resp.raise_for_status()
        return resp
    
    def post(self):
        all_chunks = self._get_chunks()
        merged_chunks = self._merge_chunks(all_chunks)
        for cur_chunk in tqdm(self._sort_chunks(merged_chunks)):
            resp = self._make_request(self._to_api_payload(cur_chunk))
            self.correlate_ids(resp.json())


        print(merged_chunks)

    @staticmethod
    def _is_field_payload(obj: Any) -> bool:
        """
        Heuristic to detect field entries in the API payload/response so we can skip them
        while correlating node structures.
        """
        return isinstance(obj, dict) and obj.get("type") == "field"

    @staticmethod
    def _only_node_children(payload_children: list[dict]) -> list[dict]:
        """
        From a payload node's children, return only entries that are actual nodes (not field nodes).
        """
        return [c for c in payload_children or [] if not TanaInputRequest._is_field_payload(c)]

    def _correlate_node_recursive(
            self,
            in_node: Node,
            out_payload_node: dict,
            mapping: dict[Node, NodeID],
    ) -> None:
        """
        Match a single input Node to a single output payload node and recurse to its children.
        """
        node_id = out_payload_node.get("nodeId") or out_payload_node.get("node_id")
        if node_id is not None:
            mapping[in_node] = node_id

        # Pair input children with output children that are actual nodes (skip field entries)
        out_child_nodes = self._only_node_children(out_payload_node.get("children", []))
        if len(in_node.children) != len(out_child_nodes):
            # If there is a mismatch, we still zip the minimum length to avoid IndexError.
            # Consider raising/logging if you need strict 1:1 correlation guarantees.
            pass

        for child_in, child_out in zip(in_node.children, out_child_nodes):
            self._correlate_node_recursive(child_in, child_out, mapping)

    def correlate_ids(self, response_payload: dict) -> dict[Node, NodeID]:
        """
        Correlate each input Node in this request to the returned nodeID in the response.

        Expected response structure (top-level):
          { "nodes": [ <node>, <node>, ... ] }
        Each node mirrors the input node shape, enriched with nodeID.
        """
        mapping: dict[Node, NodeID] = {}
        out_nodes = response_payload.get("children") or []
        for in_root, out_root in zip(self.nodes, out_nodes):
            self._correlate_node_recursive(in_root, out_root, mapping)

        for node, node_id in mapping.items():
            node.set_node_id(node_id)
        return mapping


if __name__ == '__main__':
    pass