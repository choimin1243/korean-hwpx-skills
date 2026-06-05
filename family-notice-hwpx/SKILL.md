---
name: family-notice-hwpx
description: Create Korean elementary school family notice HWPX files from a topic using a saved blank 가정통신문 template and a completed reference example. Use when Codex needs to draft, fill, visually inspect, screenshot, and finalize a Hancom HWPX family notice, especially requests like "주제를 주면 가정통신문 만들어줘", "빈틀로 안내장 작성", "가정통신문 hwpx 완성", or "캡쳐해서 표/행/열 보기 좋게 점검".
---

# Family Notice HWPX

## Workflow

1. Use `assets/family-notice-template.hwpx` as the starting template. Never overwrite it; copy or generate a new output file.
2. Read `references/writing-guide.md` before drafting the notice body. Match the tone, length, and one-page density of `assets/family-notice-reference-complete.hwpx`.
3. Draft a Korean 가정통신문 from the user's topic:
   - title: one formal line, usually ending with `안내`, `협조 안내`, or `운영 안내`
   - opening: let the script add the fixed greeting already used by the school
   - body: 8-16 concise paragraphs or bullet lines, including parent guidance/action items
   - closing: include a polite request and thanks
4. Save the drafted body to a UTF-8 text file, one paragraph or bullet per line. Use `■`, `○`, and ` -` bullet prefixes when helpful.
5. Run `scripts/fill_family_notice.py` to create the HWPX:

```bash
py -3.12 scripts/fill_family_notice.py --title "제목" --body "C:/path/body.txt" --output "C:/path/final.hwpx"
```

6. Open the output in Hancom Office and capture the page. Check that the title, body text, date, and principal line stay inside the intended boxes and that row heights look balanced.
7. If the body overflows, wraps awkwardly, or leaves large empty bands, revise the body file and regenerate. Prefer shortening/rebalancing content over changing the school header or template structure.
8. Deliver only after visual review. Mention the output path and whether the screenshot/layout check passed.

## Layout Rules

- Keep the document to one page unless the user explicitly requests a longer notice.
- Keep the school header, logo, phone, URL, outer table, and principal line unchanged.
- Use short sentences and parent-facing language; avoid dense policy prose.
- Body capacity is limited. Aim for about 900-1,300 Korean characters total, including bullets and date.
- Use no more than four `○` subsections and no more than three ` -` child bullets under each.
- If the visual check shows cramped text near the bottom, reduce bullets before reducing the greeting or closing.

## Commands

Create a notice from the bundled template:

```bash
py -3.12 scripts/fill_family_notice.py --title "디지털 성폭력 예방 및 가정 연계 지도 안내" --body "C:/work/body.txt" --output "C:/work/디지털성폭력예방가정통신문.hwpx"
```

Inspect extracted preview text:

```bash
py -3.12 scripts/fill_family_notice.py --preview "C:/work/디지털성폭력예방가정통신문.hwpx"
```

Use a different template only when the user provides one:

```bash
py -3.12 scripts/fill_family_notice.py --template "C:/path/blank.hwpx" --title "제목" --body "C:/path/body.txt" --output "C:/path/out.hwpx"
```

## Visual Verification

Use Hancom Office for final judgment because HWPX XML edits do not prove rendered layout.

1. Open the generated `.hwpx` visibly.
2. Fit the page to screen and inspect:
   - header logo and school identity remain unchanged
   - title is centered and not clipped
   - body table has balanced top/bottom spacing
   - long bullet lines wrap cleanly
   - date and `인천이음초등학교장` are visible at the bottom
3. Capture the rendered page. If no dedicated screenshot tool is available, use a Windows screenshot command or manual capture.
4. If a row or column looks poor, shorten body text, split a long bullet, or reduce subsection count, then regenerate and re-check.

Read `references/visual-check.md` for a compact checklist and a PowerShell screenshot fallback.
