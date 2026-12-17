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
