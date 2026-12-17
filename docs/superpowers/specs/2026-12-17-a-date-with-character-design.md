# Round 97: a date with character

Date: 2026-12-17. Rulings 5201–5214; builder check 5221–5239 (§3); main session 5240–5259;
built 5260a… (§4).

## 1. Why

The date tile is the most repeated thing on a club's page: one per session in the list, one on
each session page, one on the poster. Every club has the same one, a filled block in the second
colour (else the club colour) with the weekday, the day and the month (site.css 120–129). The
looks rounds gave clubs their own corners, cards, buttons, header, headings and fonts. The tile is
the last everyday shape that every club still has in the same form.

Event and club pages show dates in a few common ways (general practice, no single source): the
filled block we have; a calendar sheet with the month on a coloured strip, like the calendar icon
on every phone; a big numeral with no box, as in fixture lists and event listings; and a round
badge on friendlier, playful pages. All four use the markup we already have.
`_date_tile.html` keeps the full date for screen readers in a `.vh` span and hides the three
visible parts (`aria-hidden`), so a style needs CSS only. The template, the reading order and
the words do not change.

This round adds one look setting, «Datum», with four styles. The default is today's tile, and
pages that keep it stay byte for byte the same.

## 2. Rulings

- **5201 — The four styles.** A new field `Appearance.date_style` (`DateStyle` TextChoices,
  `max_length=10`, default `"filled"`), label «Date» («Datum»):
  - `filled`, «Filled» («Gefüllt»): today's tile and the default. Nothing changes.
  - `sheet`, «Calendar sheet» («Kalenderblatt»): the month on a band in the date colour at the
    top, and the day and weekday below it in the text colour on the card colour, inside an
    outline in the date colour's edge. This is the caller's «Ribbon» (the month on a band),
    drawn the way people know it from calendar icons.
  - `number`, «Big number» («Grosse Zahl»): no box. The weekday, then the day at 2.25rem
    (1.875rem in a phone row) in the text colour, with a 0.25rem bar in the date colour's edge
    under it, then the month. In picture cards the tile sits on a plate in the card colour with
    the outline, so the number does not stand on the photo.
  - `circle`, «Circle» («Kreis»): today's colours in a round badge, 4rem wide (3rem in a phone
    row, the same as today's column there). This is the caller's «Badge».

  Today's tile is called «Gefüllt», not «Kalenderblatt». It is a filled block, like the filled
  buttons. A calendar sheet is light with a coloured strip, and that is the second style.
  Rejected: an outlined tile (it looks like the grey outline of a called-off or past session,
  Rulings 4503, 4523); a style that drops the weekday or the month (the month headings appear
  only when the list spans more than one month, home.html:21); the day in the heading font
  (round 95's own font can be very wide: a wide test font drew «28» about 84 px wide in a 48 px
  phone column); pictures or emoji; a diagonal ribbon (slanted text breaks at 320 px and with
  Larger text).

- **5202 — One date colour; no new colour.** Every style uses only the variables the tile uses
  today: `--second`/`--on-second`/`--second-edge`, falling back to `--accent`/`--on-accent`/
  `--accent-edge`, plus `--card`, `--text`, `--muted` and `--border`. The theme CSS does not
  change, there is no new custom property, and the sheet has no colour literal (a test checks
  this). Measured:
  - **Palette sweep** (`build_palettes`, 312,576 palettes: 8 fixed club colours plus 24 hues ×
    6 lightnesses × 2 saturations; no second colour, or every 7th of the same set; plain, tinted,
    glow and paper backgrounds; light, coloured and second-colour headers; light and dark):
    on-second on second ≥ 4.50 (filled; the sheet's month; circle); text on card ≥ 13.50 (the
    sheet's day and weekday; the number's plate); text on page and both glows ≥ 10.07 (the
    number in rows); muted on page, card and glows ≥ 4.50 (called off or over); the second
    colour's edge on page and card ≥ 3.00 (the bar and the outlines, WCAG 1.4.11).
  - **Chromium, computed colours** of the day, weekday and month on 576 page states (5212):
    lowest 4.61 for filled, sheet and circle, 13.5 for number.

- **5203 — On the pages.** `Theme.date_style` (default `"filled"`) and `date_style_of(appearance)`,
  which works like `heading_style_of` (the stored value if this version knows it, else
  `"filled"`), set in `theme_from`. `base.html` gets
  `{% if theme.date_style and theme.date_style != "filled" %} data-dates="{{ theme.date_style }}"{% endif %}`
  on `<html>` right after `data-headings`, and the link to `signups/date-tiles.css` right after
  the headings.css link, with the same condition. It is linked for every medium (print keeps
  the style). The new sheet is capped at **2,800 bytes** (draft below: 2,746).
  - Lines are borders, not box-shadows. Forced colours drops box-shadows but keeps borders, and
    so does print without background colours. cards.css's forced-colours outline stays.
  - The phone rules are scoped to `.session-list:not(.session-cards)` because the picture-card
    list also has the class `session-list` (rows.css is not linked there).
  - Picture cards: the tile still overlaps the picture by half and keeps its 4 px ring in the
    card colour. The card text moves down to 3.9rem for number and 3rem for circle (measured:
    the title starts at least 12 px under the tile).
  - Called off or over: grey in every style. status.css's rule plus three rules here give muted
    text and lines in `--border`. The row's words already say so, so the status never relies on
    colour alone.
  - The circle uses `min-height` and a 2rem radius, not a fixed height, so WCAG 1.4.12 text
    spacing makes it taller instead of pushing glyphs outside (measured, 5212).
  - CSS `order` moves only the `aria-hidden` spans (the sheet puts the month first). Screen
    readers still read «Donnerstag, 17. Dezember 2026» from the `.vh` span.

  ```css
  /* Round 97's date tiles when not filled (Rulings 5201-5206): the same markup; lines are borders, so forced colours and paper keep them. */
  html[data-dates] .date-tile{box-shadow:none}
  html[data-dates] .session-cards .date-tile{box-shadow:0 0 0 4px var(--card)}
  html:is([data-dates=sheet],[data-dates=circle]) .date-tile,html[data-dates=number] .session-cards .date-tile{border:1.5px solid var(--second-edge,var(--accent-edge))}
  /* Calendar sheet: the month on a band in the date colour, the day and the weekday on the card. */
  html[data-dates=sheet] .date-tile{padding:0 0 .4rem;overflow:hidden;background:var(--card);color:var(--text)}
  html[data-dates=sheet] .date-tile .mon{order:-1;align-self:stretch;margin-bottom:.25rem;padding:.15rem 0;border-bottom:1.5px solid var(--second-edge,var(--accent-edge));background:var(--second,var(--accent));color:var(--on-second,var(--on-accent));font-weight:700;letter-spacing:.06em;text-transform:uppercase}
  html[data-dates=sheet] .date-tile .wd{order:1}
  /* Big number: no box; the day large in the text colour, a bar in the date colour under it. */
  html[data-dates=number] .date-tile{padding:0;background:none;color:var(--text)}
  html[data-dates=number] .date-tile .day{padding-bottom:.1rem;border-bottom:.25rem solid var(--second-edge,var(--accent-edge));font-size:2.25rem}
  html[data-dates=number] .session-cards .date-tile{padding:.45rem 0 .5rem;background:var(--card)}
  html[data-dates=number] .session-cards .session-text{padding-top:3.9rem}
  html[data-dates=circle] .session-cards .session-text{padding-top:3rem}
  /* Circle: the tile round, in the date colour. */
  html[data-dates=circle] .date-tile{min-height:4rem;padding:.15rem 0;border-radius:2rem}
  html[data-dates=circle] .date-tile .wd{font-size:.6875rem}
  html[data-dates=circle] .date-tile .day{margin:.05rem 0;font-size:1.5rem}
  html[data-dates=circle] .date-tile .mon{font-size:.75rem}
  /* Called off or over: grey, as the filled tile (Rulings 4503, 4523). */
  html[data-dates] .date-tile.is-off{color:var(--muted);border-color:var(--border)}
  html[data-dates=sheet] .date-tile.is-off .mon{background:none;color:inherit;border-color:var(--border)}
  html[data-dates=number] .date-tile.is-off .day{border-color:var(--border)}
  /* A list row on a phone (rows.css). */
  @media screen and (max-width:31.99rem){
  html[data-dates=circle] .session-list:not(.session-cards) .date-tile{min-height:3rem;border-radius:1.5rem}
  html[data-dates=circle] .session-list:not(.session-cards) .date-tile :is(.wd,.mon){font-size:.625rem;line-height:1.05;letter-spacing:.02em}
  html[data-dates=circle] .session-list:not(.session-cards) .date-tile .day{margin:0;font-size:1.125rem}
  html[data-dates=number] .session-list:not(.session-cards) .date-tile .day{font-size:1.875rem}
  }
  ```

- **5204 — The poster follows in ink; the drawn pictures keep the filled tile.** `admin/signups/poster.html`
  has its own CSS (an outlined tile 6.25rem wide in `--accent-edge`). When the style is not
  filled, `<html>` gets `data-dates="…"` and a second `<style>` block comes after the first one
  (about 700 bytes, inside the same `{% if %}`). Measured: one A4 page for each style, in
  German and English, for an open session and a called-off one. Tile sizes: 100×119 (filled),
  100×124 (sheet), 100×116 (number), 112×112 (circle).

  ```css
  /* The date in the club's style, in ink (Ruling 5204): lines only, as the outlined tile. */
  [data-dates=sheet] .date-tile{padding:0 0 .55rem;overflow:hidden}
  [data-dates=sheet] .date-tile .mon{order:-1;align-self:stretch;margin-bottom:.35rem;padding:.2rem 0;border-bottom:2.5px solid var(--accent-edge);font-weight:700;letter-spacing:.06em;text-transform:uppercase}
  [data-dates=sheet] .date-tile .wd{order:1}
  [data-dates=number] .date-tile{padding:0;border:0}
  [data-dates=number] .date-tile .day{padding-bottom:.15rem;border-bottom:.35rem solid var(--accent-edge);font-size:4rem}
  [data-dates=circle] .date-tile{width:7rem;min-height:7rem;padding:0;border-radius:3.5rem}
  [data-dates=circle] .date-tile .day{font-size:2.75rem}
  ```

  The share picture, the link card and the home-screen icon are drawn by Pillow. They keep the
  filled tile; drawing the other styles there is a round of its own. Emails, the programme,
  the month overview and the calendar feed have no tile and do not change.

- **5205 — The default stays byte for byte.** With `filled` there is no attribute and no link,
  the theme CSS does not change and `_date_tile.html` does not change. So every existing page
  hash (`PAGES_BEFORE`, `CSS_BEFORE` and the `before_round_*` helpers in tests/test_card_style.py)
  passes unchanged, with no `before_round_97` helper. New tests: for sheet, number and circle,
  each page equals the filled page once ` data-dates="X"` and the date-tiles.css link are each
  removed exactly once. The pages are home in list and card layout, a session, confirm,
  manage, and both editor previews. The same goes for the poster with its attribute and second
  `<style>` block.

- **5206 — The look machinery.** `date_style` becomes the 17th and last name in `LOOK`. It goes
  into `Meta.fields` after `heading_style`, into the «Formen und Kopfzeile» fieldset after
  `buttons`, and into `_CHOICES` after `heading_style`. `StoredLook` gets
  `date_style = CharField(max_length=10, default="filled")` (EarlierLook, SavedStyle,
  PlannedLook), so older rows read as filled. **Migration `theming/migrations/0038_date_style.py`**
  has four AddFields and depends on round 96's 0037. If round 96 adds no migration, it becomes
  `0037_date_style` and depends on `0036_heading_font_file`; §4 says which.
  - `appearance-admin.js` `looks`: `"date_style"` goes after `"buttons"` and the comment says
    «ten» instead of «nine». That adds 13 bytes: 17,589 on today's file, or 17,569 after round
    94. The cap of 17,600 stays.
  - change_form.html: saved styles and earlier looks carry `data-date_style` (17 data
    attributes).
  - `_NOT_IN_A_STYLE` gets `"date_style"`: ready-made styles do not set it, as with the buttons
    and the headings' style.
  - `_DIFFERENCES["date_style"]` goes right after `"buttons"` (the pinned order), with the four
    labels of 5213.
  - Saved styles, plans, «Zuletzt verwendet» and the organiser's look check already work
    over `LOOK`, and «Gespeichertes Erscheinungsbild zeigen» (compare.js, round 68) compares
    preview URLs, which carry `date_style` (5208). Tests check that each value round-trips
    through each of them.

- **5207 — Look codes become `look5/`.** Rounds 92–95 left the prefix alone (94: Ruling 4902;
  95: Ruling 5033, which keeps `look4/`). Round 96 («loose ends») is being written at the same
  time and is not expected to add a look field. A new field gets a new prefix, as round 88 did. `PREFIX = "look5/"` with seventeen values, `date_style` last.
  `OLD_PREFIXES = {"look4/": ("filled",), "look3/": ("standard", "filled"),
  "look2/": ("filled", "standard", "filled"), "look1/": ("straight", "filled", "standard", "filled")}`.
  The ValueError reads "a look code has seventeen values, or fewer after look1/ to look4/".
  Any other prefix is refused as today. In `look-code.js`: `"look5/"`, `look([1-5])` and
  `if (v < 5) parts.push("filled"); // Ruling 5207`. Measured: +49 bytes, 3,927 on today's file
  or 3,989 after round 94. The cap goes from 3,950 to **4,000** in its four pins
  (test_button_style.py:294, test_look_code.py:597, test_look_on_a_phone.py:861,
  test_previews_follow_the_form.py:390). Update the README's example code. If round 96 took
  `look5/` after all, use `look6/` and add `look5/` to the old prefixes.

- **5208 — The editor: a tenth group of radio cards.** Round 94's `ChoiceCards` adds a group
  «Datum» after «Schaltflächen», with four cards whose words are the choice names.
  - **Samples** are CSS only, `aria-hidden`, and the text is the digits «14» only (round 94
    forbids words in the CSS; digits are not a word, and the test's rule should say so). Each
    sample is a small tile in the saved colours. The draft below is 787 bytes. Its selectors
    follow round 94's built markup.
    ```css
    /* Dates (round 97): the tile in small, «14» in it, in the date colour. */
    [data-field=date_style] .look-sample::before{content:"14";inset:4px 16px;border-radius:var(--r);background:var(--lc-date);color:var(--lc-on-date);font:800 14px/28px system-ui,sans-serif}
    [data-field=date_style] [data-value=sheet]::before{padding-top:5px;background:linear-gradient(var(--lc-date) 0 7px,var(--lc-card) 0);color:var(--lc-text);line-height:23px;box-shadow:inset 0 0 0 1px var(--lc-date-edge)}
    [data-field=date_style] [data-value=number]::before{inset:3px 18px 6px;border-radius:0;background:none;color:var(--lc-text);font-size:20px;line-height:23px;box-shadow:inset 0 -3px var(--lc-date-edge)}
    [data-field=date_style] [data-value=circle]::before{inset:3px 13px;border-radius:50%;line-height:30px}
    ```
    The date group also joins round 94's `:has(#id_corners …)` radius rules (about 140 bytes),
    because filled and sheet follow the corners as the tile does.
  - **Colours.** `choice_colours` adds `--lc-date`, `--lc-on-date` and `--lc-date-edge`. They
    are the `second`, `on_second` and `second_edge` of the palette `look_thumb` uses (the dark
    palette when the look is always dark). `Palette` fills them with the club colour's values
    when there is no second colour, exactly as the pages fall back. `look_thumb`'s palette
    lines move into a helper that both functions use. `look_thumb`'s output stays byte for
    byte the same (its pins and round 94's equality test show it). A test checks that the
    three equal the theme CSS's `--second`/`--on-second`/`--second-edge`, or the `--accent…`
    values without a second colour.
  - **Cap.** choices.css goes to round 94's built size plus this round's measured growth,
    rounded up to the next 100, and no more than 7,500. The editor gets one more row of cards.
    The builder measures the page at 1280 px before and after, and the growth must stay under
    about 100 px.
  - **Previews.** The preview URL takes `date_style` like any `_CHOICES` field, so both
    previews follow the unsaved choice. Round 93's `preview-shows.js` MAP gets
    `date_style: ".date-tile"` in both previews, as for `second_colour`, under round 93's cap
    rule.
  - `pick.js` does not change. A pick target on the tile would change every preview's bytes.

- **5209 — «Wirkung» sets set the date.** Round 94's `FEELS` gets a sixth key:
  Ruhig → `sheet`, Freundlich → `filled`, Verspielt → `circle`, Sportlich → `number`.
  Each matches its set: quiet outlines, today's friendly fill, round and playful, and the
  fixture-list number. The date shows under any header. Round 94's known weakness (Ruling 4927)
  is that two of the five fields are invisible with the default light header. Now each of the
  four sets also draws a different date on every page.
  - `feel.js` `NAMES` gets `"date_style"` (+14 bytes). The buttons carry `data-date_style`.
    «Wie vorher» and «Wirkung: X» now compare six fields. If the built file goes over round
    94's cap of 2,100, the cap becomes 2,200.
  - The help text gets a new msgid (the old one goes away): "Corners, cards, buttons, the date,
    the header's edge and pattern in one click. Each can still be changed on its own below.
    The edge and the pattern show with a coloured header." In German: «Ecken, Karten,
    Schaltflächen, Datum, Rand der Kopfzeile und Muster mit einem Klick. Jede Einstellung lässt
    sich unten weiterhin einzeln ändern. Rand und Muster zeigen sich bei farbiger Kopfzeile.»
    Its Translators comment names the six fields.
  - Bold buttons still come only with bold cards. A test checks that the four sets give four
    different dates.

- **5210 — What leaves it alone.**
  - «Try a new look» (`look-mix.js`) does not change, and neither do `GROUPS` or the font
    `PAIRS`. The tile uses the text font, so there is no pairing to make. The 1,200-draw digest
    and `CURRENT` stay (Ruling 4370i). A test checks that shuffling every group and then
    «Zurück» leaves `date_style` as it was.
  - Ready-made styles do not set it (5206).
  - Thumbnails do not draw a date: look-thumb.css is at 3,790 of 3,800 bytes. An earlier look's
    button names the date in its words.
  - The look check (round 78) gets no tip: every style meets the same contrast.

- **5211 — The look on one sheet.** The «Formen» list gets a fifth cell, «Datum». It shows the
  tile in the saved style (`_date_tile.html` with a fixed date from `sheet_context`, at
  `zoom:.55`, drawn from the sheet's own `<style>` because the sheet does not link site.css)
  and the style's name. `.shapes` gets five columns in print and at ≥ 60rem, and keeps two
  below 40rem. Measured with the widest German look: a fifth cell that wraps to a second row
  makes the sheet 2 pages; five columns keep it on 1 page. English stays at 1 page either way.

- **5212 — Accessibility (WCAG 2.2 AA), measured.** Chromium measured 576 page states, twice.
  It used four looks: the green default; yellow #f2c400 with navy #1d3557, a coloured header
  and glow; #1f6f5c with gold #ffe066, the header in the second colour, dots, wave, bold cards
  and round corners; grey #777777 with paper, outlined cards, square corners, a coloured header
  and slant. Each look ran × 4 styles × list and cards × light, dark and always dark ×
  standard and Larger text × a true 320 px (no scrollbar) and 1280 px × home and session page.
  Results:
  - 0 pages scroll sideways (1.4.10);
  - 0 glyphs outside the circle;
  - 0 titles broken inside a word;
  - lowest contrast 4.61 (1.4.3);
  - tile sizes at standard / Larger text:
    - filled: 48×64 / 54×72 in a phone row, 64×77 elsewhere;
    - sheet: 48×72 and 64×80;
    - number: 48×67 and 64×76, with a 64×93 plate in cards;
    - circle: 48×48 / 54×54 in a phone row, 64×64 / 72×72 elsewhere.

  The phone circle was also checked in all five fonts × German and English × both text sizes,
  with capitals headings: no glyph outside and no broken word. WCAG 1.4.12 text spacing (line
  height 1.5, letter spacing .12em, word spacing .16em) at 320 and 1280 px, both sizes, all four
  styles: nothing outside the tile. Forced colours and print were screenshotted. All lines show
  in both, and the tile is never a target and never moves.

- **5213 — German.**

  | English | German |
  |---|---|
  | Date (label; msgid exists) | «Datum» |
  | How the date of each session looks on the families' pages: in the second colour, or else in the club colour. | «Wie das Datum der Anlässe auf den Seiten der Familien aussieht: in der zweiten Farbe, sonst in der Vereinsfarbe.» |
  | Filled (msgid exists) | «Gefüllt» |
  | Calendar sheet | «Kalenderblatt» |
  | Big number | «Grosse Zahl» |
  | Circle | «Kreis» |
  | Filled date (earlier look) | «Datum gefüllt» |
  | Date as a calendar sheet (earlier look) | «Datum als Kalenderblatt» |
  | Date as a big number (earlier look) | «Datum als grosse Zahl» |
  | Date in a circle (earlier look) | «Datum im Kreis» |
  | the «Wirkung» help of 5209 | as in 5209 |

  The earlier-look labels follow «Schaltflächen gefüllt». Each new msgid has a Translators
  comment that says what the tile looks like. The implementer writes
  `tests/test_german_round97.py` as xfail, and the main session writes the .po. The README gets
  an item «Dates» after «Your own font for headings», and docs/test-tour.md gets one step:
  choose «Kreis», see the list, then go back to «Gefüllt».

- **5214 — Tests.**
  - **New, `tests/test_date_style.py`:**
    - the model, choices and migration operations;
    - `theme_from` and `date_style_of` (an unknown stored value gives filled);
    - the attribute and link only when not filled;
    - the equivalence tests of 5205;
    - the sheet's cap and that it has no colour literal;
    - the poster;
    - look codes in Python and in node (look1/ to look4/ give filled; look6/ is refused);
    - stored looks and their labels;
    - the editor group, POST of every value, and the read-only viewer's text;
    - `choice_colours`;
    - `FEELS` with six keys and four different dates, and `feel.js`;
    - «Try» leaves it alone;
    - the MAP.
  - **New, in Chromium:**
    - the 5212 matrix, with a called-off session page added, and each header, pattern, edge
      and card value at least once;
    - glyphs inside the circle;
    - no broken words;
    - computed contrast ≥ 4.5;
    - the card title ≥ 12 px under the tile;
    - forced-colours borders;
    - text spacing;
    - poster and sheet each on one A4 page;
    - axe on the editor.
  - **Existing tests that change:**
    - the `const looks` literals in 16 files, and the length and SHA of appearance-admin.js;
    - `look4/` → `look5/` (test_look_code 16, test_button_style 7, test_heading_style 6,
      test_header_edge 5; cover_style, look_on_a_phone, month_overview, own_font and soft_glow
      2 each; cover_tint, header_second, paper, previews_follow_the_form,
      session_picture_colours and welcome_headline 1 each);
    - «sixteen» and `len(LOOK)` counts;
    - the `_DIFFERENCES` and `_NOT_IN_A_STYLE` pins (test_button_style.py:840, 851;
      test_card_style.py:797, 802);
    - the data-attribute counts (test_look_thumb.py:525, test_own_styles.py:516);
    - the look-code cap in its four places;
    - test_editor_sections' Shapes list and order;
    - round 94's `FEELS`, feel.js and choices.css tests;
    - test_look_on_one_sheet's shapes grid.

## 3. Builder check (Rulings 5221–5239) and what the main session decided

The read-only builder check binds over §2 where they differ; the main session's rulings bind over both.


Read-only check of /tmp/claude-0/s/869182837240/scratchpad/r97-spec-draft.md against
/tmp/claude-0/s/869182837240/scratchpad/wt/bc97 (3aa45a8, rounds 91–96 and round 94 built;
nothing changed there). The draft was built on two scratch copies,
/tmp/claude-0/s/869182837240/scratchpad/bc97/tree and /tmp/claude-0/s/869182837240/scratchpad/bc97/tree2
(tree2 adds the look sheet and the sample fix of 5225), and measured in Chromium through the
round 96 harness. Results: /tmp/claude-0/s/869182837240/scratchpad/bc97/measure/*.json, pictures
in /tmp/claude-0/s/869182837240/scratchpad/bc97/shots/, the existing suite's run in
/tmp/claude-0/s/869182837240/scratchpad/bc97/targeted-run2.txt and tree2-run.txt.
These rulings bind over the draft where they differ.

- **5221 — The draft's facts, corrected.**
  - Round 96 added no migration; the last one is `0036_heading_font_file`. The new migration is
    **`theming/migrations/0037_date_style.py`**: four AddFields (appearance, earlierlook, plannedlook,
    savedstyle), depending on 0036. `makemigrations` generated exactly that on the scratch copy.
  - Round 94 is in the checkout. `appearance-admin.js` is 17,556 bytes today, so +13 gives
    **17,569** (the draft's «17,589 on today's file» is stale). `look-code.js` is 3,940 bytes today,
    not 3,927.
  - The look-code cap of 3,950 has **five** pins, not four:
    - test_button_style.py:304 (test_the_script_writes_and_reads_look3);
    - test_heading_style.py:320 (test_the_script_writes_and_reads_look4);
    - test_look_code.py:610 (test_the_script_is_small);
    - test_look_on_a_phone.py:862 (test_the_scripts_cap_is_3950_bytes);
    - test_previews_follow_the_form.py:390 (test_look_code_js_stays_within_its_cap).
  - `preview-shows.js` has no `MAP`. Its table is `ROWS`, and the second colour's row becomes
    `["second_colour date_style", ".date-tile", ".date-tile"]`. That is +11 bytes:
    5,245 → **5,256** of the 5,262 cap (test_preview_shows.py:196).
  - Corrections to round 94's choices.css as the draft describes it:
    - The variables are `--lc-*`, so the corner variable is `--lc-r`, not `--r`.
    - A sample is 56×26 px.
    - The `:has(#id_corners …)` rules (choices.css:30–32) already set `--lc-r` on every
      `.look-choices`, so the draft's «about 140 bytes» to join them is not needed.
  - Other pins and lists the draft got wrong or missed:
    - The pins of `_DIFFERENCES` and `_NOT_IN_A_STYLE` are test_button_style.py:843/854,
      test_header_edge.py:685, test_heading_style.py:1045/1059, test_motion.py:604/610 and
      test_text_size.py:403. test_card_style.py:797/802 do not break.
    - The draft does not name `_EARLIER_ORDER` (pinned at test_earlier_looks.py:384) or
      `CARD_FIELDS` (forms.py).
    - Two tests pin base.html's `<html …>` tag: test_button_style.py:539 and
      test_heading_style.py:496.
    - Two tests pin the writer's literal `"look4/" + names`: test_button_style.py:302 and
      test_heading_style.py:317.
  - The draft's tile sizes, its lowest contrast of 4.61 and its poster sizes are exactly what the
    measurements found (5226, 5229).

- **5222 — Look codes: a filled date keeps writing `look4/`; `look5/` only for the other three.**
  (Point a.) Both writers drop a last value of `filled` and write the shorter code:
  - Python: `if parts[-1] == "filled": return "look4/" + "/".join(parts[:-1])`.
  - JS: `const p = names.map((n) => look[n]); if (p.at(-1) == "filled") p.pop(); // Ruling 5222`
    and `return "look" + (p.length - 12) + "/" + p.join("/")`.

  The reader is the draft's:
  - `PREFIX = "look5/"` with 17 values; `OLD_PREFIXES` as in 5207.
  - In JS, `look([1-5])` and `if (v < 5) parts.push("filled")`.
  - The error message reads «seventeen values, or fewer after look1/ to look4/».

  Why:
  - Every look a club has today writes the same code byte for byte. A site that has not had
    round 97 still reads it, and refuses only a code that really holds a new date.
  - The prefix still gives the number of values (look4/ = 16, look5/ = 17), so no reader changes
    beyond the draft's.
  - The roughly 45 look4/ codes in 15 test files and the README example (README.md:541) stay.

  The other reading, a look4/ code with 17 values, is rejected: it breaks prefix = count, and an
  older site would refuse it with a wrong count message. Measured on the scratch copy:
  - look-code.js is 3,940 → **4,078** bytes (the draft's way: 3,989). The cap becomes **4,100** in
    the five pins.
  - Python and node write the same codes. The pins of the literal `"look4/" + names` (5221) are
    reworded to check the computed prefix.
  - The tests' «later version» examples that use `look5/` move to `look6/`. They still pass either
    way, but they would no longer test a later version:
    - test_button_style.py:266–267, test_header_edge.py:261–262;
    - test_heading_style.py:279–280 and 332;
    - test_look_code.py:162 and 413, test_look_on_a_phone.py:88 and 782–784.

- **5223 — The Python machinery, file by file.** (Point a.)
  - **models.py**
    - `LOOK` ends `"heading_style", "date_style"`.
    - Add `Appearance.DateStyle` and the field (help text as in 5213).
    - `StoredLook.date_style = CharField(max_length=10, default="filled")`.
  - **theme.py**
    - Add `Theme.date_style = "filled"` and `date_style_of()`, and set it in `theme_from`.
    - The docstrings that say «sixteen» say «seventeen»: `preview_theme`, theme.py:810.
    - The same goes for look_preview.py:69 and the look_code.py docstrings.
  - **forms.py**
    - `CARD_FIELDS` takes `"date_style"` after `"buttons"`.
    - `Meta.fields` takes it after `"heading_style"`.
    - The field is required, like the other nine groups (the precedent of rounds 84 and 88).
  - **admin.py**
    - `_CHOICES` takes it after `heading_style`.
    - `_DIFFERENCES["date_style"]` goes after `"buttons"`.
    - `_NOT_IN_A_STYLE` takes it after `"buttons"`.
    - `_EARLIER_ORDER` takes it after `"buttons"`, before the corners.
    - The «Formen und Kopfzeile» fieldset takes it after `buttons`.
  - **change_form.html**: saved styles and earlier looks carry `data-date_style` (17 attributes).
    Ready-made style buttons carry none, so the apply loop skips the date.
  - **No change needed**, because they work over `LOOK` or the form:
    - history.py, plans.py, `_comparable`, `_look_changed`, look_check.py;
    - organiser.py's `first_steps`/`_same_look`;
    - presets.py (5231).
  - **Tests**
    - Every look dict with 16 keys that reaches `look_code`, `_clean`, `_look_changed` or
      `preview_theme` gains `"date_style": "filled"`.
    - Every test POST of the editor gains `"date_style"`. Start with the shared `form_data` in
      tests/test_appearance_admin.py:37. Several files build their own dicts.
    - Four modules do not even collect without it (list below).

- **5224 — The tenth group needs no new script.** (Point b.)
  - Measured: `appearance-admin.js` goes 17,556 → **17,569** of its 17,600 cap.
    The change is `"date_style"` after `"buttons"` in `looks`, and the comment says «ten».
  - Round 94 reads every group through `form.elements[name].value`. So the previews, «Recently
    used», compare.js and the saved styles follow the date with no other JS.
  - `feel.js`, `look-mix.js` (date not in `GROUPS`, 8,385/8,400), `pick.js` and `compare.js` do
    not change.
  - **31 bytes stay free.** If fix96 or round 94's fixes take more than that, raise the cap to
    17,700 with that reason. Do not split a script out for one name.

- **5225 — The samples: the draft's idea, reshaped so filled and circle differ.** (Point b.)
  The draft's shape draws filled and circle as the same disc when the corners are round:
  `--lc-r` is 9 px on a 22 px box (shots/v1/teal/editor-date-1280.png). Binding CSS, after
  «/* The pattern in the band» (+873 bytes; choices.css 6,301 → **7,174**, cap **7,200** by the
  draft's own rule):
  ```css
  /* The date (round 97): the tile in small on a card, «14» in it, in the date colour. */
  [data-field=date_style] .look-sample{background:var(--lc-card)}
  [data-field=date_style] .look-sample::before{content:"14";inset:0 17px;border-radius:calc(var(--lc-r)/2);background:var(--lc-date);color:var(--lc-on-date);font:800 13px/26px system-ui,sans-serif}
  [data-field=date_style] [data-value=sheet]::before{padding-top:6px;background:linear-gradient(var(--lc-date) 0 6px,var(--lc-card) 0);color:var(--lc-text);line-height:20px;box-shadow:inset 0 0 0 1px var(--lc-date-edge)}
  [data-field=date_style] [data-value=number]::before{inset:1px 16px 3px;border-radius:0;background:none;color:var(--lc-text);font-size:18px;line-height:19px;box-shadow:inset 0 -3px var(--lc-date-edge)}
  [data-field=date_style] [data-value=circle]::before{inset:2px 17px;border-radius:50%;line-height:22px}
  ```
  - **Colours.** `--lc-date`, `--lc-on-date` and `--lc-date-edge` are the `second`, `on_second`
    and `second_edge` of the theme that `choice_colours` already builds for the saved header
    (thumbs.py:125, `theme_from`). Like the pattern tones, they come from the dark palette when
    the look is always dark.
    - They are not taken from `look_thumb`'s palette. That palette is built without `paper=`
      (thumbs.py:47 against theme.py:693), so for paper looks it is not the pages' colour.
    - `look_thumb` stays untouched.
    - The draft's test (the three equal the theme CSS) then holds by construction.
  - **Measured in the editor**: teal, green and the always-dark yellow look; 320, 390 and
    1280 px; light and dark admin. Pictures: shots/{teal,green,yellow}/editor-date-*.png.
    - There are 4 cards, each at least 66×49. Nothing scrolls sideways.
    - At 320 px the cards wrap to two lines. In dark admin a sample keeps the look's own card
      colour, white unless the look is always dark, as round 94's samples do.
    - The date row is exactly as tall as the «Muster» row: 223/151/180 px at 320/390/1280. This
      replaces the draft's «growth under about 100 px», which the row (180 px at 1280) does not
      meet. Nor does any other two-line group.
  - **test_choice_cards**
    - The content set becomes `["", "14", "AA", "Aa"]`: digits, not words.
    - `cards == 36` becomes 40.
    - The nine-group lists take the date.

- **5226 — date-tiles.css as drafted; its cap of 2,800 is confirmed.** (Point c.) Extracted
  verbatim it is **2,746** bytes.
  - **The matrix: 2,304 Chromium visits.**
    - Scope: 4 looks × 4 styles × list and cards × light, dark and always dark × standard and
      Larger × 320/390/768/1280 px, in German. Pages: home, the session page, a 60-character
      title, a called-off session and a past one. The programme has sessions with and without a
      maximum, and a picture.
    - Nothing scrolls sideways.
    - No glyph lies outside a tile, with one exception: the number style's «Apr» descender in
      Literata, 1–2 px below its line at 320/390, where there is no box.
    - No word breaks beyond what filled already breaks: «Familienwaldnachmittag» at 320, in
      every style.
    - Lowest contrast: 4.61 (grey #777777, the same as filled). The number style is ≥ 13.5;
      called off and past are ≥ 5.69.
    - The picture-card title is at least 14.3 px under the tile.
    - The sizes are exactly 5212's.
  - **Text spacing (1.4.12): 960 visits**, half of them with the spacing injected, in all five fonts with capitals headings, both sizes,
    de and en, at 320 and 1280.
    - Nothing lies outside a tile and nothing overlaps; the smallest card gap is 3.3 px.
    - The circle grows to 48×63.8 or 64×78.9, as intended.
  - A full session, a series or a missing maximum change nothing, because `_date_tile.html` has
    no such branch. «No second colour» is the green default look.

- **5227 — Forced colours and print are measured; the harness has a trap.** (Point c.)
  - **What was measured.** 192 visits: green and teal, all four styles, list and cards, home,
    session and called off, at 390 and 1280. Forced colours were light and dark.
    - Under forced colours, the sheet, the circle and the number's plate keep a 1 px border in the
      system colour: LinkText in rows, CanvasText on the session page.
    - Cards keep cards.css's 2 px outline. The number's bar is a border, so it stays.
    - A called-off tile is grey.
  - **Print**
    - Every line keeps the date colour.
    - Without background graphics, Chromium drops the band and the fill and darkens the text.
  - **Not this round's to fix.** Today's filled tile in a list row has no line at all under
    forced colours.
  - **The trap.** A Playwright `fullPage` screenshot drops the emulated media. On every visit that
    took one, forced colours and print came back unforced (shots/old-forced/ shows it).
    - **The round's Chromium tests measure first, then take a viewport screenshot if any.**

- **5228 — Chromium only through the round 96 harness.** (Point c.) Every Chromium test of
  this round uses tidy's `in_chromium`/`site` or `played` (tests/test_the_session_page.py).
  - So every visit of 430 px or less runs with Playwright's default `--hide-scrollbars` (a true
    320), and wider visits get 15 px bars. All of this check's 3,500 visits did; tree2's run of
    tests/test_true_width.py passes with the measuring file in it.
  - There is no own launch, no `::-webkit-scrollbar` rule and no naming of the flag.
  - A new variant of VISIT joins test_true_width's anchor list.
  - Editor checks use test_previews_follow_the_form's `in_chromium`, as test_choice_cards does.
  - If fix96 renames the overlay flag, these tests use its name.

- **5229 — The poster as drafted.** (Point d.) A second `<style>` block holds 7 rules (about
  632 bytes of CSS), placed after the first block and before `<script>`, under the condition.
  - Measured as an A4 PDF from Chromium: **one page in 32 of 32 cases**. The cases are 4 styles
    × de/en × open, called off, a 60-character title and a picture.
  - The tiles are 100×119 (filled), 100×124 (sheet), 100×116 (number) and 112×112 (circle),
    exactly as the draft says.
  - On a called-off poster the tile stays in ink, as filled does, because the stamp says it.

- **5230 — Byte for byte: these tests prove it.** (Point e.) With filled there is no attribute
  and no link, and the theme CSS does not change. On the prototype these existing tests pass
  unchanged:
  - **test_card_style.py**: test_soft_renders_the_pages_byte_for_byte_as_before (PAGES_BEFORE)
    and test_soft_writes_the_css_byte_for_byte_as_before (CSS_BEFORE).
  - **test_motion.py**: test_no_motion_renders_the_pages_byte_for_byte_as_before (PAGES_NONE,
    with the editor preview) and test_the_theme_css_is_the_same_whatever_the_motion.
  - **test_dates_on_one_card.py**: test_the_pages_without_kinds_are_served_as_before_round_63.
  - **test_own_font.py**: test_a_stored_file_not_chosen_leaves_the_pages_byte_for_byte.
  - **test_paper.py**: test_plain_tinted_and_glow_css_are_byte_for_byte_as_before and
    test_the_organiser_area_keeps_the_plain_colours.
  - **tests/test_lists_that_fit.py**: all of it (INDEX_BEFORE).

  The `before_round_*` helpers (up to `before_round_91`) need no `before_round_97`. The editor
  itself is not byte for byte: it gains a group and the attributes of 5223.

  5205's equivalence tests add three pages to the draft's list:
  - the session page with a series row (session_detail.html:81);
  - both branches of confirm_result.html (:14, :27);
  - the look sheet.

- **5231 — The feels leave the date alone.** (Point f; this reverses 5209.) `FEELS` keeps its
  five fields, and feel.js, its help text and its msgid do not change (feel.js stays at 2,089
  of 2,100 bytes). Why:
  - Round 94's feel pictures draw no date (5210), so a press would change, on every page,
    something its picture does not show.
  - The date tells families which day it is, so it carries content. The five feel fields are
    texture.
  - A sixth key would make round 94's stored looks stop matching. `feel_of` needs every field
    to match, and the stored looks have a filled date. Measured with `presets.FEELS`: only
    Freundlich would still match. For Ruhig, Verspielt and Sportlich no button would show as
    pressed, and «Recently used» would lose their feel name (admin.py:386).

  «Wie vorher» restores the five values it kept (corners, cards, buttons, edge, pattern), as it
  does today. No feel and no «Wie vorher» ever touches the date. Changing the date by hand does
  not hide «Wie vorher», because `same()` compares the five only.

- **5232 — The look sheet: a fifth column.** In sheet.html:161, `.shapes` goes from `repeat(4`
  to `repeat(5`. The two columns at 40rem or less stay.
  - The fifth cell is «Datum». It holds `_date_tile.html` with a fixed date (14 March 2030,
    15:00) at `zoom:.55`, with the style's name under it.
  - site.css's `.date-tile` rules are copied into the sheet's `<style>`, because the sheet does
    not link site.css. A test checks they are site.css's own (Ruling 4151g).
  - Under the same condition, `<html>` takes `data-dates` and links date-tiles.css.
  - Measured: **one A4 page** in each style, in de and en, and nothing scrolls sideways at
    390 px. test_look_on_one_sheet.py passes unchanged.
  - The name needs its German: until the .po has it, the German sheet shows «Calendar sheet».

- **5233 — German, and labels with Ruling 4863.**
  - The words:
    - The labels: «Datum», «Gefüllt», «Kalenderblatt», «Grosse Zahl» and «Kreis».
    - The earlier-look words: «Datum gefüllt», «Datum als Kalenderblatt», «Datum als grosse
      Zahl» and «Datum im Kreis».
    - The help text's German is as drafted.
  - «Filled» shares its msgid with the buttons. The German is the same, and the date's
    Translators comment joins the buttons' comment.
  - Each date word names one setting. With 4863's `most = 2`, a label names at most two
    settings, and its date words count as one.
  - Rewrite every label example and test that names three settings: test_button_style.py:854,
    test_heading_style.py:1059, test_text_size.py:403 and the new date tests.
  - tests/test_german_round97.py is written as xfail; the main session writes the .po.

- **5234 — What fix96 and round 94's fixes move.**
  - **fix96 5161a (the «My sign-ups» email)**: nothing moves. Emails have no tile; only
    `_session_row`, `_session_facts` and the poster include `_date_tile.html`.
  - **fix96 5161b (the overlay flag)**: this round's Chromium visits use whatever key it lands
    (5228).
  - **fix96 5161e (the sheet's Copy button)**: it changes sheet.html, so 5232 rebases on it.
    Measure the one-page A4 again.
  - **Round 94's fixes and 4863**
    - They may spend the room left: 31 bytes in appearance-admin.js, 26 in choices.css, 6 in
      preview-shows.js, 11 in feel.js.
    - They change test_choice_cards' counts and the label pins named in 5233.
  - **So**: measure every cap again after both land. Each cap follows the measured size up to the
    next 100. Never split out a new file for one name.

- **5235 — Round 98 follows 5222 and 5231.** The r98 draft assumes three things from round 97:
  `look5/` on every code, «six keys after round 97» in `FEELS` (r98 draft line 342), and
  17,569 bytes.
  - With 5222, r98 drops trailing defaults down to `look4/`:
    - `look6/` only when the picture shape is not the default;
    - `look5/` when only the date is not;
    - `look4/` otherwise.
    - Its `OLD_PREFIXES` gains `look5/: ("corners",)`, as drafted.
  - With 5231, `FEELS` has five keys going into r98. r98's own seventh key must be decided on the
    same grounds as 5231.
  - Its migration 0038 depends on `0037_date_style`. Its +20 bytes leave 11 of 17,600.

- **5236 — Security, motion and emails: nothing new.**
  - There is no new URL, view or state-changing GET. The date is POSTed with the editor's form,
    under CSRF as today.
  - Preview URLs carry `date_style` read-only. An unknown value reads as filled
    (`date_style_of`).
  - `data-dates` takes only a choice's value and is escaped.
  - There is no animation, and the tile is never a target.
  - Screen readers read the `.vh` date; CSS `order` moves only `aria-hidden` spans.

- **5237 — The help text stays; the row height is accepted.** The draft's help text is kept.
  It explains the colour, which no sample can. The editor's row for the date may be as tall as
  «Muster» (5225).

- **5238 — New tests beyond 5214.**
  - Python and node write `look4/` for a filled date and `look5/` otherwise, and both
    round-trip.
  - The filled and circle samples' boxes differ in size in Chromium.
  - The colours of `choice_colours` equal the theme CSS, also for a paper look.
  - Forced colours and print are measured before any screenshot.
  - The sheet's date rules are site.css's.
  - Feels stay five, and a feel press leaves `date_style` alone. This replaces 5214's «FEELS with
    six keys».

- **5239 — Existing tests to update.** The two scratch-copy runs of every look-related file (the
  97 files in bc97/targeted-files.txt, plus 23 more look-related files that a second search found) give 458 failures and
  4 modules that do not collect. Every one is mechanical:
  - 16-key look dicts;
  - POST dicts without `date_style`;
  - the `const looks` literal and its pins;
  - SHA and byte caps;
  - LOOK counts and orders;
  - the `<html>` tag pins.

  None of the failures is a behaviour change for a club. Run the full suite once more after the
  edits.

Below, file by file, with the test names as pytest reports them (`[*]` = every parameter).
- **test_a_list_that_is_a_list.py**: test_the_editors_home_preview_links_it_with_list_rows[*], test_a_session_page_without_more_sessions_and_the_preview_have_none
- **test_always_dark.py**: test_the_editor_offers_and_saves_always_dark, test_each_preview_shows_what_a_device_in_its_mode_gets[*], test_the_previews_carry_no_print_colours, test_the_saved_words_follow_a_save, test_a_style_and_an_earlier_look_keep_always_dark
- **test_appearance_admin.py**: test_bright_colour_is_saved_normalised_and_explained, test_explanation_only_when_the_look_changes, test_png_logo_is_stored, test_logo_at_the_limit_is_accepted, test_logo_can_be_removed, test_new_logo_wins_over_remove, test_saved_message_and_breadcrumb_name_the_club, test_the_editor_saves_a_pattern_and_refuses_an_unknown_one, test_the_script_sends_the_pattern_and_presets_leave_it
- **test_button_style.py**: test_the_select_follows_the_cards_in_shapes_and_header, test_the_editor_saves_the_buttons_and_a_style_keeps_them, test_an_earlier_look_keeps_the_buttons, test_a_preview_link_made_before_still_opens_filled, test_the_buttons_are_the_fifteenth_value_of_a_look, test_the_form_has_it_right_after_the_edge, test_codes_are_written_with_the_buttons_after_the_edge, test_the_buttons_round_trip[*], test_a_look2_code_is_read_with_filled_buttons, test_a_look1_code_is_read_straight_and_filled, test_the_count_message_names_every_version, test_the_script_writes_and_reads_look3, test_the_old_lines_are_still_round_83s_but_for_this_round, test_the_earlier_look_labels_come_right_after_the_cards, test_after_a_styles_name_the_buttons_may_follow_the_cards, test_the_editor_script_sends_the_buttons_with_the_look
- **test_card_style.py**: test_the_card_style_is_part_of_the_look_right_after_the_corners, test_an_earlier_look_keeps_its_card_style, test_a_card_style_change_alone_is_a_change_of_look, test_the_select_follows_the_corners_in_shapes_and_header, test_the_editor_saves_the_card_style[*], test_a_change_of_card_style_keeps_the_old_look_and_a_style_keeps_it, test_the_previews_follow_an_unsaved_card_style[*], test_a_preview_without_a_known_value_shows_the_saved_one[*], test_the_script_follows_the_card_style_and_a_ready_made_style_keeps_it, test_the_script_is_pinned_and_within_its_cap
- **test_choice_cards.py**: test_a_pasted_code_fills_selects_and_radio_groups_alike[*], test_a_code_with_a_value_the_form_does_not_offer_changes_nothing[*], test_the_nine_choices_are_groups_of_cards_named_by_their_labels, test_every_choice_of_a_card_field_is_saved_and_shown_chosen[*], test_choices_css_is_under_its_cap, test_choices_css_draws_with_the_thumbnails_fonts_and_holds_no_words, test_in_chromium_every_card_is_a_target_and_nothing_scrolls_sideways
- **test_club_notice.py**: test_an_empty_notice_and_no_date_are_fine, test_a_date_in_the_past_is_allowed, test_saving_a_style_leaves_the_notice_and_keeps_none_in_the_style, test_going_back_to_an_earlier_look_leaves_the_notice, test_the_editor_saves_the_notice_folded, test_saving_a_past_date_shows_the_line_after_the_save
- **test_compare_saved_look.py**: test_only_mode_and_page_show_the_saved_look[*]
- **test_cover_admin.py**: test_an_uploaded_cover_is_stored_without_location_data, test_remove_clears_every_cover_field_and_the_sample_flag, test_a_new_focus_alone_keeps_the_bytes_and_clears_the_sample_flag, test_the_same_focus_keeps_the_sample_flag, test_a_post_without_cover_fields_keeps_the_cover, test_an_upload_with_a_focus_uses_it_and_clears_the_sample_flag, test_an_upload_keeps_the_stored_focus_when_none_is_sent, test_an_empty_focus_means_unchanged, test_the_cover_is_processed_before_the_save_transaction_opens
- **test_cover_style.py**: test_the_editor_saves_the_style[*], test_a_post_without_the_style_keeps_the_stored_one, test_an_upload_with_a_style_uses_it_and_one_without_keeps_it, test_a_style_is_kept_without_a_cover_and_after_removing_it, test_a_new_style_keeps_the_sample_flag_and_records_no_earlier_look, test_a_saved_style_neither_carries_nor_changes_it, test_the_home_preview_shows_the_chosen_style, test_a_new_file_shows_in_the_chosen_style, test_the_script_sends_the_style_and_follows_it_at_once
- **test_cover_tint.py**: test_the_editor_saves_the_tint_and_leaves_the_file_alone[*], test_a_post_without_the_tint_keeps_the_stored_one, test_the_tint_and_the_style_are_saved_together, test_replacing_the_cover_keeps_the_tint_and_an_upload_can_set_it, test_removing_the_cover_keeps_the_tint_for_the_next_one, test_a_tint_can_be_chosen_before_there_is_a_cover, test_a_new_tint_keeps_the_sample_flag_and_records_no_earlier_look, test_it_is_not_part_of_the_look, test_a_saved_style_neither_carries_nor_changes_it, test_the_lines_other_rounds_pin_stay
- **test_dark_mode_choice.py**: test_the_admin_saves_off_and_the_page_follows
- **test_dark_mode_editor.py**: test_the_dark_preview_of_an_always_light_club_is_light[*], test_a_bogus_choice_keeps_the_saved_value, test_the_script_watches_the_choice_but_presets_leave_it_alone
- **test_earlier_looks.py**: test_record_stores_the_outgoing_look_with_the_time, test_record_normalises_the_accent, test_a_look_that_exists_moves_to_the_top_without_a_copy, test_entries_equal_to_the_new_look_are_dropped, test_only_the_six_newest_are_kept_and_ties_go_by_id, test_a_save_that_changes_the_look_records_the_old_one, test_a_dark_mode_change_alone_records, test_a_content_only_save_records_nothing, test_saving_back_to_a_recorded_look_leaves_no_hidden_slot, test_a_seventh_look_drops_the_oldest, test_the_stored_look_is_read_fresh_not_from_the_cache, test_a_recorded_look_posted_back_in_capitals_leaves_no_duplicate, test_going_back_and_forth_keeps_each_look_once_newest_first, test_the_row_reads_the_saved_look_fresh_not_from_the_cache, test_the_order_runs_from_the_largest_areas_down, test_a_new_pattern_alone_keeps_the_old_look
- **test_editor_sections.py**: test_an_editor_without_logo_cover_or_styles, test_an_editor_with_logo_cover_and_styles, test_a_viewer_without_logo_or_cover, test_a_viewer_with_logo_and_cover, test_the_page_names_its_fields_in_the_new_order, test_the_script_is_unchanged
- **test_fonts_everywhere.py**: test_the_admin_saves_the_new_choices[*]
- **test_german_round34.py**: test_the_messages_in_german
- **test_german_round51.py**: test_the_messages_are_german
- **test_german_round54.py**: (does not collect: a 16-key look at module level; rerun every test in it after)
- **test_german_round95.py**: test_own_without_a_file_says_so_in_german
- **test_header_edge.py**: test_a_plan_and_a_preview_wear_their_own_edge, test_the_editor_saves_the_edge_and_a_style_keeps_it, test_an_earlier_look_keeps_the_stored_edge, test_a_preview_link_made_before_still_opens_straight, test_the_edge_is_the_fourteenth_value_of_a_look, test_the_form_has_it_right_after_dark_mode, test_codes_are_written_with_the_edge_after_dark_mode, test_the_stored_edge_is_written_not_the_effective_one, test_the_edge_round_trips[*], test_a_look1_code_is_read_with_the_straight_edge, test_the_earlier_look_labels_come_right_after_the_pattern, test_the_editor_script_sends_the_edge_with_the_look
- **test_header_second.py**: test_a_preview_wears_the_rule_too, test_the_second_header_without_a_second_colour_is_saved_and_shows_the_club_colour, test_a_code_holds_the_second_header_in_its_slot
- **test_header_style.py**: test_the_editor_shows_and_saves_the_header
- **test_heading_font.py**: test_recording_compares_one_spelling, test_the_form_cleans_to_one_spelling, test_the_look_compares_one_spelling, test_the_heading_font_is_part_of_the_look_right_after_the_font, test_save_reload_and_one_spelling, test_the_script_sends_it_and_styles_set_it, test_a_heading_font_change_alone_records_the_old_look
- **test_heading_style.py**: test_the_saved_style_and_earlier_look_buttons_carry_it, test_the_editor_saves_the_style_and_a_saved_style_keeps_it, test_an_earlier_look_keeps_the_headings, test_a_preview_link_made_before_still_opens_standard, test_the_heading_style_is_the_sixteenth_value_of_a_look, test_the_form_has_it_right_after_the_buttons, test_codes_are_written_as_look4_with_the_headings_last, test_look4_round_trips[*], test_an_older_code_is_read_with_standard_headings[*], test_a_look3_codes_buttons_stay_its_own, test_the_count_message_names_all_four_versions, test_the_script_writes_and_reads_look4, test_the_script_reads_every_version_as_the_server_does, test_the_old_lines_are_still_round_84s_but_for_this_round, test_the_earlier_look_labels_come_after_the_background, test_a_ready_made_style_leaves_the_headings_alone, test_the_editor_script_sends_the_headings_with_the_look
- **test_logo_alone.py**: test_the_editor_saves_and_clears_the_tick, test_removing_the_logo_keeps_the_tick, test_removing_the_logo_shows_the_name_again, test_ticking_alone_records_no_earlier_look, test_first_steps_count_a_save_of_the_page_with_the_tick, test_the_preview_follows_an_unsaved_tick[*], test_without_the_parameter_the_preview_shows_the_saved_choice, test_the_preview_names_the_logo_with_the_typed_club_name, test_without_a_saved_logo_the_preview_shows_the_name, test_the_script_sends_the_tick_and_follows_it_at_once
- **test_logo_plate.py**: test_saving_a_logo_decides_its_plate[*], test_a_jpeg_and_a_logo_that_cannot_be_drawn_get_none, test_the_plate_stays_until_the_logo_changes_or_goes, test_a_new_logo_wins_over_remove_and_brings_its_plate, test_the_field_is_the_servers_own
- **test_look_code.py**: test_a_readable_code_replaces_the_posted_look, test_without_a_second_colour_in_the_post_the_codes_none_is_saved, test_without_a_second_colour_in_the_post_the_codes_colour_is_saved, test_a_bad_posted_colour_gives_way_to_the_codes, test_an_unreadable_code_is_refused_and_nothing_is_saved[*], test_an_empty_or_blank_field_is_no_code, test_a_code_longer_than_400_characters_is_refused, test_after_a_failed_save_the_code_is_still_the_saved_looks, test_the_paste_field_is_empty_after_a_save, test_the_replaced_look_is_kept_as_an_earlier_look, test_the_code_of_the_saved_look_records_nothing, test_nothing_outside_the_look_changes, test_a_pasted_look_is_no_style_unless_named, test_the_form_takes_over_the_code_from_an_immutable_post, test_the_default_look_is_the_spec_example, test_a_look_with_every_other_value, test_the_round_trip[*], test_the_round_trip_for_every_choice[*], test_the_colours_are_written_lower_case_without_the_hash, test_a_three_digit_colour_is_written_with_six, test_the_heading_font_equal_to_the_text_font_is_written_same, test_the_values_are_the_stored_ones_in_every_language, test_each_accepted_wrapping[*], test_a_hash_before_the_second_colour_too, test_the_script_is_small, test_the_script_writes_what_python_writes, test_the_script_writes_no_code_for_a_three_digit_colour_while_it_is_typed
- **test_look_for_a_season.py**: test_the_migration, test_planning_copies_the_style_and_then_stands_alone, test_the_cached_appearance_is_never_changed, test_a_plan_copies_the_style_for_its_days, test_the_days_may_be_typed_as_a_german_organiser_types_them, test_all_three_or_none_on_the_first_missing_field[*], test_none_of_the_three_is_no_plan, test_an_unreadable_day_says_so_on_its_own_field_only, test_a_style_that_is_gone_is_not_a_choice, test_the_last_day_before_the_first_is_refused_on_the_last_day, test_a_plan_may_start_in_the_past_if_it_has_not_ended, test_one_day_today_is_a_plan, test_days_next_to_another_plan_are_no_overlap, test_a_plan_ticked_for_removal_does_not_overlap, test_a_plan_that_has_ended_neither_overlaps_nor_counts, test_ticking_a_plan_for_removal_makes_room, test_ended_plans_do_not_count_towards_six, test_a_place_taken_meanwhile_is_not_kept, test_days_taken_meanwhile_are_not_kept, test_the_style_replaced_in_the_same_post_is_planned_with_its_new_look, test_removing_plans, test_ended_plans_are_pruned_on_any_save_and_never_offered, test_planning_through_the_editor_says_so, test_a_plan_only_post_is_no_change_of_look, test_a_plan_refused_at_the_last_moment_is_said
- **test_look_on_a_phone.py**: (does not collect: `look_code(SEEN)` with 16-key looks at module level; rerun every test in it after)
- **test_look_thumb.py**: test_the_buttons_and_their_names_are_unchanged
- **test_moment_of_joy.py**: test_it_is_not_part_of_the_look, test_the_editor_saves_the_tick_without_an_earlier_look, test_a_saved_style_does_not_carry_it
- **test_month_overview.py**: test_the_editor_saves_the_tick_without_an_earlier_look, test_a_saved_style_does_not_carry_it, test_the_script_sends_the_tick_and_follows_it_at_once, test_the_preview_shows_the_overview_when_ticked, test_the_preview_without_sessions_has_no_overview, test_the_preview_has_no_buttons, test_the_preview_has_no_script
- **test_motion.py**: test_the_motion_is_part_of_the_look_right_after_the_card_style, test_an_earlier_look_keeps_its_motion, test_a_change_of_motion_alone_is_a_change_of_look, test_the_select_follows_the_card_style_in_shapes_and_header, test_the_editor_saves_the_motion[*], test_a_change_of_motion_keeps_the_old_look_and_a_style_keeps_it, test_the_previews_follow_an_unsaved_motion_without_the_sheet[*], test_a_preview_without_a_known_value_shows_the_saved_one[*], test_the_labels_are_msgids_with_the_earlier_look_context, test_no_ready_made_style_sets_the_motion, test_the_script_follows_the_motion_and_a_ready_made_style_keeps_it, test_the_script_is_pinned_and_within_its_cap
- **test_own_font.py**: test_the_form_stores_the_file_its_type_and_name, test_the_remove_tick_clears_all_three, test_a_new_file_wins_over_the_remove_tick, test_a_save_without_an_upload_keeps_the_file, test_the_editor_saves_an_uploaded_font, test_an_upload_also_chooses_it[*], test_another_font_can_be_chosen_and_the_file_kept, test_removing_the_chosen_file_falls_back_to_same, test_removing_a_file_not_chosen_keeps_the_choice, test_a_new_file_wins_over_the_remove_tick_and_stays_chosen, test_own_without_a_file_is_saved_as_same_and_says_so, test_choosing_the_file_keeps_the_look_before_as_an_earlier_look
- **test_own_styles.py**: test_the_defaults_are_the_default_look, test_the_migration_follows_round_32, test_a_new_name_stores_the_look_as_saved, test_the_same_name_in_other_capitals_replaces_it_in_its_place, test_a_blank_name_saves_no_style_and_raises_no_error[*], test_inner_spaces_are_collapsed_before_the_length_is_checked, test_replacing_a_name_is_allowed_with_six, test_removing_and_saving_in_one_submit_counts_the_removal_first, test_ticking_a_style_and_typing_its_name_saves_it_anew_in_last_place, test_tick_and_retype_counts_as_new_but_the_removal_makes_room, test_removing_alone, test_removing_never_changes_the_look, test_saving_a_style_through_the_editor, test_one_message_per_style_removed_and_saved, test_a_style_alone_is_not_a_change_of_look, test_saving_a_style_with_a_new_look_records_the_old_look_once, test_one_button_per_style_oldest_first_each_carrying_the_whole_look, test_the_script_is_byte_for_byte_as_before_this_round, test_the_styles_are_read_once_per_page
- **test_paper.py**: test_the_editor_offers_and_saves_it, test_a_previewed_look_on_a_phone_shows_it, test_the_look_code_writes_and_reads_paper
- **test_pattern_band.py**: test_the_pattern_is_part_of_the_look_after_the_header, test_an_earlier_look_keeps_its_pattern
- **test_picture_cards.py**: test_layout_field_defaults_to_list_and_offers_two_choices, test_layout_is_part_of_the_look_after_pattern, test_earlier_look_keeps_and_labels_layout, test_the_editor_saves_a_layout_and_refuses_an_unknown_one, test_script_sends_layout_and_presets_leave_it
- **test_plan_edges.py**: test_a_plan_that_ended_while_the_page_was_open_is_no_error, test_a_ticked_plan_that_is_gone_is_no_error_when_the_box_is_not_shown, test_a_ticked_plan_that_is_gone_is_no_error_when_the_box_is_shown, test_a_ticked_style_that_is_gone_is_no_error, test_a_plan_of_a_style_that_is_gone_with_no_style_left_is_no_hidden_error
- **test_point_at_the_preview.py**: (does not collect, as test_look_on_a_phone; rerun after)
- **test_preview_home.py**: test_default_page_is_home_with_the_first_three_upcoming_sessions, test_the_list_is_one_query, test_cards_show_their_categories_but_there_is_no_row, test_no_sessions_shows_the_empty_notice, test_unknown_page_is_home[*], test_session_page_shows_the_sample_session, test_live_club_name_reaches_header_title_and_footer, test_club_name_is_cut_to_100_and_empty_falls_back, test_welcome_text_is_live_and_escaped, test_empty_welcome_text_hides_the_saved_one, test_cover_focus_moves_the_crop, test_cover_none_hides_the_band, test_cover_new_renders_the_transparent_placeholder, test_cover_other_values_show_the_saved_cover, test_the_preview_never_loads_picture_bytes, test_view_only_organiser_still_gets_previews, test_live_text_is_trimmed_as_saving_trims_it
- **test_preview_shows.py**: (does not collect, as test_look_on_a_phone; rerun after; its cap 5262 holds at 5,256)
- **test_previews_follow_the_form.py**: test_look_code_js_stays_within_its_cap
- **test_reach_the_club.py**: test_three_links_are_kept_one_per_line_stripped, test_the_email_is_stripped_and_checked, test_the_editor_saves_both_and_refuses_a_bad_line
- **test_review_round34_35.py**: test_a_style_whose_place_was_taken_meanwhile_is_not_kept, test_replacing_a_kept_style_still_works_when_six_are_kept, test_the_admin_says_when_there_was_no_room, test_the_no_room_message_in_german
- **test_second_colour.py**: test_the_second_colour_is_part_of_the_look_right_after_the_club_colour, test_save_reload_and_clear, test_a_second_colour_change_alone_records_the_old_look, test_the_history_compares_the_second_colour_normalised, test_the_script_handles_the_second_colour_apart_from_the_looks
- **test_session_picture_colours.py**: test_the_editor_saves_the_tint[*], test_a_post_without_the_tint_keeps_the_stored_one, test_the_two_tints_are_saved_apart, test_a_new_tint_records_no_earlier_look_and_no_look_carries_it, test_the_script_within_its_new_cap
- **test_soft_glow.py**: test_the_editor_offers_and_saves_it, test_a_previewed_look_on_a_phone_shows_it, test_the_look_code_writes_and_reads_glow
- **test_text_size.py**: test_the_text_size_is_part_of_the_look_right_after_the_layout, test_an_earlier_look_keeps_its_text_size, test_a_text_size_change_alone_is_a_change_of_look, test_save_reload_and_refuse_an_unknown_size, test_the_script_sends_it_after_the_layout, test_a_text_size_change_alone_records_the_old_look, test_after_a_styles_name_the_text_size_may_follow
- **test_tips_for_your_page.py**: test_saving_a_logo_stores_its_height[*], test_the_height_stays_until_the_logo_changes_or_goes, test_a_new_logo_wins_over_remove_and_brings_its_height
- **test_two_colour_styles.py**: test_the_script_takes_both_fields_from_any_button_and_says_so
- **test_welcome_headline.py**: test_it_is_not_part_of_the_look, test_the_editor_saves_the_style[*], test_a_post_without_the_style_keeps_the_stored_one, test_a_new_style_records_no_earlier_look_and_no_look_carries_it

Also change, although they still pass:
- the `look5/` «later version» examples, which become `look6/` (5222): test_button_style.py:266–267,
  test_header_edge.py:261–262, test_heading_style.py:279–280 and 332, test_look_code.py:162
  (REFUSED) and 413, test_look_on_a_phone.py:88 and 782–784;
- the «sixteen» docstrings and comments in theming (5223), and README.md's look-code paragraph
  (the example code at :541 stays valid; add that a non-filled date writes `look5/`);
- tests/test_preview_shows.py: its `ROWS` copy (line 118) becomes `["second_colour date_style", ".date-tile", ".date-tile"]`
  (test_the_map_is_the_table_of_the_builder_check); the cap holds at 5,256;
- the A4 and contrast checks of tests/test_look_on_one_sheet.py, which pass but should gain the
  fifth cell (5232).

Not to change, despite the draft's 5214:
- round 94's `FEELS`, feel.js and «Wirkung» help tests (5231);
- test_card_style.py:797/802 (5221);
- look-mix.js's digest and `CURRENT` (5210).

### What the main session decided

- **5240 — The builder check stands.** Rulings 5221–5239 are accepted as written. 5231 reverses
  5209: the four feels leave the date alone. A sixth key would make round 94's stored Calm,
  Playful and Sporty looks match no feel, and a feel's picture draws no date. «As before»
  restores the five, as today. 5222 keeps a filled date's code at `look4/`, byte for byte, so
  every code a club has handed out stays as it was.
- **5241 — Caps with little room.** Round 94's fixes and round 96's fixes land before the build.
  The builder measures every cap again on that base (5234). Where a cap has fewer than 40 bytes
  left once round 97's own bytes are in, it may be raised to the measured size plus about 1 %
  (rounded up to the next 50 bytes). The before and after figures are recorded in §4. No byte
  is won by cutting a comment that names a ruling. appearance-admin.js gets no new behaviour
  (5224); if it needs more than 31 bytes, the behaviour goes into a small script of its own.
- **5242 — One green commit for the field.** The migration, `LOOK` and look-code changes, and
  the mechanical updates of the 458 tests 5239 lists land together in the plan's first task, so
  no commit leaves the suite red. The CSS, the poster, the cards' samples and the sheet follow
  as later tasks, each test-first.

## 4. Built (Rulings 5260a…)

Filled in by the builder once the round has landed: what was decided while building, and every
test that moved.
