# Round 80: a status that speaks for itself

The critique found that the chips telling a family whether they can still come depend on
the club's colour: «Heute» is a filled pill in the club colour with an icon and looks like
the «Anmelden» button though it cannot be tapped; with an amber club colour «Heute» and
«Ausgebucht, Warteliste offen» are the same hue; with a green one «Heute» and «Noch 13
Plätze frei» are; and in every look «few places left» and «full, waiting list» share one
amber chip. A parent's first question — can we still come? — should be answered the same
way in every look.

## 1. Fixed meanings, not the club colour (Ruling 3501)

Each state has its own chip: a shape, an icon and a colour that never come from the club
colour: places free (quiet, outline), few places left (amber), full with a waiting list
(its own colour and the clock icon, different from «few left»), full without a waiting
list, called off (red), past (grey). Each colour reads at 4.5:1 as text and 3:1 as an edge
on every page background (plain, glow, paper, the four card styles), light and dark,
forced colours keep the words. The builder check finds the chips' markup and CSS and
proposes the exact colours; the families' and editor's previews follow.

## 2. «Today» is a label, not a button (Ruling 3502)

«Today» (and «Tomorrow», if it exists) is a quiet outlined or text label with its icon, in
the ink colour, never a filled club-colour pill.

## 3. «More sessions» show whether there is room (Ruling 3503)

The «More sessions» cards on a session page show the same availability chip as the home
page's cards, so a full session does not look open.

## 4. When the club colour is close to a status colour (Ruling 3504)

If the club colour's hue is within about 30° of a status colour's (amber, green, red), the
status chip keeps its icon and outline so that it cannot be mistaken for a club-coloured
element. The builder check says whether more is needed.

## 5. Builder check (Rulings 3521–3526)

A read-only builder check walked the code. Its corrections stand: only the day words
(«Today», «Tomorrow», «Happening now», `.chip-soon`) take the club colour; the other chips
already use fixed tokens (`--ok`, `--warn`, `--bad` in site.css), but «few left» and «full,
waiting list» share `--warn`, and «places free» is green, which clashes with a green club
colour. There is no «full without a waiting list» (the waiting list is always open), and
no chip for «called off» or «past» (those pages use notices): this round adds none (3525).
The session page's facts show no chip. The date chips (`_date_chip.html`, «Other dates»,
«All N dates», under picture cards) use the same classes and follow. The month overview,
emails, programme and poster show no status. The editor's home preview renders the real
home page and follows by itself. There are three card styles, and the card is #fff / #1b2225.

- **3521 — a new sheet, fixed colours.** `signups/static/signups/status.css`, linked in
  `signups/templates/signups/base.html` right after site.css (site.css and the theme's
  `<style>` stay byte for byte). Its own cap: 2300 bytes. Nothing in it reads `--accent`,
  `--second`, `--link`, `--accent-edge` or `--on-accent`. The tokens are repeated in the
  three blocks as site.css does (light; `prefers-color-scheme: dark` on screen without
  `data-mode="light"`; `data-mode="dark"` on screen), so print stays light:

  | state | class | icon | light fill / text / edge | dark fill / text / edge |
  |---|---|---|---|---|
  | places free (>3) | chip-free | users | none / var(--text) / var(--border) | same |
  | few left (1–3) | chip-few | alert | var(--warn-bg) / var(--warn) / #8f6400 | var(--warn-bg) / var(--warn) / #d6a02f |
  | full, waiting list | chip-wait | clock | #f1e8fb / #5a2a8c / #7b46b8 | #2c2140 / #dcc6f5 / #b394e2 |

  Every text ≥ 6:1 on its fill; every edge ≥ 3.15:1 on the darkest and lightest page
  background any look can give (67 light and 65 dark backgrounds computed over 8 club
  colours × tint × plain/glow/paper × second colours; the check's numbers are the test's
  expectations). Edges are borders, not inset shadows, so forced colours and print keep
  them. The words are unchanged; the threshold stays 3 (Ruling 580). Rulings 580/581's
  «the same amber, the people icon» and dates-on-one-card's «chip-wait for three or fewer»
  are superseded.
- **3522 — the day words as a quiet label.** `.chip.chip-soon{color:var(--text);background:none;box-shadow:none;padding-inline:0;font-weight:700}`
  in status.css (site.css's pinned rule stays; this one wins). Ink text, its icon in
  `currentColor`, no fill, no edge. Rulings 104/105 («filled with the club colour») are
  reversed.
- **3523 — «More sessions» show whether there is room.** The rows use `chips="all"`; a
  new context key `more_rows` pairs each session with its `places_left` from the rows the
  view already has (no new query); `more_sessions` keeps its type and order. Ruling 518
  («no day word, no places left») is reversed: these rows never have started, so they show
  «Today»/«Tomorrow» when it applies, the availability chip, and «Example».
- **3524 — no hue rule.** Fixed colours, icons and borders make a clash with the club
  colour impossible to mistake; a test asserts the sheet reads no club colour, and a
  screenshot with the amber club colour at 390 shows the three as different things.
- **3525 — no new chips** for «called off» or «past» (notices say it); `chip-ok` and
  `chip-bad` stay in site.css unused by the families' pages after this round.
- **3526 — the manage page.** «On the waiting list» (`.status-waiting`) takes the violet
  of 3521, so «waiting list» looks the same on every page; «waiting for confirmation»
  stays amber.

## 6. What the builder decided (Rulings 3550a–3550j)

- **3550a — the edges' measure.** `tests/test_status_chips.py` recomputes the check's
  backgrounds with `build_palettes` (8 club colours × plain/tinted × plain/glow/paper × 4
  second colours; the cards, each glow's box corners, paper's strongest speck: 67 light,
  65 dark) and asserts every text at 6:1 on its fill and every edge at 3:1 (WCAG's) on all
  of them, and at 4.5:1 on the card the chips sit on. Not 3.15: the amber edge's lowest is
  3.145 (#8f6400 on a glow's corner, #c8c8c8), which the check rounded. Measured in
  Chromium on the card: few left 6.99 (text on fill) and 5.26 (edge) light, 8.84 and 6.86
  dark; waiting list 8.24 and 6.16 light, 9.61 and 6.34 dark; places free 15.95 and 3.69
  to 4.79 (the look's line colour) light, 13.5 and 4.53 dark. The outline chip's ink and
  line keep 4.5:1 and 3:1 on every background of the set (a test).
- **3550b — the edge's pixel comes from the padding.** `.chip:is(.chip-free, .chip-few,
  .chip-wait, .status-waiting)` pads `calc(.35rem - 1px) calc(.75rem - 1px)`, so a chip
  with a border is as big as before and as «Example»: 33.3px high at 390 and 1280.
- **3550c — the date chips.** The roomy state (`date-state chip-free`, «15 left») draws
  nothing: the outline rule is `.chip.chip-free`, and the date chip's own border is its
  outline. Few left and waiting list take the fill and the edge, with `margin-block: -1px`:
  without it their date chips were 48.4px beside 46.4px ones; now all are 46.4px.
- **3550d — the confirmation page's waiting hero is violet too.** By 3526's reason
  («waiting list» looks the same on every page), `[data-outcome="waiting"] .hero-wait`
  takes `--wait`/`--wait-bg`. CSS only; csrf_failure's amber alert hero is unchanged.
- **3550e — the link.** In `base.html` status.css has a line of its own right after
  site.css's (that line is split before `{% if preview_mode %}`), so in the editor's
  preview pick.css now follows status.css. The tests of the sheets' order (cover_style,
  cover_tint, header_edge, month_overview, welcome_headline) and of pick.css's place
  (point_at_the_preview) expect it.
- **3550f — the pinned pages.** `before_round_80` (in `tests/test_card_style.py`, used by
  test_card_style, test_motion and test_dates_on_one_card) takes the new link out (exactly
  once), the chips of «More sessions» rows (refusing a page with an Example there, whose
  old form differs), and maps chip-free to chip-ok, chip-few with the alert icon to
  chip-wait with the people icon, and the date states back. No pinned hash changed.
- **3550g — the row's «example» mode goes.** With 3523 nothing passes `chips="example"`;
  `_session_row.html` keeps `chips="all"` only. `more_rows` is built from the rows by pk;
  the session page asks the database 8 times, as before (a test pins 8).
- **3550h — 3504 needs nothing more.** Screenshots with the amber (#f4a300), green
  (#2e7d32) and red (#d52b1e) club colours, light and dark, plain, glow and paper, soft,
  outline and bold cards, list and picture cards: no status chip takes the club colour,
  and the amber club colour's button (a solid fill, no icon) and the few-left chip (a pale
  fill, dark text, an edge and the warning sign) are different things.
- **3550i — forced colours.** Chromium's emulation only switches the media query (the date
  chips' LinkText border shows it matched); it does not repaint. An approximation (system
  colours, no backgrounds or shadows, borders kept) shows the three availability chips
  keeping their outlines, icons and words and «Today» a plain label. «Example» loses its
  outline there (an inset shadow, as before this round). Print stays light, with edges.
- **3550j — no new words.** No msgid is added or changed (the chips' words are as before),
  so there is no German test file for this round. «Full, waiting list open»
  («Ausgebucht, Warteliste offen») still takes two lines in a list row at 390, as before.

## The code review (Rulings 3552a–3552e)

A read-only code review of ff116a7..r80-wt found no high or medium bug; every contrast it
measured over 240 looks matched 3550a, and the edges held 3:1 over 144 club colours with
every background. Its findings, ruled:

- **3552a — «More sessions» shows a series at a date with room (low).** A kind with several
  dates is one row, and that row showed its next date even when that date was full and
  later ones had room, so the row said «Full, waiting list open» for a series a family can
  still join. The row now shows the kind's first coming date that has a place left (its
  date, day word, chip and link); only when no date of the kind has room does it show the
  next date with its full or waiting-list chip. The home page's cards are unchanged (their
  «More dates» chips already show each date). The query count stays pinned.
- **3552b — violet is a club colour too.** The status tests' colours and the screenshot set
  include a violet club colour (#7b46b8, the waiting list's own edge), so a violet date
  tile next to the violet waiting-list chip is checked.
- **3552c — «Example» and «places free» (accepted).** Both are quiet outlined pills; the
  example marker only shows on the organiser's example sessions, and the words tell them
  apart.
- **3552d — words.** The README says «Today» and «Tomorrow» come with a calendar and
  «Happening now» with a clock.
- **3552e — tidy tests.** `tests/test_status_chips.py` has its imports at the top and its
  lines and blank lines as the other test files.

What the fixes decided:

- **3552f — a series sits where its shown date does.** «More sessions» keeps its order (the
  page's categories first, then by start), and a kind's start is that of the date it shows:
  a series shown at a later date with room moves down among the rows, so their dates stay
  in order. `dates.firsts_with_room` picks the date from the rows the page has, so the page
  still asks the database 8 times (a test with such a series pins it too); `dates.firsts`
  stays the home page's, whose card keeps its next date, full, with its «More dates» chips
  showing the room. No pinned page changes: the pinned programmes (`a_fixed_programme`,
  round 63's 1964 programme) have no kind of three, and every hash holds. The README says
  it under «Dates of a kind».
- **3552g — what has room.** A date with a place left, or without a maximum (a kind's dates
  may differ in their limit): it can always be signed up for. A past, under-way or
  called-off date is never the one shown (the list has no past or called-off date, and
  «More sessions» leaves out what has started), whether the page is another session's or
  one of those dates' own.
- **3552h — violet needs nothing more.** With #7b46b8 among the tests' club colours the set
  is 76 light and 73 dark backgrounds; every text keeps 6:1 on its fill and every edge 3:1
  (on the violet looks alone the lowest edges are 3.31 for few left and 3.87 for the
  waiting list, light, and 4.65 and 4.30 dark). Screenshots at 390, light and dark (paper,
  bold cards, the list, no second colour, so the date tile takes the club colour): the tile
  is a solid violet block with white numerals (dark: near-black on #9d76ca) and no icon;
  the waiting-list chip is a pale pill (dark: #2c2140) with a 1px edge, the clock and its
  words. They share a hue but not a shape, a fill or an icon, and read as different
  things; status.css stays as it is. With a second colour the tile takes that colour.
