# Plan: a welcome that speaks up (round 71)

Spec: `docs/superpowers/specs/2026-12-16-a-welcome-that-speaks-up-design.md` (Rulings 2701–2712,
builder check 2721–2733; where they differ, 2721–2733 win). Implementer's own rulings 2750a….
Test first (see each new test fail), commit per task, staging files by explicit path.

## Task 1 — the field (2701, 2702, 2728, 2729)
`Appearance.WelcomeStyle` (plain, headline) with translator comments, `welcome_style` field
(label, help text, default plain), migration `theming/0028_welcome_style`. Tests: default,
choices, labels; not in `LOOK`; `look-mix.js`/`look-code.js` do not name it.

## Task 2 — Theme and the split (2703, 2723)
`welcome_style_of`, `Theme.welcome_style`, `Theme.welcome_words` → `(lead, rest, long)` or None.
Tests: no break, `\n`, `\r\n`, several breaks (the rest keeps its own breaks), a leading blank
line (plain), a 90- and a 91-character first line, plain style → None, no text → None.

## Task 3 — the home page and welcome.css (2704–2707, 2721, 2722, 2730–2732)
The one-line template change and the link before the tint link; `welcome.css` as in 2721
(≤ 800 bytes). Tests: plain markup byte for byte (and the pinned hashes still hold); the
headline markup in each cover style and without a cover, with and without a logo; the `long`
class; HTML in the text escaped in both parts; the link only with the headline and a text; the
scripts block still ends with the tint link when there is one; the CSS rules by pattern.

## Task 4 — the editor (2708, 2724, 2725, 2727)
The form field (required=False, empty = unchanged), the «Your club» section, the preview's
`_CHOICES`, `preview_appearance` and the `text` dict, `appearance-admin.js`'s list (re-pin size
and SHA in every test that pins it; the `COVERS` string and counts). Tests: a POST without the
field keeps the saved value; a POST with headline saves it; the preview address with
`welcome_style=headline` shows the headline; a bad value falls back to the saved one; the
section lists.

## Task 5 — README and the test tour (2712)
English only. Do not touch `locale/`.

## Task 6 — browser check (own server, port 8672)
At 320, 390 and 1,280 px, light and dark: no cover, band, large picture and beside; with a short
first line («Willkommen beim Familienverein!») and a long one (over 90 characters), with a rest
of two lines; with a logo in the card. Measure the lead's font size against the h1, the beside
card's text block against the picture's height at 1,280, no sideways scroll, axe on the home
page (report only new findings). In the editor: switch the choice and see the preview change
without saving. Print preview (emulate print media) of the home page: the lead at 14 pt.
Screenshots (deviceScaleFactor 1) in the scratchpad folder `r71shots/`; look at them.

## Task 7 — full suite in the worktree; report
