# Round 75: the previews follow the form

The editor's promise is that the previews show what the form holds, before saving. The
tour found two places where they show the saved look instead, and a handful of rows in
**Your styles** that sit out of line or say less than they should.

## 1. The preview headings follow the dark mode choice (Ruling 3001)

The headings over the two page previews («Light mode», «Dark mode», and «Light mode:
shows the dark page» / «Dark mode: shows the light page», Rulings 542, 656) are drawn from
the **saved** dark mode (`theming/admin.py` `render_change_form`, the comment says "it
changes on the next save"). The note under them already follows the form at once. Choose
«Always dark» without saving: the light preview shows the dark page under «Light mode».
Save «Always dark», then choose «Always light»: «Light mode: shows the dark page» over a
light page.

- Each preview's heading holds its words for every choice, and the form's current choice
  shows the right one: CSS only, in the editor's own style block, from the dark mode
  field's selected option (`#appearance_form:has(… option[value="on"]:checked)` or the
  radio equivalent). No change to appearance-admin.js (16819/17000).
- Without CSS `:has` (old browsers) the saved choice's words show, as today.
- Screen readers read only the shown words (`display: none` on the others).
- After a failed save the form's typed choice shows, as today for everything else.

## 2. A chosen logo shows in the previews before saving (Ruling 3002)

A cover picture chosen but not saved already shows in the page previews: an object URL
replaces the picture in each preview once it loads. A logo chosen but not saved shows
nowhere, with or without «Logo only in the header»; it appears only after saving.

- The same for the logo: while a logo file is chosen, the previews' address carries
  `logo=chosen`, so the preview draws the logo's places (header, welcome card) even when no
  logo is saved, with the saved logo or a transparent stand-in as their address; once a
  preview loads, the script puts the object URL into those places. The email preview too.
- A chosen file wins over a ticked «Remove logo», in the previews as on save (see 3022).
- appearance-admin.js may grow past 17000: the cap becomes 17500 (pinned SHA updated in
  every test that pins it).

## 3. Your styles, in line (Rulings 3003–3008)

From the tour's screenshots 31-yourstyles-with-plan.png and 32-notsaved.png:

- **3003 — Paste a code** sits on its own line above a wide box, out of line with every
  other row. Its box takes the width of the code box above it, so the label stays at the
  left like the other rows.
- **3004 — the Copy button** is taller than the code box beside it. Both are the same
  height (the box grows to the button's 44px touch height, or both meet in between; the
  builder check measures).
- **3005 — «from:» and «until:»** are rows of their own, in lower case. They become
  «First day» and «Last day», the words the errors already use («The last day is in the
  past.»).
- **3006 — Plan for a while** shows «---------» before a style is chosen. It shows
  «Choose a style» instead.
- **3007 — «Copied»** stays under the code box after the look changes, above «Not saved
  yet.», though the code it copied is no longer the one in the box. It goes as soon as
  the code changes.
- **3008 — the second colour's swatch** shows the club colour while the field is empty.
  The builder check finds what an empty second colour means on the pages. If the club
  colour (or a colour made from it) stands in, the swatch keeps showing it and a short
  word beside it says so («the club colour»); if nothing stands in, the swatch is empty
  and outlined.

## 4. Words (main session)

German for every new msgid: «Erster Tag», «Letzter Tag», «Stil wählen».

The old `pgettext("plan", "from"/"until")` entries go obsolete.

## 5. The review of round 70 (Rulings 2651–2655)

- **2651 — no scrollbar inside the email preview.** `.appearance-preview iframe{box-sizing:
  border-box}` makes the fitted email frame 2px shorter than its document, so a classic
  scrollbar appears for 1–2px of scroll and takes 15px of the email's width, at every
  two-column width. It becomes `.appearance-preview iframe{inline-size:calc(100% - 2px)}`
  (measured by the reviewer at 1280 folded, 1366, 1440, 1920: no sideways scroll, no
  inner scroll). `test_the_frames_fit_the_preview_column` follows.
- **2652 — the email preview refits when its column changes.** Folding or opening the admin
  menu switches between one and two columns at 1024–1280 and leaves the email frame up to
  166px too tall or too short until the next look change. `fit()` also runs from a
  `ResizeObserver` on the frame (inline size), in appearance-admin.js (within the 17500
  cap of Ruling 3002).
- **2653 — the focus ring of «Show the saved look»** is cut off on its left by the
  sticky scroll box. The button gets `margin-inline-start:4px` (in the container block).
- **2654 — narrow one-column forms keep their colour rows.** With the menu open at 150%
  zoom (form 499px), the club colour and second colour rows are clipped by Django's
  `.form-row{overflow:hidden}`; the narrow-column rules live only in the container block.
  The rules that let those rows wrap apply at every width (outside the container block).
- **2655 — focus on a preview out of view** (the dark preview frame takes focus while
  scrolled away): known, deferred.


## 6. The builder check (Rulings 3021–3028)

- **3021 — the headings.** `dark_mode` is a `<select id="id_dark_mode">` (values `auto`,
  `off`, `on`) inside `<form id="appearance_form">`. `render_change_form` gives each page
  preview a `labels` list of `(choice, text, saved)` for the three choices (light: auto
  «Light mode», off «Light mode», on «Light mode: shows the dark page»; dark: auto «Dark
  mode», off «Dark mode: shows the light page», on «Dark mode»), `saved` where the choice
  is the stored one (after a failed save: the typed one, Ruling 545a). The template draws
  `<span class="pv pv-<choice>[ saved]">` for each. CSS after `.appearance-preview p{…}`:
  `.appearance-preview .pv:not(.saved){display:none}`, then for each choice
  `#appearance_form:has(#id_dark_mode option[value=X]:checked) .appearance-preview .pv
  {display:none}` and `… .pv-X{display:inline}`. A viewer (no select) and an old browser
  keep the saved words. Pressing «Show the saved look» shows the saved look in the
  frames while the headings follow the form: accepted. Ruling 542 («They update on the
  next save») is superseded. The test helper `preview_headings` (test_always_dark.py,
  used by test_german_round40.py) returns the `.saved` span's text.
- **3022 — the logo.** Param `logo=new|none` (as `cover`), set for every frame, the email
  too. `preview_appearance` sets a stand-in `logo_type` for `new` with no saved logo and
  clears it for `none`, so «Logo only in the header», the beside style and the welcome
  card behave as with a logo; `preview_view` and `email_preview_view` put `BLANK` (the
  1×1 data URI) in `logo_url` for `new`. The script keeps one object URL for the chosen
  file (revoked on change; the swatch decode uses it too), reloads the previews on
  change and on «Remove logo», and on each frame load puts the URL into
  `[data-pick=logo]` and `.welcome>img` (pages) or the email's `img`. A chosen file
  wins over «Remove logo», as on save (`forms.py`: `if new_logo … elif remove_logo`).
  The preview does not validate the file: a file too large or of another type previews
  and is refused on save with the usual error. «The logo in the preview is the saved
  one» (look-and-theming spec, line 137) is superseded. About +500 bytes: within 17500.
- **3023 — Paste a code.** `.field-apply_code input.vURLField{flex:1 1 16rem;
  min-inline-size:0;inline-size:auto;box-sizing:border-box}`: the box stays on the
  label's line, as wide as the code row (box and button together). Django's
  `.vURLField{width:30em}` and the 160px label made it wrap.
- **3024 — Copy's height.** `.look-code` gets `min-block-size:44px`: box and button are
  both 44px. The pinned `.look-code-row .button` rule stays.
- **3025 — First day, Last day.** `label=_("First day")`, `label=_("Last day")`; the old
  context entries go obsolete. Tests: test_look_for_a_season.py, test_german_round51.py.
- **3026 — Choose a style.** `_style_choices` starts with `("", _("Choose a style"))`.
- **3027 — «Copied» goes with a new code.** In look-code.js `update()`: remember the box's
  value before writing the new one; when it changed, empty the status line. About +55
  bytes: the cap becomes 3800 (test_look_code.py, test_look_on_a_phone.py).
- **3028 — the empty second colour.** On the pages an empty second colour falls back to
  the club colour (`var(--second, var(--accent))`). The swatch keeps showing it; the
  text box gets the placeholder «Club colour» (existing msgid, «Vereinsfarbe»), which
  shows exactly while the box is empty.

### The builder's sub-rulings (3050a–3050h)

- **3050a — the headings' words in the context.** Each preview keeps its `label` (the words
  marked saved; the email's «Email») beside `labels`; the template draws the spans when there
  are labels, else the label. `test_the_headings_change_with_the_next_save` becomes
  `test_the_saved_words_follow_a_save` (Ruling 542 superseded). `preview_headings` returns the
  `.saved` span's words, or the email's plain words; `heading_spans` gives every span.
- **3050b — the chosen files go only where they are asked for.** On each load the script puts
  a chosen file into a preview only when the frame's own loaded address asks for it
  (`logo=new`, `cover=new`). «Show the saved look» loads the saved address, so the saved logo
  and cover stay in it; before, a chosen cover was put into the saved look's preview too.
- **3050c — a restored «Remove logo» tick.** Restored after a failed save, it reloads the first
  previews, as the cover's tick does; `test_previews_follow_a_remove_tick_restored_after_a_failed_save`
  (test_preview_home.py) is widened to both ticks.
- **3050d — the code box's 44px.** Ruling 3024's height is given by
  `.field-look_code .look-code-row .look-code{min-block-size:44px}` (0,3,0), right after the
  `.look-code` rule, which stays as it was. Below 1025px Django's responsive.css, loaded after
  the editor's styles, gives a form row's text boxes `min-height:2.25rem` with (0,2,1): on
  `.look-code` (0,1,0) the box stayed 36px beside the 44px Copy (measured at 390).
- **3050e — what lets the colour rows wrap (Ruling 2654).** `flex-wrap:wrap;row-gap:.5rem` on
  the club colour's and second colour's flex containers, outside the container block, right
  after the «No second colour» focus rule; the block's grid stays in the block and wins there.
  The grid outside the block would put the label beside the box on phones (Django stacks them
  below 768px) and, with Django's 20em box, still clip at 150% zoom. Measured: nothing clipped at
  390, 700, 853 (150%, menu open and folded), 1024 and 1280. On phones the stacked parts get
  .5rem between them.
- **3050f — the observer (Ruling 2652).** It starts at the frame's first load (also from the
  window's load, for a frame that loaded before the script ran): before it the frame holds an
  empty page. It fits in the next animation frame, so the height `fit()` sets is not reported
  in the same observation (no «ResizeObserver loop» error). It reacts to any size change, its
  own height included; that second fit changes nothing. The window's resize listener stays.
- **3050g — one object URL per chosen file.** The logo's swatches use the previews' URL, as
  the cover's did; `picked()` no longer revokes, and one helper makes and revokes both files'
  URLs. appearance-admin.js ends at 17494 bytes (cap 17500), look-code.js at 3784 (cap 3800).
- **3050h — the stand-in logo.** `logo=new` with no saved logo gives the type `image/png`
  (only that there is one counts; no bytes are read); with a saved logo its own type stays.
  The preview page's head carries the transparent stand-in too (its icon, and the share
  picture's address when there is no cover): a frame's head is never seen or shared. Below the
  container block the frames stay 2px wider than their column, as Ruling 2650c left them; the
  section is no scroll box there and the page does not scroll sideways.

## Merged with round 77 (Rulings 3051a–3051b)

- **3051a.** With a chosen logo file (`logo=new`) or «Remove logo» ticked (`logo=none`) the
  previews show no plate: the saved logo's plate must not land on a file the server has not
  seen; the plate is decided when the file is saved (round 77's README line).
- **3051b.** German: «First day» «Erster Tag», «Last day» «Letzter Tag», «Choose a style»
  «Vorlage wählen» (the editor calls a style a «Vorlage»: «Eigene Vorlagen»), not 3026's
  «Stil wählen».

## After the code review (Rulings 3052a–3052e)

- **3052a — a file the browser kept after Back.** Chrome and Firefox keep a chosen file in its
  box when the person comes back to the editor; the `pageshow` handler (Ruling 1343) skipped
  file boxes, so the previews and the logo's swatches forgot the file the box still showed.
  File boxes now count like every other field: a box whose value differs from its default
  (empty) gets a `change` event, so the previews and swatches pick the file up again. Ruling
  1343 is amended: «every field» includes the two file boxes.
- **3052b — the container block's hash.** Rounds 73 and 75 together changed the block, so
  `WIDE_SHA256` is pinned again to what both left (done before the fix wave).
- **3052c — a real stand-in.** `BLANK` becomes a complete 1×1 transparent GIF
  (`data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7`); the
  shorter string was not a whole picture, and a browser may show it as a broken image.
- **3052d — the logo's colour suggestions follow «Remove logo».** With the tick and no new
  file there is no logo, so no swatch row, as the cover's row already did; unticking brings the
  saved logo's row back. appearance-admin.js may grow to 17550 bytes.
- **3052e — the colour rows' extras line up.** From 768px, where Django puts the label beside
  the box in one column, the extras under the club colour and second colour (their swatch rows
  and hints) start under the box, not under the label: `padding-inline-start:170px` on the
  extras, outside the container block, which keeps its own grid.
- **3052f — a margin, not padding (amends 3052e).** The extras start under the box by
  `margin-inline-start:170px` with `flex-basis:100%`, not padding: the container block resets
  these rows' margin but not their padding, so padding pushed them 170px too far inside the
  block, and the block cannot change (`WIDE_SHA256`, one `@container`). `flex-basis:100%` puts
  each row on its own line, so a row never sits beside the picker. Measured at 900–1280, menu
  open and folded, and at 150% zoom: each row's first word starts at the box's left edge.
  The «No second colour» button stays where it was.
