# Round 87: the session pictures in the club's colours

Date: 2026-12-17. Rulings 4201–4210; builder check 4221–4237 (§3); main session 4240–4247;
built 4250a… (§4).

## 1. Why

The pictures that clubs upload for their sessions come from everywhere: a phone photo of
the gym, a stock picture of a ball, a scan of last year's flyer. Side by side on the picture
cards (round 25) they clash: one warm, one blue, one grey. Round 62 already lets the cover
picture lean towards the club colour or become a duotone in the club's two colours, drawn
by the browser while the file stays untouched. Brand-led sites use the same trick to make
mixed photos read as one set. The session pictures have no such choice.

## 2. Rulings

- **4201 — the choice.** A new setting «Colours of the session pictures» («Farben der Bilder
  bei den Anlässen») with the cover's three values: As taken, Soft tint, Club colours. The
  default is As taken, so no club's page changes. Like the cover's tint, it is not part of
  the look (Ruling 1802): styles, look codes, plans and earlier looks leave it alone. It sits
  in the editor next to the cover's «Colours of the picture».
- **4202 — where it shows.** The pictures on the picture cards, in the spotlight, and the
  large picture on the session page. Not on the organisers' pages, in emails, on the
  share picture or link previews, on the poster or the programme, or on the cover (which
  has its own choice).
- **4203 — drawn by the browser.** Uploaded files are never changed. The builder picks the
  technique: the cover's (`tint.css`, an `::after` layer on a wrapper) or an SVG duotone
  filter on the `<img>` itself, which needs no wrapper.
- **4204 — dark pages.** Pictures are dimmed on dark pages as the cover's duotone is.
- **4205 — cancelled sessions.** A cancelled session's picture keeps its cancelled look,
  which wins over the tint.
- **4206 — examples.** The example sessions' pictures take the tint too, so the preview
  shows the choice at once.
- **4207 — the editor.** The preview redraws when the choice changes. «Try a new look»
  leaves it alone (it is not part of the look).
- **4208 — forced colours and print.** Pictures appear as taken.
- **4209 — no cost when unused.** With As taken, the pages are byte for byte what they are
  today: no new class, no new sheet, no new markup.
- **4210 — tests.** The choice is stored and kept when a style is applied. The classes or
  filters are present only where 4202 says. Pages with As taken are unchanged (the hash
  pins). In Chromium: a red and a blue photo, both tinted, come out within a small OKLab
  distance of each other in Club colours, and are as taken in forced colours and print. Dark.
  German.

## 3. Builder check (Rulings 4221–4237) and what the main session decided

The read-only builder check binds over §2 where they differ. In short:

- **An SVG filter on the picture itself (4221–4224).** The three pictures are bare `<img>`s
  inside grids and flex rows, and they carry the card-to-page `view-transition-name`. A
  wrapper with an `::after` layer, as the cover uses, would break both. Instead,
  `Theme.picture_filters` holds an inline, `aria-hidden` SVG with two filters, `pic-tint`
  and `pic-tint-dark`. Each is one `feColorMatrix`: the cover's duotone is linear, so one
  4×5 matrix reproduces it exactly. The string is empty when the choice is As taken. A new
  sheet `pic-colours.css` (cap 900 bytes) applies the filters inside `@media screen`, with
  dark, forced-colours and `:not(.is-cancelled)` rules. Measured in Chromium: the duotone
  matches the cover's within 1/255; a red and a blue photo end up 0.019 apart in OKLab
  instead of 0.365; the view transition keeps the tint; print and forced colours show the
  picture as taken.
- **Which pictures (4225–4229).** `.session-thumb` (cards and list rows), `.spotlight-picture`
  and `.session-hero`. «More sessions», the month and «My sign-ups» have no pictures.
  Example sessions' pictures tint with no extra code.
- **Storage and editor (4230–4233).** The field is `session_tint`, reusing `CoverTint`,
  after `welcome_style`. It is not in `LOOK`. Migration `0034_session_tint`. The form
  copies it as it copies the cover's tint. It sits in the «Home page» section after the
  month overview. The preview's field list in `appearance-admin.js` needs the new name
  (16 bytes).
- **As taken stays byte for byte (4234).** Every addition renders empty on an existing line.
  No pinned-page helper changes.
- **German, tests, order (4235–4237).** As written below.

Main-session rulings:

- **Ruling 4240 — §3 binds.** The technique, the placement in «Home page» (the draft's
  «next to the cover's tint» is struck) and the sheet's name are the builder's.
- **Ruling 4241 — the editor script's cap.** `appearance-admin.js` may grow to 17600 bytes
  (from 17550) for the one name. The exact length and hash pins move with it, each with a
  comment naming this ruling. Nothing else is added to the script.
- **Ruling 4242 — other browsers.** Only Chromium is measured. The README says that a
  browser which cannot draw the filter shows the pictures as taken. No test claims
  Firefox or Safari.
- **Ruling 4243 — the session page's preview.** The editor's session-page preview has no
  large picture (it never had one), so the home preview is where the choice shows. The
  draft's 4207 holds for the home preview only.
- **Ruling 4244 — the look sheet.** Round 86's sheet does not show this choice (it is not
  part of the look).
- **Ruling 4245 — order.** Built after round 86. The migration number is rechecked then.
- **Ruling 4246 — the German is the main session's.** The implementer writes the English
  with `# Translators:` comments and `tests/test_german_round87.py` marked xfail («German
  written by the main session»). It never runs makemessages or compilemessages.
- **Ruling 4247 — the test tour.** One step: choose «Club colours» for the session pictures
  and look at the picture cards.

The builder check's full text follows.


Checked against /tmp/claude-0/s/869182837240/scratchpad/wt/integ (HEAD 5dd38d9, theming migrations end at 0031,
appearance-admin.js is 17533 bytes here; round 84 takes it to 17544, tests/test_card_style.py:767). Experiments:
/tmp/claude-0/s/869182837240/scratchpad/bc87/ (gen.py, gen2.py, gen3.py, pt.css, shot*.js, cmp*.js; Chromium 158 via
Node Playwright). Nothing inside any worktree was touched.

### What is there today (facts the rulings rest on)

- Session pictures are shown to members in exactly three templates, each a bare `<img>` with no wrapper:
  - `signups/templates/signups/_session_row.html:21` `<img class="session-thumb">` (two branches: picture cards, and the
    list layout's small picture when `picture` is true). Used on the home page only with a picture: the «More sessions»
    rows on the session page pass `picture=False` (session_detail.html:76), month views (`_month_overview.html`) and
    «My sign-ups» show none.
  - `signups/templates/signups/_spotlight.html:6` `<img class="spotlight-picture">`.
  - `signups/templates/signups/session_detail.html:15` `<img class="session-hero{% if state == "cancelled" %} is-cancelled{% endif %}">`.
  Nothing else renders `pic_url`, `pic_large_url` or `picture_large_url` (grep over signups/ and theming/). Cancelled
  sessions are filtered out of the home list (views.py:68 `cancelled_at__isnull=True`), so `is-cancelled` only ever
  occurs on the hero.
- All three carry `view-transition-name:pic-<id>; view-transition-class:session-picture` (the card to page flight,
  Ruling 476). site.css:328 sizes the pseudo-elements.
- The cover's technique (tint.css, 1395/1400 bytes) needs a wrapper with `position:relative; isolation:isolate` and an
  `::after` layer. An `<img>` cannot have `::after`, and none of the three pictures has a wrapper: the thumb is a grid
  item of `.session-card` (cards.css:9 `grid-area:1/1`; site.css:271-277 `order`, `flex`, `:has(.session-thumb)`), the
  spotlight picture a grid child of `.spotlight-card` (spotlight.css:8,27,28), the hero a block child of the content.
- Existing filters on these pictures: dark pages dim them with `brightness(.85)` at specificity (0,3,0)
  (site.css:29, 42; spotlight.css:32, 34); `.session-hero.is-cancelled{filter:grayscale(1)}` (site.css:279) and its dark
  twins (:30, :43, specificity (0,4,0)).
- Round 62's wiring of `cover_tint` (all to be copied): models.py:123 `CoverTint`, :363 field; forms.py:123 declared
  `ChoiceField`, :212-213 `_cover_tint_before`, :470 `data.get(...) or self._cover_tint_before`; theme.py:442
  `cover_tint_of`, :509 into `Cover(tint=...)`; admin.py:59 `_CHOICES`, :361 `preview_appearance`'s `Appearance(...)`
  copy, :541 fieldset, :799 the `text` dict; appearance-admin.js:103 and its two uses (:124 URL params, :326 change
  listeners).

### Measured (Chromium 158, Playwright)

All in bc87/. «dist» is the OKLab Euclidean distance of two pixels.

1. SVG duotone on the `<img>` works with `filter:url(#id)` from an external stylesheet, chained with `brightness()`, in
   `data-mode` light/dark and `prefers-color-scheme`, under `forcedColors:'active'` and `media:'print'` (rules in
   `@media screen`).
2. Red and blue photos of equal luminance, Club colours (accent #1f6f5c, second #e8a33d): dist 0.0000 at the dark end,
   0.003 mid, 0.019 at the light end (8-bit clipping); as taken 0.12 to 0.34. Flat saturated red (200,40,40) and blue
   (40,60,200): dist 0.019 (as taken 0.365). Soft tint: 0.06 to 0.21 (as taken 0.12 to 0.34); flat pair 0.227.
3. The single-matrix duotone below reproduces the real cover (tint.css `.cover-duo`, light) within 1/255 on every
   channel; the dark duotone (pale = `color-mix(second 10%, #cfccc6)`, deep = `color-mix(accent 45%, #000)`, times .7)
   within 1/255. The soft tint matches mid and light tones exactly; the darkest ~5 % of tones differ by up to 10/255
   (the browser's ClipColor in the `color` blend; the matrix cannot clip like that). Fine.
4. View transition (same-document, `view-transition-name` + `view-transition-class:session-picture`, animation paused
   at 1 s): the snapshot is the tinted picture (pixels (45,83,70) .. (99,122,107), green; as taken it would be red).
   So a tinted thumb flies into a tinted hero, same filter, same colours, no jump. The existing dark `brightness(.85)` on
   named images already relies on this.
5. Cancelled hero stays grey in light and dark; forced colours give the as-taken pixels (190,57,47) in light and the
   dimmed (162,48,40) in dark, exactly today's.
6. Not tested (no Firefox/WebKit here): Gecko and WebKit support `filter:url(#id)` on HTML elements and
   `color-interpolation-filters`, for years (Firefox 35+, Safari 9.1+); an engine that does not apply it shows the
   picture as taken, a safe fallback. Say so in the build notes; do not claim it was tried.

### Rulings

- **4221 - Technique: (b), an SVG filter on the `<img>` itself, no wrapper.** (a) is rejected: it needs a wrapper
  around each of the three images, which changes the grid/flex structure in cards.css, site.css and spotlight.css,
  moves `view-transition-name` (and so the Ruling 476 flight) to the wrapper, and would have to be conditional markup in
  the pinned pages. (b) costs no markup on the `<img>` at all. Also rejected: a pure-CSS `filter` chain (`sepia`
  `hue-rotate`, a one-hue ramp, cannot map shadows and lights to two colours); `mix-blend-mode` on the `<img>` (it
  blends with whatever is behind, the card, not with a colour of ours). Replace the draft's 4203 with this.
- **4222 - What the filter is: one `feColorMatrix` per mode, nothing else.** Not `saturate 0` plus
  `feComponentTransfer` tables: that is three more elements and a rounded table, where the colour map is linear and one
  4x5 matrix does it exactly. Always `color-interpolation-filters="sRGB"` (the default `linearRGB` would give
  different colours from the cover) and `x="0" y="0" width="1" height="1"` (no 10 % margin to paint).
  Formulas, `L = (.2126, .7152, .0722)` (CSS `grayscale`), all channel values 0..1:
  - Club colours, light: `deep = oklab-mix(accent, #000, 65 %)`, `pale = oklab-mix(second or accent, #fff, 25 %)`.
    Dark: `deep = oklab-mix(accent, #000, 45 %)`, `pale = oklab-mix(second or accent, #cfccc6, 10 %)`, then times
    `dim = .7` (the cover's `--dim`). `accent` and `second` are the palette's own for that mode:
    `theme.light.accent / .second`, `theme.dark.accent / .second` (`Palette.second` equals `accent` without a second
    colour, palette.py:169, which is what `var(--second, var(--accent))` gives).
    Row for channel c (the contrast 1.1 of the cover folded in):
    `[k*L_r, k*L_g, k*L_b, 0, deep_c - .05*(1-deep_c)*pale_c]` with `k = 1.1*(1-deep_c)*pale_c`; dark rows times `dim`
    (all five numbers). Why: the cover is `screen(deep, multiply(pale, g))` = `deep + (1-deep)*pale*g`, linear in the grey.
  - Soft tint: `t = .35`, `Lb = (.3, .59, .11)` (the compositing spec's luminosity, not `L`), `cs` = the mode's accent.
    Row for channel c: `[(1-t)*[i==c] + t*Lb_i for i in r,g,b] + [0, t*(cs_c - Lb.cs)]`. Dark: the three linear
    numbers of each row times `.85` (site.css's dimming comes first on the cover, the layer is not dimmed), the offset
    unchanged. Alpha row `0 0 0 1 0` always.
  - Numbers with at most 4 decimals, zeros as `0`. Measured: the whole `<svg>` with two filters is about 520 bytes.
  - The OKLab mix is a new small function `oklab_mix(a, b, share)` in theming/palette.py beside `mix()` (palette.py:143),
    using the existing `_oklab` (:83) and the inverse (`_srgb`, :104 region), clamped; `color-mix(in oklab)` has no
    gamut mapping beyond that. A Chromium test (4236) pins it against the browser's own `color-mix`.
- **4223 - The markup: empty when «As taken».** New in `theming/theme.py`: `Theme.picture_filters: str = ""` (the
  ready `<svg>...</svg>`, or empty) and `picture_tint_of(appearance)` (the stored value if it is in
  `Appearance.CoverTint.values`, else `"none"`, like `cover_tint_of` at :442), called from `theme_from` which fills
  `picture_filters` only when the tint is not `none` (the preview builds unsaved looks through the same function:
  admin.py:339 then `theme_from`). The `<svg>` is exactly
  `<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><filter id="pic-tint" ...>
  <feColorMatrix type="matrix" values="..."/></filter><filter id="pic-tint-dark" ...>...</filter></svg>`:
  `position:absolute`, because a 0x0 inline svg alone in a line can still make a line box; not `display:none`
  (Safari and Chrome then drop the filter). Both modes are always emitted (a missing id would silently drop the filter).
  Placement, every tag on the same line as an existing tag so that an empty render adds no byte, not even a newline:
  - session_detail.html:15, `{% if picture %}{{ theme.picture_filters|safe }}<img class="session-hero...`
    (only with a picture).
  - home.html:7, `{% block content %}{{ theme.picture_filters|safe }}` (same line; the line break after the tag stays
    where it is). Emitted on the home page whenever tinted, with or without a picture on it (about 520 bytes; checking
    pictures in the head would cost more than it saves).
  - The sheet: `{% if theme.picture_filters %}<link rel="stylesheet" href="{% static 'signups/pic-colours.css' %}">{% endif %}`,
    in home.html's scripts block (line 5) **before** the existing tint.css link and after the welcome link (it must come
    after spotlight.css, whose dark rule it overrides; being before tint.css keeps
    test_cover_tint.py:394 `scripts.endswith(LINK)` true), and at the end of session_detail.html's scripts block
    (line 11, `{% endif %}{% endblock %}`, gated also on `picture`). The new file's name must not contain `tint.css` or
    `cover.css`: tests assert both absent from other pages (test_cover_tint.py:469-476). `pic-colours.css` is safe.
  - Nowhere else: no class on any `<img>`, no `data-` attribute on `<html>`, nothing in base.html, nothing in
    `_session_row.html`/`_spotlight.html` (they stay byte-identical, which keeps every pinned picture test untouched).
- **4224 - The sheet `signups/static/signups/pic-colours.css`, cap 900 bytes** (draft below is 714 with its comment;
  tested in Chromium, bc87/pt.css). One selector list, three times, all inside `@media screen` (print and the poster
  show the pictures as taken, 4208), no `@supports` needed (no colour mixes in CSS):
  ```
  /* The session pictures in the club's colours (round 87). */
  @media screen{
  :root :is(.session-thumb,.spotlight-picture,.session-hero:not(.is-cancelled)){filter:url(#pic-tint)}
  :root[data-mode=dark] :is(<same>){filter:url(#pic-tint-dark)}
  @media (prefers-color-scheme:dark){:root:not([data-mode=light]) :is(<same>){filter:url(#pic-tint-dark)}}
  @media (forced-colors:active){
  :root :is(<same>){filter:none}
  :root[data-mode=dark] :is(<same>){filter:brightness(.85)}
  @media (prefers-color-scheme:dark){:root:not([data-mode=light]) :is(<same>){filter:brightness(.85)}}
  }
  }
  ```
  (The last nested media line was not in my tested file; it is needed so that «auto» mode with a dark device in forced
  colours keeps today's dimming. Add it and re-run the forced-colours check.) Specificity: the light rule is (0,3,0),
  the dark ones (0,4,0), above site.css's (0,3,0) and spotlight.css's (0,3,0) dark rules, and later in the cascade.
  `:not(.is-cancelled)` leaves the cancelled hero to site.css's grey (4226). Dimming is inside the SVG for the dark
  filter, so no `brightness()` in the tinted rules. No `!important`, no `z-index`, no left/right words.
  `:is()` and `:not()` with a compound are already used by site.css.
- **4225 - Which pictures (4202 stands, made exact).** Tinted: `.session-thumb` (both branches of `_session_row.html`),
  `.spotlight-picture`, `.session-hero`. Not tinted: the admin's picture previews and cover crop frames; the poster, the
  programme, the email pictures, the share picture and link card (all drawn server-side, they do not render these
  templates); the cover (own choice); the date tiles and `.session-panel` / `.spotlight-panel` (no picture). No other
  template shows a session picture to members (checked: grep above); the draft's «more sessions or month views» do not
  have pictures.
- **4226 - Cancelled, over, example.** A cancelled session's hero keeps `grayscale(1)` exactly as today (excluded by
  `:not(.is-cancelled)`; measured grey in light and dark). A session that has taken place has no special picture style
  today; it is tinted like the rest. Example sessions' pictures are ordinary `SessionPicture` rows drawn by demo.py
  (`demo_pictures.draw(...)`; `cover_is_sample` is only about the cover), so they tint with no extra code.
- **4227 - The flight (Ruling 476).** Both ends carry the same filter in the same mode, so the group's old and new
  snapshots are tinted alike (measured, point 4 above): no colour jump, nothing to do. Do not add the tint to a
  wrapper or to the `::view-transition-*` rules. The `object-fit:cover` rule for the pseudo-elements is untouched. Keep
  the rule that a thumb and a hero are always tinted together: that is why one setting drives both, and why 4202 may not
  be split later («cards only» would make the picture change colour in flight).
- **4228 - Dark pages (4204 made exact).** The tinted picture is dimmed as the cover's tint is: Club colours with the
  dark colours of 4222 times .7 (the cover's `--dim`), Soft tint with `.85` before the layer. Both are in the SVG's dark
  filter; `data-mode="dark"`, `data-mode="light"` and the `prefers-color-scheme` auto case are the three selectors in
  4224. The preview's `data-mode` on `<html>` (base.html:3) works the same.
- **4229 - Forced colours and print (4208).** Forced colours: `filter:none` in light, today's `brightness(.85)` in dark
  (4224); measured as taken. Print: the tint rules are in `@media screen`, so print shows the file as taken (site.css:369
  hides `.session-thumb` in print anyway; the hero prints as taken).
- **4230 - Storage.** `Appearance.session_tint = models.CharField(_("Colours of the session pictures"), max_length=10,
  choices=CoverTint, default=CoverTint.NONE, help_text=...)`, placed **after `welcome_style`** in models.py (not beside
  `cover_tint`: test_welcome_headline.py:41 pins `welcome_style` right after `cover_tint`). Reuse `CoverTint` (same three
  values, same three msgids). Not in `LOOK` (models.py:21, a test pins `len(LOOK) == 14`, test_cover_tint.py:198, which
  round 84 and 85 will have moved; leave the count to them and assert `"session_tint" not in LOOK`). Saved styles, look
  codes, earlier looks, plans and «Try a new look» need no code: they carry `LOOK` only, and no `Appearance(...)`
  elsewhere copies fields (grep: only admin.py:196 for thumbs and :339). Migration
  `theming/migrations/0034_session_tint.py`, dependency `("theming", "0033_header_second")`, one `AddField` with choices,
  default `"none"`, `max_length=10`, label and help (recheck the number when building: after rounds 84 and 85 land it is
  0034; if 84 or 85 slip, the next free number). Round 86 has no migration.
- **4231 - The words.**
  English label «Colours of the session pictures»; help «Drawn by the browser: the files stay as they are. Link
  previews, emails, the poster and the programme show the pictures as taken.» (the draft's help promised nothing about
  where; this says it, and replaces «link previews show it as taken», which is the cover's). Choices reuse
  «As taken», «Soft tint», «Club colours» (po lines 3148, 3152, 3156, already translated).
  German, formal and with «ss»: label «Farben der Bilder bei den Anlässen»; help «Vom Browser gezeichnet: Die Dateien
  bleiben, wie sie sind. Linkvorschauen, E-Mails, Plakat und Programm zeigen die Bilder wie aufgenommen.»
  («Linkvorschauen» as po:2908, «Plakat» po:1297, «Programm» po:309, «E-Mails» po uses «E-Mail».) Translators comments on
  both new msgids in models.py; the form takes label and help from the model field as `welcome_style` does
  (forms.py:~131). Compile `django.mo` (it is committed).
- **4232 - The form.** Declare on `AppearanceForm` (forms.py, after `welcome_style`) a `ChoiceField(label=..., choices=
  Appearance.CoverTint.choices, required=False, help_text=...)` with label and help taken from
  `Appearance._meta.get_field("session_tint")`, as `welcome_style` is (forms.py:131-135). It is not in `Meta.fields`
  (forms.py:182, like `cover_tint`), so **yes, it must be copied by hand**: `self._session_tint_before =
  self.instance.session_tint` and `self.fields["session_tint"].initial = ...` next to forms.py:212-215, and
  `appearance.session_tint = data.get("session_tint") or self._session_tint_before` in `_apply_cover` (forms.py:471,
  the same method sets `welcome_style`; it runs on every save, with or without a cover). Without that copy the field
  would be dropped on save, or reset to `""` by a post that omits it. An unknown value is refused by `ChoiceField`.
- **4233 - The editor.**
  - Placement: **«Home page» fieldset, after `month_overview`** (`["layout", "month_overview", "session_tint"]`, admin.py
    ~:569): not beside the cover's tint as the draft says. The cover section is only about the cover file, is hidden
    for viewers without a cover, and the setting is about the session list and pages. (If the main session prefers the
    draft's place, put it last in `cover` at admin.py:541 and in `FORM_ONLY` accordingly; the page works either way.)
    A viewer sees the model field read only, like `welcome_style` (test_editor_sections.py:19-21: it is excluded from
    `FORM_ONLY` for that reason, so exclude `session_tint` there too).
  - Preview, with no bytes of new logic: `_CHOICES["session_tint"] = Appearance.CoverTint.values` (admin.py:59, the loop
    at :376 applies it generically), `preview_appearance`'s `Appearance(...)` copies `session_tint=saved.session_tint`
    (admin.py:361), and the `text` dict (admin.py:~799) gets `"session_tint": obj.session_tint` so the previews open
    with the typed value after a failed save.
  - **appearance-admin.js: it needs one name added, and it does not fit.** The list is hard-coded at :103
    (`["cover_style", "cover_tint", "welcome_style"]`); `previewUrl` (:124) and the change listeners (:326) loop over
    it, so nothing but that array changes. `, "session_tint"` is 16 bytes: 17544 + 16 = 17560 > 17550. No way around it
    without JS: the iframe URL is built there. Ruling: add `"session_tint"` to that array and **raise the cap to 17600**
    (precedent: Ruling 3052d, 17500 to 17550), re-pinning the exact length and sha256 where they are pinned
    (test_card_style.py:675, 767-768; test_editor_sections.py:213, 402; test_motion.py:544, 642; test_own_styles.py:463;
    test_header_edge.py:736) and the cap comment `<= 17550` in test_cover_style, test_cover_tint:795, test_dark_mode_editor,
    test_earlier_looks, test_logo_alone, test_month_overview, test_text_size, test_theming, test_two_colour_styles
    (`grep -l 17550 tests/*.py`). The shorter name `pics` would still be over (+9 = 17553), so keep the descriptive name.
    «Try a new look» draws nothing of it (it is in the covers list, not `looks`).
  - The home previews use the club's real first three upcoming sessions (admin.py:456-470), so they show the tint
    exactly when one of those has a picture (always for the example sessions of demo.py). The **session-page preview
    shows no hero at all** (`preview_context`, admin.py:439, passes no `picture`), so the draft's «the preview shows the
    choice at once» holds for the home preview only; do not add a sample picture to the session preview (the cover's
    preview has the same limit and 4207 does not ask for more). Say so in the build notes.
- **4234 - As taken, byte for byte (4209).** Every addition is `{{ theme.picture_filters|safe }}` (empty string) or a
  `{% if theme.picture_filters %}` link, each on an existing line, so no template renders a byte differently. The pinned
  page tests need **no new `before_round_*` helper**: test_card_style.py (`before_round_74` :570, `before_round_80`
  :613, `before_round_81` :636, `PAGES_BEFORE`), test_dates_on_one_card.py (`without_round_66/73` :1126-1146, the hash
  pins from round 63), and the other sha256-pinned pages (test_cover_style, test_cover_tint, test_dark_band,
  test_header_edge, test_look_for_a_season, test_moment_of_joy, test_month_overview, test_motion, test_own_styles,
  test_paper, test_heading_font, ...) keep passing unchanged. Those fixtures also have no session picture, so the hashes
  could not catch an `<img>` change; the picture pages are guarded by test_member_pictures.py, test_picture_cards.py,
  test_spotlight.py, test_session_over.py, test_more_sessions.py, test_always_dark.py and test_friendly_edges_css.py
  (they grep `session-thumb`, `spotlight-picture`, `session-hero`), which stay untouched because the `<img>` tags do
  not change. The new check (4236 d) renders the pages with a picture and `none` through the same
  «template less this round's additions» comparison as test_cover_tint.py:395-425.
  Two existing tests need a touch: test_cover_tint.py:450-460 pins the exact sheet order for covers (unchanged as long as
  the session tint is `none` there, so no edit), and test_editor_sections.py:150-175 (the editor's field order, add
  `"session_tint"` after `"month_overview"`) and `HOME` at :26.
- **4235 - Risks found in the draft.**
  1. 4203 left the technique open: decided (4221). The «filter needs no wrapper» claim is right; the cover's technique does
     need one, and is wrong here.
  2. 4207 «the preview redraws»: needs the JS name and the cap raise (4233); the draft counted no bytes. This is the only
     JS change.
  3. 4202 says «the large picture on the session page» but the session page's preview has none (4233).
  4. «No new sheet» in 4209 is true for As taken only; say «no new sheet, class or markup when As taken».
  5. Specificity: a plain `.session-thumb{filter:url()}` would lose to the dark `brightness(.85)` rules in dark pages
     (the same trap as round 62's 1805); the selectors of 4224 are built for it. A builder who writes the rule shorter
     will pass the light tests and fail the dark one: keep the dark Chromium test (4236 c).
  6. Inline `<svg>` in `display:none` breaks the filter in Chrome and Safari; the `position:absolute` form is required.
  7. Filter on a lazy image is fine (filter applies to the box, the decode happens whenever); no `will-change` is wanted.
  8. A tinted thumb in the picture cards is part of a grid item with `overflow:hidden` on the card (cards.css:7): the filter
     is on the `<img>` inside it, clipped as before. No change.
  9. Soft tint is only close to the cover's in the darkest 5 % (up to 10/255, measured); accept, do not chase it.
  10. The tint is global, not per session: the draft has no way to keep one picture as taken. Fine, out of scope; note it in
      the README as the cover's 1811 does.
  11. Accessibility: the pictures keep `alt=""` (thumb, spotlight) and the hero's real alt; nothing moves. A strong duotone
      lowers the contrast inside the picture, but no text sits on it (the card text is below; the date tile is opaque).
  12. A club that sets Club colours with the accent and second colour near each other (look_check's «second colour hardly
      shows», look_check.py:28) gets a nearly one-colour picture; that is the choice's nature, no new tip.
- **4236 - Tests to add, and the order of work.**
  New file `tests/test_session_picture_colours.py` (module-level `pytestmark = django_db`, use test_cover_tint.py's
  helpers as a model):
  a. Storage and form: the field is a three-choice `CharField(max_length=10)` default `none`, after `welcome_style`; the
     migration adds exactly that one field and `makemigrations --check` is clean; the editor saves each value; a post
     without it keeps the stored one; an unknown value is refused and changes nothing; not in `LOOK`; look code identical
     for every value; a saved style, a pasted code, a plan and «Try a new look» leave it alone; no earlier look recorded
     by changing it; the editor shows it in «Home page» after «Show a calendar...» (month overview); a viewer sees it read
     only.
  b. Theme: `picture_tint_of` for each value and an unknown one; `Theme.picture_filters` empty for `none`, contains two
     filter ids and the `sRGB` attribute for the others; the matrices of 4222 for a fixed accent and second against
     hand-computed numbers; with no second colour, pale uses the accent; `oklab_mix` agrees with Chromium's `color-mix`
     within 2/255 for three palettes (browser test, skip as the existing Chromium tests do when no browser).
  c. Chromium (look at test_cover_tint.py:647 for the way these are run): a page with a red and a blue session picture
     (use two generated PNGs through `save_picture`), Club colours: the two thumbs, spotlight pictures and heroes come out
     within 0.03 OKLab of each other (measured 0.0 to 0.02); Soft tint: closer than as taken; As taken unchanged pixels;
     dark (`data-mode=dark` and emulated `colorScheme:'dark'` with no `data-mode`): both tinted and dimmed, equal to the
     cover's duotone within 3/255; `data-mode=light` on a dark device: light colours; forced colours: as taken (light) and
     `.85`-dimmed (dark); print emulation: as taken; the cancelled hero grey whatever the tint; thumb and hero have the same
     pixels at the same size (4227).
  d. Pages: with `none` the home page (list and cards, with and without spotlight and cover) and the session page are
     byte-for-byte what the current templates render less this round's additions (copy
     `without_this_round`/`home_now_and_before`), for pages with pictures; with `soft` or `duo`: the `<svg>` once, in the
     home page's content and before the hero on the session page, the sheet once, last but for tint.css/edge/motion
     (home) and last (session page, only with a picture); no svg and no sheet on privacy, «My sign-ups», a manage page, the
     confirmation pages, «More sessions» rows, the poster, the programme, emails, the manifest, the share picture, the link
     card and the picture files (same bytes with and without the choice, as test_cover_tint.py:488-545); the session page
     without a picture has neither svg nor sheet.
  e. The sheet: size cap 900, name has no `tint.css`/`cover.css`, every rule in `@media screen`, no `!important`,
     `:not(.is-cancelled)` present three times, the dark selectors before the forced-colours block, specificity above
     site.css's two dark rules (quote them as test_cover_tint.py:588-600 does).
  f. Editor: `_CHOICES` has the key and the preview follows a valid parameter and keeps the saved value otherwise; the
     iframes' sources carry `session_tint` (home previews; not the email preview); a failed save refills with the typed
     value; the home preview draws the filter for a tinted choice; the script's covers array has the four names, its
     size is the new exact length and under 17600, hash re-pinned.
  g. German: `tests/test_german_round87.py` (as test_german_round83.py): label, help, the three choices still translated,
     no «ß», formal.
  h. Re-pins: the cap and hash lines of 4233; test_editor_sections field order and `FORM_ONLY`.
  Order: (1) model, migration, form, `_apply_cover` copy, tests 4236 a; (2) `oklab_mix`, `picture_tint_of`,
  `Theme.picture_filters`, tests b; (3) the sheet and the three template additions, tests d, e (the As-taken byte test
  first: it must be green before any visible change); (4) Chromium tests c; (5) editor wiring, JS name, cap raise and the
  re-pins, tests f, h; (6) German and `compilemessages`, tests g; (7) README (next to the cover tint paragraph at
  README.md:669), full suite.
- **4237 - Reversals and conflicts.** None. 4204 is consistent with Ruling 1805 (the cover is the exception to 1408, the
  pictures keep the same dimming through the SVG); 4202 does not touch Ruling 476, and 4227 pins why.

### Short answers to the numbered questions

1. (b), one `feColorMatrix` per mode, ids `pic-tint` and `pic-tint-dark`, inline `<svg>` emitted only when tinted (4221-4224).
2. Field `session_tint`, `max_length=10`, reuse `CoverTint`, migration 0034, not in `LOOK`, form must copy it by hand
   (forms.py:471 pattern), «Home page» fieldset, preview via `_CHOICES` + `Appearance(...)` copy + `text` dict, and a
   16-byte JS addition that needs the cap raised to 17600 (4230-4233).
3. Thumb (both branches of `_session_row.html`), spotlight picture, session hero; nothing else exists for members; the
   flight stays consistent because both ends take the same filter (4225, 4227).
4. Dark, forced, print, cancelled, examples as 4224-4229; As taken is byte-identical, no pinned test needs a new helper
   (4234).
5. Draft risks in 4235; German: label «Farben der Bilder bei den Anlässen», help as 4231, choices reuse po:3148-3157.
6. 4236.

## 4. What the builder decided (Rulings 4250a–4250m)

Built on round 85 (bea9c12; round 86 is not in this tree, 4244 and 4245), test-first, one commit
per plan task, migration 0034 as planned. Measured in Chromium 158 on the dev server with a
migrated copy of the check database (club #b4462b, second #2f5d8a, the cover as a band tinted
«duo») and four example sessions with demo.py's pictures, at 390 and 1280 px, light and dark,
for each of the three values, at a device pixel ratio of 2: the thumbs, the spotlight picture and
the hero turn into the club's two colours with «Club colours», lean towards the club colour with
«Soft tint», and are dimmed in dark as the cover is; the cancelled hero stays grey; nothing
scrolls sideways. axe (WCAG 2.0/2.1 A and AA) finds nothing on the home page (picture cards and
list, a category filter) and on a session page (with a picture, and cancelled) at either width
in either mode. With «As taken» the home and session pages are byte for byte those of bea9c12
(tests d). A saturated red and blue picture measured through the filters (OKLab distance, the
palette's own): as taken .365; «Soft tint» .20 to .27 (they stay apart); «Club colours» .016 to
.023 (one family), for a green, a rust and a red club.

- **4250a – Numbers keep their leading zero.** `_number` writes at most 4 decimals and strips
  trailing zeros (4222) but writes `0.1747`, not `.1747`, the way SVG attributes are commonly
  written; the `<svg>` with both filters is 573 bytes (soft) and 575 (duo), not «about 520». A
  test pins it under 600.
- **4250b – `oklab_mix` returns unrounded floats.** `oklab_mix(a, b, share)` in palette.py gives
  the clamped sRGB channels 0..1 so that the matrix is built from exact numbers and rounded once.
  To share the inverse without copying it, `_srgb` now calls two small helpers,
  `_linear_of_oklab` and `_encoded` (clamp and transfer); its output is unchanged (the palette
  tests pass as before). A Chromium test pins `oklab_mix` against the browser's own
  `color-mix(in oklab, …)` within 2/255 for the sixteen mixes of four looks (both modes, deep and
  pale).
- **4250c – `picture_filters(light, dark, tint)` reads only the two palettes.** A module function
  in theme.py, filled in by `theme_from`, so plans, the previewed look and «Try a new look» follow
  the colours they show with no code of their own (tested); `picture_tint_of` as 4223.
- **4250d – The sheet as 4224, its comment shorter, `:not(.is-cancelled)` six times.** 889 bytes
  of 900 (the comment names theme.py's filters). 4224 says the list appears «three times»: it
  counted the tinted rules; the forced-colours rules carry the same list, so the cancelled hero
  keeps site.css's grey there too. Tests pin six rules, all in `@media screen`, and the
  specificity above site.css's and spotlight.css's dark rules.
- **4250e – As taken, byte for byte, with one spy.** A spy on `views.render` renders the same
  context a second time through the templates less this round's additions (the added tags
  removed as text), and the two pages must be equal, on the home page (both layouts, with and
  without a welcome, a tinted cover, a coloured header, an edge, motion, the month overview) and
  on the session page (with a picture, cancelled with one, without one). A second test pins that the
  additions are each there once, on lines that were already there. That the templates less the
  additions are bea9c12's was checked by hand with git (a test cannot ask git).
- **4250f – The flight is tested against a live server.** The pixel checks of every mode run
  through the suite's `played` harness; the flight to the session page (Ruling 476) does not:
  with Playwright's fulfilled requests Chromium skipped the cross-document transition in about two
  runs of three (the old page had one, the new page's `pagereveal` none). Against pytest's live
  server it ran three of three; the animations are held at 125 ms of .25 s and the group's middle
  is sampled.
- **4250g – Tolerances.** Pixels of a filtered photo against the matrix applied by hand: 3/255;
  the flight's middle against either end: 6/255 (the snapshot is scaled while it flies).
- **4250h – README.** A paragraph «Colours of the session pictures» right after the cover tint's,
  with 4242's sentence that only Chromium was measured.
- **4250i – The test tour.** 4247's step is added to step 17 (the home page section, which
  already asks for picture cards) rather than numbered anew, so the later steps keep their numbers.
- **4250j – A pin moved.** test_welcome_headline.py pinned the end of home.html's scripts block;
  it now expects the new link between the welcome link and tint.css's, as 4223 places it.
- **4250k – German.** tests/test_german_round87.py holds 4231's label and help and the reused
  choices («Wie aufgenommen», «Sanft getönt», «In den Vereinsfarben»), xfail until the main
  session writes them (4246); no `makemessages`, no `compilemessages` (4231's last sentence is the
  main session's). It also asserts no «ß».
- **4250l – A cancelled session's page with a picture still gets the `<svg>` and the sheet.**
  4223 gates them on `picture` only; the sheet leaves that hero alone, so they draw nothing, and
  gating on the state as well would add template logic to a pinned line for about 1 kB.
- **4250m – `focusable="false"` stays.** It is in 4223's markup; axe does not object, and old
  Edge would otherwise put the hidden `<svg>` in the tab order.

## 5. Code review (Rulings 4251a–4251f)

The review rendered one lossless test image (greys 0–255, black, white, saturated colours) as
tint.css's cover and as the hero and thumb, in Chromium 158, for five looks (default #1f6f5c,
yellow #f2c500, navy #1b2a5e, #b4462b with #2f5d8a, #1f6f5c with #e8a33d), both tints, light,
always-dark and auto-dark, and again in the running app with one upload used as both. As taken
is byte for byte; where the tint applies, the flight, cancelled heroes, forced colours, print,
axe, the editor and the German are sound. Two claims of §3 are not: the single matrices do not
match the cover outside mid tones.

- **4251a – Soft tint draws the blend itself (High).** One matrix cannot do what
  `mix-blend-mode: color` does at the gamut's edge (ClipColor). Measured: the default green's
  white turns (236,255,255) on a session picture and stays white on the cover; yellow is off by
  up to 66/255 (white turns (255,255,189)); navy's black turns (0,0,18); #b4462b's black turns
  (28,0,0). That is the spec's own example, the white paper of a scanned flyer. Replace
  `_soft_rows` with the blend drawn in the filter, the same as tint.css line 6 paints:
  `<feFlood flood-color="{the mode's accent}" flood-opacity=".35"/>`
  `<feBlend in2="SourceGraphic" mode="color"/>` `<feComposite in2="SourceAlpha" operator="in"/>`.
  Dark: the picture dimmed first by a `feComponentTransfer` (linear, slope `PICTURE_DIM`, .85) on
  `SourceGraphic`, given a `result`, which is the blend's `in2`; the layer is not dimmed (4222's
  order stands). `color-interpolation-filters="sRGB"` and the 0/0/1/1 region stay. The
  reviewer's prototype is within 3/255 of the cover in all 15 soft cases. Another engine that
  ignores `mode` would draw normal compositing, a 35 % wash of the club colour over the photo,
  still the photo: acceptable, and 4242's README sentence (only Chromium measured) stands.
- **4251b – The duotone in two steps (Medium).** The cover's `contrast(1.1)` clamps the grey to
  0..1; the folded matrix does not, so blacks, blown highlights and white paper are off by up to
  9–12/255 in light and 6–7 in dark (default look, white: cover (203,227,220), picture
  (212,235,228)). Two `feColorMatrix` steps: first the grey with the contrast, each of R, G, B
  `1.1·L_r 1.1·L_g 1.1·L_b 0 −0.05` (a step's output is clamped to 0..1); then per channel c
  `(1−deep_c)·pale_c·dim 0 0 0 deep_c·dim`, alpha `0 0 0 1 0`. Prototype: within 2/255 in all 15
  duo cases. 4222's «one `feColorMatrix` per mode» and §3's «within 1/255» and «mid and light
  tones exactly» are replaced by 4251a and this ruling.
- **4251c – A test that draws the cover beside the picture (Medium).** The tests proved the
  browser applies the matrix, not that the picture matches the cover: `cover_soft` left out
  ClipColor, the duo samples never reached the clamp, and the only comparison with the cover was a
  Python model on two mid tones. New Chromium test, through the suite's `played` harness: one page
  per case showing a lossless 0–255 grey ramp plus black, white, the six primaries and secondaries,
  #f2c500 and #1b2a5e, once as the cover (tint.css, `.cover-soft` / `.cover-duo`) and once as
  `.session-hero`, with the real theme CSS, site.css, tint.css, pic-colours.css and
  `picture_filters()`. Looks: default, yellow #f2c500, navy #1b2a5e, #b4462b with #2f5d8a; light
  and dark (`data-mode`); both tints: 16 cases, each patch's centre within 3/255. The Python
  models either gain ClipColor and the clamp (W3C Compositing, SetLum/ClipColor) with samples at
  the extremes, or are deleted where the Chromium test covers them; the test that checks pixels
  against `apply(matrix, pixel)` is deleted or rewritten for the new filters. 4250g's 3/255 now
  means «against the cover».
- **4251d – The `<svg>` may grow to 900 bytes.** 4250a's pin (under 600) moves to under 900 for
  either tint, with this ruling's number in the test. If the measured size is over 900, stop at
  the smaller markup that still passes 4251c and report it; the cap does not move again in this
  wave.
- **4251e – Paint cost: no change (Low).** 26 pictures, software raster, full scroll: at 390 px
  raster time goes from about 220 ms (as taken) to about 370 (either tint), about +70 %; at
  1280 px within noise; the scroll's duration is the same, so no frames are dropped. Rechecked
  after 4251a and 4251b only if the new filters are visibly slower in the 4251c run.
- **4251f – Unchanged.** As taken byte for byte (4234), where the tint applies (4225), the
  flight (4227), cancelled, forced colours and print (4226, 4229), the editor (4233), the German
  (4231) and the README all stand. No new msgid.
