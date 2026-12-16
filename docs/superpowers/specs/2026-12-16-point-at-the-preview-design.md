# Point at the preview (round 65)

## 1. Why

The Appearance editor has grown to more than twenty settings, arranged in sections (round 36).
An organiser looking at the home preview thinks «the header should be calmer» or «that welcome
text needs changing». They then have to work out which section and which field that is. Website
builders solved this years ago: in the preview, a part shows an outline when you point at it, and
clicking it opens the setting that controls it. Shopify calls this the preview inspector. This
round brings that to the club's editor, for the parts of the page a club can change.

It is a shortcut and nothing more. Every setting stays reachable from the form as it is today,
by keyboard and screen reader. Pages outside the preview do not change by a single byte.

## 2. Rulings

- **2101 — what can be pointed at.** In the home preview and the session-page preview, these
  parts, each with the field it leads to:

  | Part | `data-pick` | Field it opens (id) |
  |---|---|---|
  | the header band | `header` | `id_header` |
  | the logo or club name in it | `logo` | `id_logo` (the upload) |
  | the cover picture | `cover` | `id_cover_style` (or the upload if there is no cover) |
  | the welcome text | `welcome` | `id_welcome_text` |
  | the page background, outside cards | `background` | `id_background` |
  | a session card or row | `cards` | `id_card_style` |
  | a section heading («Kommende Anlässe», a month) | `heading` | `id_heading_font` |
  | the sign-up button on the session page | `accent` | `id_accent` |

  Parts not in the table (the notice, the categories, the spotlight's session) belong to
  other pages of the admin, and are not pickable in this round. If a field is missing from
  the form (view-only users), the part is not pickable either.
- **2102 — marked only in the preview.** The templates add `data-pick="KEY"` and
  `data-pick-label="…"` only `{% if preview_mode %}`. Every real page stays byte for byte the
  same, and existing whole-page hash tests must stay green. The label is the field's own
  verbose name, translated, so the outline reads «Kopfzeile» or «Titelbild» in German.
- **2103 — the outline.** In the preview, pointing at a pickable part draws a 2px dashed
  outline, offset 2px inside the part, in the club's link colour. The part's label sits in a
  small tag at its top-left corner, in the link colour with the page's background colour as
  text, and `cursor: pointer`. The innermost part wins: pointing at the logo outlines the logo,
  not the header. The rules live in a preview-only stylesheet,
  `theming/static/theming/pick.css`, of at most 700 bytes, linked only `{% if preview_mode %}`.
  In forced colours the outline is `Highlight`.
- **2104 — the click.** A click on a pickable part in the preview stops the click from
  following any link. The preview's script then sends
  `parent.postMessage({pick: KEY}, location.origin)`. A click elsewhere behaves as it does
  today. The script is `theming/static/theming/pick.js`, at most 1,600 bytes. It is linked in
  the preview pages only, `{% if preview_mode %}`, and in the editor page. In the editor it
  listens; in the preview it sends. The same file serves both: it decides which by whether
  `window.parent !== window` and the page has `data-pick` parts.
- **2105 — the editor's answer.** When a pick message arrives, the editor:
  - checks that `event.origin === location.origin`, that `event.source` is one of the preview
    frames, and that the key is one of the nine (2124);
  - opens the section that holds the field, if the sections are collapsible (round 36: find
    how a section opens and use the same means);
  - scrolls the field into view (`block: "center"`, smooth only if the user has not asked for
    reduced motion);
  - moves the focus to it (`preventScroll: true`);
  - gives its row a short highlight: a 2px outline in the admin's link colour for about two
    seconds, with no animation under reduced motion.

  The focus move tells a screen reader where it landed. No live region is needed.
- **2106 — a hint.** Above the previews, under the «Preview» heading, add one short line:
  «Click a part of a preview to go to its setting.» It is shown only when the script runs:
  hidden by default, and revealed by pick.js in the editor.
- **2107 — the email preview** is sandboxed and is not pickable.
- **2108 — appearance-admin.js is not touched.** It is near its cap (16,604 of 16,700 bytes)
  and pinned by hash. pick.js is its own file.
- **2109 — no new settings, no new models, no migration.**
- **2110 — the German.** «Klicken Sie auf einen Teil der Vorschau, um zu seiner Einstellung
  zu springen.» The labels are the fields' existing German names.

## 3. The builder check (Rulings 2121–2136)

These amend §2; where they differ, they win.

- **2121 — the preview is inert, so the script reads the pointer's position.** `base.html`
  puts `inert` on the header, the notice band, `main` and the footer in preview mode (tests
  pin it), so nothing inside them is hit, hovered or clicked. pick.js in the preview listens
  on `document` for `pointermove`, `pointerleave` and `click`. It takes every `[data-pick]`
  whose `getBoundingClientRect()` holds the pointer and chooses the one with the smallest
  area: the innermost part wins. There is no `:hover` rule and no `preventDefault`, because
  nothing in the preview can navigate.
- **2122 — one outline box.** pick.js appends one `<div id="pick-box" hidden
  aria-hidden="true">` to `<body>`. Its fixed position and size come from the chosen part's
  rectangle, and its `data-label` from the part's `data-pick-label`.
  - pick.css: `#pick-box{position:fixed;pointer-events:none;box-sizing:border-box;outline:2px
    dashed var(--link);outline-offset:-4px;z-index:9}`.
  - The tag: `#pick-box::after{content:attr(data-label);position:absolute;left:0;top:0;
    background:var(--link);color:var(--bg);font:600 12px/1.4 system-ui;padding:0 6px}`.
  - `html[data-picking]{cursor:pointer}` while a part is chosen.
  - In forced colours, the outline is `Highlight` and the tag `Highlight` on `HighlightText`.

  Caps: pick.css at most 900 bytes, pick.js at most 2,200 (these replace 700 and 1,600).
- **2123 — where the attributes go**, all `{% if preview_mode %}`:
  - `base.html`: the header `header`; the brand `logo` with a logo, or `club` without one;
    `<body>` `background`, the fallback, as the largest part.
  - `home.html`: the cover `cover` (both places it renders); `section.welcome` `welcome`; the
    `<h1>` and `h2.month` `heading`; each session `<li>` `cards`. Not `_session_row.html`, which
    reads only what it is given, and not the spotlight, overview, notice or categories.
  - `session_detail.html`: `<h1>` and `h2#signup-heading` `heading`; `section#signup` `cards`;
    the form's submit button `accent`.

  The labels are `{% translate %}` of the msgids the form already uses ("Header", "Logo",
  "Club name", "Cover picture", "Welcome text", "Background", "Cards", "Font for headings",
  "Club colour"). Check each exists. If one does not, use the form field's own label and
  note it.
- **2124 — nine keys (replaces 2101's table).** One map in pick.js, used by both sides:
  `header`→`id_header`, `logo`→`id_logo_upload`, `club`→`id_club_name`,
  `cover`→`id_cover_style`, `welcome`→`id_welcome_text`, `background`→`id_background`,
  `cards`→`id_card_style`, `heading`→`id_heading_font`, `accent`→`id_accent`. `accent` exists
  only on the session page.
- **2125 — who may pick.** In the preview, a part counts only if
  `parent.document.getElementById(id)` exists: the previews are same-origin, so view-only users
  get no outline. The preview sends `parent.postMessage({pick: KEY}, location.origin)` only
  inside a frame. The editor accepts a message only if:
  - `event.origin === location.origin`;
  - `event.source` is the `contentWindow` of an `iframe[data-preview-mode]:not([data-fit-height])`;
  - the key is in the map, and its element exists.
- **2126 — the editor's answer (replaces 2105).** The sections are plain fieldsets: there is
  nothing to open. The editor:
  - scrolls the field into view, `block:"center"`, smooth unless the user prefers reduced
    motion;
  - focuses it with `preventScroll:true`;
  - adds `appearance-picked` to its `.form-row` (else its parent) for 2,000 ms.

  The rule `.appearance-picked{outline:2px solid var(--link-fg);outline-offset:2px}` goes in
  the change form's own style block.
- **2127 — links.** The change form's extrahead gets `<script src="{% static 'theming/pick.js'
  %}" defer></script>` after the look-mix line, for everyone (the order test includes it).
  `base.html`'s head, after site.css, gets `{% if preview_mode %}` pick.css and pick.js, not in
  the `scripts` block, which the pages override. Neither file holds `http://`, `https://`, or a
  word a user reads.
- **2128 — the hint.** `<p class="appearance-pick-hint" hidden>` under the Preview heading.
  pick.js reveals it when at least one of the nine ids exists. Its style is
  `.appearance-pick-hint{margin:0 0 .5rem;font-size:.8125rem;color:var(--body-quiet-color)}`.
- **2129 — tests.**
  - Re-pin the preview pages in `tests/test_motion.py` (preview list/auto, cards/on), with the
    reason in the comment.
  - Loosen `tests/test_appearance_admin.py`'s `<header class="site-header" inert>` to a regex,
    and check `data-pick="header"`.
  - Real-page hash tests stay green unchanged. Add one test that real pages carry no
    `data-pick`, pick.css or pick.js.
  - Add tests for the preview markup per page and layout; for the map against the editor's
    real ids (all nine for an editor, none for a viewer); for the link tags; for the caps; and
    for the German.
- **2130 — not touched:** appearance-admin.js, look-mix.js, look-code.js, site.css, the email
  preview, models, migrations, Python.
- **2131 — touch.** A tap is a click: pick at once, with no outline first.
- **2132 — nesting.** Smallest area wins: the beside cover wins over the welcome card, the logo
  over the header, and `background` only where nothing else is.
- **2133 — reloads.** Every field change reloads the frames; the script keeps no state.
- **2134 — the German:** the hint, as in 2110; the labels already exist.
- **2135 — scope:** `preview_mode` is set only by the two preview contexts, so the shared
  look preview (round 54) and every real page get nothing.
- **2136 — accessibility.** The box is `aria-hidden` and the preview stays inert. The focus
  move to the field is the announcement. Every setting stays reachable from the form.

## 5. What was built (Rulings 2150a–2150k)

These amend §2 and §3; where they differ, they win.

- **2150a — the last part at the point wins (replaces «smallest area» in 2121 and 2132).**
  pick.js reads the parts in page order and chooses the last one whose rectangle holds the
  pointer. A part inside another comes after it, so the innermost wins; where two overlap, the
  one drawn on top wins. 2132's cases come out the same: the beside cover wins over the welcome
  card, the logo over the header, and `background` only where nothing else is. The two rules
  differ where the welcome card lies over the cover and is the larger of the two. Smallest area
  would then outline the cover under the card, but the pointer is on the card. The parts are
  read once per load, as every field change reloads the frame (2133).
- **2150b — the brand's marks sit on the logo `<img>` and the name `<span>`, not on
  `<a class="brand">` (amends 2123).** The link holds both, so with a logo and the name it
  could lead to only one field. Now the logo leads to `id_logo_upload` and the name to
  `id_club_name`. With the logo alone, only the logo is marked: the name is there only for
  screen readers.
- **2150c — no jitter: one drawing per frame, and a pause on the way out.** Pointer moves and
  scrolls only ask for the next animation frame, and the box is drawn there. A move out to a
  part that holds the shown one waits 250 ms of frame time before the box moves. Examples are
  a card to the gap between cards, which is the background, or the beside cover to the text
  of its welcome card. Meanwhile the box stays on the shown part and keeps following it. A move
  in, or across to a neighbour, is at once. So a sweep down the list never flashes the
  background between the cards.
- **2150d — scrolling: the box follows (the brief's choice).** `scroll` on the preview's window
  asks for a frame, and the box is drawn again from the part's new rectangle. It is not hidden.
- **2150e — the box and its tag (amends 2122).**
  - The box is the part's rectangle grown by 4 px on every side and clamped to the frame. The
    outline lies 2 px inside it (`outline-offset:-2px`), so the dashes lie 2–4 px outside the
    part and cover no letter and no card edge.
  - Under the dashes, `box-shadow:inset 0 0 0 2px var(--bg)` fills their gaps with the page's
    colour. A header in the club colour is often the colour of `--link` itself, and dashes in
    `--link` alone vanished on it. The two colours show on any ground.
  - The tag sits on the box's top line at its left, as a label with rounded corners. Its ring,
    `box-shadow:0 0 0 1px var(--bg)`, keeps its shape on a header in the club colour.
  - pick.js gives the sheet the box's top as `--top`, and the tag's top is
    `max(-1.4em,calc(0px - var(--top)))`. With room above (1.4em, its height), the tag sits on
    the line and covers nothing of the part. With less, it comes down only as far as the frame's
    top edge. A part at that edge (the header, the background) gets its tag inside, over the
    line. A logo 18 px from the top keeps its tag above it, over the line, not over the logo.
    This replaces the `data-in` switch the first build had.
  - The tag's font falls back to `sans-serif`, and it does not wrap.
  - In forced colours, `forced-color-adjust:none` keeps the tag filled `Highlight` with
    `HighlightText` letters. The browser drops the box's shadow, so the gaps are clear.
  - The cover's outline crosses the welcome card that lies over it. This is meant: it shows
    how far the picture reaches.
- **2150f — pick.js may hold 3,400 bytes (replaces 2,200 in 2122).** It holds 3,397.
  - The 2,200 did not count what this round's feel needs: drawing per frame, the pause, the
    scroll, the clamp and the tag's room. A plain version without them was already about
    2,300.
  - Getting under 2,200 would mean minifying, unlike every other script here.
  - pick.css keeps its 900 (it holds 715).
- **2150g — handlers.** In the preview, pick.js sets `document.onpointermove`,
  `onpointerleave`, `onclick` and `window.onscroll`. No other script on those pages sets them,
  and the properties keep the file small. The editor listens for `message` with
  `addEventListener`, as its other scripts share the window.
- **2150h — the other rounds' tests.** These pinned the preview's markup and now strip or
  allow the marks:
  - `unmarked()` in `tests/test_point_at_the_preview.py` strips the two attributes. The
    preview helpers of `test_preview_home`, `test_cover_style` and `test_logo_alone` return
    the page through it.
  - `test_cover_style`'s source check, `test_home_months`'s heading and
    `test_more_sessions`'s `LI` allow the marks.
  - `test_appearance_admin`'s header is the regex of 2129.
  - `test_header_edge` (round 61) renders the straight edge's pages from round 60's header
    line. That line now carries this round's marks, so the editor's previews still compare
    byte for byte.
  - The two preview pins in `test_motion` were re-taken. A diff against each page before the
    round shows only this round's link tags and marks.
  - The script order (appearance-admin, look-code, look-mix, pick; look-code before pick for
    a viewer) is tested in this round's file, so `test_look_mix` is unchanged.
- **2150i — the German.** The only new msgid is the hint, «Click a part of a preview to go to
  its setting.». The nine labels reuse msgids the form already has, and each was checked
  against its German. The German for the hint is left to the main session, which writes the
  catalogue. Until then the hint reads in English on a German page.
- **2150j — the browser check** (Chromium, device scale factor 2, at 1440×900 and 1280×900).
  - Every part outlines with its German tag, in light and dark, on the home page (list and
    picture cards; band, tall and beside covers; logo with and without the name) and on the
    session page.
  - Box against part: off by 0 px in every case read, during a wheel scroll too.
  - Slow (4 px a frame) and quick sweeps changed no rectangle within one part and never
    flashed the background.
  - After the rebase onto round 61: with the header in the club colour and the wave edge, the
    header's dashes show white and green, its tag sits inside at the top, and the logo's tag
    sits above the logo.
  - Tall cover with a long welcome text: the overlap gives «Begrüssungstext». Beside: from the
    picture to the text, the box moves after 250 ms.
  - A click focuses the right field for each part, centred (its top at about 435 of 900).
    The field shows `:focus-visible`, and the row's outline lasts about 2 s.
  - Smooth scrolling is still at 0 after 60 ms, and reduced motion is at its end by then.
  - At 1280 the previews sit below the form, and every click still lands.
  - A view-only user gets no hint, no box and no message.
  - axe-core on the editor (WCAG 2 A and AA, 2.1 AA, best practice): no violations.
- **2150k — not done here.** The hint's German (2150i). No `locale/` file was touched.

## 4. Sources

- Shopify's preview inspector: clicking an outlined element in the preview opens its setting,
  and on a phone a tap selects the setting
  (help.shopify.com, «Customizing with the Preview inspector»).
- Shopify's developer notes on marking sections and blocks for the editor
  (shopify.dev, preview inspector best practices).

## 6. German (Ruling 2160)

The one new sentence, the hint under the preview's heading: «Click a part of a preview to go to
its setting.» → «Klicken Sie auf einen Teil der Vorschau, um zu seiner Einstellung zu
springen.» The outline's labels are the fields' own names, German already. Proven red first in
`tests/test_german_round65.py`.

## 7. The review (Rulings 2161–2163)

These amend §2, §3 and §5; where they differ, they win.

- **2161 — no part falls through to «Background» by mistake (replaces 2123's «not the
  spotlight, overview, notice»).** A part with no mark of its own reached the mark on `<body>`.
  Pointing at the notice band, the spotlight's card or the month overview outlined the whole
  page, tagged «Background», and a click focused the background field.
  - The notice band is `accent` («Club colour»): its tint is the club colour mixed into the
    card colour.
  - The spotlight's card and the month overview's card are `cards` («Cards»): they are cards,
    and the «Cards» setting draws them.
  - The footer stays the body's `background`: it sits on the page's background. A template
    comment in `base.html` says so.
  - The nine keys, pick.js's map and the labels do not change. The marks are
    `{% if preview_mode %}` as before, so members' pages carry none (tested on the home page with
    the notice, the spotlight and the overview).
  - Tests in `tests/test_point_at_the_preview.py`:
    - `HOME` now holds the spotlight's heading and card, and `HOME_ALL` adds the notice and the
      overview. Both are pinned in page order.
    - The exact tags are pinned for both layouts, and the notice on the session preview too.
    - A node test lays the preview's own marks out over the body. Pointing at the notice, the
      spotlight's heading, its card, the overview and the footer gives «Club colour», «Font for
      headings», «Cards», «Cards» and «Background». A click on each sends `accent`, `heading`,
      `cards`, `cards` and `background`. Before the change, all five gave «Background».
  - The other rounds' tests:
    - `test_motion`'s two preview pins were re-taken. A diff against each page before shows
      only the marks on the notice band, the spotlight's heading and the spotlight's card (the
      fixed programme has no overview).
    - `test_club_notice`'s two preview band checks allow the mark between the label and
      `inert`, as the header's check does (2129).
    - `test_month_overview`'s preview tests read the page through `unmarked()` (its
      `preview_page`), as 2150h's helpers do. Its `BOX` pattern stays the real page's
      opening tag (Ruling 2228).
- **2162 — the pause on the way out after a pause has run out (amends 2150c).** pick.js reset
  `since` only when the part under the pointer was the shown one or not round it. After a pause
  ran out with the pointer at rest, `since` stayed set. The next move out then went round the
  whole page at once.
  - Now the frame that ends a pause resets `since` too:
    `if (now - since < 250) p = shown, soon(); else since = 0;`.
  - The logic: `since` is set only while a pause runs. Every frame that ends one or moves
    elsewhere clears it, so each move out waits its own 250 ms.
  - pick.js holds 3,465 bytes, and its cap is 3,500 (replaces 2150f's 3,400).
  - The test: from the logo out to the header, the pointer rests there, then makes one move
    out to the background. The first frame still shows «Header», and «Background» comes after
    256 ms of 16 ms frames. Before the fix, the first frame showed «Background».
- **2163 — the spotlight's heading is `heading`.** «Not to be missed» is drawn in the headings'
  font (site.css's `h1, h2`). It sits on the page outside the spotlight's card, so it too fell
  through to «Background».
  - The month overview's captions are in the headings' font as well, but they lie inside the
    overview's card. They lead to «Cards» as the card does, and are not marked apart: the box
    stays one part.
  - The browser check (Chromium, 1440×900, device scale factor 2, the demo club with a notice,
    a spotlight and the overview), English and German:

    | Part pointed at | Tag | Field focused by a click |
    |---|---|---|
    | the notice band | «Club colour» / «Vereinsfarbe» | `id_accent` |
    | the spotlight's heading | «Font for headings» / «Schrift für Überschriften» | `id_heading_font` |
    | the spotlight's card | «Cards» / «Karten» | `id_card_style` |
    | the overview, and a month's caption in it | «Cards» / «Karten» | `id_card_style` |
    | the footer | «Background» / «Hintergrund» | `id_background` |

    No script errors.
