#!/usr/bin/env python3
"""Fill the bundled Korean family notice HWPX template.

This script edits the zipped HWPX package directly. It is tuned for the saved
Incheon Ieum Elementary 가정통신문 blank template bundled with this skill.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


NS = {
    "hs": "http://www.hancom.co.kr/hwpml/2011/section",
    "hp": "http://www.hancom.co.kr/hwpml/2011/paragraph",
}
ET.register_namespace("hs", NS["hs"])
ET.register_namespace("hp", NS["hp"])


SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
DEFAULT_TEMPLATE = SKILL_DIR / "assets" / "family-notice-template.hwpx"
PRINCIPAL = "인천이음초등학교장"


def q(name: str) -> str:
    prefix, local = name.split(":", 1)
    return f"{{{NS[prefix]}}}{local}"


def text_content(elem: ET.Element) -> str:
    return "".join(t.text or "" for t in elem.findall(".//hp:t", NS))


def make_lineseg(vertpos: int = 0, lines: int = 1, chars_per_line: int = 53) -> ET.Element:
    arr = ET.Element(q("hp:linesegarray"))
    for i in range(max(lines, 1)):
        ET.SubElement(
            arr,
            q("hp:lineseg"),
            {
                "textpos": str(i * chars_per_line),
                "vertpos": str(vertpos + i * 1600),
                "vertsize": "1000",
                "textheight": "1000",
                "baseline": "850",
                "spacing": "600",
                "horzpos": "0",
                "horzsize": "46112",
                "flags": "393216",
            },
        )
    return arr


def estimate_lines(text: str) -> int:
    if not text:
        return 1
    # The reference template wraps near 53 Korean characters in the body cell.
    return max(1, (len(text) + 52) // 53)


def make_p(
    text: str = "",
    para: str = "29",
    char: str = "26",
    leading_space: bool = False,
    vertpos: int = 0,
) -> ET.Element:
    p = ET.Element(
        q("hp:p"),
        {
            "id": "2147483648",
            "paraPrIDRef": para,
            "styleIDRef": "0",
            "pageBreak": "0",
            "columnBreak": "0",
            "merged": "0",
        },
    )
    if leading_space:
        run_space = ET.SubElement(p, q("hp:run"), {"charPrIDRef": "18"})
        ET.SubElement(run_space, q("hp:t")).text = " "
    run = ET.SubElement(p, q("hp:run"), {"charPrIDRef": char})
    if text:
        ET.SubElement(run, q("hp:t")).text = text
    p.append(make_lineseg(vertpos=vertpos, lines=estimate_lines(text)))
    return p


def paragraph_advance(text: str, para: str) -> int:
    if not text:
        return 1600
    if para == "18":
        return 2560
    return estimate_lines(text) * 1600


def classify_line(line: str) -> tuple[str, str]:
    stripped = line.strip()
    if not stripped:
        return "16", "25"
    if stripped.startswith("■"):
        return "16", "27"
    if stripped.startswith("○"):
        return "16", "27"
    if stripped.startswith("-"):
        return "16", "25"
    if stripped.startswith(" -"):
        return "16", "25"
    return "29", "26"


def read_body(path: Path) -> list[str]:
    raw = path.read_text(encoding="utf-8-sig")
    lines = [line.rstrip() for line in raw.splitlines()]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def korean_date(today: dt.date | None = None) -> str:
    today = today or dt.date.today()
    return f"{today.year}. {today.month}. {today.day}."


def replace_title(root: ET.Element, title: str) -> None:
    candidates = []
    for p in root.findall(".//hp:p", NS):
        para = p.attrib.get("paraPrIDRef")
        runs = p.findall("./hp:run", NS)
        if para == "18" and len(text_content(p).strip()) <= 1:
            candidates.append(p)
    if not candidates:
        raise RuntimeError("Could not locate the empty title paragraph.")
    p = candidates[0]
    for child in list(p):
        p.remove(child)
    run = ET.SubElement(p, q("hp:run"), {"charPrIDRef": "23"})
    ET.SubElement(run, q("hp:t")).text = title
    arr = make_lineseg()
    arr[0].attrib.update({"vertsize": "1700", "textheight": "1700", "baseline": "1445", "spacing": "1020", "horzsize": "44092"})
    p.append(arr)


def find_body_sublist(root: ET.Element) -> ET.Element:
    for sublist in root.findall(".//hp:subList", NS):
        content = text_content(sublist)
        if "학부모님께" in content and PRINCIPAL in content:
            return sublist
    raise RuntimeError("Could not locate the main body cell.")


def replace_body(root: ET.Element, body_lines: list[str], date_text: str) -> None:
    sublist = find_body_sublist(root)
    for child in list(sublist):
        sublist.remove(child)

    paragraphs = []
    cursor = 0

    def add(text: str = "", para: str = "29", char: str = "26", leading_space: bool = False) -> None:
        nonlocal cursor
        paragraphs.append(make_p(text, para=para, char=char, leading_space=leading_space, vertpos=cursor))
        cursor += paragraph_advance(text, para)

    add("학부모님께", para="19", char="26", leading_space=True)
    add("안녕하십니까?", para="29", char="26")
    add("항상 본교 교육활동에 관심과 협조를 보내주셔서 감사드립니다.", para="29", char="26")
    for line in body_lines:
        para, char = classify_line(line)
        text = line if line.startswith(" ") else line.strip()
        add(text, para=para, char=char)
    add("", para="16", char="25")
    add(date_text, para="18", char="10")
    add("", para="16", char="25")
    add(PRINCIPAL, para="18", char="10")
    sublist.extend(paragraphs)


def update_preview_text(workdir: Path) -> None:
    section = workdir / "Contents" / "section0.xml"
    tree = ET.parse(section)
    text = "<" + "><".join(s for s in re.split(r"\s*\n\s*", text_content(tree.getroot())) if s) + ">"
    preview = workdir / "Preview" / "PrvText.txt"
    preview.parent.mkdir(exist_ok=True)
    preview.write_text(text, encoding="utf-8")


def write_hwpx(workdir: Path, output: Path) -> None:
    if output.exists():
        output.unlink()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        mimetype = workdir / "mimetype"
        if mimetype.exists():
            zf.write(mimetype, "mimetype", compress_type=zipfile.ZIP_STORED)
        for path in sorted(workdir.rglob("*")):
            if path.is_dir() or path.name == "mimetype":
                continue
            zf.write(path, path.relative_to(workdir).as_posix())


def fill(template: Path, title: str, body: Path, output: Path, date_text: str) -> None:
    if not template.exists():
        raise FileNotFoundError(template)
    body_lines = read_body(body)
    if not body_lines:
        raise ValueError("Body file is empty.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="family_notice_") as td:
        workdir = Path(td)
        with zipfile.ZipFile(template) as zf:
            zf.extractall(workdir)
        section = workdir / "Contents" / "section0.xml"
        tree = ET.parse(section)
        root = tree.getroot()
        replace_title(root, title)
        replace_body(root, body_lines, date_text)
        tree.write(section, encoding="utf-8", xml_declaration=True)
        update_preview_text(workdir)
        write_hwpx(workdir, output)


def print_preview(path: Path) -> None:
    with zipfile.ZipFile(path) as zf:
        try:
            data = zf.read("Preview/PrvText.txt")
        except KeyError:
            data = zf.read("Contents/section0.xml")
    print(data.decode("utf-8", errors="replace"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--title")
    parser.add_argument("--body", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--date", default=korean_date())
    parser.add_argument("--preview", type=Path, help="Print preview text from an HWPX and exit.")
    args = parser.parse_args(argv)

    if args.preview:
        print_preview(args.preview)
        return 0
    missing = [name for name in ("title", "body", "output") if getattr(args, name) is None]
    if missing:
        parser.error("Missing required arguments: " + ", ".join("--" + m for m in missing))
    fill(args.template, args.title, args.body, args.output, args.date)
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
