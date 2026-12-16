# Plan: round 41, a style for the cards

Spec: `docs/superpowers/specs/2026-12-16-card-style-design.md`. It covers Rulings 552–565
and 566–576; where they differ, §6 wins over §3. Write the test first in every task, and
make one commit per task.

This round is built on top of round 40 (always dark). Round 40 brings its migration, its
print fragment in the theme CSS (its Ruling 540), and `Theme.mode`.

German is not part of this plan. German is the compiled default language, so every test
that asserts English text sends `HTTP_ACCEPT_LANGUAGE="en"`.

## Task 1 — the field and the look

- Add `Appearance.CardStyle` and `card_style` (Rulings 552 and 566).
- Add `StoredLook.card_style`, which reaches `EarlierLook` and `SavedStyle` (Ruling 574).
- Add the migration, using the next free number.
- Add `card_style` to `LOOK` after `corners`, and to `Meta.fields` after `corners`.
- Re-pin the `LOOK` tuple in the five tests that quote it (Ruling 575), changing only the
  literal.
- Tests:
  - the defaults;
  - an old earlier look and an old saved style read as soft;
  - `record_earlier_look` stores the value.

## Task 2 — the theme CSS

- Add `Theme.card_style` (default "soft") and `theme_from`'s fallback.
- Add `Theme._card_props(palette)`, emitted next to every `_colours(...)` call: the light
  root, device-dark, `css_for_mode` with `text=True`, and round 40's print fragment
  (Rulings 567–570).
- Outlined:
  - light: `1px solid rgb(text / .30)`, no shadow;
  - dark: `rgb(text / .28)`.
- Bold: `2px solid` the text colour, plus a `4px 4px 0` shadow in `palette.edge`.
- In site.css, the `.card` rule reads the two properties with today's values as
  fallbacks (Ruling 555). Re-measure site.css; it must stay at or under 20200.
- Tests:
  - Soft: theme CSS is byte for byte today's in all modes (golden strings taken before
    the change). The home page and the session page are byte for byte today's.
  - Outlined and bold, in each mode: the exact properties.
  - The visibility measure (Ruling 569): outlined 1.5:1 or more against page and card;
    bold's shadow 3:1 or more. Use the nine ready-made colours, #ffe066 and #111111,
    plain and tinted, light and dark.
  - Programme and poster theme CSS unchanged.
  - No stylesheet sets `box-shadow` or `border` on `.card` without the properties
    (Ruling 572).

## Task 3 — the editor

- In the Shapes fieldset, put `card_style` after `corners` (Ruling 566).
- Add `_CHOICES["card_style"]` for the previews.
- Add `_DIFFERENCES` with three labels in the "earlier look" context (Ruling 573).
- Add `_NOT_IN_A_STYLE` += `card_style`.
- In `change_form.html`, add `data-card_style` on the saved-style and earlier-look
  buttons only (Ruling 574).
- Script: add `"card_style"` to `looks` (Rulings 562, 575). Raise the cap to 15400,
  re-pin the size and SHA, the `looks` literal, the section order and
  `_NOT_IN_A_STYLE`, in exactly the tests Ruling 575 lists.
- Tests:
  - the select and its place;
  - the preview reads the parameter;
  - the description labels;
  - the data attributes are on saved styles and earlier looks, and not on ready-made
    styles.

## Task 4 — README, tour, browser check

- README: one sentence in the design paragraph. Tour: one step in section 2, after
  step 7 (Corners are in step 7's section), and renumber nothing. Add it as «7b» or fold
  it into step 7.
- Browser check (Chromium, your own port and sqlite file; stop your server by PID):
  - all three styles × 320, 390 and 1280px × light and dark;
  - list and picture-card layouts;
  - spotlight on, notice on;
  - the session page and the sent page.
- Check:
  - no sideways scroll;
  - the bold shadow is not clipped;
  - the focus ring on a bold session card stays visible (Ruling 571);
  - the picture inside a bold picture card meets the border cleanly at round corners;
  - print emulation with a dark colour scheme shows the light outline (Ruling 567).
- Run axe-core on each load, and keep the screenshots in the scratchpad.
- Run the full suite. Report the commits, the suite count, the site.css size and any
  deviation from the spec, recorded in the spec as a lettered ruling (576a, …).
