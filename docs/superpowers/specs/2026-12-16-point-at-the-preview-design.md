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

## 4. Sources

- Shopify's preview inspector: clicking an outlined element in the preview opens its setting,
  and on a phone a tap selects the setting
  (help.shopify.com, «Customizing with the Preview inspector»).
- Shopify's developer notes on marking sections and blocks for the editor
  (shopify.dev, preview inspector best practices).
