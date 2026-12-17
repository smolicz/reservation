# Plan: round 88, headings with character

Spec: `docs/superpowers/specs/2026-12-17-headings-with-character-design.md`
(Rulings 4301–4366; §3 binds over §2). Built on top of round 87. Each task test-first.

1. **The look setting.** `Appearance.HeadingStyle`, `heading_style` (16th of `LOOK`),
   `StoredLook`, `Meta.fields`, migration `0035_heading_style` (next free number), look
   codes `look4/` in Python and `look-code.js` (cap 3900 kept), and every test dict, tuple,
   order and code of 4352, in one commit.
2. **The page.** `Theme.heading_style`; base.html's `data-headings` and the headings.css link;
   the sheet of 4328. Tests: Standard byte for byte (the old-lines method of 4350); the
   attribute and link only for Large and Capitals; the sheet's shape and cap.
3. **In Chromium.** 320 and 1280 px, both styles, normal and Larger text, four fonts: no
   sideways scroll; the computed values of 4328; `text-transform` only where 4322–4323
   say; «Straße» as «STRASSE»; a 15-letter title unbroken at 320 px; a long club name
   and title wrap; a long welcome first line stays as typed. Screenshots per 4366.
4. **The editor.** `_CHOICES`, `_DIFFERENCES` (labels), `_NOT_IN_A_STYLE`, the Letters
   fieldset, `data-heading_style` on saved styles and earlier looks, the name in
   `appearance-admin.js` (4343, 4362) with its re-pins; a shuffle keeps the value.
5. **The look sheet.** Round 86's sheet names the style and its sizes (4347).
6. **Words.** README item after Buttons, the test-tour step,
   `tests/test_german_round88.py` xfail (4365).
7. **What the builder decided.** §4 with Rulings 4370a….
