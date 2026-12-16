# Plan: round 42, motion when scrolling

Spec: `docs/superpowers/specs/2026-12-16-scroll-motion-design.md`. It covers
Rulings 583–596 (§3) and 641–654 (§4). Where they differ, §4 wins. Write the test first
in every task, and make one commit per task.

This round is built on top of round 41 (card style, migration 0018). German is not part
of this plan; the main session adds it after landing. German is the compiled default
language, so every test that asserts English text sends `HTTP_ACCEPT_LANGUAGE="en"`.

## Task 1 — the field, the look and the theme

- Add `Appearance.Motion` with `NONE = "none", _("No motion")`, `FADE = "fade",
  _("Fade in")` and `RISE = "rise", _("Rise")`. Put a `# Translators:` comment on Fade
  in and on Rise.
- Add the `motion` field after `card_style`, with the help text of Ruling 583
  (Rulings 583, 644).
- Add `StoredLook.motion` with default "none" and no choices.
- Add migration `0019_motion`, modelled on 0018 (Ruling 654).
- Add `motion` to `LOOK` and `Meta.fields` after `card_style`.
- Add `Theme.motion` (default "none") and `theme_from`'s fallback for unknown values
  (Ruling 641).
- Re-pin the `LOOK` tuples in the six tests that quote them, and the `round_32` list in
  `tests/test_own_styles.py` (Ruling 653). Change only the literals.
- Tests:
  - the defaults;
  - an old earlier look and an old saved style read as "none";
  - `record_earlier_look` stores the value;
  - `theme_from` falls back for an unknown value.

## Task 2 — the sheet and where it loads

- Write `signups/static/signups/motion.css` exactly as Rulings 586, 587 and 652 say:
  - one `@media screen and (prefers-reduced-motion: no-preference)` block holding one
    `@supports (animation-timeline: view())` block;
  - selectors prefixed `[data-motion="fade"]` or `[data-motion="rise"]`;
  - only `.session-list > li`, `.spotlight` and `.subscribe` move;
  - the keyframes start at `opacity: .15` (Rise adds `translate: 0 1.25rem`);
  - each rule is `animation: <name> linear both;`, then `animation-timeline: view();`,
    then `animation-range: entry 0% entry 60%;`.
- Keep the sheet at or under 1200 bytes.
- In `base.html`:
  - add `data-motion="{{ theme.motion }}"` on `<html>` after `data-mode`, only when not
    "none" (Rulings 642, 643);
  - add an empty `{% block motion %}{% endblock %}` right after the scripts block.
- Fill that block in `home.html` and `session_detail.html` only, and only when the
  motion is not "none" and the page is not a preview (Rulings 642, 646).
- `site.css` does not change.
- Tests:
  - With none, the home and session pages are byte for byte today's. Take golden
    strings before the change.
  - With fade and with rise, the page gains exactly the attribute and the link, and the
    link comes after `site.css`, `cards.css` and `spotlight.css`.
  - The sheet's structure, as in Ruling 593 and Ruling 652: no `transform`, no
    `opacity: 0`, the order of the three properties, only the listed selectors, and
    the size cap.
  - No sheet sets a `transform` on the moving elements.
  - `site.css` sets no `overflow` or `overflow-x` on `html` or `body` (Ruling 649).
  - No link on the privacy, 404, sent, confirm, manage and 500 pages, the programme,
    the poster or in emails.
  - A preview has the attribute but no link (Ruling 646).

## Task 3 — the editor

- In the Shapes fieldset, put `motion` after `card_style`.
- Add `_CHOICES["motion"]`.
- Add `_DIFFERENCES["motion"]` right after `card_style`, with "No motion", "Fade in"
  and "Rise" in the "earlier look" context (Ruling 644).
- Add `motion` to `_NOT_IN_A_STYLE`.
- In `change_form.html`, add `data-motion` on the saved-style and earlier-look buttons
  only.
- Script: add `"motion"` to `looks`, after `"card_style"`, and change the comment to
  "carry none of the other six". The cap stays 15400 (Ruling 653).
  - Re-pin the size and the SHA, the nine `looks` literals, the comment pin,
    `_NOT_IN_A_STYLE` in test_text_size and the field order in test_editor_sections.
  - Change only the literals.
- No editor note (Ruling 645).
- Tests:
  - the select and its place;
  - the preview reads the parameter;
  - the earlier-look labels;
  - the data attributes are on saved styles and earlier looks, and not on ready-made
    styles.

## Task 4 — README, tour, browser check

- README: one sentence in the design paragraph.
- Tour: fold one line into the design section, as Ruling 595 says. Say that the
  previews stay still and that the motion is seen on the real home page.
- Browser check (Chromium, your own port and sqlite file; stop your server by PID):
  - Fade and Rise × 390×844 and 1280×900 × light and dark;
  - the list and picture-card layouts, with the spotlight and `.subscribe` showing;
  - the session page's more-sessions rows.
- Measure with real scroll steps (`page.mouse.wheel`), as in Ruling 592:
  - read each row's computed opacity at each step;
  - no row is fainter than .5 once its top edge is more than a fifth of the viewport
    above the bottom;
  - rows already in view on load are at full opacity.
- With reduced motion emulated, nothing is faint and nothing moves.
- Print emulation shows everything at full opacity.
- Fly home → session → home with Rise on, and check that the tile lands in place
  (Ruling 590).
- Run axe-core with reduced motion emulated on each page, and once with motion on after
  scrolling to the bottom (Ruling 650). Keep the screenshots in the scratchpad.
- Run the full suite. Report the commits, the suite count, the sheet size, the script
  size and any deviation from the spec, recorded in the spec as a lettered ruling
  (654a, …).
