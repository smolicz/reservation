# Round 90: the status where you decide («Der Stand, wo man entscheidet»)

Date: 2026-12-17. Rulings 4501–4511; builder check 4521… (§3); main session 4540…;
built 4560a… (§4).

## 1. Why

Round 80 gave the home page a status language: an outline chip while there is room, amber
when few places are left, violet when the session is full and has a waiting list, and never
the club's colour. The language stops at the home page (critique 89, findings 2, 13 and 19;
checked against the code):

- **The session page, where the family decides.** It says the same things in other forms.
  The availability is grey text («Noch 7 Plätze frei») in the card and «7 von 10 Plätzen
  belegt» further down. The capacity bar is filled in the club colour (`.bar::before`,
  `--accent-edge`), so a full session's bar is green in the default look: the colour of
  «go».
- **The date tile.** It stays in the club colour when the session has been called off or
  has taken place.
- **The clock.** It means five things: the time, «läuft gerade», «Wartet auf Bestätigung»,
  «Auf der Warteliste» and «Dieser Anlass hat stattgefunden». A violet chip and an amber
  chip carry the same icon, and so does the time beside them.
- **The organisers' pages** have no status language at all:
  - every «Demnächst» bar is in the link colour, and 15 of 15 with two waiting looks like
    any busy session;
  - «Abgesagt», «Beispiel» and «Im Rampenlicht» are the same grey outline;
  - past sessions in the list carry no mark;
  - at 390 px «Anlass hinzufügen» is the last of four equal grey pills.

This round carries round 80's language to the session page and the organisers' pages, and
gives each state its own icon. It comes after round 89 and builds on its changes (4509).

## 2. Rulings

- **4501 — The session page shows the home page's chip.**
  - **One partial.** The availability part of `_session_chips.html` (the `if places_left == 0
    … elif … endif` chain) moves to a new partial `_room_chip.html`, which `_session_chips.html`
    includes. Home rows and the spotlight render byte for byte as before (their pins prove
    it), so the chip is one partial everywhere it appears.
  - **Under the facts.** In the states open with a maximum and full (the preview's open state
    included), session_detail.html shows `<p class="room-chip">` holding that chip, right
    after `_session_facts.html`. It is outside `.facts`, because `.facts .icon` would grey the
    chip's icon. The phone gets the status right under the date, as the home card had it. The
    full state gets «Ausgebucht, Warteliste offen» there, which round 89 took out of
    `.before-signup` along with the notice.
  - **In the card.** The open card's grey `<p class="hint">Noch N Plätze frei</p>` becomes
    `<p class="room-chip">` with the same chip, right under «Anmelden»: the coloured status
    sits where the family decides. The full card gets no chip, because its heading
    «Warteliste» and round 89's paragraph say it in words.
  - **What it does not show.** No day word, no «Beispiel» chip, and nothing without a
    maximum, for a closed, started, over or called-off session (those have their notice).
  - **The words** are the home page's, so there is no new message. One rule in status.css
    (`.room-chip{margin:.75rem 0 0}`) spaces it.
- **4502 — The bar is filled in the status colour, never the club colour.** `_capacity.html`
  adds one class to the bar: `is-full` in the state full, `is-few` while open with 1–3 places
  left, and none otherwise. status.css (after site.css, same specificity):
  - `.bar::before{background:var(--muted)}` for room, and for a started, over or closed
    session;
  - `.bar.is-few::before{background:var(--few-edge)}`, the amber chip's edge;
  - `.bar.is-full::before{background:var(--wait-edge)}`, the violet chip's edge.

  Every fill was measured against every background a look can draw (16 club colours × plain
  or tinted × plain, glow or paper × 6 second colours = 576 palettes, light and dark). The
  minimum contrast, non-text 3:1:

  | Fill | Light | Dark |
  |---|---|---|
  | muted | 4.50 | 4.51 |
  | few-edge | 3.15 | 3.94 |
  | wait-edge | 3.68 | 3.64 |

  The bar stays `aria-hidden`, and the words above it carry the number. site.css is not
  touched: its `.bar::before` rule and test_design's assertion of it stand, and status.css
  overrides them.
- **4503 — A called-off or past session's tile turns grey.** `_session_facts.html` gives
  `.facts` the class `is-off` when `session.is_cancelled or session.has_taken_place`. The
  rule in status.css:

  `.facts.is-off .date-tile{color:var(--muted);background:none;box-shadow:inset 0 0 0 1.5px var(--border)}`

  The tile becomes an outline in the page's grey, with words at least 4.50 and an edge at least
  3.00 in every look, light and dark. This applies on the session, manage and confirm pages.
  Home rows never show such a session (the list leaves out called-off and ended sessions), so
  `_session_row.html` is untouched. The notice above the facts still says why, so colour
  never says it alone.
- **4504 — The clock is for time. Pending, waiting list and past get their own icons.** There
  are three new icons in `signups/templates/signups/icons/`. Each is drawn as the others are:
  one line, no newline at the end, `class="icon"`, a 24-unit viewBox, 20 px, stroke 2, round
  caps and joins, `aria-hidden` and `focusable="false"`, the drawing inside 2–22:
  - `hourglass.svg`, pending: `<path d="M5 22h14M5 2h14"/><path d="M17 22v-4.17a2 2 0 0 0-.59-1.42L12 12l-4.41 4.41A2 2 0 0 0 7 17.83V22M7 2v4.17a2 2 0 0 0 .59 1.42L12 12l4.41-4.41A2 2 0 0 0 17 6.17V2"/>`;
  - `list-numbered.svg`, waiting list (a list with numbers, where the family is «Nummer N»):
    `<path d="M10 6h11M10 12h11M10 18h11M4 6h1v4M4 10h2M6 18H4c0-1 2-2 2-3s-1-1.5-2-1"/>`;
  - `flag.svg`, has taken place: `<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><path d="M4 22v-7"/>`.

  **The rule: the icon follows the chip's family.** Every violet `chip-wait` and
  `status-waiting` carries the numbered list, and every amber `status-pending` the hourglass.
  The critique's draft gave the hourglass to every pending state. That would put two families
  on one violet chip; the words «noch nicht bestätigt» already say what is pending. What
  changes:
  - **To the numbered list:** «Ausgebucht, Warteliste offen» (`_room_chip.html`), «Auf der
    Warteliste» on the manage page, the manage page's «you joined the waiting list» notice,
    the waiting confirm page's hero (`hero-wait`), and round 89's two violet chips (the sent
    page's «Warteliste» and the manage page's «Warteliste · noch nicht bestätigt»).
  - **To the hourglass:** «Wartet auf Bestätigung».
  - **To the flag:** «Dieser Anlass hat stattgefunden.»
  - **The clock stays** for time: the facts' «When», the rows' time, the poster, the day word
    of a session under way, «Die Anmeldung für diesen Anlass ist geschlossen» and the manage
    page's «has started» notices (both are closed because it started), and the look plan that
    ended.

  A test lists every `icons/clock.svg` include in the templates, so a new one must be added on
  purpose.
- **4505 — The organisers' pages speak the same language.**
  - **The helper.** One helper in `signups/templatetags/organiser.py`, `room(session, now)`,
    returns `"full"` (0 left), `"few"` (1–3 left) or `""`. It gives a state only while sign-up
    is open: a maximum, not started, not called off. The numbers are the list's own
    (`with_numbers`), so no query is added.
  - **Chips.** They are `gl-badge`s with the families' words, so there is no new message:
    - `gl-full` «Ausgebucht, Warteliste offen»;
    - `gl-few` «Noch N Plätze frei» (the same msgid in `ngettext`);
    - `gl-bad` «Abgesagt» in red;
    - a neutral «Hat stattgefunden» for a session that has ended and was not called off (the
      change page card's existing word).

    This challenges the critique's «Ausgebucht · 2 warten», «Noch 3» and «Vorbei». The waiting
    count is already in the numbers line, and one word per state across families' and
    organisers' pages is easier to learn than two.
  - **Where they show:**
    - «Demnächst», after the title (only room states: it lists no past or called-off
      sessions);
    - the sessions list's title cell, with its badges;
    - the change page's card (`_glance`).
  - **Bars.** `.cu-bar span` turns `--body-quiet-color` (Django's grey: #666 light, #d0d0d0
    dark). `.cu-bar.gl-few span` and `.cu-bar.gl-full span` take the amber and violet edges.
  - **Tokens.** admin-glance.css's three token blocks gain `--gl-few`, `-bg`, `-edge`,
    `--gl-full`, `-bg`, `-edge` and `--gl-bad`, `-bg`, with the values of status.css and
    site.css. A test proves they are equal. The `--gl-list` dot for «waiting» turns violet
    (#7b46b8 / #b394e2), the same family.
  - **Measured** on the admin's backgrounds (light #ffffff, #f8f8f8, #e4e4e4, #ffffcc; dark
    #121212, #212121, #1b1b1b, #00363a):

    | Badge or bar | Light | Dark |
    |---|---|---|
    | few badge: text on fill / edge | 6.99 / 4.14 | 8.84 / 5.62 |
    | full badge: text on fill / edge | 8.24 / 4.84 | 9.61 / 5.19 |
    | «Abgesagt» badge: text on fill / edge | 6.00 / 5.42 | 7.42 / 6.57 |
    | few bar on the track | 4.95 | 6.85 |
    | full bar on the track | 5.80 | 6.33 |
    | grey bar on the track | 5.41 (4.52 on #e4e4e4) | 10.44 |
- **4506 — «Anlass hinzufügen» is the sessions list's main button.**
  - `session/change_list.html` puts `{{ block.super }}` (Django's add link) first in
    `object-tools-items`, before «Programm drucken», «Späte Abmeldungen und Nichterscheinen»
    and «Jahr in Zahlen».
  - admin-glance.css:

    `.model-session .object-tools a.addlink{--button-fg:inherit;--object-tools-fg:var(--button-fg);--object-tools-bg:var(--button-bg);--object-tools-hover-bg:var(--button-hover-bg)}`

    This is the admin's main-button pair: the link colour with white in light mode, the club
    colour with its own ink in dark mode. `inherit` undoes base_site.html's white
    `--button-fg` for this one link; that white rule stays for the others.
  - The grey pills keep their size (44 px high below 768 px).
- **4507 — The empty «Zuletzt bearbeitet» box stays: out of scope.** It is Django's own action
  log (Ruling 895), and it is empty only until the organiser's first save. A look card there
  was struck in round 86's builder check, and the editor is one click away. This round does
  not reopen it.
- **4508 — Sheets and caps.**
  - status.css grows from 1517 to about 1790 bytes, within its 2300 cap. test_status_chips's
    allowed variables gain `--muted`.
  - admin-glance.css grows from 3309 to about 4480 bytes. Its cap in
    test_lists_that_fit.py:768 goes from 3400 to 4700.
  - site.css (SHA pin) and every other sheet keep their bytes. There is no script and no look
    setting.
- **4509 — Built on round 89.** This round needs round 89 landed first. Both edit
  session_detail.html, manage.html, confirm_result.html and signup_sent.html, and this round
  builds on these changes of round 89's:
  - the full session's explanation inside the card (4408), which is why the full card gets no
    chip and the chip under the facts carries «Ausgebucht» on the phone;
  - the sent page's and the manage page's violet chips (4402, 4405), which get the numbered
    list;
  - the manage page's calendar condition and confirm form (4405, 4406), which this round
    leaves as they are;
  - the waiting confirm page's buttons (4409), whose hero icon changes here.

  test_moment_of_joy's chain becomes `before_round_89(before_round_90(new))` for the waiting
  outcome.
- **4510 — What stays the same, and how the tests prove it.**
  - **Home pages** (`PAGES_BEFORE`) and **the start page** (`INDEX_BEFORE`: Basteln 15 left, so
    no chip or class) hold with no helper.
  - **Open session pages.** test_card_style and test_dates_on_one_card gain a
    `before_round_90` helper. It takes the `room-chip` paragraph after the facts out and turns
    the card's chip back into the hint, each found exactly once.
  - **Pages for a confirmed sign-up** on an open session keep their bytes: no `is-off`, no
    waiting icon. The round 88 manage template test of round 89 is extended with the icon swap
    for the waiting page.
  - **Tests that move on purpose:**
    - test_status_chips's `chip-wait` clock assertion;
    - test_more_sessions' and test_moment_of_joy's clock lines;
    - test_session_over's notice icon;
    - test_lists_that_fit's `.cu-bar span` link colour (lines 795 and 802), `DOT_COLOURS`'
      `--gl-list` and the cap;
    - the cancelled and past rows of the sessions list.
  - **New tests** in `tests/test_status_where_you_decide.py`:
    - the chip in each state on the session page and in the preview;
    - the bar class per state;
    - `is-off` for called-off and over sessions only;
    - the three icons' shape (one line, the shared attributes, the drawing inside 2–22) and
      the clock allow-list;
    - `room()` at 0, 1, 3 and 4 places left, started, called off and unlimited;
    - the organiser chips, bars and tokens equal to status.css and site.css;
    - the add link first, with its rule.
- **4511 — Words.** No new message: «Noch N Plätze frei», «Ausgebucht, Warteliste offen»,
  «Abgesagt», «Hat stattgefunden» and «Anlass hinzufügen» exist.
  `tests/test_german_round90.py` checks that the organiser pages show them in German. It is
  not xfail, unless the builder has to add a string (then that test is xfail for it alone).
  README: «violet with a clock» becomes «violet with a numbered list», and the organiser
  paragraph names the chips. The test tour gains a step for the session list's chips and add
  button.

## 3. Builder check (Rulings 4521–4539) and what the main session decided

The read-only builder check binds over §2 where they differ; the main session's rulings bind over both.


Read against `/tmp/claude-0/s/869182837240/scratchpad/wt/integ` (f0801e8 = round 85's head; rounds 86–89 are not in
it, so round 89's templates were read from its draft and round 86–88's helpers not at all). Measured here: `measure.py`,
`sweep.py` (palette contrast), `forced.html`/`forced.js` (forced colours), `icons.html`/`icons.png` (the three icons
beside the clock at their drawn size), `admin-*.png` and `s-*.png`, `card-*.png` (a copy of the tree in `repo/`
with a first draft of the chip, the bar and the add link, served on port 8747 and stopped; the checkout was not changed).
Rulings here bind over the draft.

**4521 — The chip on the session page (4501): the markup is as drafted, the CSS is not.**
- `_room_chip.html` holds exactly the `{% if places_left == 0 %}…{% endif %}` chain, written as one file with
  `{% load i18n %}` on the same line as the `{% if`, **no trailing newline**, and the indentation of the lines inside the
  chain kept. `_session_chips.html` keeps the eight spaces and the newline before the include and after it. The home,
  spotlight and More-sessions pins prove byte equality; if one moves, the partial's whitespace is wrong, not the pin.
- Under the facts, inside `.before-signup`: `<p class="room-chip">{% include "signups/_room_chip.html" %}</p>`,
  condition `{% if places_left is not None and state == "open" or state == "full" %}` (Django's `and` binds tighter; do not use
  the `state in "open full"` substring trick). The editor's preview passes `state: "open"`, `places_left: 7` (theming/admin.py:474), so it shows it.
- **The draft's CSS overlaps the calendar link.** Measured: `.facts` has `margin-bottom:1.25rem`, `.add-to-calendar` has `margin:-.75rem 0 1rem`.
  With `.room-chip{margin:.75rem 0 0}` the margins collapse to 1.25rem under the facts and the calendar link's `-.75rem`
  pulls it **12 px up into the chip** (chip 335–369, link 357 at 390 px). Use
  `.room-chip{margin:-.75rem 0 1.75rem}` (chip 8 px under the facts, calendar link 16 px under the chip; measured at 390 and 1280)
  and, for the card, `#signup .room-chip{margin:.75rem 0 1rem}` (12 px under the heading, 16 px above the form; measured). Both rules
  only use no variable at all, so `test_the_sheet_reads_no_club_colour` is unaffected by them.
- In the card the chip replaces `<p class="hint">…places left</p>` for state `open` with a maximum: `<p class="room-chip">{% include "signups/_room_chip.html" %}</p>`.
  The full card has none (its paragraph says it). Accepted redundancy: on a phone the same count appears in the chip under
  the facts, «N von M Plätzen belegt», the bar's «Anmelden · Noch N Plätze frei» and the card's chip; the card's chip is where the
  family decides and is also what a two-column page shows beside the form. Not reduced.
- Tests that break with it: the pinned open session pages (see 4528) and nothing counting «places left» on a session page
  (the counts in test_member_pages.py:205 and test_member_pictures.py:61 are on the home page).

**4522 — (Q4) The bar's colours: measured, and the forced-colours rendering.** The bar sits on the **page** background
(`.capacity` is in `.before-signup`, not in a card) and its track is `var(--bg)`, so the 3:1 test is the fill against `bg`; against the
card too, since the same palette serves the card chip. Measured with `theming.palette.build_palettes` for the nine ready-made styles
(forest, lake, berry, sunshine, coral, slate, alpine, meadow, harbour) × plain/tinted/glow/paper × light and dark (dark is also «always
dark»: it is the same dark palette), and for 72 hues × lightness × tinted × glow × paper × three second colours:

| Fill | vs page, light | vs card, light | vs page, dark | vs card, dark | vs the glow's own two colours (worst) |
|---|---|---|---|---|---|
| `--muted` | 5.51 | 6.20 | 6.73 | 7.23 | 4.51 L / 5.65 D |
| `--few-edge` | 4.68 | 5.26 | 6.38 | 6.86 | 3.83 L / 5.35 D |
| `--wait-edge` | 5.48 | 6.16 | 5.90 | 6.34 | 4.48 L / 4.95 D |

Every cell is above 3. (The nine styles alone: few-edge light ≥ 4.78 on the page, muted ≥ 5.63; the draft's table has lower
minima, 3.15 for few-edge, which I did not reproduce: its muted figure 4.51 equals my worst case on the glow colours. Use the draft's numbers
nowhere in a test: the test computes the minima from the palette code, as the plan says, and asserts ≥ 3.) The track's own edge,
`--border`, is ≥ 3.35 (light) and ≥ 4.4 (dark) on the page in all nine styles.
- **Forced colours** (Chromium, `forcedColors: "active"`, light and dark): today the bar is **invisible**: the track's `box-shadow` is dropped
  and both fills compute to Canvas (`rgb(255,255,255)` / black), with or without this round. The bar is `aria-hidden`, and the numbers («4 von 7 Plätzen
  belegt») and the chips (borders survive) carry the state. **Do not add a forced-colours rule to status.css**: it would add a new
  context, and `test_the_tokens_are_set_as_site_css_sets_its_own` asserts the sheet has exactly three (light, system dark, chosen dark). Print hides `.bar`.
- Class rules: `_capacity.html` gets `class="bar{% if state == "full" %} is-full{% elif state == "open" and places_left <= 3 %} is-few{% endif %}"`
  (`places_left` is an int whenever the block shows; a room state keeps `class="bar"` byte for byte). `.bar::before{background:var(--muted)}`,
  `.bar.is-few::before{…var(--few-edge)}`, `.bar.is-full::before{…var(--wait-edge)}` (after site.css, `(0,1,1)` ties and `(0,2,1)` wins; verified in Chromium).
  site.css and test_design.py:157 (`.bar::before` is `var(--accent-edge)`) stand.

**4523 — (Q4) The grey tile: the class goes on the tile, not on `.facts`.** `.facts.is-off` would turn `class="facts"` into `class="facts is-off"` on
called-off and past pages, which breaks `'<div class="facts">'` / `'class="facts"'` assertions in four tests
(test_within_reach.py:344, test_session_over.py:59, test_saved_titles_links.py:250, test_tell_families.py:715). Put it on the tile instead:
`Session.is_off` (a property: `is_cancelled or has_taken_place()`; no migration), `_session_facts.html` passes `off=session.is_off` to
`_date_tile.html`, which writes `class="date-tile{% if off %} is-off{% endif %}"`. Open, closed and running sessions keep the
tile's bytes. CSS in status.css: `.date-tile.is-off{color:var(--muted);background:none;box-shadow:inset 0 0 0 1.5px var(--border)}`
(`(0,2,0)` beats site.css's `.date-tile` and equals `.session-cards .date-tile`, which only home cards use, and they never show such
a session). Measured: `--muted` on page ≥ 5.51 / on card ≥ 6.20 (light), ≥ 6.73 / 7.23 (dark); `--border` ≥ 3.35 / 3.69 (light), ≥ 4.40 / 4.53 (dark): above 4.5
and 3.0 for words and edge in all nine styles and always dark. Applies where `_session_facts` is included (session, manage, and
the waiting/confirmed confirm pages, which only show facts for a live session). `_session_row.html` is untouched.

**4524 — (Q5) The icons.** Checked against the 14 existing files: all are one line with no trailing newline (last byte `>`), 227–397 bytes,
`class="icon" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"`
(only `tag.svg` adds `icon-tag`). The drafted paths are Lucide's `hourglass`, `list-ordered` and `flag` on the same grid and stroke
(374, 285 and 291 bytes with the shared prefix). **The files are not drawn at 20 px**: site.css:70 sets `.icon{width:1.15em;height:1.15em}`, so a chip's icon is 18.4 px at 16 px text
(larger with Larger text) and a hero's is 2rem. Rendered at both sizes beside clock, users, alert, check and calendar (`icons.png`): the hourglass,
the numbered list and the flag are clearly distinct from each other and from the clock, and none is mistaken for the people, alert or calendar icon; at 18 px
the list's «1 2» is small but reads as a numbered list (two number stubs and three lines). Use as drafted; the flag stays for «has taken place»
(alternatives such as calendar-check clash with the calendar icon).
- **The family rule needs a scope.** «Every `chip-wait` … carries the numbered list» is wrong for the date chips: `_date_chip.html`'s
  `<span class="date-state chip-wait">` has **no icon at all** and must stay without. Scope the test to `<span class="chip chip-wait">` and `<span class="chip status-waiting">` /
  `status-pending`. `csrf_failure.html`'s `hero-wait` is amber with the alert icon and stays.
- Exact replacements: `_room_chip.html` (chip-wait → list-numbered); manage.html `status-pending` → hourglass, `status-waiting` → list-numbered,
  the `data-waiting-notice` notice (line 39) → list-numbered; confirm_result.html's `hero hero-wait` → list-numbered; session_detail.html's
  `state == "over"` notice → flag (the `closed` notice keeps the clock); round 89's sent-page chip and pending-waiting chip → list-numbered.
  Kept as the clock: `_session_facts.html`'s When, `_session_row.html`'s time, the poster, `_session_chips.html`'s running day word, manage.html:95's
  «has started» notice, `theming/…/look_ended.html`'s clock if there is one (check by grep). The allow-list test names each file and count of
  `icons/clock.svg` includes.

**4525 — (Q4) Organisers: where the helper lives, and what the new class does to pinned strings.**
- `room(session)` goes in `signups/organiser.py` (next to `with_numbers` and `fill_percent`, which `admin.py` already imports), not in the template-tag module; the template tag module
  only wraps it for `_coming_up.html` (`{% room_state s as room %}`). Returns `"full"` / `"few"` / `""`: a maximum (truthy, as the list tests it), not started, not called off,
  `left = max(max_people - taken, 0)`, `left == 0` → full, `1..3` → few. `with_numbers` supplies `taken`, so no query is added.
- Chips are `gl-badge`s: `gl-full` «Ausgebucht, Warteliste offen», `gl-few` «Noch N Plätze frei» (`ngettext("%(n)s place left", "%(n)s places left", n) % {"n": n}`, the catalogue's
  msgid exists with these plurals), `gl-bad` «Abgesagt» (the message "Cancelled"), and «Hat stattgefunden» ("Has taken place") neutral, for an ended session that was not called off.
- The bar class goes on the **`.cu-bar` span**: `<span class="cu-bar gl-few" …>`. A room state keeps `class="cu-bar"` byte for byte.
- Tokens: reproduced the draft's table (admin backgrounds #fff #f8f8f8 #e4e4e4 #ffffcc / #121212 #212121 #1b1b1b #00363a): few badge text 6.99 L / 8.84 D, edge ≥ 4.14 / 5.62; full 8.24 / 9.61,
  edge ≥ 4.84 / 5.19; bad 6.00 / 7.42, edge ≥ 5.42 / 6.57; bars as drafted (grey `--body-quiet-color` 4.52 on #e4e4e4, 10.44 dark). A badge's fill is ~1.1:1 against the row, its **border** carries the 3:1 (all ≥ 4.14). `--gl-list`
  violet #7b46b8 / #b394e2 passes `test_each_status_has_its_dot_colour` (≥ 3 on all eight backgrounds).
- **Pinned strings that move** (the draft listed only 795, 802, DOT_COLOURS, the cap and «the cancelled and past rows»): test_lists_that_fit.py:307 and :334 (the cancelled badge becomes
  `gl-badge gl-bad`), :295–298 (the full session's `cu-bar` gains `gl-full`), the past-session rows of the same file and test_german_round47.py:25 only if their session shows the new neutral badge
  in the **list** (it does for an ended, not called-off session), test_session_at_a_glance.py:285 (4 of 4: `cu-bar gl-full`) and :323 (the `_glance` card already has «Has taken place»: unchanged unless the order of badges changes; keep
  Example first, then the state, then the rest), test_german_round48.py:34/40 are unaffected.

**4526 — (Q4 extra) «Anlass hinzufügen» is the main button: verified, one test the draft missed.** In the copy, with `{{ block.super }}` first and the rule appended to admin-glance.css:
light: add link `rgb(180,70,43)` on white 5.45:1 (the other three `rgb(116,116,116)`), dark: `rgb(198,114,94)` with ink `rgb(11,15,16)` 5.48:1; 44 px high at 390 and 26 px at 1280,
as the pills; the Django `+` icon is kept. In dark, `--button-hover-bg` equals `--button-bg` (theme.py:154), so the hover shows no change on that link: accepted (focus ring and underline of Django stay).
`--button-fg:inherit` is needed (base_site.html pins the white one on `.object-tools a`), and the rule's `(0,3,1)` wins. **`tests/test_programme.py::test_session_list_object_tool_before_penalties` (line 826)
asserts `items[:2] == [URL, penalties]` and breaks**: the add link is now first; assert `items[:3] == [add, URL, penalties]`. test_lists_that_fit.py:500's media-query rule and test_organisers_pages_tidy.py's sheet pins are untouched.

**4527 — Sheets, caps and the contexts rule.** status.css: the draft's 1790 bytes plus my two longer `.room-chip` rules ≈ 1,880–1,950, within 2,300; `--muted` joins the allowed variables in
`test_the_sheet_reads_no_club_colour`. All new rules are in the no-media context (see 4522). admin-glance.css ≈ 4,480 → cap 4,700 (test_lists_that_fit.py:768). site.css stays 20,190 bytes
(`test_site_css_is_untouched`), signup-bar.css and every other sheet unchanged.

**4528 — (Q6) Pins that move.** Open session pages gain a chip and the card's chip: `PAGES_BEFORE[("session", "list", "off")]` (test_card_style),
`PAGES_BEFORE_ROUND_63["session page"]` (test_dates_on_one_card), and **test_motion's `PAGES_NONE`** — the draft missed it — which holds `PAGES_BEFORE`'s session page and `("session", "cards", "auto")`;
`test_no_motion_renders_the_pages_byte_for_byte_as_before` (×2 stored values × those two pages). Define `before_round_90(html)` in test_card_style.py: remove `<p class="room-chip">…</p>` after the facts
(exactly once, the page has a maximum and room), turn the card's `<p class="room-chip">` back into `<p class="hint">{n} places left</p>` (exactly once), and drop `class="bar"` additions (none for room);
apply it **first** in each chain (newest change first, before `before_round_88` etc.). Home pages and the spotlight hold with the include (`_session_chips`, `_spotlight`, More sessions), as do
`INDEX_BEFORE` (admin index, Basteln 15 left: no chip, no class), the open pages of tests that compare a page with itself (test_family_answer_form.py:355), every email, the poster, `GOLDEN`.
Pages for a **confirmed** sign-up on an open session keep their bytes (no `is-off`, no waiting icon); the manage page of a pending sign-up gets the hourglass instead of the clock (the round 89 manage test extended, as the draft says).

**4529 — The words.** No new message; checked in the .po: «Ausgebucht, Warteliste offen», «Noch %(n)s Platz/Plätze frei», «Abgesagt», «Hat stattgefunden», «Anlass hinzufügen» (msgid "Add session"; Django's "Add %(name)s" shows
on the list link and is translated by `signups/django_words.py`: check its German in the new test). `tests/test_german_round90.py` is not xfail. No translatable text in the new Python except through `gettext`/`ngettext`.

**4530 — Empty and edge states.** A session without a maximum: no chip, no bar, no class (checked: `_capacity.html` renders only with `places_taken`). Called off, past, closed: no chip (their notice says it), muted bar for closed. A series (eleven dates): the
chip is per page. A 60-character title: the chip is a separate paragraph, nothing wraps against it. 320 px: the chips are short («Ausgebucht, Warteliste offen» wraps to two lines inside its border, as on the home page today). Larger text: chip and icon scale with `em`.
No second colour: the sheet reads no club colour at all. Always dark: the dark tokens. Reduced motion: nothing animates. Focus: no new focusable element in this round except the add link (a real link with the admin's focus style).

**4531 — The editor preview.** `session_detail.html` renders in the editor with `preview_mode`; the chip is drawn there (state open, 7 left), the card's chip too, the bar has no class. Round 86's look-sheet route/preview context is untouched (the preview gains it by template only), as the plan says.

**4532 — Order of work.** 1. `_room_chip.html` and the pins (home byte for byte) before anything else; 2. session page chips + `before_round_90` in all three files (test_card_style, test_dates_on_one_card, **test_motion**); 3. bar; 4. `Session.is_off` + tile; 5. icons + the family rule + clock allow-list + the moved tests (4533); 6. organisers + add link + test_programme; 7. words, docs, full suite; Chromium at 390 and 1280 for the chip spacing, the add link and the contrast list.

**4533 — Why the draft's list of moved tests was wrong in both directions.** Not moving: `test_session_over.py` (its notice test asserts only `"<svg" in notice`; no clock is named), `test_more_sessions.py` (its `OLD_ROW` includes `_session_chips.html`, so the home page is compared with the
same partial; line 36's clock is the row's time). Moving, not in the draft: test_few_places.py::test_each_state_has_its_own_icon (`(2, 2, "chip-wait", "clock")` → `"list-numbered"`, and its docstring), test_status_chips.py:224 (reads `_session_chips.html` for the chip-wait line: now `_room_chip.html` and the list icon) and :254 (the hero in the
waiting branch), test_moment_of_joy.py (the waiting outcome's hero: `before_round_90` beside `before_round_89`), test_programme.py:826, the pinned organiser strings of 4525, test_motion.

**4534 — Things deliberately not done.** No forced-colours rule for the bar (4522); no chip in the full card; no «Beispiel» or day word on the session page's chip; no new script, look setting or migration; no change to `_session_row.html`, `_spotlight.html`, poster, Django's «Zuletzt bearbeitet» (4507 stands).

---

### Every existing test to update (round 90)

- `tests/test_card_style.py::test_soft_renders_the_pages_byte_for_byte_as_before[session-list-off]` (add `before_round_90` first in the chain; define it here).
- `tests/test_dates_on_one_card.py::test_the_pages_without_kinds_are_served_as_before_round_63[session page]` (same helper).
- `tests/test_motion.py::test_no_motion_renders_the_pages_byte_for_byte_as_before` (the two session pages of `PAGES_NONE`, both stored values; same helper).
- `tests/test_status_chips.py`: `test_the_families_pages_use_the_three_states_and_no_green_or_red_chip` (line 224), `test_the_confirmation_pages_waiting_list_hero_is_the_violet_too` (line 254), `test_the_sheet_reads_no_club_colour` (adds `--muted`), `test_the_sheet_stays_within_its_cap` (still 2300; check the size).
- `tests/test_few_places.py::test_each_state_has_its_own_icon[2-2-chip-wait-clock]`.
- `tests/test_moment_of_joy.py`: the two waiting-outcome tests of round 89 get `before_round_90` as well.
- `tests/test_lists_that_fit.py`: `test_the_sheet_stays_within_its_cap` (3400 → 4700), `test_the_index_lost_its_inline_bar_rules_to_the_sheet` (line 795: `var(--link-fg)` → the grey), `test_the_index_is_the_same_page_but_for_the_moved_rules_and_the_link` (line 820, built on `OLD_BAR_RULES` at line 800–802; check whether the old rule text it restores still matches), `test_the_dot_colours_are_set_once_per_theme_and_read_at_3_to_1` (`DOT_COLOURS`: `--gl-list` violet), the tests at :307, :334, :295 (cancelled badge, full bar) and any past-row assertion.
- `tests/test_session_at_a_glance.py` lines 285 and (if the badge order shows) 323; `tests/test_german_round47.py:25` if it lists the sessions-list cell of a past session.
- `tests/test_programme.py::test_session_list_object_tool_before_penalties` (line 826).
- `tests/test_within_reach.py`, `tests/test_session_over.py`, `tests/test_saved_titles_links.py`, `tests/test_tell_families.py`: **not** touched, because the class goes on the tile (4523); if the builder puts `is-off` on `.facts` instead, these four need `class="facts is-off"` and I do not rule that.

Not moving (checked): test_design.py:157 (site.css keeps `.bar::before`), test_session_over.py, test_more_sessions.py, test_day_words.py:138 (the running chip keeps the clock), INDEX_BEFORE, the home pins, every email test.

### What the main session decided

- **4540 — the builder check stands.** Rulings 4521–4539 are accepted in full, including the
  chip spacing, `Session.is_off` for the grey tile, the scoped icon test and `before_round_90` in
  test_card_style, test_dates_on_one_card and test_motion.
- **4541 — forced colours.** The capacity bar stays as it is in forced colours (invisible
  today, as the check found); the chip beside it carries the state in words, so nothing is lost.
  A later round may draw the bar with system colours.
- **4542 — «Zuletzt bearbeitet».** The organisers' start page keeps Django's recent-actions box
  for now (4507); replacing it is left for a later round about the start page.

## 4. What the builder decided (Rulings 4560a…)

Built on 54b6d8c (rounds 84–87 and 89 with their German; round 88 not in the tree). §3 and
4540–4542 were followed; where they left a choice, or where building found something they did not
foresee:

- **4560a — The partial.** `signups/_room_chip.html` is `{% load i18n %}` and the availability chain
  cut out of `_session_chips.html` exactly, from `{% if places_left == 0 %}` to the inner
  `{% endif %}`, with no trailing newline; `_session_chips.html` includes it where the chain stood.
  The home pins (test_card_style, test_dates_on_one_card, test_motion, test_few_places,
  test_status_chips) ran green before and after that commit with no test changed: the home page is
  byte for byte the same.
- **4560b — `before_round_90` also gives the clock back (4528 missed one pin).** The numbered list on
  the violet chip (4504) reaches every home page with a full session: test_dates_on_one_card's 1964
  home pages show the full «Singing» session, so «the home pins hold» was true for the partial only.
  `before_round_90(html, session_page=False)` in test_card_style turns `chip-wait`'s numbered list
  back into the clock on every page; on a session page it also takes out the chip under the facts
  with its line and turns the card's chip back into `<p class="hint">…</p>`, each found exactly once.
  It runs first in each chain (test_card_style, test_dates_on_one_card, test_motion); every pinned
  hash is unchanged. test_moment_of_joy has its own `before_round_90` for the waiting hero (chained
  inside `before_round_89`), test_waiting_list_says_so one for the manage page's three icons.
- **4560c — Where the chips show.** Under the facts when `places_left is not None and state == "open"`
  or `state == "full"`; in the card only while open with a maximum, in place of the grey hint. Called
  off, over, closed and no maximum: no chip. The editor preview draws both (7 left). Spacing as 4521,
  measured in Chromium at 320, 390 and 1280 px: facts → chip 8 px, chip → calendar link 16 px,
  card heading → chip 12 px, chip → first field 16 px.
- **4560d — The bar's class.** `_capacity.html` writes `is-full` for state full and `is-few` for an
  open session with 1–3 left; a session with room keeps `class="bar"` byte for byte, and the preview
  has no class. `.bar::before` turns `--muted`, `.bar.is-few::before` `--few-edge`,
  `.bar.is-full::before` `--wait-edge`.
- **4560e — The grey tile** is 4523 exactly: `Session.is_off`, `off=session.is_off` from
  `_session_facts.html`, `.date-tile.is-off` in status.css. `_session_row.html` and the poster are
  untouched.
- **4560f — The inset edge.** test_status_chips forbade any `box-shadow: inset` in status.css (no chip
  draws its edge that way). The grey tile needs one to keep its size, so the test now asserts that
  `.date-tile.is-off` is the only rule with one.
- **4560g — Icons.** hourglass, list-numbered and flag as 4524 (one line, no newline, the shared
  opening). The clock stays on the poster, the running day word, the facts' time, the home row, the
  manage page's «has started», the closed notice and the notice of an ended look plan; a test lists
  these seven files as the only ones allowed to include the clock.
- **4560h — No `{% room_state %}` tag.** `coming_up` already loops over its sessions in Python, so it
  sets `session.room` and `session.left` there (`room()` and `places_left()` in organiser.py, from
  `with_numbers`); no query is added and the template reads two attributes.
- **4560i — Badges with a kind.** `admin._badges` takes words or `(word, kind)` pairs and writes
  `gl-badge gl-<kind>` for the latter; a plain word keeps `class="gl-badge"` byte for byte.
  `_state_badge(session, now)` gives full, few, «Has taken place» (neutral) or nothing.
- **4560j — The list's order** is Example, then the state, then «In the spotlight»; a called-off
  session shows only «Cancelled», now `gl-bad`.
- **4560k — The bars.** The list's places cell and the change page's card share `places_column`, so
  the card's bar takes `gl-few`/`gl-full` too; «Demnächst» reads `s.room`.
- **4560l — Sizes.** status.css 1517 → 2193 bytes (cap 2300 unchanged); admin-glance.css 3309 → 4569
  bytes, cap 3400 → 4700 (4508, test_lists_that_fit). site.css and signup-bar.css keep their SHA.
- **4560m — The change page's card shows no «Cancelled» badge.** Its error note already says the
  session was called off; the card shows Example and the state badge only for a session that was not
  called off, as before.
- **4560n — No new message.** Every word is an existing msgid (4529); tests/test_german_round90.py
  checks the German on the session page, the list, «Demnächst» and the card, marked xfail as the
  brief asks (all pass today).
- **4560o — Chromium.** Default green, yellow #f2c400 and navy #1f3a5f; light, dark and always dark;
  320, 390 and 1280 px; places free, few, full with a waiting list, called off, past, pending,
  waiting; session, home, manage, organisers' start page and sessions list (279 pages). No overflow.
  Lowest measured: page bar with room 6.62 light / 8.10 dark, few 4.83 / 7.68, full 5.65 / 7.10;
  grey tile words 6.62 / 7.23, edge 4.40 / 4.53; admin badges text ≥ 6.00, edges ≥ 5.26; admin bars
  ≥ 4.95; the add link ≥ 4.91 light / 5.41 dark, first, 44 px high at 320 and 390, 26 px at 1280.
  axe: one finding, `target-size` on Django's own filter links in the sessions list, there before
  this round; not touched.

Tests that moved: test_card_style (`ICON`, `ROOM_CHIP`, `before_round_90`), test_dates_on_one_card
and test_motion (`before_round_90`), test_status_chips (the partial, the numbered list, `--muted`, the
inset rule), test_few_places (the numbered list), test_moment_of_joy (the waiting hero),
test_waiting_list_says_so (the open card's chip; the manage page's icons), test_lists_that_fit (full
bar, «Cancelled» red in English and German, cap 4700, the grey `.cu-bar span`, the violet
`--gl-list`), test_session_at_a_glance (full bar), test_programme (`items[:3]` with the add link
first). Two that §3 did not list, found by the full suite: test_first_steps
(`test_tick_and_progress_fills_use_the_link_colour`: the «Demnächst» bar is the grey now) and
test_year (`test_session_list_object_tool_after_penalties`: `items[:4]`, the add link first). New:
tests/test_status_where_you_decide.py and tests/test_german_round90.py.

## 5. Code review (Rulings 4561a–4561f)

The review rendered 498 pages in five looks (green; yellow with Larger text and Large headings;
navy always dark with Capitals; red on paper with Larger text; violet with a second colour equal
to the few-places edge) at 320, 390 and 1280 px: no sideways scroll, axe clean on the families'
pages, the bar's fill 4.83:1 or more against its track, the grey tile, the icons, the organisers'
badges and «Add session», no N+1 (12 vs 48 sessions), `before_round_90` tight, the hand merge
with round 89's fixes right, the German complete.

- **4561a – «Full» only when it is full (Medium).** A party bigger than the places left waits
  (Ruling 4422) while the session still has room: with 8 of 10 taken, `/sent/?wait=4` showed
  «Full, waiting list open» beside a page that says «2 places left» twice. The sent page shows the
  session's real state: it includes `signups/_room_chip.html` with the session's places left, as
  the session page does (violet only at 0, amber or the outline otherwise); its second step
  already says the party goes on the waiting list. The manage page's sentence for a party that
  would wait says «The session is full at the moment. …» only when no place is left; otherwise
  a new sentence: «Not enough places are left for your party at the moment. When you confirm,
  you are put on the waiting list.» (German by the main session: «Im Moment sind nicht mehr
  genügend Plätze für Ihre Anmeldung frei. Wenn Sie bestätigen, kommen Sie auf die
  Warteliste.»). An xfail test in tests/test_german_round90.py holds it.
- **4561b – Badges on the change page's bar keep an edge (Low).** On the club-coloured heading
  bar of a session's change page, the state badges' fills and edges fall to 2.15–2.80:1 in dark
  and their edges to about 1.1:1 in light. `.session-glance h2 .gl-badge` gets a ring in the
  admin's own page colour, `box-shadow:0 0 0 1.5px var(--body-bg)`, measured at least 3:1 against
  the bar in both modes for the red, green and yellow clubs; the badges' words are unchanged.
  admin-glance.css's cap (4700) holds.
- **4561c – One count in the first screen on a laptop (Low; 4521 revised).** From `60rem`, where
  the open card stands beside the facts, the facts' chip is hidden while the card shows the same
  chip: the chip under the facts carries a class that only the open state sets, and
  session-columns.css hides it in its `60rem` block. On phones both stay (they are a screen
  apart, and the card's is the one beside the button). session-columns.css may grow to 2,100
  bytes (its test names this ruling).
- **4561d – An ended session's notice takes the flag (Low).** On the manage page of a session
  that has taken place, the notice uses the flag icon (Ruling 4504's «a past session»), not the
  clock; a session that has started and not ended keeps the clock. The test's clock allow-list
  stays as it is.
- **4561e – Stale words (Low).** 4560n's «marked xfail» describes the build; c60871a removed the
  mark (the German predates the round). tests/test_first_steps.py's test named
  `…use_the_link_colour` is renamed for what it asserts (the grey bar).
- **4561f – Unchanged.** Forced colours (4541), «Last edited» (4542), the bar's colours, the
  tile, the icons elsewhere, the organisers' list and the German stay as built.
- **4561g – The confirmation email says it the same way (found in the fix wave).** The
  confirmation email (`confirm_body.html` and `.txt`; `full_now` from `would_wait(signup)` in
  signups/messages.py) told a party of 4 at 8 of 10 taken «The session is full at the moment.»
  It uses 4561a's rule: «full» only at 0 places, otherwise 4561a's new sentence (its msgid and
  German already exist). Both parts of the email, tested; the round-89 email pins that assert the
  old wording for a session that still has room are corrected, not the others.

### Built on 4561g (Ruling 4561h)

- **4561h – The email takes the manage page's two facts.** `build_message` reads
  `places_left_if_waiting` once (one SUM, as `would_wait` did) and gives the confirmation's
  templates `would_wait` (the subject's «Waiting list –» and the button «Join the waiting list»,
  as before) and `full_now` (0 places left: «The session is full at the moment. …»; otherwise
  4561a's sentence), the names manage.html uses. Same place in both parts, first after the
  greeting. The new sentence keeps one comment for translators (4461f): manage.html's now names
  the email too; the email's templates point to it. tests/test_status_where_you_decide.py checks
  10/8/4, 4/4/1 and 4/3/2 in both parts, a party that fits, the one SUM and the comment;
  tests/test_german_round90.py the German email (not xfail: the German is in the catalogue).
  Corrected round-89 pins (2 of 4 places left, a party of 3): test_waiting_list's
  `…only_when_the_party_does_not_fit`, test_waiting_list_says_so's `…would_wait_says_so_first`
  and `…the_waiting_email_is_as_before`, whose old templates now render no sentence for that
  party (their `full_now` is false), so it compares without one.
