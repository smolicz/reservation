# Round 98: pictures in shape («Bilder in Form»)

Date: 2026-12-17. Rulings 5301–5315; builder check 5321–5339 (§3); main session 5340–5359;
built 5360a… (§4).

## 1. Why

The looks rounds gave clubs their own corners, cards, buttons, header, headings, fonts and,
in round 97, dates. The session pictures are the largest things on a club's home page, and
they still have one shape everywhere: a rectangle with the theme's corners (site.css 271 and
278 give `.session-thumb` and `.session-hero` `border-radius: var(--radius)`; in picture
cards and the spotlight, the card's own corners clip the picture, cards.css 8–9,
spotlight.css 6). Site builders now offer picture shapes as a preset choice. Squarespace's
image block, for example, has a «Shape» picker with an arch, an oval, a circle and a tilted
rectangle next to the plain frame. The arch is the shape most used on family, school and
small-business pages. This is general practice, not a source this round relies on.

This round adds one look setting, «Form der Bilder bei den Anlässen», with four shapes.
The default is today's frame, and pages that keep it stay byte for byte the same.

What the code says, checked against the integ checkout (6351af1: rounds 88–92 and 95
built; 93, 94, 96 and 97 specified):
- **Where session pictures show.** Exactly three `<img>`s (round 87, Ruling 4225):
  - `.session-thumb` in `_session_row.html:21`: the picture card's picture, or the list
    row's small square. Round 91's compact phone rows hide it below 32rem (rows.css 13);
  - `.spotlight-picture` in `_spotlight.html:6`;
  - `.session-hero` in `session_detail.html:18`.
  - Without a picture, a card shows `.session-panel` and the spotlight shows
    `.spotlight-panel`: a tinted panel, sometimes with the pattern as a `::before`.
- **Not where the task assumed.** «Mehr Anlässe» on the session page shows no pictures: it
  passes `picture=False` (session_detail.html:81). The editor's session-page preview has
  none either (Ruling 4243).
- **Links and focus.** No picture is itself a link. A card's link is the
  `<a class="card session-card">` around it, which is focused with
  `:focus-visible{outline:3px solid var(--link);outline-offset:2px}` (site.css 64). The
  spotlight's link is its title, stretched over the card by `::after` (spotlight.css). The
  hero is no link.
- **Cover and poster.** The cover (`.cover img`) is a full-width band (site.css 257), a large
  picture, or the picture beside the welcome text (cover.css). The poster's picture is a
  strip of the page (poster.html 59–62).
- **Server-drawn pictures.** The share picture, the link card and the icons are drawn by
  Pillow (signups/share_picture.py, link_card.py).

Measured in Chromium 158.0.8127.88 on port 8755, with a copy of the r97 database migrated
through theming 0036. Every shape was injected into the editor's previews and the real
pages, with a test photo of faces placed on the lines at 1/6, 1/3, 1/2, 2/3 and 5/6. The
scripts, the CSS drafts, `measure-final.json` and the screenshots are in
`/tmp/claude-0/s/869182837240/scratchpad/r98/` (`measure.js`, `el.js`, `checks.js`,
`sheetfit.js`, `poster.js`, `el/*.png`).

## 2. Rulings

- **5301 — The setting: four shapes.**
  - **The field.** `Appearance.picture_shape` (`PictureShape` TextChoices, `max_length=10`,
    default `"corners"`). Its label is «Shape of the session pictures» («Form der Bilder bei
    den Anlässen»), worded like round 87's «Farben der Bilder bei den Anlässen». The choice
    labels use `pgettext_lazy("picture shape", …)`:
    - `corners`, «Like the corners» («Wie die Ecken»): today's frame with the theme's
      radius. This is the default, and nothing changes.
    - `arch`, «Arch» («Rundbogen»): the top is an elliptical arch, and the foot keeps the
      corners. The word is not «Bogen», which the header's edge «Curve» already uses.
    - `pebble`, «Pebble» («Kiesel»): four unequal soft corners, like a flat stone. The
      smallest corner is at the bottom left, under the date tile.
    - `slant`, «Slanted edge» («Schräge Kante»): the foot rises to the right. It is not
      «Rand», which is the header's edge.
  - **Rejected:**
    - Circle or oval. They hide 21.5 % of a 3:2 frame (π/4 is kept).
    - Pill. It hides 14.3 % of a 3:2 frame, and on the square list picture it becomes a
      circle.
    - A tilted or rotated picture. It would need overflow and its own room, and it breaks
      the grid at 320 px.
    - A wave or a torn edge. The header already has the wave, and on an 88 px picture it
      looks like noise.
    - Mask images or SVG blobs. They need files, and their outlines vanish in forced
      colours.
    - A different shape on each card. The card-to-page flight (Ruling 476) would morph
      between shapes, and one preview card would no longer stand for all of them.
  - **Its place in the editor.** «Formen und Kopfzeile», right after round 97's «Datum»:
    corners, card_style, buttons, date_style, picture_shape, motion, celebrate, header,
    pattern, edge. It is a shape like the others, and the «Wirkung» sets write shapes
    (5311). Round 87's «Farben der Bilder» stays under «Startseite», because it is not a
    look (Ruling 4201).
  - **Help text.** "On the home page and on each session's page. Arch and pebble round off
    the corners of the picture; its middle always stays. The cover picture, the poster and
    link previews keep their shape."

- **5302 — Which pictures take the shape.**
  - **They do:** `.session-thumb` (picture cards, and list rows from 32rem), `.spotlight-picture`
    and `.session-hero`. Without a picture, `.session-panel` and `.spotlight-panel` take the
    shape too, so a row of cards reads as one set.
  - **They do not:**
    - the compact phone rows, which have no picture below 32rem (round 91);
    - «Mehr Anlässe», which has no picture;
    - the cover (5304) and the poster (5313);
    - the share picture, the link card and the icons (5313);
    - emails, the programme, the month overview and «Meine Anmeldungen», which have no
      pictures;
    - the welcome logo and the category signs.
  - **What the shape is applied to.** The `<img>` or the panel itself. The link, the card
    and the spotlight's title are never shaped (5307).

- **5303 — The four shapes, exactly, and «no lost faces».**
  - **CSS only.** `border-radius` for the arch and the pebble, `clip-path: polygon()` for
    the slant. No mask and no file. Percent radii follow every frame: 3:2 cards, 2:1 cards
    on one column, 4:1 panels, square list pictures, the 16:9 spotlight and hero, and the
    spotlight beside its text. The sheet is in 5305.
  - **The arch in a card.** In a picture card and in the spotlight, the picture is flush
    with the card's edges. There the arch stands on a straight foot (radius 0 at the bottom),
    and the card's own corners clip the rest, as today. In list rows and on the hero, the
    foot keeps `var(--radius)`.
  - **The date tile.** In picture cards it still overlaps the picture by half. The slant
    keeps the full height on the left, under the tile, and the pebble's smallest corner
    (20 % × 26 %) is there too.
  - **«No lost faces», as a rule and a test.** A shape may hide at most **12 %** of any frame
    and **none** of the frame's inner two thirds: the rectangle between 1/6 and 5/6 of its
    width and of its height. That rectangle holds every thirds line, where people and faces
    are usually placed. With a picture's focus «top» (`object-position: center top`), the
    chosen part sits at the frame's top. There the arch keeps the middle and rounds only the
    outer sixths. That cost is the reason the help text says that the corners are rounded
    off.
  - **Measured by hit testing** (`elementFromPoint` on a 120 × 120 grid; Chromium clips hit
    testing by `border-radius` and `clip-path`). Each frame was measured with square, soft
    and round corners. The hero was measured with the saved round corners only:

    | Frame (viewport) | px | Like the corners | Arch | Pebble | Slant |
    |---|---|---|---|---|---|
    | Picture card, 3 columns (1280) | 329×219 | 0.0–0.1 % | 10.0 % | 9.0 % | 6.4–6.5 % |
    | Picture card, 2 columns (700) | 324×216 | 0.0–0.1 | 10.2 | 9.0 | 6.5–6.6 |
    | Picture card, 1 column (390) | 356×178 | 0.0–0.1 | 9.9 | 9.0 | 7.0–7.1 |
    | Picture card at a true 320 | 286×143 | 0.0–0.2 | 9.9 | 8.9 | 7.0–7.2 |
    | Panel, 1 column (390) | 356×89 | 0.0–0.2 | 9.3 | 8.7 | 7.0–7.2 |
    | List row, 5.5rem (560) | 88×88 | 0.1–2.9 | 9.3–10.9 | 8.2 | 7.0–8.9 |
    | List row, 7rem (768) | 112×112 | 0.0–1.7 | 9.9–10.7 | 8.5 | 7.0–8.2 |
    | Spotlight 16:9 (390) | 356×200 | 0.8–0.9 | 11.0 | 9.5 | 7.0–7.1 |
    | Spotlight at 320 | 286×161 | 0.8–1.0 | 10.7 | 9.3 | 7.0–7.2 |
    | Spotlight beside the text (1280) | 511×286 | 0.0–0.1 | 10.3 | 9.1 | 4.9–5.0 |
    | Session page (390) | 358×201 | 0.3 | 10.4 | 9.1 | 7.2 |
    | Session page (1280) | 640×360 | 0.1 | 10.4 | 9.2 | 4.0 |

    The inner two thirds lost 0.00 % in every case. The largest share is 11.0 %, under the
    12 % cap. The test photo shows it: the faces on the 1/6 and 5/6 lines stay whole, and
    only what lies outside them is rounded off (`el/sheet-hero1280.png`, `el/cards1280-*.png`).
    The help text says the same in words.

- **5304 — The cover keeps its own shape.** Measured with the arch, the pebble and the slant
  applied to `.cover img`:
  - **The band.** At 1280 px it is 1280×320, and at 390 px it is 390×128. The welcome card
    covers its lowest 40 px (13 % and 31 %). An arch or a pebble opens grey corners of
    `.cover`'s `var(--border)` right under the header, and that grey runs the width of the
    page (`el/sheet-cover1280.png`). A slant's cut is hidden under the welcome card,
    except at the edges.
  - **The large picture** has the same overlap, by 5rem.
  - **Beside the text,** the picture is flush with the welcome card, and the card's corners
    already shape it.
  - **The ruling.** The cover is a page band, not a framed picture, and the header's edge
    (round 61) already shapes the band's top. So the setting covers the session pictures
    only, its help says so, and its name says «bei den Anlässen».

- **5305 — On the pages.**
  - **The theme.** `Theme.picture_shape` (default `"corners"`) and
    `picture_shape_of(appearance)`, which works like `heading_style_of`: the stored value if
    this version knows it, else `"corners"`. It is set in `theme_from`.
  - **The attribute.** `base.html` puts
    `{% if theme.picture_shape and theme.picture_shape != "corners" %} data-pictures="{{ theme.picture_shape }}"{% endif %}`
    on `<html>`, right after round 97's `data-dates`.
  - **The sheet.** A new `signups/static/signups/pic-shapes.css` is linked where the
    pictures can be, as round 87's pic-colours.css is: in home.html's `scripts` block right
    after the pic-colours link, with
    `{% if theme.picture_shape and theme.picture_shape != "corners" %}`, and in
    session_detail.html with `{% if picture and theme.picture_shape != "corners" %}`. It is
    linked for every medium, because the session page prints its picture. Its cap is
    **1,300 bytes**; the draft below is 1,194.
  - **Specificity.** `html[data-pictures=…] :is(…)` beats site.css (0,1,0) and cards.css's
    `.session-cards .session-thumb{border-radius:0}` (0,2,0). The arch's flush rule is
    (0,3,1).

  ```css
  /* The session pictures' shape (round 98, Rulings 5302-5306), linked only when it is not «Like the corners». The picture or its panel only, never the link or card around it: focus rings stay whole. */
  html[data-pictures=arch] :is(.session-thumb,.session-hero){border-radius:50% 50% var(--radius) var(--radius)/50% 50% var(--radius) var(--radius)}
  /* Flush with a card's edges, the arch stands on a straight foot. */
  html[data-pictures=arch] :is(.session-cards .session-thumb,.session-panel,.spotlight-picture,.spotlight-panel){border-radius:50% 50% 0 0/50% 50% 0 0}
  html[data-pictures=pebble] :is(.session-thumb,.session-panel,.spotlight-picture,.spotlight-panel,.session-hero){border-radius:30% 42% 36% 20%/38% 30% 42% 26%}
  html[data-pictures=slant] :is(.session-thumb,.session-panel,.spotlight-picture,.spotlight-panel,.session-hero){clip-path:polygon(0 0,100% 0,100% calc(100% - min(14%,1.75rem)),0 100%)}
  /* A panel's pattern stays inside the shape. */
  html[data-pictures] :is(.session-panel,.spotlight-panel){overflow:hidden}
  /* Forced colours draw the spotlight's panel as a line: kept whole. */
  @media (forced-colors:active){html[data-pictures=slant] .spotlight-panel{clip-path:none}}
  ```

  - **The panels need `overflow:hidden`.** Measured: without it, the spotlight panel's dot
    pattern (`::before`, `inset:0`) showed outside the arch and the pebble, because a
    border radius does not clip an absolute child (`el/sheet-panel.png` before,
    `sheet-panel2.png` after). `clip-path` clips it anyway.
  - **The slant's depth** is `min(14 %, 1.75rem)`: 10–12 px on a list picture, 1.75rem on
    the session page. On a wide hero, 14 % would be a ramp.
  - **The default stays byte for byte.** With `corners` there is no attribute and no link.
    The theme CSS, the templates' markup, site.css, cards.css and spotlight.css do not
    change. Every existing hash (`PAGES_BEFORE`, `CSS_BEFORE` and the `before_round_*`
    helpers in tests/test_card_style.py) therefore passes unchanged, with no
    `before_round_98` helper.
  - **New tests.** For arch, pebble and slant, each page equals the `corners` page once
    ` data-pictures="X"` and the pic-shapes.css link are each removed exactly once. The pages
    are home in list and card layout, a session page with a picture, and the editor's home
    preview. On confirm, manage and a session page without a picture, only the attribute is
    removed: they have no link.

- **5306 — Dark pages, the tint, forced colours, paper.**
  - **Dark and always dark.** Pages dim pictures with `filter: brightness(.85)` (site.css
    29, 42; spotlight.css), and round 87 tints them with `filter:url(#pic-tint…)`
    (pic-colours.css). CSS applies the filter first and then clip-path and border-radius, so
    the two do not meet.
    - Measured: dark, with the «Club colours» tint and each shape: tinted and shaped
      (`el/cards1280-*-dark-duo.png`).
    - The cancelled hero's grayscale stays.
  - **Forced colours.** The pictures keep the shape: a shape is not a colour, and round 87
    already shows them as taken (Ruling 4208).
    - The card's border and the focus ring are system colours, unchanged.
    - The cards' panel becomes Canvas, as it does today.
    - The spotlight's panel is drawn with a 1 px CanvasText line inside it (spotlight.css).
      The line follows the arch and the pebble (measured: `el/sheet-panel2.png`).
      `clip-path` cut the slant's line open along the foot, so in forced colours the
      slanted panel keeps its rectangle (the last rule above).
  - **Paper.**
    - The list and card pictures, the spotlight picture and both panels are not printed
      today (site.css 369, spotlight.css, cards.css), and they stay unprinted.
    - The session page's picture prints in its shape. Measured with
      `emulateMedia({media:"print"})`: the computed `border-radius`/`clip-path` are kept
      and the screenshot and the PDF show the shape (`el/sheet-print.png`).

- **5307 — Focus rings and layout (WCAG 2.4.7, 2.4.11, 2.4.13; 1.4.10).**
  - **Never on a focusable element.** The shape is applied only to the `<img>` or the panel,
    never to `a`, `.card`, `.session-card`, `.spotlight-card` or `.spotlight-title`. A test
    reads every selector in pic-shapes.css and checks this.
  - **Measured.** The first picture card on the real home page was focused with Tab, at 1280
    and 390. In the 8 px band around its border box, where the 3 px outline at 2 px offset
    lies, each shape changed **0 pixels** against «Wie die Ecken». The ring (`solid 3px`,
    offset `2px`) is the same (`el/focus*.png`). The card's `:target` outline (cards.css)
    and the spotlight card's border on `:focus-within` are unaffected in the same way.
  - **Layout unchanged.** `border-radius` and `clip-path` change no box.
    - Measured: on all 13 frames × 4 shapes × 3 corners, each element's rectangle and the
      page's height equal those of «Wie die Ecken».
    - `scrollWidth` equals the width at a true 320 px, so nothing scrolls sideways.
    - Larger text scales the rem sizes as today.
  - **Not colour alone, contrast.** Nothing new carries meaning. The pictures are
    decoration (`alt=""`) except the hero, whose `alt` is the description, unchanged.
  - **Motion.** Nothing moves; reduced motion is unaffected.
  - **The card-to-page flight** (Ruling 476) keeps its names. Mid-flight capture was not
    measured: a cross-document flight starts a new renderer, and CDP's playback rate does
    not carry over. The end state shows the hero in its shape (`el/vt-*.png`). The builder
    records one frame mid-flight. If Chromium's snapshot drops the shape during the flight's
    0.3 s, that is accepted and §4 records it.

- **5308 — The look machinery.**
  - **LOOK.** `picture_shape` becomes the 18th and last name in `LOOK`, after round 97's
    `date_style`.
  - **The form and the admin.**
    - `Meta.fields` lists it after `date_style`.
    - The fieldset is as in 5301.
    - `_CHOICES` gets it after `date_style`.
  - **Stored looks.** `StoredLook` gets
    `picture_shape = CharField(max_length=10, default="corners")`, with the comment «those
    kept before round 98 are like the corners». EarlierLook, SavedStyle and PlannedLook
    inherit it.
  - **Migration `theming/migrations/0038_picture_shape.py`.** Four AddFields, depending on
    round 97's `0037_date_style`. Round 96 adds no migration, so round 97's is 0037. If round
    97 landed under another number, take the next free one and record it in §4.
  - **`appearance-admin.js`.**
    - `looks` gets `"picture_shape"` right after `"date_style"`, and the comment «carry none
      of the other ten» becomes «eleven».
    - That is +20 bytes: 17,556 after round 94, 17,569 after round 97, 17,589 after this
      round. The cap of 17,600 stays.
    - The literal, the comment, the length and the SHA are pinned where round 97 re-pins
      them.
    - If round 97's built file leaves less than 20 bytes, the comment becomes «carry none
      of the others» (it then needs no count again) before any cap moves.
  - **change_form.html.** Saved styles and earlier looks carry `data-picture_shape` (18 data
    attributes). The ready-made styles' buttons render an empty value, which the editor's
    check skips, as it skips round 97's date.
  - **`_NOT_IN_A_STYLE`** gets `"picture_shape"`: the ready-made styles do not set it.
  - **`_DIFFERENCES["picture_shape"]`** goes right after `"date_style"` (the pinned order),
    with the four labels of 5314. Round 93's `_EARLIER_ORDER` gets it at the same place.
  - **What already works through `LOOK`, with no change.** Saved styles, plans, «Zuletzt
    verwendet», the look check and «Gespeichertes Erscheinungsbild zeigen» (compare.js
    compares preview URLs, which carry the field through `_CHOICES`). Tests check that every
    value round-trips through each.

- **5309 — Look codes become `look6/`.**
  - **Why.** A new look field gets a new prefix (Rulings 4338, 5207). An older reader must
    refuse a code rather than drop a setting.
  - **Python.** `PREFIX = "look6/"`, with eighteen values and `picture_shape` last.
    `OLD_PREFIXES` = {`look5/`: ("corners",), `look4/`: ("filled", "corners"), `look3/`:
    ("standard", "filled", "corners"), `look2/`: ("filled", "standard", "filled",
    "corners"), `look1/`: ("straight", "filled", "standard", "filled", "corners")}, which
    is round 97's map with `"corners"` appended. The ValueError reads "a look code has
    eighteen values, or fewer after look1/ to look5/".
  - **`look-code.js`.** `"look6/"`, `look([1-6])` and
    `if (v < 6) parts.push("corners"); // Ruling 5309` (+51 bytes: 3,989 after round 97 →
    about 4,040). The cap goes from 4,000 to **4,100** in its four pins
    (test_button_style.py:294, test_look_code.py:597, test_look_on_a_phone.py:861,
    test_previews_follow_the_form.py:390).
  - **The README's example code** follows.
  - **If round 97 took a prefix other than `look5/`,** use the next one and add round 97's
    to the old prefixes.

- **5310 — The editor: an eleventh group of radio cards.**
  - **The cards.** Round 94's `ChoiceCards` adds the group «Form der Bilder bei den
    Anlässen» after «Datum». It has four cards whose words are the choice names.
  - **The sample** is CSS only and `aria-hidden`, with no text. It is a small 3:2
    «landscape» (sky in the tinted button's fill `--lc-fill`, a hill in the club colour
    `--lc-accent`) drawn in the shape. The variables already exist (round 94's
    `choice_colours`), so the server adds nothing.
    - The slant is drawn deeper (25 %) than on the pages, so it reads at 24 px.
    - «Wie die Ecken» follows the checked corners: the group joins round 94's (and round
      97's) `:has(#id_corners …)` radius rules with `,[data-field=picture_shape]`
      (+54 bytes).
    - Rendered light, dark and with each radius: `el/sample.png`.

    ```css
    /* Pictures (round 98): a small landscape in the saved colours, in each shape. */
    [data-field=picture_shape] .look-sample::before{inset:6px 10px;border-radius:var(--r);background:linear-gradient(165deg,var(--lc-fill) 58%,var(--lc-accent) 58%)}
    [data-field=picture_shape] [data-value=arch]::before{border-radius:50% 50% var(--r) var(--r)/50% 50% var(--r) var(--r)}
    [data-field=picture_shape] [data-value=pebble]::before{border-radius:30% 42% 36% 20%/38% 30% 42% 26%}
    [data-field=picture_shape] [data-value=slant]::before{clip-path:polygon(0 0,100% 0,100% 75%,0 100%)}
    ```

  - **The cap.** choices.css grows by about 621 bytes (567 for the samples, 54 for the
    joins). Its cap is the built size after round 97 plus this round's measured growth,
    rounded up to the next 100, and at most 8,100.
  - **Editor height.** The editor gets one more row of cards. The builder measures the
    page at 1280 px before and after, and the growth must stay under about 120 px.
  - **Previews.** The preview URL takes `picture_shape` like any `_CHOICES` field, so both
    previews follow the unsaved choice.
    - Round 93's `preview-shows.js` MAP gets, on the home preview,
      `picture_shape: ".spotlight-picture,.spotlight-panel,.session-thumb,.session-panel"`.
      The session-page preview has no picture (Ruling 4243), so the field gets no selector
      there and shows the top, as round 93 does for a part a page lacks.
    - This is about +80 bytes, under round 93's cap rule.
    - `pick.js` is not changed: a new pick target would change every preview's bytes.
  - **Viewers** see the choice's words, read-only.

- **5311 — «Wirkung» sets set the pictures' shape.**
  - **The sets.** Round 94's `FEELS` (six keys after round 97) gets a seventh,
    `picture_shape`:
    - Ruhig → `corners`: today's frame, in Ruhig's square corners;
    - Freundlich → `arch`;
    - Verspielt → `pebble`;
    - Sportlich → `slant`, next to Sportlich's slanted header edge.
  - **Why.** The four sets get four different shapes. Unlike the edge and the pattern, the
    pictures show under any header. So, like round 97's date, this makes each set visibly
    different on every page with pictures, which further answers Ruling 4927's weakness.
  - **«No lost faces» holds for every set's shape (5303).** The preview shows the result
    at once (round 93).
  - **`feel.js`.** `NAMES` gets `"picture_shape"` (+17 bytes), and the buttons carry
    `data-picture_shape`. «Wie vorher» and «Wirkung: X» compare seven fields. If the built
    file goes over its cap after round 97, the cap rises to the next 100.
  - **The help text gets a new msgid,** and round 97's goes away: "Corners, cards, buttons,
    the date, the pictures' shape, the header's edge and pattern in one click. Each can still
    be changed on its own below. The edge and the pattern show with a coloured header."
    Its Translators comment names the seven fields.
  - **Tests.** The four sets give four different shapes. Bold buttons still come only with
    bold cards.
  - **The set thumbnails** do not change (5313).

- **5312 — The look on one sheet: a sixth cell «Bilder».**
  - **The cell.** The «Formen» list gets a sixth cell after round 97's «Datum». It shows a
    small landscape in the club colour (`.shape-picture`, 3.25rem, 3:2) in the saved shape,
    and the shape's name.
    - The sheet's `shapes()` context adds `picture_shape` and `picture_label`.
    - The sheet's own `<style>` gets four short rules: the same radii and polygon as 5310,
      with `var(--radius)`.
    - `.shape-picture` joins the `print-color-adjust: exact` list (sheet.html 37), so
      paper keeps it.
  - **The columns.** `.shapes` gets six columns in print and from 60rem, three from 40rem
    (two even rows), and two below 40rem.
  - **Measured** with round 97's cell simulated, in German and English, as an A4 PDF:
    - six columns: one page in both languages, and the list stays 86 px tall;
    - five columns with a sixth cell that wraps: two pages in German;
    - three columns: two pages in German.

    So six columns it is (`el/sheet-six.png`).

- **5313 — What leaves it alone.**
  - **The poster.** It keeps its picture with the corners. Its picture is a strip that gives
    way to the text (poster.html 153–156): 900×139 px at 900 px in print emulation (6.5:1),
    and about 3.6:1 to 5.8:1 on A4. An arch there is a flat lens, and its top cuts the
    faces that the strip's crop has already moved to the top edge (measured:
    `el/sheet-poster.png`).
  - **The share picture, the link card and the icons.** Pillow draws them. Their picture is
    a full-bleed panel, and chats and feeds crop previews again in their own shapes. They do
    not change, as round 97 decided for the date.
  - **Emails, the programme and the month overview** have no pictures.
  - **Thumbnails** do not draw pictures, and look-thumb.css is at 3,790 of 3,800 bytes. An
    earlier look's button names the shape in words.
  - **«Try a new look»** (`look-mix.js`) does not change, and neither do `GROUPS`, the font
    `PAIRS`, the 1,200-draw digest or `CURRENT` (Ruling 4370i). A test checks that shuffling
    every group and then «Zurück» leaves `picture_shape` as it was.
  - **Ready-made styles** do not set it (5308).
  - **The look check** (round 78) gives no tip. The inner two thirds are never cut, and the
    preview shows the real pictures.

- **5314 — German (Swiss «ss», formal «Sie», «»).**

  | English | German |
  |---|---|
  | Shape of the session pictures (field) | «Form der Bilder bei den Anlässen» |
  | On the home page and on each session's page. Arch and pebble round off the corners of the picture; its middle always stays. The cover picture, the poster and link previews keep their shape. (help) | «Auf der Startseite und auf der Seite jedes Anlasses. Rundbogen und Kiesel runden die Ecken des Bildes ab, die Mitte bleibt immer sichtbar. Titelbild, Plakat und Linkvorschauen behalten ihre Form.» |
  | Like the corners (context «picture shape») | «Wie die Ecken» |
  | Arch (context «picture shape») | «Rundbogen» |
  | Pebble (context «picture shape») | «Kiesel» |
  | Slanted edge (context «picture shape») | «Schräge Kante» |
  | Pictures like the corners (earlier look) | «Bilder wie die Ecken» |
  | Pictures in an arch (earlier look) | «Bilder im Rundbogen» |
  | Pictures as pebbles (earlier look) | «Bilder als Kiesel» |
  | Pictures with a slanted edge (earlier look) | «Bilder mit schräger Kante» |
  | Pictures (the sheet's sixth cell) | «Bilder» |
  | the «Wirkung» help of 5311 | «Ecken, Karten, Schaltflächen, Datum, Form der Bilder, Rand der Kopfzeile und Muster mit einem Klick. Jede Einstellung lässt sich unten weiterhin einzeln ändern. Rand und Muster zeigen sich bei farbiger Kopfzeile.» |

  - **Translators comments.** Each new msgid has one that says what the picture looks like.
    The «picture shape» context keeps «Arch» and «Slanted edge» apart from the header edge's
    «Curve»/«Bogen» and «Slanted edge»/«Schräger Rand» (earlier look).
  - **The German test.** The implementer writes `tests/test_german_round98.py` as xfail, and
    the main session writes the .po.
  - **README and test tour.** The README gets an item «Pictures in shape» after round 97's
    «Dates». docs/test-tour.md gets one step: choose «Rundbogen», look at the picture cards
    and at one session's page, then choose «Wie die Ecken» again.

- **5315 — Tests.**
  - **New, `tests/test_picture_shape.py`:**
    - model, choices, default and migration operations; `LOOK` has 18 names;
    - `picture_shape_of` (an unknown stored value gives corners);
    - the attribute only when the shape is not corners, and the link only on home and on a
      session page with a picture;
    - the equivalence tests of 5305;
    - the sheet's cap; it has no colour literal; every selector targets only the five
      classes, never a link or a card (5307);
    - look codes in Python and node: look1/ to look5/ give corners, look6/ has 18 values,
      look7/ is refused;
    - stored looks and their four labels, `_NOT_IN_A_STYLE`, `_DIFFERENCES`' order;
    - the editor group: POST of every value, and the viewer's words;
    - `FEELS` with seven keys and four different shapes, and `feel.js` `NAMES`;
    - the MAP entry;
    - «Try» leaves it alone;
    - the sheet's sixth cell.
  - **New, in Chromium.** Use round 96's VISIT (Ruling 5106) for true phone widths, with no
    scrollbar CSS.
    - 5303's hit-test grid on the 13 frames × 3 shapes × 3 corners: at most 12 % hidden, and
      0 % of the inner two thirds;
    - every element's rectangle and the page's height are equal to «Wie die Ecken»'s, and
      nothing scrolls sideways at 320 px;
    - the focus band is pixel-identical at 390 and 1280;
    - a panel's pattern stays inside the shape;
    - forced colours: pictures shown, and the slanted spotlight panel's line whole;
    - print: the session page's picture shaped, the others not printed;
    - dark, always dark and the «Club colours» tint: the filter and the shape both apply
      (the computed `filter` is unchanged and `clip-path`/`border-radius` are set);
    - the cover's computed style is equal for all four values;
    - the sheet is one A4 page in German and English;
    - axe on the editor with the new group, in the light and the dark admin.
  - **Existing tests that change, on top of round 97's re-pins:**
    - the `const looks` literals, and the length and SHA of appearance-admin.js;
    - `look5/` → `look6/` wherever round 97 wrote `look5/`;
    - «seventeen» → «eighteen» and the `len(LOOK)` counts;
    - the `_DIFFERENCES` and `_NOT_IN_A_STYLE` pins (test_button_style.py:840, 851;
      test_card_style.py:797, 802);
    - the data-attribute counts (test_look_thumb.py:525, test_own_styles.py:516);
    - the look-code cap in its four places;
    - test_editor_sections' Shapes list and order;
    - round 94's and 97's `FEELS`, feel.js, choices.css and «Wirkung» help tests, and
      test_german_round94/97 for the replaced help msgid;
    - test_look_on_one_sheet's shapes grid (six columns);
    - round 93's MAP tests.

## 3. Builder check (Rulings 5321–5339) and what the main session decided

The read-only builder check binds over §2 where they differ; the main session's rulings bind over both.


Read-only check of r98-spec-draft.md and r98-plan-draft.md against the checkout
wt/bc98 (2da8579), which was not touched. Everything below was built and measured on scratch
copies in this folder:

- **treeF**: checkout + round 94's fixes (the wt/fix94 diff, 4961a–f).
- **treeA**: treeF + round 97. This is the round 97 builder check's scratch build plus
  0037_date_style and date-tiles.css; see r97.patch. It stands in for round 97 as built.
- **treeB**: treeA + round 98 as corrected below; the diff is r98.patch. It holds
  0038_picture_shape.
- **treeC**: treeF + round 98 alone (the 17th field, look5/). It was used only to list the
  tests that round 98 breaks.

Chromium visits went through tidy's harness (`site`, `played`, `in_chromium`), with phones at
true widths and overlay scrollbars. The scratch test file is treeB/tests/test_zz_bc98_measure.py,
and the raw results are in measure/*.json and measure/*.png.

These Rulings bind over the draft.

- **5321 — Facts the draft has wrong.** The build follows the corrected facts.
  - **The sample's variables.** The editor's sample uses `var(--r)` and `--lc-fill`. Neither
    exists. The real ones are:
    - `--lc-r`. choices.css:31–33 sets it on `.look-choices` from the checked corners, with
      `form:has(#id_corners …)`, for every group. So the draft's `:has` join (+54 bytes) is not
      needed: «Wie die Ecken» follows the corners already.
    - `--lc-tint`, the tinted buttons' fill (thumbs.py `choice_colours`).
  - **preview-shows.js has no MAP.** It holds `ROWS`, a list of
    `[names, home selector, session selector]`. tests/test_preview_shows.py:110–122 copies it.
  - **look-code.js.**
    - Its cap is pinned in **five** places, not four:
      - test_button_style.py:304
      - test_heading_style.py:320
      - test_look_code.py:610
      - test_look_on_a_phone.py:861–862, `test_the_scripts_cap_is_3950_bytes`
      - test_previews_follow_the_form.py:390
    - After round 97 the file is **4,078** bytes, not 3,989.
    - With 5322 round 98 adds 94 bytes, not 51.
  - **The «Wirkung» help.** Round 94's fix 4961d has already replaced it: «Corners, cards,
    buttons, the header's edge and pattern in one click. Each can still be changed on its own
    below. The edge shows with a coloured header.» The draft's new msgid in 5311 contradicts
    both 4961d and 5231.
  - **The table in 5303 is biased low.** Its figures come from hit testing, which misses
    pixels along a curved clip. Control: a circle measured **20.66 %** by hit testing, against
    a true 21.46 %. The figures by pixel area are in 5324.
  - **The «later version» examples.** Round 97 moves them from `look5/` to `look6/`. Round 98
    must move them on to `look7/`; see 5339.
  - **The plan follows these Rulings.**
    - Task 1: «before task 1» expects 4,078 bytes for look-code.js. The cap is 4,250, in
      five pins (5334). It is one green commit with 5339's test updates (5242).
    - Task 3: pixel area, not hit testing (5324).
    - Task 4: no `:has()` join (above). The growth is as measured (5329). It uses `ROWS`
      (5331).
    - Task 5: no `FEELS` key, no feel.js change and no new help msgid (5323).
    - Task 6: six columns, with no three-column step (5332).

- **5322 — Codes: `look6/` only for a shape that is not the default; every code writes the
  lowest prefix that can hold it (5222, 5235).** look5/ cannot hold both new fields:
  - Round 97 hands out 17-value `look5/` codes, so `look5/` must keep meaning 17 values.
  - The prefix is the count: `look{len − 12}/`.
  - A round 97 reader then refuses `look6/` («not a look code of this version») instead of
    dropping the shape (4338).

  The code:
  - **Python.**
    - `PREFIX = "look6/"`.
    - `OLD_PREFIXES` is round 97's map with `"corners"` appended (as drafted).
    - `_DEFAULT_TAIL = ("corners", "filled")`. `look_code` pops `"corners"` and then
      `"filled"` while they end the list, and returns `f"look{len(parts) - 12}/"`.
    - The error message: «a look code has eighteen values, or fewer after look1/ to look5/».
  - **look-code.js.** It is 4,172 bytes (+94):
    - `if (p.at(-1) == "corners" && p.pop() && p.at(-1) == "filled") p.pop(); // Rulings 5222, 5322`
    - `/^look([1-6])$/`
    - `if (v < 6) parts.push("corners"); // Ruling 5322`

  Measured on treeB (codes_check.py):
  - The prefixes:
    - A filled date with the corners shape gives `look4/`.
    - Another date with the corners shape gives `look5/`.
    - Any other shape gives `look6/`, also with a filled date: `filled` then stands in its
      slot.
  - Every old code in the tests and the README reads, and its shape is the corners. Four
    strings were refused, and that is right: they were regex fragments or pinned refusals.
  - 3,000 random looks round-trip, and node equals Python on 200 of them.
  - All 736 looks with the corners shape give the same code as round 97, byte for byte.
  - `look7/…` is refused as «not a look code of this version». A `look6/` code with 17
    values is refused with the count message.
  - The README's example (`look4/…`, :541) stays valid. Add one sentence: a shape that is
    not the default writes `look6/`.

- **5323 — The feels leave the pictures' shape alone. 5311 is rejected (the grounds of
  5231/5240).**
  - Stored looks unmatch. After 0038 every stored look has the corners shape. A sixth key
    (Freundlich → arch, Verspielt → pebble, Sportlich → slant) would unmatch every stored
    Friendly, Playful and Sporty look. `feel_of` needs every key, so only Calm would still
    match. Pressed buttons and the «Recently used» feel names (admin.py:386) would go.
  - A feel's picture draws no session picture. look-thumb.css is at 3,790 of 3,800 bytes.
  - feel.js is at 2,197 of 2,200 bytes after 4961a, so the draft's +17 does not fit.
  - So `FEELS`, `FEEL_FIELDS`, feel.js, the feel buttons' data attributes and the «Wirkung»
    help msgid (4961d's) stay as they are. «Wie vorher» restores five values.
  - The draft's 5314 row for the «Wirkung» help is dropped. So is test_german_round94/97's
    change for it.

- **5324 — «No lost faces», measured by pixel area and bounded against «Wie die Ecken».**
  - **The method.** Hit testing undercounts, so the test counts pixels instead. Each frame is
    painted solid `#2a9d8f` (`object-position:-99999px`, background, `::before` none). The text
    and the date tile are hidden. The frame's clip is then screenshotted. All shapes, frames
    and corners were measured this way (pixels.json, analyse_pixels.py).
  - **Measured**, the share of the frame hidden:

    | Shape | Range | Its worst frame |
    |---|---|---|
    | Wie die Ecken | 0.0–3.6 % | list row 88×88, round corners |
    | Arch | 10.7–12.6 % | 12.61 % on the 88×88 list row and 11.89 % on 112×112, both with round corners |
    | Pebble | 8.95–9.98 % | |
    | Slant | 3.97–9.54 % | |

    - The arch is **over the draft's 12 % cap** on round-corner list rows. Most of that is the
      foot's own 18 px corners, which «Wie die Ecken» hides too.
    - Measured beyond «Wie die Ecken» on the same frame: arch at most **10.87 %**, pebble
      9.57 %, slant 7.52 %.
    - The inner two thirds lost **0 pixels** in every case.
  - **Why the inner two thirds never lose a pixel, by analysis:**
    - Arch. The point (1/6, 1/6) lies inside the half-ellipse ((2/3)² + (2/3)² = 8/9 < 1) at
      any ratio.
    - Pebble. No pair of radii sums over 100 % (72/56/64/72), so the browser does not scale
      them. The inner corner points give 0.16 to 0.65 < 1.
    - Slant. Its depth is at most 14 % < 1/6.
  - **The rule.** A shape hides at most **12 % more of a frame than «Wie die Ecken» hides on
    the same frame**, and none of the inner two thirds. Both are measured by pixel area, at
    320, 390, 560, 768 and 1280, with square, soft and round corners. The new Chromium test
    uses this method in place of 5303's hit-test grid and the plan's task 3.
  - **Every new Chromium test goes through tidy's harness** (`site`, `in_chromium`,
    `played`), as this check's visits did, so phones get true widths with overlay scrollbars.
    This replaces the plan's «round 96's VISIT».

- **5325 — Every picture place, and the wide ratio of round 99.** The places, checked in the
  templates and in Chromium:
  - **Picture cards.** `.session-cards .session-thumb`, flush, take the arch's straight foot.
  - **List rows** from 32rem: 5.5rem and 7rem squares.
  - **Round 91's compact phone rows.** rows.css hides `.session-thumb` below 31.99rem, so
    there is nothing to shape.
  - **The spotlight.** The picture and the panel, stacked or side by side.
  - **The session page's hero.**
  - **«Mehr Anlässe».** It is rendered with `picture=False` (session_detail.html:81), so
    nothing is shaped.
  - **Missing pictures.** `.session-panel` and `.spotlight-panel` take the shape.
    `overflow:hidden` keeps their dot pattern inside it (measure/panels.png).
  - **Signs.** They sit in the category labels (signs.css), never in a frame, so they are
    never shaped.
  - **The cover.** Its computed style (`.cover`, `.cover img`) is identical for all four values
    in band, large and beside, at 390 and 1280.
  - **Boxes and layout.** In 168 visits, every element's rectangle and the page's height equal
    those of «Wie die Ecken». Nothing scrolls sideways at 320. The attribute and the link
    appear only for a shape that is not the default, on home and on a session page with a
    picture.
  - **The wide ratio.** Percent radii keep the share whatever the ratio:
    - the flush arch hides (1 − π/4)/2 = 10.73 % at any ratio;
    - the pebble about 9.5 %;
    - the slant at most 7 %, because its depth is `min(14 %, 1.75rem)`.

    Measured on a real 2.4:1 frame (the cards' spotlight beside its text at 1280, 511×213):
    arch 10.75–10.80 %, pebble 9.55 %, slant 6.64–6.75 %. Round 99's 2.4:1 phone spotlight
    therefore needs no change to pic-shapes.css. Its tests add the new frame to 5324's list.

- **5326 — pic-shapes.css as drafted; the links as drafted.**
  - The sheet is the draft's, verbatim: 1,194 bytes, cap **1,300**. Its specificities beat
    site.css and cards.css as the draft says: (0,2,1), and (0,3,1) for the flush arch.
  - base.html keeps the `theme.picture_shape and` guard, as `data-buttons` has one: a page
    without a theme then gets no `data-pictures=""`.
  - session_detail.html uses
    `{% if picture and theme.picture_shape and theme.picture_shape != "corners" %}`, the same
    condition as home.html.
  - Checked: site.css (SHA 11c36723a4a09893…, still pinned), cards.css, spotlight.css,
    rows.css, pic-colours.css, tint.css, cover.css and signup-bar.css are byte-identical in
    treeB.

- **5327 — Focus rings stay whole (2.4.7, 2.4.11, 2.4.13).**
  - Tab reaches the first picture card in 4 presses, at 390 and 1280. Its ring is `solid 3px`,
    offset 2px.
  - The 8 px bands outside the card's border box are pixel-identical (md5) across all four
    shapes (focus.json, focus-*.png).
  - The selectors name only `.session-thumb`, `.session-panel`, `.spotlight-picture`,
    `.spotlight-panel` and `.session-hero`, never a link or a card. The spotlight title's
    stretched `::after` link is not shaped.

- **5328 — Forced colours, print, dark, and round 87's tint (measured, modes.json, 152 cases).**
  - **Forced colours, light and dark.**
    - The pictures keep their shape.
    - The spotlight panel's 1 px CanvasText outline follows the arch and the pebble.
    - The slanted spotlight panel has `clip-path:none` there, so its line is whole.
    - Panels' `::before` is none, as today.
  - **Print.**
    - The home pictures and panels are `display:none`, as today.
    - The hero prints in its shape: computed `50% 50% 18px 18px` for the arch, and so on.
  - **Dark and always dark**, with the tint none, duo or soft.
    - The computed `filter` is unchanged: `url(#pic-tint-dark)` or `brightness(.85)`.
    - The shape applies on top.
    - The cancelled hero keeps its grayscale. That holds by construction: pic-shapes.css sets
      no filter.

- **5329 — The editor's eleventh group: the sample corrected, the growth accepted.**
  - **The sample** (+693 bytes in choices.css), placed before «The pattern in the band»:

    ```css
    /* The pictures' shape (round 98): a picture in the club colour with a pale hill, on a card, in each shape. */
    [data-field=picture_shape] .look-sample{background:var(--lc-card)}
    [data-field=picture_shape] .look-sample::before{inset:3px 11px;border-radius:var(--lc-r);background:radial-gradient(45% 40% at 25% 100%,var(--lc-tint) 96%,#0000),var(--lc-accent)}
    [data-field=picture_shape] [data-value=arch]::before{border-radius:50% 50% var(--lc-r) var(--lc-r)/50% 50% var(--lc-r) var(--lc-r)}
    [data-field=picture_shape] [data-value=pebble]::before{border-radius:30% 42% 36% 20%/38% 30% 42% 26%}
    [data-field=picture_shape] [data-value=slant]::before{clip-path:polygon(0 0,100% 0,100% 75%,0 100%)}
    ```

    - The picture is 30×20 px, 3:2, in the 52×26 sample.
    - The larger hill of my first build (70 % 60 %) hid the silhouette (editor-B-*.png). This
      smaller one keeps all four shapes apart at 320 and 1280, in the light and the dark
      admin, for a green look, a yellow look with round corners and an always dark look
      (sample-*.png).
    - The admin's scheme does not change the look's colours.
    - choices.css's existing `[data-value=slant]{--lc-m…}` also reaches this card. It is
      harmless: the sample does not read `--lc-m`.
  - **Measured** on treeA → treeB (editor-A/B.json):
    - 44 cards; at round 97 there are 40.
    - The lowest card is 49 px, the narrowest 58 px.
    - No sideways scroll at 320, 390 or 1280.
    - The scrollbar wraps no group into more rows.
  - **The four cards wrap 3 + 1** at 320 and in the 1280 form column («Like the corners» is
    the long one), as round 97's date group does.
  - **Growth.** The draft's «under about 120 px» cannot be met. Measured: **+216 px at 1280**
    (with and without a scrollbar), **+188 at 390**, **+259 at 320**. That is two rows of cards
    plus the help: round 97's date group is 180 px.
  - **The rows of cards at 1280** go from 13 (en) and 14 (de) at round 97 to **15 and 16**.
    Round 97 already breaks the `<= 12` of round 94's fix test; see 5339. Accepted, as 5237
    accepted the date's row.

- **5330 — The help text says what is true of the slant too.** The draft's text names the
  arch and the pebble only. The slant cuts the foot.
  - **English:** "On the home page and on each session's page. Each shape takes a little off
    the edges, never the middle. The cover picture, the poster and link previews keep their
    own shape."
  - **German:** «Auf der Startseite und auf der Seite jedes Anlasses. Jede Form nimmt nur an
    den Kanten etwas weg, nie in der Mitte. Titelbild, Plakat und Linkvorschauen behalten ihre
    eigene Form.»

- **5331 — The previews: one `ROWS` row.**
  - The row, right after `session_tint`:
    `["picture_shape", ".spotlight-picture,.spotlight-panel,.session-thumb,.session-panel", ""],`
  - The empty session selector moves the session-page preview to home, as round 93 does for a
    part a page lacks. The session preview has no picture (4243).
  - The file grows by 94 bytes: 5,256 → **5,350**.
  - pick.js does not change.

- **5332 — The look sheet: a sixth cell «Bilder», six columns, no new breakpoint.**
  - The cell, its rules and `.shape-picture` in the print-colour list are as drafted.
  - `.shapes` becomes `repeat(6, …)`. The existing two columns at 40rem or less stay. The
    draft's extra three-column step from 40rem to 60rem is not needed. At 800 px the six
    columns are about 100 px each, and nothing scrolls sideways.
  - **Measured** in en and de, for the green look and tests' `WORST` look, each date style
    and each shape (48 sheets), as A4 PDFs:
    - **one page every time**;
    - the shapes row 115 px (en) and 130 px (de);
    - no sideways scroll at 320, 390, 640 or 800.
  - The existing sheet tests pass on treeB, among them test_look_on_one_sheet,
    test_german_round86's worst case on one A4 page and test_german_round92.

- **5333 — The default page stays byte for byte: the hash tests, run on treeB.**
  - With «Wie die Ecken» there is no attribute and no link. The theme CSS and site.css,
    cards.css and spotlight.css do not change, so there is **no `before_round_98` helper**.
  - Every one of these passes unchanged on treeB, with no change to its hashes: 357 passed,
    including the sheet and width tests.
    - test_card_style.py: `test_soft_renders_the_pages_byte_for_byte_as_before` (`PAGES_BEFORE`,
      helpers `before_round_74/79/80/81/90/91`) and
      `test_soft_writes_the_css_byte_for_byte_as_before` (`CSS_BEFORE`).
    - test_motion.py: `test_no_motion_renders_the_pages_byte_for_byte_as_before` and
      `test_the_theme_css_is_the_same_whatever_the_motion`.
    - test_dates_on_one_card.py: `test_a_home_page_without_kinds_is_as_before`,
      `test_a_session_page_without_other_dates_is_as_before` and
      `test_the_pages_without_kinds_are_served_as_before_round_63`.
    - test_own_font.py: `test_a_stored_file_not_chosen_leaves_the_pages_byte_for_byte`,
      `…_leaves_the_sheet_byte_for_byte` and `test_bundled_heading_fonts_preload_as_before`.
    - test_paper.py: `test_plain_tinted_and_glow_css_are_byte_for_byte_as_before`.
    - test_always_dark.py: `test_follow_the_device_and_always_light_are_as_before` and
      `test_emails_are_the_same_whatever_the_dark_mode`.
    - test_cover_style.py: `test_the_band_page_is_byte_identical`.
    - test_moment_of_joy.py: `test_without_the_celebration_the_page_is_byte_for_byte_as_before`.
    - test_waiting_list_says_so.py: `test_the_other_manage_pages_are_byte_for_byte_as_before`.
    - test_lists_that_fit.py: `test_the_index_is_the_same_page_but_for_the_moved_rules_and_the_link`.
    - test_true_width.py: all.
  - The draft's equivalence tests (5305) are kept.

- **5334 — Caps, measured on fix94 + round 97 (treeA) and then round 98 (treeB).**

  | File | After r97 + fix94 | Cap then | After r98 | Cap for r98 |
  |---|---|---|---|---|
  | appearance-admin.js | 17,569 | 17,600 | **17,589** (+20) | 17,600 stays, 11 left |
  | look-code.js | 4,078 | 4,100 (r97) | **4,172** (+94) | **4,250** (5241: +1 %, next 50), in its five pins |
  | preview-shows.js | 5,256 | 5,262 | **5,350** (+94) | **5,450** (test_preview_shows.py:196) |
  | choices.css | **7,262** | see below | **7,955** (+693) | **8,050** (5241) |
  | feel.js | 2,197 | 2,200 | 2,197 | unchanged (5323) |
  | look-thumb.css | 3,790 | 3,800 | 3,790 | unchanged |
  | pic-shapes.css | — | — | 1,194 | 1,300 (new) |
  | site.css | SHA pinned | | unchanged | unchanged |

  - **Warning for the merge before round 98.** Round 94's fixes add 88 bytes to choices.css
    (6,301 → 6,389). Round 97 alone leaves 26 of its 7,200 cap. So **fix94 and round
    97 together reach 7,262, over 7,200**, and whichever lands second must re-pin the cap by
    5241: about 7,350.
  - appearance-admin.js keeps its cap, so the 17 `<= 17600` pins in 15 files do not move. Only
    the exact-length pins move, from round 97's 17,569 to 17,589.

- **5335 — The look machinery as drafted (5308), with these specifics.**
  - `LOOK` has 18 names, `picture_shape` last.
  - `PictureShape` uses `pgettext_lazy("picture shape", …)`.
  - `StoredLook` gets `CharField(max_length=10, default="corners")`.
  - Migration **0038_picture_shape** depends on `0037_date_style` and has four AddFields:
    appearance, earlierlook, plannedlook and savedstyle. makemigrations --check is clean.
  - The order is after `date_style` everywhere:
    - `CARD_FIELDS`
    - `Meta.fields`
    - the «Shapes and header» fieldset
    - `_CHOICES`
    - `_DIFFERENCES`
    - `_NOT_IN_A_STYLE`
    - `_EARLIER_ORDER`
    - appearance-admin.js `looks` («the other eleven»)
    - both of change_form.html's `data-picture_shape`
  - The earlier-look labels keep 4863: one setting each.
  - It lands as one green commit with the test updates of 5339 (5242).

- **5336 — German.** It is as drafted, except for the help (5330) and the «Wirkung» row
  (5323). The words:
  - the field: «Form der Bilder bei den Anlässen»;
  - the choices: «Wie die Ecken», «Rundbogen», «Kiesel» and «Schräge Kante»;
  - the earlier looks: «Bilder wie die Ecken», «Bilder im Rundbogen», «Bilder als Kiesel» and
    «Bilder mit schräger Kante»;
  - the sheet: «Bilder».

  With «picture shape» as the context, these msgids do not collide with the edge's
  «Slanted edge»/«Schräger Rand» (earlier look), and msgfmt --check passes.

- **5337 — What leaves it alone (5313) holds.**
  - Each of these is unchanged by the build:
    - the poster;
    - the share picture, the link card and the icons;
    - emails;
    - the programme and the month overview;
    - «My sign-ups»;
    - the thumbnails;
    - look-mix.js: `GROUPS` has no `picture_shape`, so «Try» and «Zurück» never touch it;
    - the ready-made styles;
    - the look check.
  - The cover's computed style is identical (5325).

- **5338 — Security, motion and emails: nothing new.**
  - There is no new URL or view, and no GET that changes anything. The shape is POSTed with
    the editor's form, under CSRF.
  - `data-pictures` takes only a choice's value: `picture_shape_of` maps an unknown stored
    value to the corners, and the value is escaped.
  - Preview URLs carry `picture_shape` read-only, through `_CHOICES`.
  - Nothing moves. The card-to-page flight keeps its names.
  - Emails have no session pictures.

- **5339 — Existing tests to update.** The method:
  - The 111 look-related test files of bc97/targeted-files.txt were run on treeC: round 98
    on treeF's base, as the 17th field with `look5/`. So were 15 more files, which a grep for
    what round 98 touches found. The base check on treeF is described under «The result».
    The failures are listed below, by file and test name.
  - Once round 97 has landed, the same tests fail for the same mechanical reasons, one field
    on:
    - look dicts without `picture_shape`;
    - POSTs without it;
    - `LOOK` counts and orders;
    - the `looks` literal and its pins;
    - the caps;
    - the template-line pins;
    - the code prefixes.

    In round 98's real build, read the list as follows:
    - each `look5/` that round 98 writes in treeC is the build's `look6/`;
    - each `look6/` «later version» example becomes `look7/`;
    - «seventeen» becomes «eighteen».

  **The result.** On treeC:
  - **410 tests in 48 files** fail;
  - **4 modules** do not collect.

  The base was checked two ways. The first half of the files ran whole on treeF: 2,874
  passed, none failed. Every one of the 410 was then rerun on treeF, and every one passed.
  So all 410 are round 98's.

  None of them is a change of behaviour for a club. The failures are mechanical:
  - look dicts and POSTs without the new key (most of them);
  - the `looks` literal and the exact length of appearance-admin.js;
  - `LOOK` counts and orders, and the count message;
  - the caps of look-code.js, preview-shows.js and choices.css;
  - the copy of `ROWS`;
  - the template-line pins of home.html and session_detail.html;
  - the editor's group, card and row counts.

  **The modules that do not collect.** test_look_on_a_phone.py:174 runs
  `SEEN_CODE = look_code(SEEN)` at module level. Without `picture_shape` in its look dicts
  it raises `KeyError`, and that takes down the modules that import from it:
  - test_point_at_the_preview.py
  - test_preview_shows.py
  - test_german_round54.py

  To get past that, only line 174 was patched in treeC. After that:
  - test_point_at_the_preview.py and test_german_round54.py pass whole;
  - test_look_on_a_phone.py and test_preview_shows.py fail as listed.

  Below, file by file, with the test names as pytest reports them. `[*]` means every
  parameter fails; otherwise the failing parameters are named.

- **test_always_dark.py**: test_the_editor_offers_and_saves_always_dark, test_the_saved_words_follow_a_save, test_a_style_and_an_earlier_look_keep_always_dark
- **test_appearance_admin.py**: test_bright_colour_is_saved_normalised_and_explained, test_explanation_only_when_the_look_changes, test_png_logo_is_stored, test_logo_at_the_limit_is_accepted, test_logo_can_be_removed, test_new_logo_wins_over_remove, test_saved_message_and_breadcrumb_name_the_club, test_the_editor_saves_a_pattern_and_refuses_an_unknown_one, test_the_script_sends_the_pattern_and_presets_leave_it
- **test_button_style.py**: test_the_select_follows_the_cards_in_shapes_and_header, test_the_editor_saves_the_buttons_and_a_style_keeps_them, test_an_earlier_look_keeps_the_buttons, test_a_preview_link_made_before_still_opens_filled, test_the_buttons_are_the_fifteenth_value_of_a_look, test_the_form_has_it_right_after_the_edge, test_codes_are_written_with_the_buttons_after_the_edge, test_the_buttons_round_trip[*], test_a_look2_code_is_read_with_filled_buttons, test_a_look1_code_is_read_straight_and_filled, test_the_count_message_names_every_version, test_the_script_writes_and_reads_look3, test_the_old_lines_are_still_round_83s_but_for_this_round, test_the_earlier_look_labels_come_right_after_the_cards, test_after_a_styles_name_the_buttons_may_follow_the_cards, test_the_editor_script_sends_the_buttons_with_the_look
- **test_card_style.py**: test_the_card_style_is_part_of_the_look_right_after_the_corners, test_an_earlier_look_keeps_its_card_style, test_a_card_style_change_alone_is_a_change_of_look, test_the_select_follows_the_corners_in_shapes_and_header, test_the_editor_saves_the_card_style[*], test_a_change_of_card_style_keeps_the_old_look_and_a_style_keeps_it, test_the_script_follows_the_card_style_and_a_ready_made_style_keeps_it, test_the_script_is_pinned_and_within_its_cap
- **test_choice_cards.py**: test_a_pasted_code_fills_selects_and_radio_groups_alike[*], test_a_code_with_a_value_the_form_does_not_offer_changes_nothing[*], test_the_nine_choices_are_groups_of_cards_named_by_their_labels, test_every_choice_of_a_card_field_is_saved_and_shown_chosen[*], test_choices_css_is_under_its_cap, test_in_chromium_a_scrollbar_wraps_no_group_into_more_rows, test_in_chromium_every_card_is_a_target_and_nothing_scrolls_sideways
- **test_club_notice.py**: test_an_empty_notice_and_no_date_are_fine, test_a_date_in_the_past_is_allowed, test_saving_a_style_leaves_the_notice_and_keeps_none_in_the_style, test_going_back_to_an_earlier_look_leaves_the_notice, test_the_editor_saves_the_notice_folded, test_saving_a_past_date_shows_the_line_after_the_save
- **test_cover_admin.py**: test_an_uploaded_cover_is_stored_without_location_data, test_remove_clears_every_cover_field_and_the_sample_flag, test_a_new_focus_alone_keeps_the_bytes_and_clears_the_sample_flag, test_the_same_focus_keeps_the_sample_flag, test_a_post_without_cover_fields_keeps_the_cover, test_an_upload_with_a_focus_uses_it_and_clears_the_sample_flag, test_an_upload_keeps_the_stored_focus_when_none_is_sent, test_an_empty_focus_means_unchanged, test_the_cover_is_processed_before_the_save_transaction_opens
- **test_cover_style.py**: test_the_editor_saves_the_style[*], test_a_post_without_the_style_keeps_the_stored_one, test_an_upload_with_a_style_uses_it_and_one_without_keeps_it, test_a_style_is_kept_without_a_cover_and_after_removing_it, test_a_new_style_keeps_the_sample_flag_and_records_no_earlier_look, test_a_saved_style_neither_carries_nor_changes_it, test_the_script_sends_the_style_and_follows_it_at_once
- **test_cover_tint.py**: test_the_editor_saves_the_tint_and_leaves_the_file_alone[*], test_a_post_without_the_tint_keeps_the_stored_one, test_the_tint_and_the_style_are_saved_together, test_replacing_the_cover_keeps_the_tint_and_an_upload_can_set_it, test_removing_the_cover_keeps_the_tint_for_the_next_one, test_a_tint_can_be_chosen_before_there_is_a_cover, test_a_new_tint_keeps_the_sample_flag_and_records_no_earlier_look, test_it_is_not_part_of_the_look, test_a_saved_style_neither_carries_nor_changes_it, test_the_lines_other_rounds_pin_stay
- **test_dark_mode_choice.py**: test_the_admin_saves_off_and_the_page_follows
- **test_dark_mode_editor.py**: test_the_script_watches_the_choice_but_presets_leave_it_alone
- **test_earlier_looks.py**: test_record_stores_the_outgoing_look_with_the_time, test_record_normalises_the_accent, test_a_look_that_exists_moves_to_the_top_without_a_copy, test_entries_equal_to_the_new_look_are_dropped, test_only_the_six_newest_are_kept_and_ties_go_by_id, test_a_save_that_changes_the_look_records_the_old_one, test_a_dark_mode_change_alone_records, test_a_content_only_save_records_nothing, test_saving_back_to_a_recorded_look_leaves_no_hidden_slot, test_a_seventh_look_drops_the_oldest, test_the_stored_look_is_read_fresh_not_from_the_cache, test_a_recorded_look_posted_back_in_capitals_leaves_no_duplicate, test_going_back_and_forth_keeps_each_look_once_newest_first, test_the_row_reads_the_saved_look_fresh_not_from_the_cache, test_the_order_runs_from_the_largest_areas_down, test_a_new_pattern_alone_keeps_the_old_look
- **test_editor_sections.py**: test_an_editor_without_logo_cover_or_styles, test_an_editor_with_logo_cover_and_styles, test_a_viewer_without_logo_or_cover, test_a_viewer_with_logo_and_cover, test_the_page_names_its_fields_in_the_new_order, test_the_script_is_unchanged
- **test_fonts_everywhere.py**: test_the_admin_saves_the_new_choices[*]
- **test_german_round34.py**: test_the_messages_in_german
- **test_german_round51.py**: test_the_messages_are_german
- **test_german_round95.py**: test_own_without_a_file_says_so_in_german
- **test_header_edge.py**: test_a_plan_and_a_preview_wear_their_own_edge, test_the_editor_saves_the_edge_and_a_style_keeps_it, test_an_earlier_look_keeps_the_stored_edge, test_a_preview_link_made_before_still_opens_straight, test_the_edge_is_the_fourteenth_value_of_a_look, test_the_form_has_it_right_after_dark_mode, test_codes_are_written_with_the_edge_after_dark_mode, test_the_stored_edge_is_written_not_the_effective_one, test_the_edge_round_trips[*], test_a_look1_code_is_read_with_the_straight_edge, test_the_earlier_look_labels_come_right_after_the_pattern, test_the_editor_script_sends_the_edge_with_the_look
- **test_header_second.py**: test_a_preview_wears_the_rule_too, test_the_second_header_without_a_second_colour_is_saved_and_shows_the_club_colour, test_a_code_holds_the_second_header_in_its_slot
- **test_header_style.py**: test_the_editor_shows_and_saves_the_header
- **test_heading_font.py**: test_recording_compares_one_spelling, test_the_form_cleans_to_one_spelling, test_the_look_compares_one_spelling, test_the_heading_font_is_part_of_the_look_right_after_the_font, test_save_reload_and_one_spelling, test_the_script_sends_it_and_styles_set_it, test_a_heading_font_change_alone_records_the_old_look
- **test_heading_style.py**: test_the_saved_style_and_earlier_look_buttons_carry_it, test_the_editor_saves_the_style_and_a_saved_style_keeps_it, test_an_earlier_look_keeps_the_headings, test_a_preview_link_made_before_still_opens_standard, test_the_heading_style_is_the_sixteenth_value_of_a_look, test_the_form_has_it_right_after_the_buttons, test_codes_are_written_as_look4_with_the_headings_last, test_look4_round_trips[*], test_an_older_code_is_read_with_standard_headings[*], test_a_look3_codes_buttons_stay_its_own, test_the_count_message_names_all_four_versions, test_the_script_writes_and_reads_look4, test_the_script_reads_every_version_as_the_server_does, test_the_old_lines_are_still_round_84s_but_for_this_round, test_the_earlier_look_labels_come_after_the_background, test_a_ready_made_style_leaves_the_headings_alone, test_the_editor_script_sends_the_headings_with_the_look
- **test_logo_alone.py**: test_the_editor_saves_and_clears_the_tick, test_removing_the_logo_keeps_the_tick, test_removing_the_logo_shows_the_name_again, test_ticking_alone_records_no_earlier_look, test_first_steps_count_a_save_of_the_page_with_the_tick, test_the_script_sends_the_tick_and_follows_it_at_once
- **test_logo_plate.py**: test_saving_a_logo_decides_its_plate[*], test_a_jpeg_and_a_logo_that_cannot_be_drawn_get_none, test_the_plate_stays_until_the_logo_changes_or_goes, test_a_new_logo_wins_over_remove_and_brings_its_plate, test_the_field_is_the_servers_own
- **test_look_code.py**: test_a_readable_code_replaces_the_posted_look, test_without_a_second_colour_in_the_post_the_codes_none_is_saved, test_without_a_second_colour_in_the_post_the_codes_colour_is_saved, test_a_bad_posted_colour_gives_way_to_the_codes, test_an_unreadable_code_is_refused_and_nothing_is_saved[*], test_an_empty_or_blank_field_is_no_code, test_a_code_longer_than_400_characters_is_refused, test_after_a_failed_save_the_code_is_still_the_saved_looks, test_the_paste_field_is_empty_after_a_save, test_the_replaced_look_is_kept_as_an_earlier_look, test_the_code_of_the_saved_look_records_nothing, test_nothing_outside_the_look_changes, test_a_pasted_look_is_no_style_unless_named, test_the_form_takes_over_the_code_from_an_immutable_post, test_the_default_look_is_the_spec_example, test_a_look_with_every_other_value, test_the_round_trip[*], test_the_round_trip_for_every_choice[background, buttons, card_style, corners, dark_mode, edge, font, header, heading_font, heading_style, layout, motion, pattern, text_size], test_the_colours_are_written_lower_case_without_the_hash, test_a_three_digit_colour_is_written_with_six, test_the_heading_font_equal_to_the_text_font_is_written_same, test_the_values_are_the_stored_ones_in_every_language, test_each_accepted_wrapping[*], test_a_hash_before_the_second_colour_too, test_the_script_is_small, test_the_script_holds_no_words_of_its_own, test_the_script_writes_what_python_writes, test_the_script_writes_no_code_for_a_three_digit_colour_while_it_is_typed
- **test_look_for_a_season.py**: test_the_migration, test_planning_copies_the_style_and_then_stands_alone, test_the_cached_appearance_is_never_changed, test_a_plan_copies_the_style_for_its_days, test_the_days_may_be_typed_as_a_german_organiser_types_them, test_all_three_or_none_on_the_first_missing_field[*], test_none_of_the_three_is_no_plan, test_an_unreadable_day_says_so_on_its_own_field_only, test_a_style_that_is_gone_is_not_a_choice, test_the_last_day_before_the_first_is_refused_on_the_last_day, test_a_plan_may_start_in_the_past_if_it_has_not_ended, test_one_day_today_is_a_plan, test_days_next_to_another_plan_are_no_overlap, test_a_plan_ticked_for_removal_does_not_overlap, test_a_plan_that_has_ended_neither_overlaps_nor_counts, test_ticking_a_plan_for_removal_makes_room, test_ended_plans_do_not_count_towards_six, test_a_place_taken_meanwhile_is_not_kept, test_days_taken_meanwhile_are_not_kept, test_the_style_replaced_in_the_same_post_is_planned_with_its_new_look, test_removing_plans, test_ended_plans_are_pruned_on_any_save_and_never_offered, test_planning_through_the_editor_says_so, test_a_plan_only_post_is_no_change_of_look, test_a_plan_refused_at_the_last_moment_is_said
- **test_look_on_a_phone.py**: test_the_mode_and_the_colour_bar_follow_the_preview, test_the_code_is_read_forgivingly_and_written_again, test_the_round_trip, test_the_scripts_cap_is_3950_bytes, test_the_editors_link_follows_the_fields
- **test_look_thumb.py**: test_the_buttons_and_their_names_are_unchanged
- **test_moment_of_joy.py**: test_it_is_not_part_of_the_look, test_the_editor_saves_the_tick_without_an_earlier_look, test_a_saved_style_does_not_carry_it
- **test_month_overview.py**: test_the_editor_saves_the_tick_without_an_earlier_look, test_a_saved_style_does_not_carry_it, test_the_script_sends_the_tick_and_follows_it_at_once
- **test_motion.py**: test_the_motion_is_part_of_the_look_right_after_the_card_style, test_an_earlier_look_keeps_its_motion, test_a_change_of_motion_alone_is_a_change_of_look, test_the_select_follows_the_card_style_in_shapes_and_header, test_the_editor_saves_the_motion[*], test_a_change_of_motion_keeps_the_old_look_and_a_style_keeps_it, test_the_labels_are_msgids_with_the_earlier_look_context, test_no_ready_made_style_sets_the_motion, test_the_script_follows_the_motion_and_a_ready_made_style_keeps_it, test_the_script_is_pinned_and_within_its_cap
- **test_own_font.py**: test_the_form_stores_the_file_its_type_and_name, test_the_remove_tick_clears_all_three, test_a_new_file_wins_over_the_remove_tick, test_a_save_without_an_upload_keeps_the_file, test_the_editor_saves_an_uploaded_font, test_an_upload_also_chooses_it[*], test_another_font_can_be_chosen_and_the_file_kept, test_removing_the_chosen_file_falls_back_to_same, test_removing_a_file_not_chosen_keeps_the_choice, test_a_new_file_wins_over_the_remove_tick_and_stays_chosen, test_own_without_a_file_is_saved_as_same_and_says_so, test_choosing_the_file_keeps_the_look_before_as_an_earlier_look
- **test_own_styles.py**: test_the_defaults_are_the_default_look, test_the_migration_follows_round_32, test_a_new_name_stores_the_look_as_saved, test_the_same_name_in_other_capitals_replaces_it_in_its_place, test_a_blank_name_saves_no_style_and_raises_no_error[*], test_inner_spaces_are_collapsed_before_the_length_is_checked, test_replacing_a_name_is_allowed_with_six, test_removing_and_saving_in_one_submit_counts_the_removal_first, test_ticking_a_style_and_typing_its_name_saves_it_anew_in_last_place, test_tick_and_retype_counts_as_new_but_the_removal_makes_room, test_removing_alone, test_removing_never_changes_the_look, test_saving_a_style_through_the_editor, test_one_message_per_style_removed_and_saved, test_a_style_alone_is_not_a_change_of_look, test_saving_a_style_with_a_new_look_records_the_old_look_once, test_one_button_per_style_oldest_first_each_carrying_the_whole_look, test_the_script_is_byte_for_byte_as_before_this_round, test_the_styles_are_read_once_per_page
- **test_paper.py**: test_the_editor_offers_and_saves_it, test_a_previewed_look_on_a_phone_shows_it, test_the_look_code_writes_and_reads_paper
- **test_pattern_band.py**: test_the_pattern_is_part_of_the_look_after_the_header, test_an_earlier_look_keeps_its_pattern
- **test_picture_cards.py**: test_layout_field_defaults_to_list_and_offers_two_choices, test_layout_is_part_of_the_look_after_pattern, test_earlier_look_keeps_and_labels_layout, test_the_editor_saves_a_layout_and_refuses_an_unknown_one, test_script_sends_layout_and_presets_leave_it
- **test_plan_edges.py**: test_a_plan_that_ended_while_the_page_was_open_is_no_error, test_a_ticked_plan_that_is_gone_is_no_error_when_the_box_is_not_shown, test_a_ticked_plan_that_is_gone_is_no_error_when_the_box_is_shown, test_a_ticked_style_that_is_gone_is_no_error, test_a_plan_of_a_style_that_is_gone_with_no_style_left_is_no_hidden_error
- **test_preview_shows.py**: test_the_map_is_the_table_of_the_builder_check, test_every_name_in_the_map_is_a_field_of_the_form_or_a_preview_parameter, test_the_script_is_small, test_a_change_shows_its_part_keeps_the_place_or_goes_to_the_top
- **test_previews_follow_the_form.py**: test_look_code_js_stays_within_its_cap
- **test_reach_the_club.py**: test_three_links_are_kept_one_per_line_stripped, test_the_email_is_stripped_and_checked, test_the_editor_saves_both_and_refuses_a_bad_line
- **test_review_round34_35.py**: test_a_style_whose_place_was_taken_meanwhile_is_not_kept, test_replacing_a_kept_style_still_works_when_six_are_kept, test_the_admin_says_when_there_was_no_room, test_the_no_room_message_in_german
- **test_second_colour.py**: test_the_second_colour_is_part_of_the_look_right_after_the_club_colour, test_save_reload_and_clear, test_a_second_colour_change_alone_records_the_old_look, test_the_history_compares_the_second_colour_normalised, test_the_script_handles_the_second_colour_apart_from_the_looks
- **test_session_picture_colours.py**: test_the_editor_saves_the_tint[*], test_a_post_without_the_tint_keeps_the_stored_one, test_the_two_tints_are_saved_apart, test_a_new_tint_records_no_earlier_look_and_no_look_carries_it, test_the_templates_have_the_additions_once_each_on_lines_that_were_there, test_the_script_within_its_new_cap
- **test_soft_glow.py**: test_the_editor_offers_and_saves_it, test_a_previewed_look_on_a_phone_shows_it, test_the_look_code_writes_and_reads_glow
- **test_text_size.py**: test_the_text_size_is_part_of_the_look_right_after_the_layout, test_an_earlier_look_keeps_its_text_size, test_a_text_size_change_alone_is_a_change_of_look, test_save_reload_and_refuse_an_unknown_size, test_the_script_sends_it_after_the_layout, test_a_text_size_change_alone_records_the_old_look, test_after_a_styles_name_the_text_size_may_follow
- **test_tips_for_your_page.py**: test_saving_a_logo_stores_its_height[*], test_the_height_stays_until_the_logo_changes_or_goes, test_a_new_logo_wins_over_remove_and_brings_its_height
- **test_two_colour_styles.py**: test_the_script_takes_both_fields_from_any_button_and_says_so
- **test_welcome_headline.py**: test_it_is_not_part_of_the_look, test_home_html_has_the_additions_once_each, test_the_editor_saves_the_style[*], test_a_post_without_the_style_keeps_the_stored_one, test_a_new_style_records_no_earlier_look_and_no_look_carries_it

**Also change, although they still pass on treeC or exist only once round 97 has landed:**
- **Round 97's own re-pins move one step on:**
  - the four exact-length pins of appearance-admin.js: `17569` → `17589` in
    - test_button_style.py:927
    - test_header_edge.py:747
    - test_heading_style.py:1109
    - test_session_picture_colours.py:1299
  - the look-code.js cap of 4,100 → **4,250** in its five pins (5321). Rename
    `test_the_scripts_cap_is_3950_bytes` to match.
  - tests/test_preview_shows.py's cap → **5,450**. Its `ROWS` copy (:110–122) gains
    `["picture_shape", ".spotlight-picture,.spotlight-panel,.session-thumb,.session-panel", ""]`
    after `session_tint`.
  - test_choice_cards.py:
    - the choices.css cap → **8,050**;
    - `CARDS` (:31) gains `"picture_shape"` after `"date_style"`, and its comment says
      «eleven»;
    - `test_in_chromium_every_card_is_a_target_and_nothing_scrolls_sideways`: `cards == 44`;
    - `test_in_chromium_a_scrollbar_wraps_no_group_into_more_rows`: rows ≤ **16**. That is
      15 measured in en and 16 in de, against round 97's 13/14 and round 94's `<= 12`.
      Update its comment on the editor's growth (5329).
  - the «seventeen» count message → «eighteen», and `len(LOOK) == 17` → 18.
- **The «later version» examples** that round 97 moves to `look6/` move on to **`look7/`**:
  - test_button_style.py:266–267
  - test_header_edge.py:261–262
  - test_heading_style.py:279–280 and 332
  - test_look_code.py:162 (`REFUSED`) and 413
  - test_look_on_a_phone.py:88 and 782–784

  A `look6/` code is now valid. Where these strings are 17-value fragments they would still
  be refused, but by the count message, not as «a later version».
- **Round 97's new test files** cannot be named before it lands: its date-style tests and
  tests/test_german_round97.py. They take the same mechanical updates:
  - 17-key looks gain `"picture_shape": "corners"`;
  - `LOOK` has 18 names;
  - its `look5/` assertions stay valid, because a date that is not filled with the corners
    shape still writes `look5/`.
- **The «sixteen»/«seventeen» docstrings and comments in theming.** In look_code.py's module
  docstring, name `look5/` as round 97's and `look6/` as this round's. In README.md's
  look-code paragraph, the example at :541 stays valid; add the `look6/` sentence (5322).
- **tests/test_look_on_one_sheet.py** passes on treeB unchanged. It may gain the sixth cell's
  checks (5332).

**Not to change, despite the draft's 5315:**
- round 94's `FEELS`, feel.js, the feel buttons and the «Wirkung» help tests, and
  test_german_round94/97 for the help msgid (5323);
- test_card_style.py:797/802 (the `_DIFFERENCES`/`_NOT_IN_A_STYLE` pins). They pass on treeC;
- every page and CSS hash, and the `before_round_*` helpers (5333);
- look-mix.js's digest and `CURRENT`.

### What the main session decided

- **5340 — The builder check stands.** Rulings 5321–5339 are accepted. 5323 rejects 5311 on the
  same grounds as 5231: the feels leave the pictures' shape alone. A code keeps the lowest
  prefix that holds it (5322): `look4/` for the default date and shape, `look5/` once the date
  is not filled, `look6/` once the shape is not «as the corners».
- **5341 — Caps on the real base.** The caps of 5334 were measured on a scratch tree. The
  builder measures them again on the integ branch after round 97 is merged, and applies 5241's
  rule: the measured size plus about 1 %, rounded up to the next 50 bytes, with the before and
  after figures recorded in §4. appearance-admin.js keeps 17,600.
- **5342 — Order.** Round 98 branches from the integ branch once round 97 is merged into it,
  while round 97's review runs. Round 97's review fixes land after round 98, on top of it. As
  in 5242, the field, the migration 0038, the prefix logic in Python and JS, and the mechanical
  updates of the tests 5339 lists land in one green commit.

## 4. Built (Rulings 5360a…)

Filled in by the builder once the round has landed: what was decided while building, and every
test that moved.
