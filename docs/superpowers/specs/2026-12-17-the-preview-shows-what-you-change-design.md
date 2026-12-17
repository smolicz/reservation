# Round 93: the preview shows what you change («Die Vorschau zeigt, was Sie ändern»)

Date: 2026-12-17. Rulings 4801–4812; builder check 4821–4839 (§3); main session 4840–4859;
built 4860a… (§4).

## 1. Why

Organisers are volunteers. They learn the editor by changing something and watching the
preview. Most look fields, though, change a part the preview is not showing (critique 89,
finding 16). After «Schaltflächen: Umrandet», the visible 722 px of the light preview shows
the header, the notice, the cover and the welcome card, and no button. The spotlight's button
is about 1,000 px down a page frame that scrolls on its own. The same happens with the second
colour (date tiles), cards against list, the month overview and the card style.

The code agrees:

- **One way only.** Round 65's `pick.js` goes from the preview to the field (a click on a part
  focuses its field). Nothing goes the other way.
- **Every preview starts at the top.** `appearance-admin.js` reloads the previews by setting
  each frame's `src` (300 ms after typing, at once for a choice). A new document starts at the
  top, so after every change the organiser is back at the header, wherever they were looking.
  `compare.js` reloads the frames with `location.replace` and loses the place too.
- **The frames are ours.** They are same-origin admin pages (`xframe_options_sameorigin`; the
  email preview is sandboxed with `allow-same-origin`). `appearance-admin.js` and `compare.js`
  already read their `contentDocument` and `contentWindow`. The editor needs no messages to
  reach into them.

Three smaller gaps:

- **«Neues Erscheinungsbild ausprobieren» is in the middle of the form** (finding 18). The
  template puts it right under the ready-made styles. `look-mix.js` then moves it before
  «Farben» (Ruling 1323), so at 1280 px it lands at y = 2,361 of 6,941, between «Hinweis» and
  «Farben». The other whole-look tools, the ready-made styles, are at the top.
- **«Zuletzt verwendet» entries are walls of text** (finding 18). `earlier_looks_for_row`
  always names the font and the header. It then names every field that differs among the
  saved look and all the looks shown, so one entry carries the differences of the other five.
  An entry reads «Standard · Überschriften wie der Text · Kopfzeile hell · Zweite Farbe
  #1F6F5C · Hintergrund schlicht · …». The thumbnail and the date are there already (round 69).
- **«Grosses Bild» fills a laptop's first screen** (finding 20). `cover.css` gives `.cover-tall`
  `clamp(14rem, 60vw, 34rem)` with at most 70 % of the screen's height. That is 544 px at
  1280 × 800, and «Kommende Anlässe» starts at y = 737 of 800, with no session in view.

## 2. Rulings

- **4801 — The editor reaches into the previews itself, from one new file.**
  - **The file.** A new `theming/static/theming/preview-shows.js`, linked from
    `change_form.html` right after `pick.js`, for everyone who opens the editor. Viewers get
    the overview of 4808. The following of 4803–4805 needs the look fields and does nothing
    without them, as `pick.js` does for a viewer. Members' pages never load it.
  - **Its cap.** The built size rounded up to the next 100 bytes, at most 4,500, pinned in
    `tests/test_preview_shows.py`.
  - **Nothing else grows.** `appearance-admin.js` (17,575 of 17,600 after round 88) and
    `pick.js` are not touched. `pick.js` keeps its nine-key map, its 3,500-byte cap and its
    tests.
  - **How it reaches the frames.** Directly, as `appearance-admin.js` and `compare.js` do:
    `frame.contentDocument` after `load`, `frame.contentWindow.scrollTo`. No `postMessage`
    and no new code in the frames. The frames' pages stay byte for byte the same.
  - **Which frames.** Only the two page previews (`iframe[data-preview-mode]:not([data-fit-height])`).
    The email preview is never scrolled or marked.
  - **What it never scrolls.** The editor page and the preview column. Only the frames'
    own windows move. A test holds the editor's `scrollY` and the column's `scrollTop` while
    following happens.
- **4802 — The map from field to part.** One table, `MAP`, in the new file: a field's name →
  a CSS selector on the home page and one on the session page. The first match in document
  order is the part. These are selectors, not new `data-pick` marks: members' templates are
  untouched, and `pick.js`'s count of `data-pick` holds.

  | Fields | Home page | Session page |
  |---|---|---|
  | `header`, `pattern`, `edge`, `club_name`, `logo`, `logo_upload`, `remove_logo`, `logo_alone` | `.site-header` | `.site-header` |
  | `notice_text`, `notice_until` | `.notice-band` | `.notice-band` |
  | `cover`, `cover_upload`, `remove_cover`, `cover_style`, `cover_tint`, `cover_focus` | `.cover` | — |
  | `welcome_text`, `welcome_style` | `.welcome` | — |
  | `heading_font`, `heading_style` (round 88) | `h1` | `h1` |
  | `corners`, `card_style` | `.spotlight-card, .session-card` | `#signup` |
  | `accent`, `buttons` | `.spotlight .button` | `#signup button` |
  | `second_colour` | `.date-tile` | `.date-tile` |
  | `layout` | `.session-list` | — |
  | `month_overview` | `.month-box` | — |
  | `session_tint` (round 87) | its first session picture | — |

  The rest have no part and keep the place (4804): `background`, `font`, `text_size`,
  `dark_mode`, `motion`, `celebrate`, and every field outside the look. A background or a font
  changes the whole page, so the place the organiser is looking at already shows it. The
  builder confirms round 87's picture selectors and round 88's field name (`heading_style`,
  or `headings` under Ruling 4362).
- **4803 — Following focus.**
  - **When.** A `focusin` anywhere in `#appearance_form`. The field's name is the target's
    `name`, or else the field named by the nearest row class `field-<name>`. That way the
    colour picker, the swatches and round 94's radio cards count too.
  - **What happens.** If the field is in `MAP`, each page preview brings its part into view
    and marks it (4806):
    - when the part is already wholly in view, nothing scrolls;
    - when it fits in the frame, it is centred;
    - when it is taller than the frame, its top goes 2rem below the frame's top.
  - **What focus never does.** It never reloads and never switches the page (4805). On the
    session page a home-only part is simply not shown.
  - **After a click in a preview.** A click there (`pick.js`) focuses the field. The part is
    then already in view, so it is only marked.
- **4804 — Following a change, read from the previews' addresses.**
  - **How it sees a change.** A `MutationObserver` on the page frames' `src`, with
    `attributeOldValue`, compares the old and new query parameters, leaving out `mode`.
  - **Why the addresses.** They change for every way a field can change: by hand, the colour
    picker, the swatches, a ready-made style, one's own style, an earlier look, a pasted code,
    «Try a new look» and «Zurück», a chosen logo or cover. One observer sees them all, with no
    listener on each field and without reading the fields (round 94's radio groups need
    nothing here).
  - **What follows.** After the frame's `load`, by the first rule that applies:
    1. **The page or the whole look changed.** When `page` changed (the page switch), or three
       or more look keys changed at once (a style, an earlier look, a code, «Try a new look»),
       the preview shows the top of the page. This is also what finding 18 asks for after
       «Try a new look». A «Try» that keeps «Schriften» and «Formen und Kopfzeile» changes
       only the colours, so it shows the button, by the next rule.
    2. **One or two keys changed.** The part of the first changed key that `MAP` knows, in
       the table's order, is shown as in 4803 and marked. For text that is being typed
       (`club_name`, `welcome_text`, `notice_text`) the part is shown but not marked, because
       a mark every 300 ms would blink.
    3. **Anything else keeps the place.** No mapped key, the same address again, or a reload
       that did not come from `src` (`compare.js`'s «Gespeichertes Erscheinungsbild zeigen»).
       Each frame then goes back to where it was. The file records each page frame's scroll
       position as it scrolls (a `scroll` listener added on each `load`; `pick.js`'s own
       `window.onscroll` stays) and puts it back after the next load, clamped to the new
       page's height.
- **4805 — A part on the other page.** On a change, not on focus, the part may be missing from
  the shown page: `MAP` has no selector there (the cover on the session page), or the selector
  finds nothing (no spotlight, so no button on the home page). If the other page has it, the
  file presses the page switch's other button once, as the organiser would. `aria-pressed`
  and the reload follow from `appearance-admin.js` as today. The file then shows and marks
  the part after that load, not the top: 4804's first rule is for the organiser's own page
  switch. If neither page has it, the place is kept. The page switch never
  moves by itself on focus, and never twice for one change.
- **4806 — The mark.**
  - **The element.** One `<div id="pick-shown" aria-hidden="true">`, appended to the frame's
    `body` and placed absolutely over the part's box, 6 px larger all round. It takes no
    pointer events, so `pick.js` keeps working under it. A new mark replaces the old one and
    restarts its time. It is removed after 1.6 s.
  - **The style**, in `pick.css` (the frames' sheet, linked only in preview mode):
    - three rings as `box-shadow`: a 3 px gap in `var(--bg)`, a 3 px ring in `var(--link)`,
      then a 2 px ring in `var(--bg)`. `--link` is the club's link colour, at least 4.5:1 on
      the page (more than the 3:1 a graphic needs). The outer ring keeps it apart from a
      coloured band;
    - `border-radius: 6px`, `z-index: 8` (under `#pick-box`'s 9);
    - a fade in and out, only inside `@media (prefers-reduced-motion: no-preference)`. Under
      reduced motion it shows and goes without animation;
    - in forced colours, `outline: 3px solid Highlight` instead of the shadows.
  - **Its cap.** `pick.css` goes from 900 to 1,200 bytes (Ruling 2122's pin).
  - **What it means.** The mark points; it says nothing and is never the only sign of
    anything. It is hidden from screen readers, as `#pick-box` is.
- **4807 — Motion.**
  - **After a load**, every scroll is `behavior: "instant"`. Members' CSS sets no
    `scroll-behavior`; the explicit value keeps it so if a future sheet does.
  - **On focus**, the frame scrolls `"smooth"`, unless the editor matches
    `(prefers-reduced-motion: reduce)` (read in the editor, as `pick.js` does); then
    `"instant"`.
  - Nothing else moves. The mark's fade is the only animation (4806).
- **4808 — «Übersicht» (overview).**
  - **The button.** «Übersicht» (English "Overview"), a toggle with `aria-pressed`, hidden
    until the file runs. It sits right after the page-switch group, outside it, so it stays
    out of the group's name. For editors it is inside `.appearance-preview-tools`, before
    «Gespeichertes Erscheinungsbild zeigen»; viewers get it too. It is styled like the
    compare button by adding `.appearance-overview` to that rule's selectors: 3 px border and
    bold when pressed, so not by colour alone, and the same focus ring. The pressed state is
    kept for the tab in `sessionStorage`.
  - **Pressed.** The file sets `data-overview` on `.appearance-preview-row`, and the editor's
    first inline style block (outside the SHA-pinned `@container` block of
    `test_editor_sections.py`) does the rest:
    - each page preview's box clips (`overflow: hidden`);
    - its frame is laid out at twice the box's width (`inline-size: calc(200% - 4px)`) and
      1,440 px tall, with a 2 px border, then drawn at half size (`transform: scale(.5)`,
      origin top left);
    - negative margins give back the space the transform leaves (`margin-block-end: -720px`).
  - **What it shows.** The page as a laptop shows it: at 1440 px the preview column is about
    456 px wide, so a frame lays out at about 910 px, wider than members' 48rem breakpoint.
    It also shows twice as much of the page in the same 720 px, so header to second session
    fits. It shows finding 20's cover too, which the phone-width previews never show.
  - **Why half, and one above the other.** The critique proposed about 55 % and light and dark
    side by side from 1440 px. Side by side in a 456 px column would show two phone pages
    with the text just as small. The editor already shows the phone page full size, so the
    overview adds the computer page, and light and dark stay one above the other. Half is
    exactly two frames' worth, and the email preview is unchanged.
  - **What still works.** Following (4803–4805) keeps working, since the frames' own windows
    scroll as before. `pick.js`'s clicks work through the transform, because the browser maps
    them into the frame.
- **4809 — «Neues Erscheinungsbild ausprobieren» under «Vorlagen».**
  - **The move.** Delete `look-mix.js`'s line `fields.accent.closest("fieldset").before(box);`
    (47 bytes; the cap stays at round 85's 8,350). The box then stays where the template
    already puts it: right after the ready-made styles section (styles, own styles, recently
    used) and before «Ihr Verein». Ruling 1323's move is struck, and its reason, being next to
    the colours, gives way to finding 18: the box starts a whole look, like the styles above
    it.
  - **The previews.** Back to the top after a press, by 4804's rule 1.
  - **Words.** README's «right above **Colours**» changes.
- **4810 — «Zuletzt verwendet» names only what differs from the saved look.**
  - **What stays.** The thumbnail and «bis {date}» (round 69). A look equal to one of the
    club's styles is still labelled with the style's name alone.
  - **Compared with the saved look only.** Each other label names only the settings in which
    this look differs from the saved look, not every setting that differs anywhere in the
    row. The comparisons are those of `_look_changed` (`_same_accent`, `_same_second`,
    `_heading_of`).
  - **A look equal to a ready-made style** gets the style's name, then its differing
    settings among `_NOT_IN_A_STYLE`.
  - **Any other look** lists its differing settings.
  - **At most three, in a fixed order.** The order, a new `_EARLIER_ORDER`, runs from the
    largest areas down: `header`, `background`, `font`, `heading_font`, `heading_style`,
    `card_style`, `buttons`, `corners`, `second_colour`, `pattern`, `edge`, `layout`,
    `text_size`, `dark_mode`, `motion`. After three comes «und N weitere Einstellungen»
    (singular «und 1 weitere Einstellung»), so a label never needs more than two lines.
  - **The words of each setting.** Today's: `_DIFFERENCES`, `_HEADER_LABELS`,
    `_HEADING_FONT_LABELS`, `_second_label`. The text font, which had a bare name, becomes
    «Schrift: Abgerundet».
  - **The colour.** The club colour stays in the thumbnail and in the visually hidden
    «, Farbe #RRGGBB». When the colour is the only difference, the label is that colour,
    visible: «Farbe #1A7F5A», with today's message and `capfirst`, and it is no longer also
    hidden.
  - **Why the saved look and not the form.** The critique says «the form». The label is
    written by the server when the page is drawn, and at that moment the form is the saved
    look. Following unsaved edits would need script in `appearance-admin.js`, which has no
    room, and labels that change under the pointer.
  - **The order pin.** Test_header_edge's pin of `_DIFFERENCES`' order stays; the new order
    is a separate tuple with its own test.
- **4811 — A large cover leaves room for a session.**
  - **The change.** `cover.css`: `.cover-tall` keeps `clamp(14rem, 60vw, 34rem)`, and its
    cap goes from 70 % to 55 % of the screen's height: `max-height: 55vh; max-height:
    55svh;`. The file stays the same size (1,672 of 1,700).
  - **What it gives.** 440 px at 1280 × 800 (was 544): «Kommende Anlässe» moves up about
    100 px, and the first session's card starts in the first screen. 396 px at 1280 × 720,
    and 422 px on a landscape tablet at 1024 × 768 (was 537).
  - **What it leaves alone.** Phones and portrait tablets: at 390 × 844 the height is still
    234 px (60vw), at 768 × 1024 still 461 px. Large screens: at 1920 × 1080 still 544 px.
  - **No tip.** The look-check tip is not added. «Grosses Bild» is a deliberate choice; a tip
    would stay on the editor for as long as the club keeps it, and still leave the families'
    first screen without a session. The cap fixes the page itself. A spotlight, if there is
    one, follows the welcome card and gains the same 100 px.
  - **Words.** README's «never more than 70 % of the screen's height» becomes 55 %.
- **4812 — Words and tests.**
  - **New English, with German:**

    | English | German |
    |---|---|
    | "Overview" (a toggle button above the editor's previews) | «Übersicht» |
    | "Font: %(font)s" (context «earlier look») | «Schrift: %(font)s» |
    | "and %(count)s more setting" / "and %(count)s more settings" (`npgettext`, context «earlier look») | «und %(count)s weitere Einstellung» / «und %(count)s weitere Einstellungen» |

    Each gets a `# Translators:` comment. None is in an f-string.
  - **The German test.** The implementer writes `tests/test_german_round93.py`, marked xfail
    until the main session writes the `.po`.
  - **Members' pages byte for byte.** No members' template changes, and the frames' HTML is
    unchanged, because the mark is added by script after load. The pinned home and session
    page hashes (`before_round_81` and its kin) pass untouched. The static files are not
    hashed into their addresses, so the new `cover.css` changes no page's HTML. Only a large
    cover's computed height changes.
  - **The tests:**
    - **node:** `MAP`'s keys and selectors, the address diff (page, three or more keys, the
      first mapped key, text keys unmarked, `mode` left out), the size cap;
    - **Django:** the script tag's place and the overview button's markup for editors and
      viewers; the labels of 4810 (style name alone, preset plus at most three, three plus
      «und N weitere», colour alone visible, «Schrift:»); the cover sheet's declarations
      (test_cover_style's pin moves to `55vh`/`55svh`); `pick.css`'s rules and cap;
    - **Chromium** (`needs_chromium`):
      - focus on «Schaltflächen» scrolls both page previews so the spotlight's button is in
        view and marked, while the editor's `scrollY` and the column's `scrollTop` stay
        unchanged;
      - a change to «Zweite Farbe» shows a date tile;
      - «Grosses Bild» chosen on the session page switches to the home page and shows the
        cover;
      - a style press shows the top;
      - a change to «Bewegung beim Scrollen» keeps the place, and so does «Gespeichertes
        Erscheinungsbild zeigen»;
      - under emulated reduced motion, scrolls are instant and the mark has no animation;
      - in forced colours, the outline;
      - «Übersicht» halves the frames, a click in an overview frame still focuses its field,
        and axe finds nothing new on the editor;
      - «Try a new look» comes right after «Zuletzt verwendet»;
      - at 1280 × 800 a large cover is 440 px and the top of the first session card is in
        view; at 390 × 844 it is 234 px.

## 3. Builder check (Rulings 4821–4839) and what the main session decided

The read-only builder check binds over §2 where they differ; the main session's rulings bind over both.


Read-only check of `r93-spec-draft.md` and `r93-plan-draft.md` against `wt/integ` (HEAD 0d30daf, round 85 built;
rounds 86–88 only as specs). Binding over the draft where they differ. Evidence is in `bc93/` (scripts `m1`–`m8`,
`proto/preview-shows.js` = a working prototype run against the live editor, `ov-*.png`). Dev server on 8748 only, stopped.
Django 5.2.20, Chromium via Playwright 1.63.

Short answer: buildable and the idea is sound (the prototype follows focus, follows changes, keeps the place, switches the
page once, and never moves the editor or the column). Four things in the draft are wrong or untrue: «Übersicht» does not
show the computer page at 1280 (764 px < 48rem) and is dropped; `#signup button` is a stepper, not the submit button; the
session page has «—» selectors that make `querySelector("")` throw; and 55 % leaves a 66 px sliver, not a session.

### Answers to the seven questions (round 93 part)

1. **Same-origin, and when.** Yes. Measured at 1280 and 1440: `frame.contentDocument` and `contentWindow.scrollTo` work on both
   page frames and on the email frame (`sandbox="allow-same-origin"`); `preview_view` is `@xframe_options_sameorigin` and
   `require_safe`. All scripts are `defer`, so the frames may already be complete when `preview-shows.js` runs: the file must
   handle `readyState == "complete" && location.href != "about:blank"` at start, as well as `load`. Reloads: `appearance-admin.js`
   sets `frame.src` 300 ms after any field `input`/`change` (selects included, through `reloadSoon`) and at once for swatches,
   styles, uploads, ticks, the page switch (`reloadPreviews`); `compare.js` uses `contentWindow.location.replace` and sets no
   `src`. Every one of them resets the frame to `scrollY = 0`, **even a `src` set to the same address** (measured: 500 → 0).
   A `MutationObserver` on the frame's `src` attribute (with `attributeOldValue`) sees every `src` set, also repeated ones.
   `pagehide` on the frame's window fires for `src`, `location.replace` and reload alike and still reads the old `scrollY`
   (measured 700/900/300). Frames also carry `pick.js`: scrolling the frame only runs its `window.onscroll = soon`, which draws
   nothing while the pointer is outside. Round 70 (sticky column, `max-block-size`, `overflow:auto`) and round 65 do not fight with
   scrolling the frames' own windows: the editor page and the column did not move in any of the 9 prototype scenarios
   (`scrollY` changes seen were Playwright's own native focus scroll, not the script's).
2. **«Übersicht»: dropped** (4827).
3. **55svh cap:** numbers in 4831; the draft's arithmetic is right, but 55 % does not do what it says; 50 % chosen.

### Rulings

- **4821 — How the file reaches the frames (replaces the mechanics of 4801 and 4804).**
  - **Which frames.** `iframe[data-preview-mode]:not([data-fit-height])`, as the draft says. Per frame, kept in a `Map`: the last
    loaded address (`was`), the scroll at `pagehide` (`at`), a `via` flag, a pending key, and the mark's timer.
  - **Start.** `was` is the frame's address when the script runs. A frame that is already complete is treated as loaded at once.
  - **`src` changes.** One `MutationObserver` **per frame** (`observe(frame, {attributeFilter:["src"]})`), not on `body` with
    `subtree` (the editor has other `src`s: swatch images, the cover frames; the prototype threw on them). It only sets
    `via = true`. The change is **not** read from the observer's old/new strings: those differ in form (the first `src` is
    relative, a script-set one absolute) and two sets before one load would lose the first. On `load` the change is read as
    `was` (the previous *loaded* document's `location.search`) against the new document's `location.search`, parsed with
    `URLSearchParams`, `mode` and `page` left out of the key diff. `was` is then replaced.
  - **Every `load`** attaches `w.addEventListener("pagehide", () => (at = w.scrollY))` to the new window. This replaces the
    draft's per-load `scroll` listener and covers `compare.js`'s `location.replace` for free.
  - **First-src parity is a test.** The server's first `src` carries the same 26 keys as the script's (measured: zero differences,
    26 each). After rounds 87/88 the server's `_preview_src` and `previewUrl()` must still carry the same keys, else the first
    change jumps to the top. Pin it: `set(keys of the saved src) == set(keys the script writes)` in Chromium after a no-op change.
  - **No `form.onX = …`.** `preview-shows.js`, like every script after look-code.js, uses `addEventListener` only (Ruling 1326;
    `look-code.js` owns `form.oninput/onchange/onclick`; test_look_mix's «leaves the forms' handlers alone» pins it for look-mix.js
    and the new file gets the same test).
- **4822 — What a load does, in this order (replaces 4804's rules).** For a load that came from `src` (`via`):
  1. a pending key (4832) → show that part, whatever else changed;
  2. `page` differs, or **three or more** keys differ → the top (`scrollTo(0,0)`);
  3. none → the place kept (also for the same address again);
  4. else the first changed key in `ROWS` order that has a row → show it (4824, 4825); if its part is missing here → 4832;
     a key with no row (`motion`, `font`, `text_size`, `dark_mode`, `background`, `celebrate`) → the place kept.
  A load that did **not** come from `src` (`compare.js`, a reload) → the place kept: `scrollTo({top: at, behavior:"instant"})`.
  - **Correction to the draft's «Try» sentence.** «Try» with «Colours» free changes `accent`, `second_colour` and `background`;
    when all three differ it is three keys, so it shows the **top** (which is what finding 18 asked for); when two differ it shows
    the first mapped one (`accent` → the button). The draft's «a Try that keeps Schriften and Formen … shows the button» is true only
    for two keys. A style, a code, an earlier look, a ready-made look all change ≥ 3 keys → top (measured: a style press → `y = 0`).
  - **Boundary.** «Three or more» counts every differing parameter except `mode` and `page` (so `logo=new` counts).
- **4823 — Measured behaviour of the prototype (evidence for 4821–4822).** Run in the live editor at 1440 × 900 with the draft's
  design: focus on «Schaltflächen» → both frames scroll to `y = 755`, the spotlight button at 334 of 722 (centred), mark present;
  `buttons` changed → same; `motion` changed after scrolling to 777 → 777 kept, no mark; a style press → 0; `second_colour`
  typed → the date tile shown and marked; page switch → 0; «Grosses Bild» chosen on the session page → the page switch pressed
  **once** for both frames (click counter 1) and the cover shown; the compare button pressed and released → 400 kept both ways; the
  club name typed → 0, no mark; the colour picker's focus → the button, marked. Zero page errors after the two fixes of 4821 and 4824.
- **4824 — The map: corrections.** Checked against the preview documents (counts of each selector, home and session, with and
  without cover, notice, month overview, cards):
  - `.site-header`, `.notice-band`, `.cover`, `.welcome`, `h1`, `.spotlight-card`, `.session-card`, `.spotlight .button`,
    `.date-tile` (3 on home, **1 on the session page**), `.session-list`, `.month-box`, `#signup` all exist as the draft says.
    `.cover` also finds the beside-picture inside the welcome card; `.welcome` and `.cover` are absent when there is neither
    picture nor welcome text, `.notice-band` when there is no notice, `.month-box` until the box is ticked, `.spotlight*` when no
    session is upcoming: «missing» is the normal case, not an error (below).
  - **`#signup button` is wrong.** The session page has **five** buttons in `#signup` (the steppers come first). Use
    `#signup button[type=submit]` (it carries `data-pick="accent"`).
  - **An empty selector must never reach `querySelector`.** The draft's «—» (no part on that page) is `""` in the table, and
    `document.querySelector("")` throws a SyntaxError that aborted the whole load handler in the prototype. The file tests the
    selector before use.
  - **`session_tint` (round 87, not in `LOOK`)**: home `.spotlight-picture,.session-thumb`, session page `.session-hero`
    (round 87 §4225–4229 names these three classes). A session without a picture finds nothing: the place is kept.
  - **`heading_style`** (round 88, `standard/large/capitals`, a look key) joins the `heading_font` row. `club_name`, `logo*` and the
    pattern/edge keys go to the header as drawn. `layout`: `.session-list` (home only). `corners`, `card_style`:
    `.spotlight-card, .session-card` / `#signup`. `notice_until` has no preview parameter, so it only works on focus.
  - **Order in the table = the order of «the first mapped key»**, as the draft says; the row index is the rank.
- **4825 — Following focus (4803, with the details the builder would guess).**
  - **Name.** `e.target.name`, else the nearest `[class*="field-"]` ancestor's `field-<name>` token (colour picker, swatch, a
    radio card's group, `pick.js`'s focus on a `div[tabindex=-1]`). Rows with several fields carry several `field-` classes on the
    row but one on each `.fieldBox`; the nearest ancestor is right.
  - **Never `scrollIntoView`** (it would move the editor and the column); only `frame.contentWindow.scrollTo`.
  - **Placement.** Wholly in view: no scroll. Shorter than the frame: centred. Taller: its top 32 px down. Measured at 722 px
    frames: the button centres at 334–361.
  - **Behaviour.** `smooth` on focus unless `(prefers-reduced-motion: reduce)` matches in the editor; `instant` after a load. Wait
    for `w.document.fonts?.ready` before measuring after a load: the web fonts (Nunito, Literata …) can reflow text after `load`.
  - **After a click in a preview** (`pick.js` → focus the field → `focusin`): the clicked frame's part is wholly in view, so only
    the mark changes there; the other frame scrolls to the part. That is wanted.
  - **Keyboard.** A Tab through the form scrolls both frames at every stop. Accepted: it is the feature; reduced motion makes it
    instant.
- **4826 — The mark (replaces the geometry of 4806).**
  - **No size change to the element.** The `div#pick-shown` is `position:absolute` at **exactly** the part's box (page coordinates:
    `rect + scroll`), and the rings are `box-shadow` spread only. A bigger element would add horizontal overflow at the frame's
    right edge (384 px frames) and a scrollbar for 2 s; a shadow adds none. The draft's «6 px larger all round» becomes the
    shadow's 3 px gap + 3 px ring + 2 px outer ring (`0 0 0 3px var(--bg), 0 0 0 6px var(--link), 0 0 0 8px var(--bg)`).
  - **Time.** 2000 ms, the same as `pick.js`'s `appearance-picked` (not 1.6 s): the mark is only a pointer and 1.6 s is easily
    missed after a smooth scroll of 300+ ms. It is removed with the element, and the timer is cleared when a new mark replaces it or a
    reload removes the document.
  - **Sheet.** `pick.css` 715 → at most **1,200** bytes (the cap in `test_the_files_keep_to_their_caps` moves from 900). No `url(`
    (`test_neither_file_reaches_out`). Fade only in `@media (prefers-reduced-motion: no-preference)`. Forced colours:
    `outline:3px solid Highlight; box-shadow:none`. `z-index:8` under `#pick-box`'s 9. `pointer-events:none`. `aria-hidden`.
  - **WCAG.** The ring is `--link`, ≥ 4.5:1 on the page, so 1.4.11 (3:1) holds with margin; it is never the only sign (the part
    is scrolled into view). 2.2.2: a 2 s highlight that the user does not wait for needs no pause.
- **4827 — «Übersicht» is dropped from round 93.**
  - **Measured, 1280 × 800 (the laptop of finding 20):** the draft's rule lays the frame out at `2 × column − 4` = **764 px**
    (`iframe.contentWindow.innerWidth`), below members' 48rem (768 px) breakpoint: the frame shows the tablet layout, not the
    computer's. At 1024 it is 661 px. Only from 1440 (column 457 px, layout 907 px) does it show the two-column page. So the claim
    «the page as a laptop shows it» holds only on a 1440 px window, the wide-screen minority. A fix (a fixed 1,100 px layout and a
    script-set scale) needs a `ResizeObserver` and gives a 0.35 scale at 1280, i.e. 5.6 px body text.
  - **Legibility at 0.5 (1440, `ov-1440.png`):** headings, buttons, the date tile and the status chip read; body text is 8 px and
    does not. The overview answers «what does the whole page look like», which following does not, but it is not what finding 16
    complained about (nothing moves).
  - **Clicks are fine:** the prototype hovered the spotlight's button in an overview frame (label «Karten»), clicked it, and the
    editor focused `id_card_style` and lit its row; the wheel scrolled the frame (0 → 300) and not the page. So the transform
    does not break `pick.js`. That is not enough to keep it.
  - **Cost avoided:** the button, `.appearance-overview` in the compare button's rules, the overview rules in the first style
    block, `sessionStorage`, the pressed state, a viewer's script tag, the German «Übersicht», README and test-tour text, the
    axe runs, and ~700 bytes. Following already answers finding 16's «if they change something and nothing moves, they conclude
    it does nothing».
  - **If wanted later** it is its own round: a «Breite Ansicht» toggle with a 1,100 px layout width and a script-set scale, with
    the 1280 numbers above in front of the author.
  - **Consequences for the draft:** 4808, the overview paragraph of 4812, plan task 7, and four lines of the Chromium list
    are struck. `preview-shows.js` is therefore linked **for editors only** (`{% if has_change_permission %}`); a viewer's
    form has no look fields and the file would do nothing. The editor's inline style block and `WIDE_SHA256` are not touched.
- **4828 — The file: place, size, tests.**
  - **Link.** `<script src="…/preview-shows.js" defer>` right after `pick.js`'s tag, editors only. `test_the_editor_links_the_script_after_look_mix_for_everyone`
    needs no change (its `TAG` is pick.js; the new tag is a different file). `test_compare_saved_look.py:156` asserts only
    pick.js < compare.js; place the new tag between them or after compare.js, either holds.
  - **Cap.** The prototype, with comments, is **4,965 bytes**; trimmed of comments about 4,200. Cap: the built size rounded up to
    the next 100, **at most 5,000** (the draft's 4,500 would force the builder to delete the guards of 4821–4825).
  - **It is `defer`.** Frames may be complete already (4821).
  - **Test style of the project for new scripts** (as `test_point_at_the_preview.py`): starts with `"use strict";\n`; no `'`, no
    backtick, no `innerHTML`; every string literal is a name, a selector, a media query or has no letter; `module.exports` for
    node tests; `ROWS`' names equal the set the test lists; no `postMessage`; no `.onX =`.
- **4829 — «Neues Erscheinungsbild ausprobieren» under «Vorlagen» (4809 stands).** Verified: the template already puts the box
  right after the styles' `</section>`, before `<p class="appearance-jump">` and `{{ block.super }}`; `look-mix.js` line 139
  `  fields.accent.closest("fieldset").before(box);` is the only thing that moves it. Deleting the line takes the file from 8,321 to
  **8,274** bytes (47, as the draft says; the line is 48 characters plus its newline). Cap 8,350 stays (pinned in
  test_look_mix, test_button_style, test_header_edge). The harness in test_look_mix.py (`closest`, `moved`) loses its fieldset
  stand-in. README line 457 («right above **Colours**») changes. The box's pressing «Try» returns the previews to the top by 4822
  when ≥ 3 keys changed; otherwise as 4822 says.
- **4830 — «Zuletzt verwendet» (4810 stands, with these confirmations).** `earlier_looks_for_row(saved, styles)` is called with
  `saved` (admin.py:812), the saved look, so «compared with the saved look» is what `current` already is; the change is that
  `differing` is today computed over *the saved look and all shown rows*, and becomes per row. The base parts «font + header»
  are no longer always printed, so every label that listed them changes. `_EARLIER_ORDER` has 15 names; with `accent` (the
  visible «Farbe #RRGGBB» rule) that covers all 16 `LOOK` keys after round 88. New strings as in 4834. The `# Translators:`
  comments say «font of the page» for «Schrift:» to keep it apart from «Überschriften».
- **4831 — A large cover leaves room for a session: 50 %, not 55 %.**
  - **Measured** with `cover_style=tall` in the preview view (a real home page) at the viewport heights below; `cover` = the cover's
    height, `spot` = the top of the spotlight card, `h1` = «Kommende Anlässe»:

    | viewport | now (70) | 55 % | 50 % (computed) |
    |---|---|---|---|
    | 1280 × 800 | cover 544, h1 746, spot 838 (not in view) | 440, h1 642, spot **734** (66 px of the card visible) | 400, spot 694 (106 px, the date line) |
    | 1280 × 720 | 504, spot 798 | 396, spot 690 (30 px) | 360, spot 654 |
    | 1366 × 768 | 538, spot 832 | 422, spot 716 | 384, spot 678 |
    | 1440 × 900 | 544, spot 838 | 495, spot 789 | 450, spot 744 |
    | 1920 × 1080 / 1080 × 1920 | 544 | 544 (unchanged) | 540 / 544 |
    | 390 × 844 / 320 × 568 | 234 / 224 | unchanged | unchanged (60vw and `14rem` win) |
    | 844 × 390 (phone landscape) | 273 | 215 | 195 |

    So: the draft's arithmetic is right (440 / 396 / 422; 234 at 390 × 844; 544 at 1920 × 1080), phones in portrait and tall
    monitors do not change, and no existing test measures a cover's height (the only pin is the declaration list in
    `test_cover_style.py::test_the_large_picture`). But at 1280 × 800 the first session starts at y = 734 of 800 with 66 px
    showing, and in a real 1280 × 720 browser window (~650 px) nothing of it shows: the draft's «the first session's card starts
    in the first screen» is only a sliver.
  - **Ruling.** `.cover-tall { height: clamp(14rem, 60vw, 34rem); max-height: 50vh; max-height: 50svh; }`. 50 % shows the
    spotlight's date line at 1280 × 800; the picture is still twice the band's 196 px; the file stays 1,672 of 1,700.
  - **Tests.** `test_the_large_picture`'s pin moves to `50vh`/`50svh`. Chromium (new, in the round's file): 1280 × 800 → 400 px
    and the first session block's top (`.spotlight-card` or `.session-card`) ≤ 720; 390 × 844 → 234; 1920 × 1080 → 540;
    844 × 390 → 195. **No 1280 × 720 assertion on a visible session**: it would fail by 14 px at 55 and the true claim is only
    «moves up by about 100 px».
  - **Words.** README line 695: «never more than 50 % of the screen's height».
  - **Dark and cards.** Layout-independent (the rule is the cover's); `welcome-over-cover`'s `-5rem` margin still overlaps.
- **4832 — The page switch on a change (4805, mechanism).**
  - **Rule.** A key whose part is missing on the shown page, and whose `ROWS` entry has a selector for the other page, presses the
    switch's other button **once** (`button[aria-pressed=false]`), as the organiser would; `appearance-admin.js` then reloads
    both frames. Before pressing, the file sets the pending key on **both** frames' state, so each frame's next `via` load shows
    that part (4822 rule 1 beats «page changed → top»), and the second frame, seeing the target page already pressed, does not
    press again. Measured: click counter 1 for two frames.
  - **No second switch.** A load that already carries a pending key never presses; if the part is missing there too, the place
    is kept.
  - **Focus never switches the page** (draft stands).
  - **`buttons` on the home page without a spotlight** (no upcoming session): `#signup button[type=submit]` exists on the sample
    session page, so the switch is pressed; stated so in the tests.
- **4833 — Nothing else changes; the safe parts.** No state changes by GET (the preview views are `require_safe`); no new
  request; no CSRF surface; no `postMessage`; no email (text or HTML) is touched; the members' templates, `site.css` and
  `signup-bar.css` (SHA-pinned) are untouched, and the preview documents' bytes are unchanged (the mark is added by script after
  load). `appearance-admin.js` and `pick.js` are unchanged (their caps and SHA pins stay).
- **4834 — Words (replaces 4812's table).** Two new strings only, each with `# Translators:`, none in an f-string:
  «Font: %(font)s» (`pgettext`, «earlier look») → «Schrift: %(font)s»; `npgettext` «and %(count)s more setting» /
  «and %(count)s more settings» → «und %(count)s weitere Einstellung» / «und %(count)s weitere Einstellungen».
  «Übersicht» is gone. `tests/test_german_round93.py`, xfail, tests these two.
- **4835 — The Chromium tests (replaces 4812's list).** Each also asserts the editor's `scrollY` and `.appearance-previews`'
  `scrollTop` are unchanged **by the script** (focus the field through `page.evaluate(() => el.focus({preventScroll:true}))`, as
  native focus scrolls the editor):
  - focus on «Schaltflächen» → the spotlight button in view (top between 0 and 722 − height) and `#pick-shown` present in both
    frames; the colour picker's focus the same; the email frame never scrolls and has no mark;
  - `buttons` changed → the same after the reload; `second_colour` typed → a `.date-tile` in view;
  - `cover_style` on the session page → «Startseite» pressed once (counter), the cover in view;
  - a style press, and a code pasted → the top; `motion` changed and «Gespeichertes Erscheinungsbild zeigen» pressed and released
    → the place kept (set `scrollTo(0,777)` first);
  - the same address set again → the place kept; the club name typed → the top and no `#pick-shown`;
  - two marks in a row → one element; under emulated reduced motion → `behavior` instant and no animation name on the mark;
    in forced colours → `outline-style` solid and `outline-color` Highlight's;
  - `first src` and the script's `src` carry the same keys (4821);
  - «Try a new look» box is right after «Zuletzt verwendet» (or after the styles) and above «Ihr Verein»;
  - the cover numbers of 4831.
  Node: `ROWS`, `changed`, `ask` (page; three keys → top; two keys → the first by row order; `mode` ignored; an unmapped key;
  same address), the cap, the project's script-style tests.
  Django: the tag's place and that a viewer's page has no tag; the label cases of 4810; the cover sheet; `pick.css`.
- **4836 — Two corrections to the draft's facts.** (a) The editor reloads on a select's change after 300 ms like typing, not «at
  once» (`reloadSoon`); only swatches, styles, uploads, ticks and the page switch are immediate. (b) `look-mix.js` is 8,321 → 8,274
  after the deletion; `appearance-admin.js` after rounds 87 and 88 is 17,576 in my simulation (the draft says 17,575; the
  difference is the comment edit), within 17,600 either way.
- **4837 — Risks the builder must watch.** (1) A frame that loads slowly (the cover photo, session pictures) shows the top for
  a moment before the file scrolls it on `load`: measured change → load ≈ 190 ms beyond the 300 ms debounce here; accepted, no
  way to scroll earlier from the editor. (2) In the one-column layout (< 54rem of form) the previews are below the fields; the
  following works but nobody sees it until they scroll down: no change. (3) The 3-key threshold counts `logo`/`cover`
  parameters; a logo chosen with a colour change is two keys and shows the first mapped (`logo` → header).
- **4838 — Order of work.** Keep the draft's plan order, minus task 7 (overview), and with tasks 5 and 6 merged around the
  prototype's structure (`ROWS`/`changed`/`ask` pure and exported; `loaded`/`show`/`focusin` in the page part).
- **4839 — Facts verified as true.** The 9-key `FIELDS` of `pick.js` (3,465 of 3,500) and its `window.onscroll`; `pick.css` 715
  of 900; `cover.css` 1,672 of 1,700; `xframe_options_sameorigin` on both preview views; the email frame's sandbox; the
  README lines 457 and 695; `_look_changed`'s comparators; the default 26-key `src`; `compare.js`'s `location.replace`; the
  `.date-tile` on the session page.

### Existing tests to update (round 93)

- `tests/test_cover_style.py::test_the_large_picture` (70vh/70svh → 50vh/50svh).
- `tests/test_point_at_the_preview.py::test_the_files_keep_to_their_caps` (pick.css 900 → 1,200); add rules for `#pick-shown`
  beside `test_the_sheet_draws_one_box_and_its_tag` (that test stays as it is).
- `tests/test_look_mix.py::test_the_box_is_moved_before_the_colours_and_shown` (the move is struck; the harness' `closest` /
  `moved` stand-ins go) and `::test_the_box_follows_the_ready_made_styles_in_the_left_column` (docstring only: it reads the
  server's HTML and still passes; add the Chromium order test).
- «Zuletzt verwendet» labels (4830). Each of these asserts label text and must be checked, and re-pinned where the new
  rule (per row against the saved look, at most three, «und N weitere») changes the text:
  - `tests/test_always_dark.py::test_an_earlier_look_names_always_dark`
  - `tests/test_button_style.py::test_a_row_that_differs_in_the_buttons_says_so`, `::test_the_buttons_follow_the_cards_in_a_label`, `::test_an_unknown_button_style_in_history_is_shown_as_stored`
  - `tests/test_card_style.py::test_an_earlier_look_names_its_cards_when_they_differ`, `::test_the_cards_are_named_only_when_they_differ`
  - `tests/test_earlier_looks.py`: `test_the_row_has_one_button_per_other_look`, `test_a_look_that_differs_only_in_dark_mode_says_so`, `test_every_button_names_each_field_that_differs_in_order`, `test_a_value_the_row_shares_but_the_current_look_does_not_is_named`, `test_a_look_equal_to_a_preset_carries_its_name`, `test_each_button_names_its_colour_for_screen_readers`, `test_a_look_that_differs_only_in_its_pattern_says_so`, `test_the_pattern_is_named_only_when_patterns_differ`, `test_the_pattern_comes_before_dark_mode`, `test_a_pattern_this_version_does_not_know_is_shown_as_stored`
  - `tests/test_header_edge.py::test_a_row_that_differs_in_the_edge_says_so`, `::test_an_unknown_edge_in_history_is_shown_as_stored`
  - `tests/test_header_second.py::test_an_earlier_look_names_the_second_colours_header`
  - `tests/test_heading_font.py::test_an_earlier_look_button_carries_and_names_its_heading_font`, `::test_the_heading_font_is_named_only_where_it_differs`, `::test_it_comes_before_the_second_colour`, `::test_each_heading_font_has_its_label`, `::test_six_labels_in_the_context_of_earlier_looks`, `::test_an_entry_in_the_other_spelling_reads_as_same`, `::test_a_ready_made_look_with_a_heading_font_is_not_the_style`
  - `tests/test_look_code.py::test_a_hand_written_heading_font_equal_to_the_text_font_reads_as_same`
  - `tests/test_motion.py::test_an_earlier_look_names_its_motion_when_it_differs`, `::test_the_motion_is_named_only_when_it_differs`
  - `tests/test_own_styles.py::test_an_earlier_look_equal_to_a_style_carries_its_name_alone`, `::test_one_field_apart_is_not_the_style`, `::test_an_earlier_look_without_a_valid_colour_is_not_compared`
  - `tests/test_paper.py::test_an_earlier_look_on_paper_says_so`
  - `tests/test_picture_cards.py::test_earlier_look_keeps_and_labels_layout`, `::test_an_unknown_layout_in_history_is_shown_as_stored`
  - `tests/test_second_colour.py::test_an_earlier_look_button_carries_its_second_colour`, `::test_the_second_colour_is_named_only_where_it_differs`, `::test_a_second_colour_that_is_not_one_counts_as_none_in_the_row`, `::test_a_preset_look_with_a_second_colour_is_not_the_preset`
  - `tests/test_soft_glow.py::test_an_earlier_look_with_a_glow_says_so`
  - `tests/test_text_size.py::test_an_earlier_look_names_its_text_size_only_where_the_rows_differ`, `::test_with_larger_text_now_a_standard_row_says_so`, `::test_an_unknown_text_size_in_history_is_shown_as_stored`
  - `tests/test_two_colour_styles.py::test_a_look_equal_to_a_new_style_is_named_after_it`, `::test_after_a_styles_name_only_what_styles_do_not_set`
  - and the German label checks in `tests/test_german_round*.py` that print a label (grep «Light header|Club-colour header» there).
- `tests/test_german_round93.py` (new, xfail).
- Not touched, checked: the SHA-pinned `site.css` and `signup-bar.css`; `test_editor_sections` (`WIDE_SHA256`); the script-order
  tests; every `appearance-admin.js` and `pick.js` pin; the 8,350 look-mix pins; the cover cap test.

### What the main session decided

- **4840 — the builder check stands.** Rulings 4821–4839 are accepted in full: no
  «Übersicht» switch (4827, the scaled frame shows the tablet page at 1280 px), the mark as an
  exact-size ring for 2 s, `preview-shows.js` capped at 5,000 bytes and linked for editors only,
  the large cover capped at 50svh (4831), the page switch pressed once for both frames (4832).
- **4841 — order.** Round 93 is built after round 92 (it only touches the editor and the large
  cover); round 94 follows it.
- **4842 — the laptop first.** Every measurement of «the part comes into view» is taken at
  1280 × 800 and 1440 × 900, the organisers' common laptop windows, as well as the defaults.

## 4. What the builder decided (Rulings 4860a…)

Built on 6cae641 (rounds 88, 90, 91, 92 and 95 landed). Every size below was measured on that
tree, not taken from §2 or §3.

- **4860a — «Try a new look» (4809, 4829), on today's sizes.** `look-mix.js` was 8,377 bytes, not
  8,321: round 85's review (Ruling 4051c) had raised its cap to 8,400. The deleted line is 47 bytes,
  as §3 says, so the file is 8,330, and the cap stays 8,400 in test_look_mix, test_button_style and
  test_header_edge (§2's «8,350» is that older cap). The node harness's fieldset stand-in is gone:
  each field's `closest` now throws, so a script that looks for a section fails.
  `test_the_box_is_moved_before_the_colours_and_shown` became
  `test_the_box_is_shown_where_the_page_puts_it`; the docstring of
  `test_the_box_follows_the_ready_made_styles_in_the_left_column` names 4809. New in Chromium:
  `test_the_box_comes_right_after_the_ready_made_styles_and_before_your_club`, with and without
  «Recently used».
- **4860b — «Recently used» (4810, 4830).** Each row is compared with the saved look as the
  buttons give theirs: the second colour as the pages show it (`second_colour_of`), the heading font
  in its one spelling (`_heading_of`), the colour by `_same_accent`. The «and N more settings» part
  is one more « · » part after the third. A preset's differences follow `_EARLIER_ORDER` too, so
  the motion now comes after dark mode, not after the buttons as in `_DIFFERENCES`. `_DIFFERENCES`
  and its order pin in test_header_edge are unchanged.
- **4860c — Nothing to name but the colour.** If no setting in `_EARLIER_ORDER` differs, the label is
  the visible «Colour #RRGGBB» (today's message with `capfirst`), and the hidden colour is left out.
  That covers the case §2 names (the colour alone). It also covers an entry written from code
  whose colour is not one, or whose second colour is not one, where the picture shows the default
  colour: the label then names that default (`DEFAULT_ACCENT`), as the picture draws it (Ruling
  2522), and never the stored value.
- **4860d — The label tests that moved.** These were re-pinned to the new rule, each with a comment
  naming 4810:
  - test_earlier_looks: the font gone, dark mode only, each field in order, the shared value, the
    preset, the hidden colour (now with round corners, since a colour alone is shown) and the four
    pattern tests;
  - test_always_dark; test_button_style (four); test_card_style (two); test_header_edge (three);
    test_header_second; test_heading_font (six, and the six parametrised labels);
    test_heading_style (three); test_motion (two); test_own_styles (three); test_paper;
    test_picture_cards (two); test_second_colour (four); test_soft_glow; test_text_size (four);
    test_two_colour_styles (two).
  - The German label tests of rounds 16, 25, 27, 28, 40, 41 and 42 changed their setup or
    their assertions so that they still check only words the catalogue already has. Round 16
    saves the «Modern» font, and rounds 25, 27 and 28 save the other value before the second
    check. The new «Schrift: …» and «und N weitere …» are in `tests/test_german_round93.py`
    (xfail).
  - New tests: `test_the_order_runs_from_the_largest_areas_down` and seven label cases.
- **4860e — The map (4802, 4824) gains round 95's fields.** `heading_font_upload` and
  `remove_heading_font` join the headings' row, so focusing the font upload shows the `h1`. They
  have no preview parameter, so they work on focus only, like `notice_until`. A test pins that every
  name in `ROWS` is a form field or one of the preview's own `logo`/`cover`. It also pins that the
  look's fields outside `ROWS` are exactly background, font, text size, dark mode and motion.
- **4860f — A part already in view wins.** When the selector finds several parts, the first one
  wholly in the frame is the part. Only when none is in view does the first in document order
  count. A click on the third session card (round 65's pick) then only marks that card, and does
  not scroll to the spotlight's card. A Tab onto «Karten» keeps a card already in view.
- **4860g — Focus marks every part, typed text too.** 4803 marks on focus. Only a change of the club
  name, the welcome text or the notice is shown unmarked (4804), because that change repeats every
  300 ms. The prototype left typed fields unmarked on focus too.
- **4860h — The mark's place.** The mark's page position is read before the scroll. An instant
  scroll (after a load, or with reduced motion) has already moved `scrollY` when the mark is placed,
  and the prototype put the ring one scroll's length off (measured: 543 px). The mark's width is
  clipped to the page's width, so it can never add a horizontal scroll bar. `aria-hidden` is set
  through `ariaHidden`.
- **4860i — Never two page switches.** Each frame waits for its fonts before it measures. Without a
  check, the second frame's wait ended after the first frame had pressed the switch, and it pressed
  again (measured: home → session → home, two clicks). A frame whose state already holds the
  pending key now does nothing until its next load. Tests: the cover on the session page and the
  buttons without a spotlight, each exactly one click.
- **4860j — The fonts.** Every load except «the top» measures after `document.fonts.ready`. That
  includes the place kept, which is clamped by the browser to the new page's height.
- **4860k — The first address (4821).** The page previews' first `src` and the script's carry the
  same keys. There are 28 of them now, not 26: round 87 added `session_tint` and round 88
  `heading_style`. The email preview's first `src` has no `mode`, while the script writes one. The
  following file never reads that frame, so the test compares the two page previews only.
- **4860l — Sizes.** `preview-shows.js` is 4,983 bytes, so its cap is 5,000 (4828). Getting there
  took trimmed comments, not dropped guards. `pick.css` is 1,170 of its new 1,200 (4826).
  `cover.css` stays 1,672 of 1,700. These are unchanged and checked: `appearance-admin.js`
  (17,576, its SHA pin in test_card_style passes, as Rulings 5029 and 5061b say), `pick.js` (3,465),
  `site.css`, `signup-bar.css` (round 91's whole-sheet test) and every members' template.
- **4860m — The mark's sheet.** The fade is `@keyframes pick-shown`: transparent at 0 and 100 %,
  opaque from 15 to 80 %, over 2 s with ease-in-out. It runs only under
  `(prefers-reduced-motion:no-preference)`. In forced colours the rule is
  `outline:3px solid Highlight;box-shadow:none`. There is no `transition` in the sheet.
- **4860n — The cover (4831), measured on the real home page.** With the test's short welcome text:
  - 1280 × 800: 400 px, and the spotlight card's top at 598;
  - 1440 × 900: 450;
  - 390 × 844: 234;
  - 1920 × 1080: 540;
  - 844 × 390: 195.

  `test_cover_style::test_the_large_picture` pins `50vh`/`50svh`. README says 50 %.
- **4860o — The tests' own rules.** Fields are changed in the Chromium tests by setting a value and
  dispatching its event. They are focused with `focus({preventScroll:true})` and clicked with
  `element.click()`. So the editor's `scrollY` and the column's `scrollTop`, checked before and
  after every test, are moved by nothing but the script. The style press uses Berry, because after
  the test's earlier changes Forest differs in one key only (its second colour). The place-kept
  checks use 600 px, which every test page can scroll to (777 was past the end at 1280 × 800).
  Reduced motion and forced colours use `page.emulateMedia`. Every Chromium test of the round
  fails with the script's tag removed (checked).
- **4860p — Words.** README:
  - «Try a new look» sits under the styles and before «Your club»;
  - a paragraph says how the previews follow focus and changes;
  - «Recently used» names what differs;
  - 50 %.

  The test tour updates step 10 (the labels), step 12 (the laptop cover), step 19 (where the box is)
  and step 20 (following, the page switch, a style to the top). The two new msgids, each with a
  `# Translators:` comment, were checked with `xgettext` into the scratch folder.

## 5. Code review (Rulings 4861a…)

A read-only review of a51c06a in a real editor session found no High finding, three Medium and
four Low. It confirmed that:
- the frames follow focus, and the ring sits exactly on the part after smooth and instant
  scrolls;
- the editor itself never scrolls, the email frame is never marked, and nothing leaks;
- keyboard-only use, reduced motion, forced colours and dark frames work;
- the label order and the German plural are right, and no raw stored value is shown;
- the «Try» box is in its place, portrait covers are unchanged, and axe-core is clean.

The main session rules:

- **4861a — No switch for a part neither page has (M1).** The script pressed the page switch whenever
  the other page's selector was non-empty. Clearing the notice on the home page therefore
  switched to the session page, which has no notice either. A row whose selector is the same on
  both pages never switches. The place is kept, as 4805 says. The same goes for `session_tint`
  without a picture. preview-shows.js's cap moves by the bytes this needs, at most to 5,100.
- **4861b — The ring shows on full-width parts (M2).** An outer ring on the header, the notice band
  and the band cover is cut off by the frame's edges, leaving a line that reads as a border.
  When the part reaches both side edges of its frame, the script marks it and pick.css draws the
  ring inside: `inset 0 0 0 3px var(--bg), inset 0 0 0 6px var(--link), inset 0 0 0 8px var(--bg)`.
  Forced colours use `outline-offset: -3px`. Smaller parts keep the outer ring. Both caps move by
  the bytes added.
- **4861c — A large picture is never smaller than the band (M3).** 50svh made «Large picture»
  shorter than «Band across the page» on short screens: 1280×690, phone landscape. The cap becomes
  `max-height: max(50svh, min(30vw, 20rem) + 3rem)`, with the `vh` fallback line. That gives 368 px at
  1280×690, and the spotlight's top stays in view. A test compares the two fits at four viewports.
- **4861d — Comparing keeps the place (L4).** A load that did not come from `src` (compare.js's saved
  document) sets `was` from the frame's own address, so a change while «Show the saved look» is
  pressed keeps the place.
- **4861e — README (L5).** «A style usually starts at the top»; one that differs in one or two
  settings shows that part (4822).
- **4861f — Two lines in German at 390 px (L6).** After a preset's name, a label names at most two
  settings before «and N more». A Chromium test measures the German labels at 390 px.
- **4861g — Headings that look the same are not a difference (L7).** For the label only, the
  heading font is compared as drawn: "same" means the text font.

## 6. What the fixer decided (Rulings 4862a…)

Built on 2e68cca. Sizes and numbers below were measured on that tree.

- **4862a — `was` is the frame's own address after every load (4861d).** The ruling names the load
  that did not come from `src`. The same gap opens after a load that did: pressing the page switch
  while comparing sets `src`, and compare.js turns that load into the saved session page in place.
  `was` was then the saved page's address (mode and page only), and the next change went to the top.
  So every load now reads `was` from `frame.src`, the form's address, and the change is read against
  the form's look either way. Test: `test_a_change_while_comparing_is_read_against_the_form_not_the_saved_look`
  (a motion keeps 600 px; the buttons show the button; after the switch while comparing, the
  session page's button). With `was` from `src` only on the other loads, its last step fails.
- **4862b — Three lines in German at 390 px remain for some labels (4861f).** The preset rule is
  built as ruled: after a style's name two settings, then «und N weitere». Measured at 390 × 844
  (the label is 260 px wide): the review's style labels now take two lines (three before), e.g.
  «Wald · Karten sanft · Konfettimuster · und 2 weitere Einstellungen». A label of three settings
  and the rest still takes three, e.g. «Kopfzeile hell · Hintergrund schlicht · Überschriften wie der
  Text · und 1 weitere Einstellung» (two from 1024 px on), and so does a style with the longest
  German words («Sonnenschein · Überschriften in Grossbuchstaben · Schaltflächen umrandet · und 4
  weitere Einstellungen»); three settings with the longest words take four («Kopfzeile in zweiter
  Farbe · Hintergrund mit sanftem Leuchten · Schrift: Gut lesbar · und 12 weitere Einstellungen»).
  4810's «never more than two lines» therefore holds at the editor's laptop width for most labels,
  not on a phone. Left as it is: the test pins the two-line style labels and one three-line label,
  so a later ruling can move it.
- **4862c — «Headings that look the same» (4861g), read narrowly.** The heading font is named when
  its setting differs and the headings are drawn in another font. Both «same» over two text fonts
  stays unnamed, as before: the text font is named already, the heading setting did not change, and
  «Same font for headings» would read as a change (test_a_value_the_row_shares… pins «Font: Classic ·
  Square corners»). Only the label compares as drawn; `_look_changed`, the presets and own styles
  keep `_heading_of`.
- **4862d — Session pictures (4861a).** «The same goes for `session_tint`» is built by giving its row
  one selector for both pages, `.spotlight-picture,.session-thumb,.session-hero`, so the rule for a
  row whose selector is the same on both pages covers it. Focus still finds the session page's
  picture there.
- **4862e — «Both side edges» (4861b).** The part's box from `left <= 0` to `right >=` the frame's
  `clientWidth` gets `class="wide"` on the mark. Measured at 1280 × 800: header and notice band
  0–384 of 384 (0–455 at 1440); the band cover the same; the picture beside the welcome text
  (18–366) and every card keep the outer ring. Chromium forces `box-shadow: none` in forced colours
  (also when emulated), so the forced rule only adds `outline-offset:-3px`.
- **4862f — Caps, moved by the bytes added.** `preview-shows.js` 4,983 → 5,245 bytes, cap 5,000 → 5,262:
  4861a +96 (within its 5,100), 4861b +106, 4861d +60. `pick.css` 1,170 → 1,316, cap 1,200 → 1,346.
  `cover.css` 1,672 → 1,776, cap 1,700 → 1,804 (pinned twice: test_cover_style and test_small_things).
  No new msgid; the «and N more» translators' comment says «two after a style's name».
- **4862g — The large picture, re-measured (4861c).** With the test's short welcome text: 1280 × 800
  400 px, the spotlight's top at 598; 1280 × 690 368 px, top at 566 (124 px of the card in view);
  844 × 390 301 px (195 before); 667 × 375 248 px. Band against large, box and picture above the card:
  1280 × 690 320/280 against 368/296; 844 × 390 253/213 against 301/229; 667 × 375 200/160 against
  248/176. On the editor's demo club (notice and a longer welcome) 1280 × 690 puts the spotlight at
  636. 390 × 844, 1440 × 900 and 1920 × 1080 are unchanged (234, 450, 540).

**4863 — the main session on §6: two settings in every label (closes 4862b).** 4810 promised
at most two lines. A style's label already stops at two settings (4861f), but a label without
a style name still names three, and in German at 390 px that is three lines. Every earlier-look
label therefore names at most two settings before «and N more». A thumbnail beside it already
tells the looks apart. This is built with round 94's fixes, since round 94 adds «Wirkung: …» labels to the same
code (4931). The 390 px German test then covers both kinds of label, and the pinned three-setting
labels change with it.
