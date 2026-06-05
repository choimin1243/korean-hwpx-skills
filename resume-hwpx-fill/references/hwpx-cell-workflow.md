# HWPX Cell Workflow

## Field extraction

Treat the text profile as a simple key-value source. Common Korean labels should normalize to:

- `이름`, `성명` -> `name`
- `주민등록번호`, `주민번호` -> `rrn`
- `전화번호`, `휴대폰`, `휴대전화`, `연락처` -> `phone`

Keep raw values exactly as supplied unless the user asks to mask or reformat sensitive fields.

## Cell audit interpretation

The audit CSV columns are:

- `section`: HWPX XML section path.
- `table`: table index within the section.
- `row`: row index within the table.
- `cell`: cell index within the row.
- `text`: visible text collected from the cell.
- `attrs`: HWPX cell attributes such as row/column addresses or spans when present.

Use table/row/cell indexes for deterministic edits. Use `attrs` only as supporting evidence because templates vary.

## Visual confirmation

For each target field:

1. Find the visible label in Hancom Office.
2. Compare it to the audit row.
3. Confirm the destination cell is the blank/input cell beside or below the label.
4. Add that coordinate to a map JSON when the label appears more than once or when merged cells make adjacency ambiguous.

## Hancom automation fallback

If package editing fails or the document uses complex controls that do not expose normal table cells, use Hancom Office automation through `pyhwpx`:

```bash
py -3.12 -m pip install pyhwpx
```

Then open the document visibly, use Hancom's table/cell navigation or search features to locate labels, and save a completed copy. Package-level scripts remain useful for generating the audit CSV and the initial map.
