# Round 53 plan: a month at a glance

The spec is `docs/superpowers/specs/2026-12-16-month-at-a-glance-design.md`. Its §4
(Rulings 912–923) wins over §2 and §3.

Build after rounds 51 and 52 have landed (theming migration 0022, and the editor
script). Work test first, one commit per task, and stage only your own files by explicit
path.

## Task 1 — the setting (Rulings 900, 915)

- `Appearance.month_overview` (`BooleanField(default=False)`), with label and help from
  §3. Migration `theming` 0022. `makemigrations --check` must be clean.
- `AppearanceForm.Meta.fields`: add it after the look fields.
- The «Home page» fieldset: `["layout", "month_overview"]`.
- `Theme.month_overview` and `theme_from`.
- `preview_appearance`: copy the saved value and apply `month_overview=0|1`, as
  `logo_alone` does.
- `appearance-admin.js`: send the tick and reload the preview on change, as for
  `logo_alone`. Keep it at 15600 bytes or less, and re-pin its size and SHA-256 where
  Ruling 915 lists.
- **Tests:**
  - the field and its default;
  - not in `LOOK`;
  - saving a style does not carry it;
  - the preview follows `month_overview=1` and `=0`;
  - the pins of Ruling 915.

## Task 2 — the overview's data (Rulings 901, 902, 912, 914, 918, 919, 922)

- `signups/month.py` returns a list of months, at most three, plus whether months were
  cut. Each month has:
  - its first day;
  - its weeks (`calendar.Calendar(0).monthdatescalendar`);
  - for each day:
    - whether it is in the month;
    - whether it is past or today;
    - its sessions (in time order);
    - the anchor, `s-<public_id>` of the first session;
    - the accessible text;
    - up to three dot colours (a hex, or `None` for the club colour).
- **Tests**, covering every case of Rulings 909 and 922:
  - months: 1, 2, 3, and 4 (cut);
  - a month starting on a Sunday and one ending on a Monday;
  - Monday first;
  - a session under way since yesterday;
  - dots: 1, 3, and 5 (three shown);
  - a category colour, and the club's;
  - local dates around Zurich midnight;
  - the names in German and English.

## Task 3 — the page (Rulings 903, 904, 906, 913, 916, 917, 920, 921)

- **`home`:** build the overview from the rows before `pick_spotlight`, only when
  `theme.month_overview` is on. Pass it, and whether the spotlight carries an anchor.
- **`home.html`:**
  - the section after the spotlight, before the list;
  - the `<li id>` only when the overview is on;
  - `month.css` in the `scripts` block, before the motion sheet.
- **`_spotlight.html`:** the `id` on the card only when the overview is on and the list
  left the session out.
- **`month.css` (≤ 1800 bytes):**
  - the grid;
  - cells at least 44 px;
  - dots;
  - today's ring;
  - past days in `--muted`;
  - `:target` outline;
  - `scroll-margin-top`;
  - print hidden;
  - side by side in a wrapping row.
- **The editor preview:** `home_preview_context` builds it the same way.
- **Tests:**
  - with the overview off, the page is byte for byte as before;
  - with it on, the page differs only as Ruling 913 says;
  - the query count is the same on and off;
  - `month.css` loads only when the overview is on;
  - the spotlight-only page;
  - the category filter cases;
  - the cut-months line.

## Task 4 — the browser check (Ruling 910) and the docs

- **The browser check.** Use Playwright on port 8400 with its own SQLite file.
  - Sizes: 390 and 1280 px, list and cards, larger text, light and dark.
  - Cells must be at least 44 px. Nothing may scroll sideways.
  - A tap on a day lands on its row with opacity 1, with motion fade and with rise.
  - Run axe on the home page.
  - Keep the screenshots in the scratchpad.
- **The docs:**
  - README: a paragraph under the home page section.
  - `docs/test-tour.md`: one step.
  - The spec: «What was built», with your own decisions from Ruling 924 on.

## Notes

- English msgids only. The main session writes the German and proves it red first.
- Keep `site.css` unchanged; it has 86 bytes left.
- Each commit message ends with exactly:

  ```
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J
  ```
