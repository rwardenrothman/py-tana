# python
from __future__ import annotations

import re
from pathlib import Path
from typing import Optional, Tuple, Dict, List


def generate_supertag_from_ts(ts_path: str, out_dir: Optional[str] = None, validate_types: bool = True) -> str:
    """
    Parse a TypeScript Tana Supertag description and generate a Python SuperTag subclass.
    The generated .py file is written next to the .ts file by default (same basename),
    or to out_dir if provided.

    Parameters:
      - ts_path: Path to the TypeScript file.
      - out_dir: Optional output directory for the generated Python file.
      - validate_types: If True (default), interactively confirm field types using questionary.
                        CheckboxField is skipped (obvious).
    Returns:
      Path (as string) to the generated Python file.
    """
    src = Path(ts_path)
    if not src.exists():
        raise FileNotFoundError(f"TS file not found: {ts_path}")

    ts = src.read_text(encoding="utf-8")

    # 1) Extract class name and supertag id
    class_name, supertag_id = _extract_class_and_id(ts, fallback=src.stem)

    # 2) Extract fields
    fields = _extract_fields(ts)

    # 3) Optionally validate/adjust field types interactively
    if validate_types:
        try:
            import questionary  # local import to avoid hard dependency when not used
        except ImportError as e:
            raise ImportError(
                "questionary is required for interactive type validation. "
                "Install it or pass validate_types=False."
            ) from e

        selectable_types = [
            "TextField",
            "UrlField",
            "EmailField",
            "PhoneField",
            "DateField",
            "FloatField",
            "IntField",
            "NodeRefField",
        ]

        adjusted: List[Dict[str, str]] = []
        for f in fields:
            suggested = _infer_field_type(f["label"], f["raw_children"])
            if suggested == "CheckboxField":
                f["ftype"] = suggested
                adjusted.append(f)
                continue

            # Ask a user to confirm or change
            answer = questionary.select(
                f"Select field type for '{f['label']}' (suggested: {suggested})",
                choices=[questionary.Choice(title=t, value=t) for t in selectable_types],
                default=suggested if suggested in selectable_types else "TextField",
            ).ask()
            f["ftype"] = answer or suggested
            adjusted.append(f)
        fields = adjusted
    else:
        # Fill the inferred type directly
        for f in fields:
            f["ftype"] = _infer_field_type(f["label"], f["raw_children"])

    # 4) Build Python class
    py_code = _build_python_class_code(class_name, supertag_id, fields)

    # 5) Write to output path
    out_folder = Path(out_dir) if out_dir else src.parent
    out_folder.mkdir(parents=True, exist_ok=True)
    out_path = out_folder / f"{src.stem}.py"
    out_path.write_text(py_code, encoding="utf-8")
    return str(out_path)

# ------------ Helpers ------------

def _extract_class_and_id(ts: str, fallback: str) -> Tuple[str, str]:
    """
    Returns (ClassName, supertag_id).
    Prefers the block comment label (/* Name */) in the supertags header if present.
    Falls back to a PascalCase version of the filename stem.
    """
    # Example to match:
    # supertags: [{
    #   /* Election */
    #   id: '_g_RBmNtz4ML'
    # }];
    header_re = re.compile(
        r"supertags\s*:\s*\[\s*\{\s*(?:/\*\s*(?P<label>[^*]+?)\s*\*/\s*)?id\s*:\s*'(?P<id>[^']+)'",
        re.DOTALL,
    )
    m = header_re.search(ts)
    label = None
    supertag_id = None
    if m:
        label = m.group("label")
        supertag_id = m.group("id")

    if not supertag_id:
        raise ValueError("Could not find supertag id in the TS file.")

    if label:
        class_name = _to_pascal_case(label)
    else:
        class_name = _to_pascal_case(fallback)

    return class_name, supertag_id


def _extract_fields(ts: str) -> List[Dict[str, str]]:
    """
    Returns a list of fields with keys: label, attribute_id, raw_children.
    """
    # Example field block:
    # {
    #   /* Name */
    #   type: 'field';
    #   attributeId: 'qkdXKuMixWrb';
    #   children: Node[];
    # },
    # or:
    # children: [{
    #   dataType: 'date';
    #   name: string;
    # }];
    field_re = re.compile(
        r"\{\s*/\*\s*(?P<label>[^*]+?)\s*\*/\s*type\s*:\s*'field'\s*;\s*attributeId\s*:\s*'(?P<attr>[^']+)'\s*;\s*children\s*:\s*(?P<children>(?:\[[\s\S]*?\]|Node\[\]))\s*;\s*\}",
        re.DOTALL,
    )
    fields = []
    for m in field_re.finditer(ts):
        fields.append(
            {
                "label": m.group("label").strip(),
                "attribute_id": m.group("attr").strip(),
                "raw_children": m.group("children"),
            }
        )
    return fields


def _infer_field_type(label: str, raw_children: str) -> str:
    """
    Infer field type name (TextField, DateField, FloatField, IntField, UrlField,
    CheckboxField, NodeRefField) using:
    - children[].dataType when present
    - label-based heuristics as fallback
    """
    dt_match = re.search(r"dataType\s*:\s*'([^']+)'", raw_children)
    if dt_match:
        dt = dt_match.group(1).lower()
        if dt == "reference":
            return "NodeRefField"
        if dt == "date":
            return "DateField"
        if dt == "boolean":
            return "CheckboxField"
        if dt == "url":
            return "UrlField"
        if dt == "number":
            return "FloatField"
        return "TextField"

    lower_children = raw_children.lower()
    if "reference" in lower_children:
        return "NodeRefField"
    if "date" in lower_children:
        return "DateField"
    if "boolean" in lower_children or "checkbox" in lower_children:
        return "CheckboxField"
    if "url" in lower_children or "website" in lower_children:
        return "UrlField"

    lname = label.strip().lower()
    if any(k in lname for k in ("date", "on date", "due")):
        return "DateField"
    if any(k in lname for k in ("url", "website", "link")):
        return "UrlField"
    if any(k in lname for k in ("priority", "flag", "done", "complete", "is ", "has ")):
        return "CheckboxField"
    if any(k in lname for k in ("int ", "integer", "count", "qty", "quantity")):
        return "IntField"
    if any(k in lname for k in ("number", "numeric", "score", "float", "votes", "vote", "amount", "rating")):
        return "FloatField"

    return "TextField"

def _to_snake_case(s: str) -> str:
    s = re.sub(r"[^\w]+", "_", s)
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    s = s.strip("_").lower()
    s = re.sub(r"_+", "_", s)
    if not s:
        s = "field"
    if s[0].isdigit():
        s = f"f_{s}"
    return s


def _to_pascal_case(s: str) -> str:
    parts = re.split(r"[^A-Za-z0-9]+", s)
    return "".join(p.capitalize() for p in parts if p)

def _to_upper_snake(s: str) -> str:
    s = re.sub(r"[^\w]+", "_", s)
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    s = s.strip("_").upper()
    s = re.sub(r"_+", "_", s)
    if not s:
        s = "VALUE"
    if s[0].isdigit():
        s = f"N_{s}"
    return s

def _extract_reference_options(raw_children: str) -> List[tuple[str, Optional[str]]]:
    """
    Parses children block for patterns like:
      id:
        | 'ID1' /* Label 1 */
        | 'ID2' /* Label 2 */
    Returns list of tuples: (id, label_or_none)
    """
    block_match = re.search(r"id\s*:\s*(?P<body>[\s\S]*?);", raw_children)
    if not block_match:
        return []
    body = block_match.group("body")

    # Match entries possibly prefixed with |, e.g.: | 'abc' /* Label */
    # Capture the string literal and optional trailing /* comment */
    entry_re = re.compile(r"[|]?\s*'(?P<id>[^']+)'\s*(?:/\*\s*(?P<label>[^*]+?)\s*\*/)?")
    options: List[tuple[str, Optional[str]]] = []
    for m in entry_re.finditer(body):
        opt_id = m.group("id").strip()
        opt_label = m.group("label").strip() if m.group("label") else None
        options.append((opt_id, opt_label))
    return options

# NEW: map descriptor -> Python annotation for attribute value (T | list[T])
def _value_annotation_for_field_type(field_type_name: str) -> str:
    mapping = {
        "TextField": "str | list[str]",
        "UrlField": "str | list[str]",
        "EmailField": "str | list[str]",
        "PhoneField": "str | list[str]",
        "FloatField": "float | list[float]",
        "IntField": "int | list[int]",
        "CheckboxField": "bool | list[bool]",
        "DateField": "datetime | list[datetime]",
        "NodeRefField": "Node | list[Node]",
    }
    return mapping.get(field_type_name, "str | list[str]")

def _build_python_class_code(class_name: str, supertag_id: str, fields: List[Dict[str, str]]) -> str:
    entries = []
    used_types = set()
    option_classes: List[str] = []
    has_node_ref_field = False
    has_date_field = False

    for f in fields:
        field_name = _to_snake_case(f["label"])
        ftype = f.get("ftype") or _infer_field_type(f["label"], f["raw_children"])
        used_types.add(ftype)
        if ftype == "NodeRefField":
            has_node_ref_field = True
        if ftype == "DateField":
            has_date_field = True
        attr_id = f["attribute_id"]

        # Annotate attribute as T | list[T]
        ann = _value_annotation_for_field_type(ftype)
        entries.append(f"    {field_name}: {ann} = {ftype}(attribute_id='{attr_id}')")

        # Generate Node(...) option classes for NodeRefField with explicit IDs
        if ftype == "NodeRefField":
            opts = _extract_reference_options(f["raw_children"])
            if opts:
                pascal_field = _to_pascal_case(f["label"])
                opt_class_name = f"{class_name}{pascal_field}Options"
                lines = [f"class {opt_class_name}:"]
                seen_names = set()
                for opt_id, opt_label in opts:
                    base_name = _to_upper_snake(opt_label or opt_id)
                    name = base_name
                    i = 2
                    while name in seen_names:
                        name = f"{base_name}_{i}"
                        i += 1
                    seen_names.add(name)
                    lines.append(f"    {name} = Node(node_id='{opt_id}')")
                joined_nodes = ", ".join(f"Node(node_id='{oid}')" for oid, _ in opts)
                lines.append(f"    ALL = [{joined_nodes}]")
                option_classes.append("\n".join(lines))

    # Build imports for only used field classes
    field_imports = ", ".join(sorted(used_types)) if used_types else ""
    field_import_line = f"from py_tana.models.fields import {field_imports}" if field_imports else ""

    imports = [
        "from py_tana.models.supertags import SuperTag",
        field_import_line,
    ]
    if has_node_ref_field or option_classes:
        imports.append("from py_tana.models.nodes import Node")
    if has_date_field:
        imports.append("from datetime import datetime")
    imports = [ln for ln in imports if ln]

    class_lines = [
        f"class {class_name}(SuperTag):",
        f"    supertag_id = '{supertag_id}'",
    ]
    if entries:
        class_lines += [""] + entries

    parts = ["\n".join(imports + [''])]
    if option_classes:
        parts.append("\n\n".join(option_classes))
    parts.append("\n\n" + "\n".join(class_lines) + "\n")
    return "\n".join(parts)


if __name__ == '__main__':
    generate_supertag_from_ts(r"/examples/election.ts")