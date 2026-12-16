# Plan: months side by side on a phone (round 66)

Spec: `docs/superpowers/specs/2026-12-16-months-side-by-side-design.md` (Rulings 2201–2210,
builder check 2221–2228; where they differ, 2221–2228 win). Implementer's own rulings 2250a….

Test first for every task: write the test, run it, see it fail for the right reason, then the
code. Commit per task, staging files by explicit path.

## Task 1 — the markup (2202, 2204, 2206, 2226, 2227, 2228)

- `_month_overview.html`: after the hidden `<h2>`, when `overview.months|length > 1 and not
  preview_mode`, `<div class="month-nav" hidden>` with two `<button type="button"
  class="step">` buttons: «Previous month» and «Next month» as `.vh` text, each with a chevron
  (`aria-hidden="true"`; CSS or a tiny inline SVG). Then `<div class="months">` holding the
  tables. Then the hint as today. The `<section>`'s opening tag unchanged.
- Tests in `tests/test_month_overview.py`: wrapper present with the tables inside; buttons
  present with two or three months, absent with one; `type="button"`, `class="step"`; the
  nav `div` has `hidden`; the words (English, `HTTP_ACCEPT_LANGUAGE="en"`); none in the
  editor's preview (`tests/test_preview_home.py` or the month tests, whichever builds the
  preview context more easily).

## Task 2 — the script tag (2207, 2226, 2227)

- `home.html` scripts block: `<script src="{% static 'signups/month.js' %}" defer></script>`
  inside the overview condition, only with two or more months and not in preview mode.
- `test_on_the_page_differs_only_by_the_overview_the_ids_and_the_sheet`: also strip the
  script tag (Ruling 2226). New tests: no script with one month, no overview, or preview; one
  script with `defer` with two or three months.

## Task 3 — the sheet (2201, 2202, 2203, 2208, 2222–2225)

- `month.css`: `container: month / inline-size` on the box; the grid moves to `.months`;
  the hint's margin; `.month-nav` wrapper rule; inside `@container month (width < 35rem)`:
  `.months` as a flex row with `overflow-x: auto`, `scroll-snap-type: x mandatory`,
  `overscroll-behavior-x: contain`, `scrollbar-width: thin`, `align-items: start`,
  `padding: .375rem`, `margin-inline: -.375rem`, `scroll-padding-inline: .375rem`, gap 1rem;
  tables `flex: 0 0 max(86%, min(100%, 17rem))`, `min-width: 0`, `scroll-snap-align: start`.
- Cap test to 2400 (Ruling 2208). `test_the_grid_cells_and_dots` follows the grid to
  `.months` (Ruling 2223). New: the container declaration, the query, the narrow rules, thin
  scrollbar, no hidden scrollbar. `site.css` untouched (its pinned size and SHA stay green).

## Task 4 — the script (2204, 2205, 2207, 2226)

- `signups/static/signups/month.js`, ≤ 1600 bytes, no words. For each `.month-box` with a
  `.months` row and a `.month-nav`: a `ResizeObserver` on the row shows the nav (`hidden =
  false`) only when `scrollWidth > clientWidth + 1`; the buttons scroll to the previous or
  next table's `offsetLeft` (relative to the row) with `row.scrollTo({left, behavior})`,
  `behavior` `"auto"` when `matchMedia("(prefers-reduced-motion: reduce)")` matches, else
  `"smooth"`; `aria-disabled="true"` at the ends (and removed otherwise), updated on
  `scrollend` if supported else on `scroll` with a `requestAnimationFrame` guard; a click on
  an `aria-disabled` button does nothing. Never wraps. No error if pieces are missing.
- Tests (static): size; no letters that form words a person reads (no string literals other
  than selectors, event names, attribute names and `"smooth"`/`"auto"`); `aria-disabled` and
  never `.disabled`; `prefers-reduced-motion`; `scrollTo`, never `scrollIntoView`;
  `ResizeObserver`.

## Task 5 — browser check (implementer, own server)

Own server on port 8648 with a copy of a demo database in the scratchpad, overview on, two
or three months. 390 and 320 px, light and dark, German: the peek at 390, none at 320; the
nav visible; Next/Previous move one month and set `aria-disabled` at the ends; a swipe
(`row.scrollLeft = …`) updates the states; Tab to a day link in the third month scrolls it
into view and its focus ring is not cut; axe clean; no sideways scroll of the page
(`documentElement.scrollWidth == 390`); picture-cards layout at 1280 px looks as before
(screenshot before and after; months side by side, no nav); list layout at 1280 px gets the
row and the nav. Screenshots in the scratchpad. Stop the server by its PID.

## Task 6 — full suite in the worktree, then report

`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider` (about 11 minutes).
`test_every_string_is_translated` is expected to fail on the two new strings (Ruling 2228):
report it, do not touch `locale/`.
