# Round 47 plan: the session page at a glance

The spec is `docs/superpowers/specs/2026-12-16-session-at-a-glance-design.md`. Its §4
(Rulings 930–938) wins over §2 and §3.

Build on the branch's tip after round 48 (it is there). Work test first, one commit per
task, and stage only your own files by explicit path. No data or saving changes, no
migration.

## Task 1 — the fields under headings and the title box (Rulings 934, 937)

- `SessionAdmin.get_fieldsets`: «Was und wo», «Wann», «Plätze und Eintritt», «Bild».
  `new_category` after `categories` only when it shows today; Ruling 467's order inside
  the first group.
- `headcount_display`, `cancelled_at` and `cancel_reason` leave the fieldsets; keep the
  `headcount_display` method and its `readonly_fields` entry.
- `#id_title{box-sizing:border-box;width:100%;max-width:40rem}` in the change template's
  own `<style>`.
- **Tests:**
  - the fieldsets' names and fields, for an editor and for a viewer, with and without the
    add-category permission, and on the add page and a copy's add page;
  - the three rows are no longer form rows on a saved, a cancelled and a reasoned
    session;
  - the title rule is in the page's `<style>`;
  - re-pin `tests/test_copy_session.py` (picture fieldset index), `tests/test_admin.py`
    (headcount) and `tests/test_tell_families.py` (the two rows) in literals only.

## Task 2 — the card (Rulings 931, 932, 938)

- `render_change_form` adds `context["glance"]` on a saved session's change page: the
  heading, the place, `places_column`'s output for the numbered session, the badges and,
  when called off, the date and the reason.
- The template: the `<section>` first in `{% block form_top %}`, before the example help
  line.
- **Tests:**
  - present only on a saved session's change page (not the add page, not a copy's add
    page);
  - heading with a day word («Heute, …», «Morgen, …») and without one (weekday first);
  - the place; the places cell equals the sessions list's cell for the same session;
  - one extra query, no more (compare the page's query count with and without the card
    by patching it out, or count the `with_numbers` call);
  - open, full with a waiting list, cancelled with and without a reason, example, taken
    place: the right badges, note and lines;
  - what was typed (title, place, reason) is escaped.

## Task 3 — the jobs bar and the sheet (Rulings 930, 933, 936)

- The attendance label choice moves into `signups/daywords.py` and the `coming_up` tag
  uses it (its tests must stay green, its query count unchanged).
- The bar's links and conditions as Ruling 933 lists them.
- The card's rules into `admin-glance.css`; cap 2800 → 3400; the change template links
  the sheet in `extrastyle` after `{{ block.super }}`.
- **Tests:**
  - each state's links, in order, with their `href`s (note page, `#share-heading`, poster,
    attendance);
  - a viewer sees no «Den Familien schreiben»;
  - the label is «Anwesenheit erfassen» today and «Anwesenheitsliste» otherwise
    (English in the test with `HTTP_ACCEPT_LANGUAGE="en"`);
  - the first link has the filled style's selector in the sheet; `min-height:44px`;
  - the sheet's cap and that the change page links it;
  - existing counts of «Plakat», «Teilen» and the attendance link on the change page are
    re-pinned only where the card adds one.

## Task 4 — the notes heading (Ruling 935)

- "Notes sent" → "Notes to the families" in `signups/templates/.../_notes.html`.
- **Tests:** the heading; the write link is still the panel's first line; re-pin
  `tests/test_note.py` and `tests/test_german_round22.py` in literals (the German one
  keeps the old German until the main session refreshes the catalogue: change that
  assertion to the English msgid check or mark what the main session must update, and
  say so in your report).

## Task 5 — the browser check and the docs

- On your own server (port 8410, your own SQLite file, `seed_demo` or the factories):
  - the change page of an open, a cancelled, a past and an example session at 390 and
    1440, light and dark: screenshots, no sideways scroll, every job link at least 44 px
    tall at 390, axe finds nothing new;
  - «Wann» is the second heading on a phone.
- README's organiser section and `docs/test-tour.md`: one or two lines each.
- Spec §5 «Built»: every place where the build differs or adds, as Rulings 940 and on
  (940, 941, …).

## Notes

- German: write only English msgids. The main session fills the German, red first.
- Never run `makemessages` or `compilemessages`, and never stage `locale/`.
- Run the full suite once at the end, in the background, into a file in the scratchpad,
  and report its last line.
