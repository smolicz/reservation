# Round 37: a session in the spotlight

Status: spec. Rulings 454–466. No questions were asked; every open point is decided
below as a ruling.

## 1. Why

A club's programme mixes small weekly sessions with one or two big ones a year: the
summer party, the lantern walk, the family weekend. In a long list by date the big one
sits in its month like any other line, often far down. Event sites let organisers
feature an event for this reason, and design systems give it a separate, larger
spotlight card with a picture and one clear call to action (Harvard's design system:
a 50/50 card "to spotlight key events with bold visuals and focused calls to action").
Home pages should feature only what serves their goal (Carleton's homepage guidance),
so the spotlight holds one session at a time, never a carousel.

## 2. What changes

- On a session's page in the organiser area, a tick **Show in the spotlight**.
- On the home page, under the heading and the category row, a large card **Not to be
  missed** with that session: its picture (or the club's coloured panel), its date and
  time, its place, the start of its description, how many places are left, and a
  button-look **Sign up** (or **Join the waiting list** when full).
- The list below stays as it is, in date order.

## 3. Rulings

- **Ruling 454 — the field.** `Session.spotlight`, `BooleanField(_("show in the
  spotlight"), default=False)`, help text «The next session ticked like this appears
  large at the top of the home page, above the list.». Migration after round 35's
  signups 0012. On the session form it sits directly after the categories. The session
  list gets a filter **In the spotlight** (yes/no); no new list column.
- **Ruling 455 — which session.** The spotlight shows the earliest session among the
  home page's *shown* sessions (upcoming, not cancelled, after the category filter) with
  `spotlight=True`. Several may be ticked: each takes its turn when the one before has
  ended. A full session may be in the spotlight (with the waiting-list wording). It is
  found in the list the view already has; no extra query.
- **Ruling 456 — with the category filter.** A family that chose «Toddlers» sees the
  spotlight only if the spotlight session is in «Toddlers»; otherwise the next ticked
  session that is, or none.
- **Ruling 457 — no twin side by side.** When the spotlight session is also the first
  session of the list below, it is shown in the spotlight only and left out of the list
  (the order stays by date, and a family never sees the same card twice in a row).
  Otherwise it is shown in both places: the list is the full programme. A month left
  empty by this has no heading.
- **Ruling 458 — where.** After the `<h1>` and the category row, before the first month,
  in `<section class="spotlight" aria-labelledby="spotlight-heading">` with
  `<h2 id="spotlight-heading">Not to be missed</h2>`, so the heading order stays h1 → h2.
  Not in the preview mode's absence: the editor's home preview shows it too when the
  ticked session is among the sessions the preview shows.
- **Ruling 459 — the card.** One link (`<a class="card spotlight-card">`) to the session,
  like the other cards; inside it no other interactive element. Contents in order: the
  picture or panel; the date as text in the second colour («Saturday, 19 December ·
  10:00–11:30», using the same date words as the session page); the title in the heading
  font at 1.5rem; the place with the pin icon; the description's first 160 characters
  (`truncatechars`, line breaks folded); the chips (day word, places left / full,
  example); and a `<span class="button">` reading **Sign up** or **Join the waiting
  list**. On screens of 40rem and wider, picture left and text right, half and half
  (the Harvard 50/50 card); narrower, the picture on top at 16:9 with `object-fit:
  cover` and the session's focus point.
- **Ruling 460 — no picture.** Without a picture the left half (or top) is the same
  coloured panel picture cards use (`.session-panel`: the club colour with the header's
  pattern), so the card never looks empty.
- **Ruling 461 — picture loading.** The spotlight picture uses the large picture with a
  `srcset` of small and large and `sizes="(min-width: 40rem) 50vw, 100vw"`, with width
  and height set to avoid layout shift. It is not lazy; with no cover picture on the
  page it gets `fetchpriority="high"`.
- **Ruling 462 — view transitions.** A `view-transition-name` must be unique on a page,
  or the browser drops the transition. The spotlight's picture and date carry none; the
  list copy keeps its names. When Ruling 457 leaves the session out of the list, the
  spotlight picture takes the list's name (`pic-<public id>`) so the picture still flies
  to the session page.
- **Ruling 463 — its own style sheet.** The spotlight's rules live in a new
  `signups/static/signups/spotlight.css`, loaded in the `scripts` block only when a
  spotlight is shown (like `cards.css` for picture cards). `site.css` is not touched (it
  is 4 bytes under its cap). The rules use the existing custom properties, so dark mode,
  the larger text size, the corners, the second colour and forced colours follow by
  themselves; the button span uses the existing `.button` look.
- **Ruling 464 — not elsewhere.** Not in emails, the calendar feeds, the poster, the
  share picture or the printable programme; the session page is unchanged.
- **Ruling 465 — a copy starts without it.** Round 19's **Copy session** does not carry
  the tick over, so a copy a week later never takes the spotlight by surprise.
- **Ruling 466 — the examples.** The example «Lantern crafting» (three weeks ahead, the
  third upcoming example) is ticked, so a new installation shows the spotlight at once
  and it repeats a session further down the list (Ruling 457's both-places case).
  **Remove examples** removes it with the other examples.

## 4. Words

English (source) and German (Swiss, formal «Sie»):

| English | German |
| --- | --- |
| show in the spotlight | im Rampenlicht zeigen |
| The next session ticked like this appears large at the top of the home page, above the list. | Der nächste so markierte Anlass erscheint gross zuoberst auf der Startseite, über der Liste. |
| In the spotlight (list filter) | Im Rampenlicht |
| Not to be missed | Nicht verpassen |
| Sign up | Anmelden |
| Join the waiting list | Auf die Warteliste setzen (existing) |

Existing msgids are reused where they exist (the builder checks «Sign up» and the
waiting-list wording already in the .po before adding new ones).

## 5. Tests (minimum)

- The field, its default, its help text and the migration.
- The spotlight shows the earliest ticked upcoming session; an ended or cancelled one
  never; none ticked, no section.
- With a category chosen: Ruling 456 both ways.
- Ruling 457: the first-in-list case drops it from the list (and an emptied month has no
  heading); the later case shows it twice.
- Exactly one `view-transition-name: pic-<id>` per page in both cases (Ruling 462).
- `spotlight.css` is linked only when a spotlight shows; `site.css` unchanged in size.
- Full session: «Join the waiting list» and the waiting-list chip.
- The copy form starts with the tick off.
- The examples tick «Lantern crafting».
- The editor's home preview shows the spotlight.
- No sideways scroll at 320px with a long title and a long place, standard and larger
  text, list and cards layout (browser check).

## 6. Builder check

A read-only builder check compared the spec with the code. Its findings are decided here;
where a ruling below differs from §3, this section wins.

- **Ruling 467 — the field's place.** On the session form `spotlight` comes after the
  categories box and the **New category** field (`session_fields` in
  `signups/admin.py`, after the `new_category` insertion). `list_filter` becomes
  `["categories", "spotlight"]`, which gives Django's own yes/no filter titled **show in
  the spotlight**. A copy needs no code: `spotlight` is not in `COPIED_FIELDS`, so the
  add form starts with the default (off); only a test pins it (Ruling 465).
- **Ruling 468 — only before it starts.** Ruling 455's candidates are the shown
  sessions that have *not started yet* (`starts_at > now`). A session under way is
  closed for sign-ups, so a **Sign up** button would lead to «closed»; and an all-day
  event would hold the spotlight for hours. The next ticked one takes over at once.
- **Ruling 469 — one function.** `signups/spotlight.py` gets
  `pick_spotlight(rows, now) -> (spot_row | None, rest_rows)`, with `rows` the
  `(session, places_left)` pairs. `rest` is `rows[1:]` when the spot is `rows[0]`
  (Ruling 457), else `rows` unchanged. Both the home view (after `home_filter`) and the
  editor's `home_preview_context` (`theming/admin.py`) call it; the template gets
  `spotlight` (the pair) and `sessions` (the rest). The notice «There are no upcoming
  sessions at the moment.» shows only when there is neither a spotlight nor a list
  (`{% elif not spotlight %}`); with a category chosen the «No sessions in this
  category» notice likewise only without a spotlight.
- **Ruling 470 — the preview.** Ruling 458's last sentence means: the editor's home
  preview shows the spotlight when the ticked session is among the three sessions the
  preview shows; it makes no query of its own.
- **Ruling 471 — the date line.** «{weekday}, {day} · {start}–{end}» with the same
  `date:"l"` and `DATE_FORMAT` as the session page's meta line, as a new msgid
  `{{ weekday }}, {{ day }} · {{ start }}–{{ end }}`; the place gets its own line with the
  pin icon. `daywords` is used only for the chip.
- **Ruling 472 — shared chips.** The chips (day word, example, full or places left) move
  from `home.html` into `signups/_session_chips.html`, used by the list and the
  spotlight. The spotlight shows the «Example» chip too (an example stays marked
  wherever it shows); `test_home_chip_only_on_examples` then counts four.
- **Ruling 473 — the link's name.** The card stays one link. Its name is the title
  (`aria-labelledby` the title's id), its description the date line and the chips
  (`aria-describedby`); the `<span class="button">` is `aria-hidden="true"` (the link is
  the action; the span only shows it). Ids are fixed (`spotlight-title`,
  `spotlight-when`, `spotlight-chips`): there is one spotlight per page.
- **Ruling 474 — its own panel.** The spotlight never uses `.session-panel` (defined in
  `cards.css` with picture-card sizes). `spotlight.css` has its own `.spotlight-panel`
  with the same club-colour background and the header pattern (a
  `spotlight-pattern-<name>` class, the tiles by relative URL like `cards.css`), hidden
  pattern in forced colours.
- **Ruling 475 — the picture's size.** `upcoming_sessions` gets
  `pic_large_h=F("picture__height")` beside `pic_large_w`, so the large picture has its
  width and height. `fetchpriority="high"` only when the page has no cover picture (at
  most one picture on a page has it). The list's first three thumbnails stay as they are.
- **Ruling 476 — view transitions in detail.** The spotlight passes no `vt_name` to
  anything and sets no `view-transition-name` while the session is also in the list.
  When Ruling 457 drops it from the list, the spotlight picture (if any) takes
  `view-transition-name:pic-<public id>;view-transition-class:session-picture`; the date
  then has no flight (a line of text does not morph well into the tile). A panel has no
  name.
- **Ruling 477 — the 50/50 split only where there is room.** In the list layout the
  column is 34rem, too narrow for half and half: there the spotlight always stacks
  (picture on top, 16:9). In the picture-cards layout (64rem column) it splits 50/50
  from 55rem. The section carries `spotlight-wide` when `theme.layout == "cards"`, so
  the rule does not depend on the list being present.
- **Ruling 478 — the style sheet.** `spotlight.css` is linked in the `scripts` block
  when there is a spotlight, independently of `cards.css`; capped at 3000 bytes by a
  test; no absolute URLs (`test_design` scans static files for them). The card copies
  `.session-card`'s colour, no underline and hover border; the title and place get
  `min-width:0; overflow-wrap:anywhere`; the picture gets the dark-mode dimming the
  thumbnails have; the button span gets a border in forced colours. In print the
  picture and panel are hidden and the text stays (the session may be missing from the
  list, Ruling 457).
- **Ruling 479 — waiting-list words.** The button reads the existing «Join the waiting
  list» («Auf die Warteliste setzen»), the chip the existing «Full, waiting list open».
- **Ruling 480 — size of the button.** `.button` is full width in `site.css`; inside the
  spotlight it is `width:auto; align-self:start` so it reads as a button, not a bar, and
  at least 44px high.
- **Ruling 480a — the picture's `sizes` (builder).** Ruling 461's
  `(min-width: 40rem) 50vw, 100vw` predates Ruling 477: the picture is half the card
  only in the picture-cards layout from 55rem, so between 40rem and 55rem it said half
  while the picture fills the column, and a tablet took the small file for a picture
  twice its width. `sizes` follows the layout instead: in the list layout
  `(min-width: 36rem) 34rem, calc(100vw - 2rem)` (the session page's picture), in the
  cards layout `(min-width: 55rem) min(32rem, calc(50vw - 1rem)), calc(100vw - 2rem)`.
- **Ruling 480b — the date line's colour (builder).** The second colour itself can be
  too light for text on a card (a yellow, say). The line takes `--second-edge` (without
  a second colour `--accent-edge`), which keeps 3:1 on cards in both modes, and is set
  as large text (bold, 1.1875rem: 19px, over 14pt) so that 3:1 is enough (WCAG 1.4.3).
- **Ruling 480c — the one link is the title's (browser check).** With the whole card an
  `<a>` named by `aria-labelledby` (Ruling 473), axe 4.14 reports
  `label-content-name-mismatch` (WCAG 2.5.3, level A) on every page: the date, place,
  description and chips are visible text inside the link but not part of its name. The
  card is now `<div class="card spotlight-card">` and the one link is the title,
  `<a class="spotlight-title" id="spotlight-title" aria-describedby="spotlight-when
  spotlight-chips">`, named by its own text; its `::after` covers the card (which is
  `position: relative`), so a click anywhere on it, picture and button span included,
  opens the session. Hover and focus colour the card's border (`:hover`,
  `:focus-within`); the title keeps the site's focus ring. Still one link and nothing
  else to press; the name is the title and the description the date and chips, as
  Ruling 473 wanted.

## 7. After the build

- **Ruling 546 — the filter's title.** Django titles a yes/no filter by the field's label,
  which gave «By show in the spotlight» («Nach im Rampenlicht zeigen»). The filter has its
  own title, «spotlight» («Rampenlicht»): «By spotlight», «Nach Rampenlicht». German: the
  heading «Nicht verpassen», the tick «Im Rampenlicht zeigen», the date line in the
  session page's format.

## 8. Review

A code review of rounds 36 and 37 found nothing serious, and these, fixed:

- **Ruling 548 — a tall picture never stretches the card.** In the picture-cards layout
  from 55rem, a portrait picture set the row's height (a 1200×1600 photo made the card
  683px tall beside 340px of text). The picture now has `height: 0; min-height: 100%`,
  so the text sets the height and the picture is cropped to it (measured: 288px card,
  286px text). The sheet's cap grows from 3000 to 3200 bytes for it.
- The test «no spotlight, no style sheet» now checks the sheet is absent; the README
  names the tick.
- Kept as ruled: the flight from the spotlight takes the list copy's picture when the
  session is in both places (Ruling 476), and the «Sign up» span stays `aria-hidden`
  (Ruling 473; a voice user says the title, the link's name).
