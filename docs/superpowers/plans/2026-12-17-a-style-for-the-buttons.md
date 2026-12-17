# Plan: round 84, a style for the buttons

Spec: `docs/superpowers/specs/2026-12-17-a-style-for-the-buttons-design.md` (Rulings
3901–3942; §3 binds over §2). Built on top of round 83. Each task test-first: write the
failing test, see it fail, make it pass, commit.

1. **The field.** `Appearance.ButtonStyle`, `Appearance.buttons` (label, help of 3932),
   `StoredLook.buttons`, `LOOK` gains `"buttons"` last; migration `0032_button_style.py`
   (or the next free number). Re-pin the field-list tests (3940). Test: field, choices,
   help, default, no missing migration.
2. **The look code.** `look3/` (3926) in `look_code.py` and `look-code.js` (cap 3900);
   old codes read as Filled; re-pin every look code in the tests (3940).
3. **The colours.** `button_tint` in `theming/palette.py` (3930) with the surfaces of
   glow and paper; `Theme.buttons`, `buttons_of`, `Theme._button_props` (3923.4). Tests:
   the contrast sweep over about fifteen colours × light/dark × plain/tinted/glow/paper;
   `--btn-*` only for Tinted and Outlined and never in `css_for_mode(text=False)`.
4. **The sheet.** `signups/static/signups/buttons.css` (3924, 3925, 3925a, 3927; cap
   2400), the link and `data-buttons` in base.html. Tests: a Filled page byte for byte as
   before; the link's place; screen-only but forced colours; no `!important`.
5. **The editor.** `_CHOICES`, `_DIFFERENCES`, `_NOT_IN_A_STYLE`, the fieldset after
   `card_style` (3931), `data-buttons` on saved-style and earlier-look buttons,
   `"buttons"` in `looks` of appearance-admin.js (re-pin its length and SHA; cap stays
   17550), look-mix.js (3939, cap +250, re-pin seeded draws), thumbnails (3933). Tests:
   round trips for a saved style, an earlier look and a plan; ready-made buttons carry no
   `data-buttons`; the shuffle's Bold rule.
6. **In Chromium.** The four styles on the session page and the home page with a
   spotlight, light and dark, at 390 and 1280: contrast as computed, the phone bar (opaque,
   visible ring), Outlined main vs secondary line 2:1, no sideways scroll, 52px high.
   Screenshots at deviceScaleFactor 2 under the scratchpad.
7. **Words.** README item **Buttons** after **Edge of the header**, the test tour step;
   `tests/test_german_round84.py` with its tests marked xfail («WAITING for German»): the
   main session writes the German.
8. **What the builder decided.** A §4 in the spec with Rulings 3950a….
