# Plan: round 95, a font of your own

Spec: `docs/superpowers/specs/2026-12-17-a-font-of-your-own-design.md` (Rulings 5001–5012;
§3's 5021–5039 bind over §2; the main session's 5040–5043 bind over both). Built beside round 91,
on the tree with rounds 86–90 (5041). Before task 1, re-measure every cap and line number §3
quotes; if a fact changed, record a Ruling 5060a… in §4. Each task is test-first, one commit per
task; new tests in `tests/test_own_font.py` unless named. `tests/fontfile.py` first (5039).

1. **Fixtures.** Read and copy the builder check's `r95-check/m/fontfile.py` and `m/woff.py` into
   `tests/fontfile.py` (one module, a docstring naming 5039). A test that a generated TTF and WOFF
   open in FreeType.
2. **Storage and checks (5022, 5024–5027).** Fields, `BLOB_FIELDS`, choice "own", migration
   0036; the clean method with the checks in 5024's order, the 4 MB `totalSfntSize` guard, the
   letters of 5026 against U+0378, the name of 5027. Every rejection of 5039 tested.
3. **Serving (5023).** `/brand/heading-font` as the logo, nosniff, CSP, `?v=`, 404, HEAD.
4. **The form and the choice (5028, 5029).** Upload selects "own"; "own" without a file saves
   "same" with 5037's message; the option rendered hidden without a file; remove versus upload.
5. **On the pages (5030, 5031).** `@font-face` «Club headings», `font-weight:100 900`, the
   preload with the file's type, the heading stack; emails' `EMAIL_FONTS` fallback; pages and CSS
   without "own" byte for byte (with a stored but unchosen file too).
6. **Looks, editor sample, sheet (5033–5035).** The earlier-look label; the second `<style>` in
   `extrastyle` only with a file; the sheet's own row, no download link.
7. **Chromium (5038, 5039).** The wide generated font at 320 px (true layout width: hide the
   scrollbars, Ruling 4371a) on home, session and sign-up pages, no horizontal overflow; axe on the
   editor with and without a file; no faux bold (measure a static font at weight 800).
8. **Words (5037, 5042, 5043).** English msgids with translators' comments, xfail German test
   `tests/test_german_round95.py` holding 5037's German, README paragraph, test-tour step.
9. **§4.** What the builder decided (5060a…).
