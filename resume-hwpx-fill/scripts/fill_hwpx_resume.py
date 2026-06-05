#!/usr/bin/env python3
"""Inspect and fill simple Korean resume HWPX table cells."""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET


FIELD_ALIASES = {
    "name": ["이름", "성명"],
    "rrn": ["주민등록번호", "주민번호"],
    "phone": ["전화번호", "휴대폰", "휴대전화", "연락처"],
}


@dataclass
class CellRef:
    section: str
    table: int
    row: int
    cell: int


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def normalize_key(key: str) -> str:
    compact = re.sub(r"\s+", "", key).strip().lower()
    for field, aliases in FIELD_ALIASES.items():
        if compact == field or any(compact == re.sub(r"\s+", "", alias).lower() for alias in aliases):
            return field
    return compact


def parse_profile(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    for line in read_text(path).splitlines():
        if not line.strip() or ":" not in line:
            continue
        key, value = line.split(":", 1)
        data[normalize_key(key)] = value.strip()
    return data


def iter_section_names(zf: zipfile.ZipFile) -> list[str]:
    return sorted(
        name
        for name in zf.namelist()
        if name.startswith("Contents/section") and name.endswith(".xml")
    )


def direct_children(elem: ET.Element, names: set[str]) -> list[ET.Element]:
    return [child for child in list(elem) if local_name(child.tag) in names]


def text_nodes(elem: ET.Element) -> list[ET.Element]:
    nodes = []
    for node in elem.iter():
        if local_name(node.tag) in {"t", "text"}:
            nodes.append(node)
    if not nodes:
        for node in elem.iter():
            if len(list(node)) == 0 and node.text and node.text.strip():
                nodes.append(node)
    return nodes


def cell_text(cell: ET.Element) -> str:
    return "".join(node.text or "" for node in text_nodes(cell)).strip()


def set_cell_text(cell: ET.Element, value: str) -> None:
    nodes = text_nodes(cell)
    if nodes:
        nodes[0].text = value
        for node in nodes[1:]:
            node.text = ""
        return
    for node in cell.iter():
        if local_name(node.tag) == "run":
            namespace = node.tag.rsplit("}", 1)[0].lstrip("{") if "}" in node.tag else ""
            tag = f"{{{namespace}}}t" if namespace else "t"
            ET.SubElement(node, tag).text = value
            cell.text = None
            return
    cell.text = value


def cell_attrs(cell: ET.Element) -> str:
    interesting = {}
    for key, value in cell.attrib.items():
        name = local_name(key)
        if name.lower() in {"rowaddr", "coladdr", "rowspan", "colspan", "hasmargin"}:
            interesting[name] = value
    return json.dumps(interesting, ensure_ascii=False, sort_keys=True)


def parse_tables(xml_bytes: bytes) -> tuple[ET.ElementTree, list[list[list[ET.Element]]]]:
    root = ET.fromstring(xml_bytes)
    tables: list[list[list[ET.Element]]] = []
    for table in [elem for elem in root.iter() if local_name(elem.tag) == "tbl"]:
        rows = []
        for row in direct_children(table, {"tr"}):
            cells = direct_children(row, {"tc"})
            if cells:
                rows.append(cells)
        if rows:
            tables.append(rows)
    return ET.ElementTree(root), tables


def inspect_hwpx(template: Path) -> tuple[dict[str, ET.ElementTree], dict[str, list[list[list[ET.Element]]]], list[dict[str, str]]]:
    trees: dict[str, ET.ElementTree] = {}
    tables_by_section: dict[str, list[list[list[ET.Element]]]] = {}
    audit: list[dict[str, str]] = []
    with zipfile.ZipFile(template, "r") as zf:
        for section in iter_section_names(zf):
            tree, tables = parse_tables(zf.read(section))
            trees[section] = tree
            tables_by_section[section] = tables
            for table_index, rows in enumerate(tables):
                for row_index, row in enumerate(rows):
                    for cell_index, cell in enumerate(row):
                        audit.append(
                            {
                                "section": section,
                                "table": str(table_index),
                                "row": str(row_index),
                                "cell": str(cell_index),
                                "text": cell_text(cell),
                                "attrs": cell_attrs(cell),
                            }
                        )
    return trees, tables_by_section, audit


def write_audit(audit: list[dict[str, str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=["section", "table", "row", "cell", "text", "attrs"])
        writer.writeheader()
        writer.writerows(audit)


def looks_blank_or_placeholder(text: str) -> bool:
    compact = re.sub(r"\s+", "", text)
    return not compact or compact in {"-", ":", "()", "[]"} or set(compact) <= {"_", ".", "·", "ㆍ", " "}


def text_has_label(text: str, labels: list[str]) -> bool:
    compact = re.sub(r"\s+", "", text)
    return any(re.sub(r"\s+", "", label) in compact for label in labels)


def automatic_targets(tables_by_section: dict[str, list[list[list[ET.Element]]]], data: dict[str, str]) -> dict[str, CellRef]:
    targets: dict[str, CellRef] = {}
    for field, labels in FIELD_ALIASES.items():
        if field not in data:
            continue
        for section, tables in tables_by_section.items():
            if field in targets:
                break
            for table_index, rows in enumerate(tables):
                if field in targets:
                    break
                for row_index, row in enumerate(rows):
                    for cell_index, cell in enumerate(row):
                        if not text_has_label(cell_text(cell), labels):
                            continue
                        if cell_index + 1 < len(row) and looks_blank_or_placeholder(cell_text(row[cell_index + 1])):
                            targets[field] = CellRef(section, table_index, row_index, cell_index + 1)
                            break
    return targets


def load_map(path: Path) -> dict[str, CellRef]:
    raw = json.loads(read_text(path))
    targets = {}
    for field, spec in raw.items():
        targets[field] = CellRef(
            section=spec["section"],
            table=int(spec["table"]),
            row=int(spec["row"]),
            cell=int(spec["cell"]),
        )
    return targets


def apply_targets(
    trees: dict[str, ET.ElementTree],
    tables_by_section: dict[str, list[list[list[ET.Element]]]],
    data: dict[str, str],
    targets: dict[str, CellRef],
) -> list[str]:
    changed = []
    for field, ref in targets.items():
        if field not in data:
            continue
        try:
            cell = tables_by_section[ref.section][ref.table][ref.row][ref.cell]
        except (KeyError, IndexError) as exc:
            raise ValueError(f"Invalid cell reference for {field}: {ref}") from exc
        set_cell_text(cell, data[field])
        changed.append(field)
    return changed


def write_hwpx(template: Path, output: Path, trees: dict[str, ET.ElementTree]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp_dir, zipfile.ZipFile(template, "r") as zin:
        tmp = Path(temp_dir) / output.name
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename in trees:
                    xml_bytes = ET.tostring(trees[item.filename].getroot(), encoding="utf-8", xml_declaration=True)
                    zout.writestr(item, xml_bytes)
                else:
                    zout.writestr(item, zin.read(item.filename))
        shutil.move(str(tmp), output)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect and fill simple Korean resume HWPX forms.")
    parser.add_argument("--template", required=True, type=Path, help="Input .hwpx template")
    parser.add_argument("--profile", required=True, type=Path, help="Text profile with key: value lines")
    parser.add_argument("--output", type=Path, help="Output .hwpx path")
    parser.add_argument("--inspect", type=Path, help="Write cell audit CSV and exit unless --output is also given")
    parser.add_argument("--map", dest="map_path", type=Path, help="JSON field-to-cell map")
    args = parser.parse_args(argv)

    data = parse_profile(args.profile)
    if not data:
        raise SystemExit(f"No key/value fields found in {args.profile}")

    trees, tables_by_section, audit = inspect_hwpx(args.template)
    if args.inspect:
        write_audit(audit, args.inspect)
        print(f"Wrote cell audit: {args.inspect}")

    if not args.output:
        print("Profile fields:", ", ".join(sorted(data)))
        print("No output requested; inspection complete.")
        return 0

    targets = load_map(args.map_path) if args.map_path else automatic_targets(tables_by_section, data)
    changed = apply_targets(trees, tables_by_section, data, targets)
    if not changed:
        raise SystemExit("No cells were changed. Create a cell map JSON after visual inspection.")

    write_hwpx(args.template, args.output, trees)
    print(f"Wrote filled HWPX: {args.output}")
    print("Changed fields:", ", ".join(changed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
