# Round 49 plan: quick dates

The spec is `docs/superpowers/specs/2026-12-16-quick-dates-design.md`. Its §5 (Rulings
950–959) wins over §4 (782–796), and §4 wins over §2 and §3.

Build on the branch's tip after round 47 (it is there). Work test first, one commit per
task, and stage only your own files by explicit path. No data or saving changes, no
migration.

## Task 1 — the widgets (Rulings 755, 782–785, 953, 954, 956)

- `NativeSplitDateTime(AdminSplitDateTime)`: a `DateInput(type="date",
  format="%Y-%m-%d")` and a time input whose `format_value` writes `%H:%M`, or
  `%H:%M:%S` for a value with seconds, with `step` 60 or 1 to match.
- `SessionAdminForm.Meta.widgets` for `starts_at` (plain) and `ends_at`
  (`NativeSplitDateTimeEnd`, with its template from task 2; in this task it may still use
  Django's).
- **Tests:**
  - types, formats, steps, `isinstance(AdminSplitDateTime)`, no `vDateField` or
    `vTimeField`, the boxes' names («Beginn, Datum» …) unchanged;
  - the session pages' media have no `calendar.js` or `DateTimeShortcuts.js` and still
    `core.js`; the Appearance editor still has them;
  - unchanged re-saves (seconds, whole minutes, microseconds) change nothing and send
    no email (`mail.outbox`);
  - German text («21.12.2026», «9.30») still saves;
  - a copy's add page: ISO date and `HH:MM`, no changed fields;
  - re-pin `tests/test_copy_session.py` (Ruling 785) in literals only.

## Task 2 — the end's group, the live region and the time-zone line (Rulings 786, 950, 955, 958)

- `signups/templates/signups/widgets/split_datetime_end.html` and
  `NativeSplitDateTimeEnd.get_context`: the `hidden` «Dauer:» group with four buttons
  (`data-minutes` 60, 90, 120, 180), the empty `role="status"` live region, and the
  three sentences in `data-` attributes.
- The «Wann» fieldset's description: «All times are local time in %(place)s.», the
  place from Ruling 955.
- **Tests:** the markup and its order; `hidden` until the script; the `data-` texts in
  English; a viewer gets the description but no group; the place for `Europe/Zurich`
  and for another zone (`settings.TIME_ZONE = "America/New_York"` → «New York»); the
  description escapes.

## Task 3 — the script (Rulings 787–792, 951, 952, 957)

- `signups/static/signups/admin-dates.js`, at most 2800 bytes, linked per Ruling 951.
- It unhides the group, makes the end's date follow the start's (Ruling 787), adds a
  duration on a tap (Ruling 790's arithmetic, Ruling 957's `HH:MM`), says what it did in
  the live region, and dispatches bubbling `input` and `change` on the end boxes only.
- **Tests:** the cap, `defer`, where the tag is (add, copy, change; not for a viewer,
  not the list), `bubbles` in the text, no words of its own in the script. Where the
  repository already runs scripts in `node` (see round 52's look-code tests and round
  45's note tests), test the follow and duration logic there too.

## Task 4 — the style (Rulings 793, 959)

- In the session change template's own `<style>`: both boxes in Django's text-input look
  at 44 px, date `11rem`, time `8.5rem`, the buttons in the admin's button look at
  44 px, the live region quiet, `.durations[hidden]{display:none!important}`.
- **Tests:** the rules are in the page's `<style>`.

## Task 5 — the browser check and the docs

- On your own server (port 8420, your own SQLite file):
  - 390 and 1440 px, light and dark, Chromium: the add page, a copy's add page and a
    saved session's change page;
  - type a start date: a same-day end follows, a multi-day end does not; the live
    region says so;
  - each duration button sets the end; the end crosses midnight correctly;
  - round 45's note: a duration tap alone shows no note; a new start date shows it;
  - every box and button at least 44 px tall at 390; no sideways scroll; axe finds
    nothing new compared with the page before this round.
- README's organiser section and `docs/test-tour.md`: one or two lines each.
- Spec §6 «Built»: every place where the build differs or adds, as Rulings 960a, 960b, …
  (only the number 960 with letters).

## Notes

- English msgids only. Never run `makemessages` or `compilemessages`, and never stage
  `locale/`. The main session writes the German and proves it red first.
- Run the full suite once at the end, in the background, into a file in the scratchpad,
  and report its last line.
