---
name: resume-hwpx-fill
description: Fill Korean resume HWPX templates with personal resume data from text files. Use when Codex needs to inspect a .hwpx resume form, identify table cell positions, visually verify/capture the target cells in Hancom Office, and insert fields such as name, resident registration number, phone number, address, education, career, certificates, or other resume entries into the correct cells while preserving the original template.
---

# Resume HWPX Fill

## Workflow

1. Read the user's source resume data first. For Korean `.txt` files, try UTF-8 before legacy encodings; if Korean text appears corrupted, inspect bytes or rerun with an explicit encoding.
2. Copy the input `.hwpx` template to a new output path before editing. Never overwrite the original unless the user explicitly requests it.
3. Run `scripts/fill_hwpx_resume.py --template <template.hwpx> --profile <resume.txt> --inspect <audit.csv>` to extract table/cell positions without modifying the document.
4. Open the template or output visibly in Hancom Office when available and capture or inspect the page so the target cells can be confirmed. Use the audit CSV to match labels, table index, row index, and cell index to the visible form.
5. If the automatic label match is enough, run the script normally. If a field belongs in a specific cell, create a JSON map and pass `--map <map.json>`.
6. Verify the completed HWPX visually in Hancom Office. Check that values stayed inside the intended cells and that no template labels were replaced accidentally.

## Quick Commands

Inspect only:

```bash
py -3.12 scripts/fill_hwpx_resume.py --template "C:/path/template.hwpx" --profile "C:/path/resume.txt" --inspect "C:/path/cell-audit.csv"
```

Fill a copy using automatic adjacent-cell matching:

```bash
py -3.12 scripts/fill_hwpx_resume.py --template "C:/path/template.hwpx" --profile "C:/path/resume.txt" --output "C:/path/resume-filled.hwpx"
```

Fill using confirmed cell coordinates:

```bash
py -3.12 scripts/fill_hwpx_resume.py --template "C:/path/template.hwpx" --profile "C:/path/resume.txt" --map "C:/path/cell-map.json" --output "C:/path/resume-filled.hwpx"
```

## Cell Map Format

Use a map when visual inspection shows the automatic label-to-next-cell rule is wrong. Indexes are zero-based and match the audit CSV.

```json
{
  "name": {"section": "Contents/section0.xml", "table": 0, "row": 0, "cell": 1},
  "rrn": {"section": "Contents/section0.xml", "table": 0, "row": 1, "cell": 1},
  "phone": {"section": "Contents/section0.xml", "table": 0, "row": 2, "cell": 1}
}
```

Supported built-in field keys are `name`, `rrn`, and `phone`. For extra fields, add them to the text profile as `key: value` and use the same key in the map.

## Visual Verification Notes

- Prefer Hancom Office or pyhwpx/COM automation for visual confirmation because HWPX package edits preserve XML but do not prove layout fit.
- If pyhwpx is available, open the document with a visible Hancom window for confirmation. If automation fails because Hancom COM is not registered, open the file manually and use the audit CSV for cell matching.
- Keep screenshots/captures as evidence while deciding the map, especially for templates with merged cells or repeated labels.
- If multiple cells share the same label, do not guess. Use the audit CSV and visual capture to choose the exact row/cell.

## Script Details

`scripts/fill_hwpx_resume.py` works directly on the zipped HWPX package. It scans `Contents/section*.xml`, finds table cells, writes an audit CSV, and replaces text inside target cells while preserving the rest of the package.

The automatic fill mode is conservative:

- It looks for Korean labels such as `이름`, `성명`, `주민번호`, `주민등록번호`, `전화번호`, `연락처`, `휴대폰`.
- It fills the next cell in the same row when that cell is empty or appears to be an input placeholder.
- It does not edit a row when the target cell already has unrelated content.

Read `references/hwpx-cell-workflow.md` when the template is complex, merged, or requires Hancom automation.
