# Round 41: a style for the cards

Status: spec. Rulings 552–565. No questions were asked; every open point is decided
below as a ruling.

## 1. Why

Everything a family reads sits on a card: the welcome, each session in the list, the
spotlight, the sign-up form, the calendar box. Today every card has the same soft
shadow. The club can choose its colours, letters, corners, header and pattern, but the
cards, the biggest surfaces on the page, always look the same.

Theme editors let the owner choose this. Shopify's theme settings give product, collection
and blog cards a **Style** (standard or card), with a border and a shadow
([Shopify help: theme settings](https://help.shopify.com/manual/online-store/themes/theme-structure/theme-settings)).
Theme documentation describes the standard style as having no shadow, and the card style
as having a background, border and shadow
([ThemeFox: product cards](https://themefox.helpscoutdocs.com/article/97-theme-settings-product-cards)).

The look of 2025–2026 also has a playful option. Neobrutalism uses high contrast, thick
borders and solid offset shadows
([NN/g: neobrutalism](https://www.nngroup.com/articles/neobrutalism/)). Trend pieces for
2026 count hard-shadow cards among the current styles and name playfulness as the
direction ([Liquid Web: website aesthetics 2026](https://www.liquidweb.com/blog/website-aesthetics/)).
For a children's club or a youth group, a bold card is a real choice, not a gimmick.

## 2. What changes

- A new choice in the editor's **Shapes and header** section, after **Corners**:
  **Cards**, with three options.
  - **Soft shadow**: today's look, and the default.
  - **Outlined**: flat, with a clear thin line and no shadow.
  - **Bold**: a thick dark outline and a solid offset shadow in the club colour.
- Every card on the families' pages follows the choice, in both previews at once.

## 3. Rulings

- **Ruling 552 — the field.** Add `Appearance.CardStyle(models.TextChoices)`:
  - `SOFT = "soft", _("Soft shadow")`
  - `OUTLINE = "outline", _("Outlined")`
  - `BOLD = "bold", _("Bold")`

  The field is `card_style = CharField(_("Cards"), max_length=10, choices=CardStyle,
  default=SOFT, help_text=_("How the boxes on the families' pages stand out from the
  page."))`. It follows `corners` in the model, the form and the **Shapes and header**
  section. It is a radio select like **Corners**, if Corners is one; otherwise the same
  widget Corners uses.
- **Ruling 553 — in the look.** `card_style` joins `LOOK` after `corners`.
  - `EarlierLook` and `SavedStyle` get the field with the same default, so an earlier
    look or a saved style made before this round brings back «Soft shadow».
  - The migration is theming 0018, or whatever number follows round 40's. It adds the
    three fields with the default, and nothing else.
- **Ruling 554 — the ready-made styles leave it alone.** A ready-made style sets colours,
  letters, corners and header (Ruling 329). The card style is the club's own choice,
  like the pattern and the layout, so clicking a style keeps it. `PRESETS` are
  unchanged.
- **Ruling 555 — how the page gets it.**
  - `Theme` gets `card_style: str`.
  - `theme_css` sets two custom properties, `--card-line` (the whole `border` value) and
    `--card-shadow` (the whole `box-shadow` value), in each palette it writes (light,
    and dark where the page has one), next to the palette's colours.
  - In `site.css`, `.card` reads `border: var(--card-line, 1px solid var(--line));
    box-shadow: var(--card-shadow, var(--shadow));`. Soft sets neither property, so a
    soft page renders exactly as today, byte for byte apart from the `<style>` block.
  - No other site.css rule changes. No new stylesheet.
- **Ruling 556 — Outlined.**
  - Light: `--card-line: 1px solid` the page's text colour mixed at 22% into transparent
    (`color-mix(in srgb, var(--ink) 22%, transparent)` or the computed equivalent,
    whichever the theme code already uses for mixes). `--card-shadow: none`.
  - Dark: the same mix of the dark text colour, at 28%, so the line reads on the dark
    card.
  - The line must show at least 1.5:1 against both the card and the page background,
    for every club colour and both backgrounds. It is not a control boundary, so 3:1 is
    not required, but it must be visible. The builder measures this.
- **Ruling 557 — Bold.**
  - Light: `--card-line: 2px solid var(--ink)` (the page's text colour) and
    `--card-shadow: 4px 4px 0` the club colour, as used for buttons (the darkened
    accent where a very light club colour gets one; Round 1's outline rule).
  - Dark: `2px solid` the dark text colour, and a `4px 4px 0` shadow in the dark
    palette's accent.
  - No blur and no spread: the shadow is a solid offset block.
- **Ruling 558 — Bold and the corners.** Bold keeps the chosen corners: square, soft
  and round all work with a hard shadow, and the box-shadow follows the radius.
- **Ruling 559 — what is a card.** Exactly the elements that already have the class
  `card` on the families' pages: the welcome, the session rows and picture cards, the
  spotlight, the sign-up form, the calendar box, the "more sessions" rows, and the cards
  on the sent, manage, cancelled and over pages.
  - Date tiles, chips, the notice band, the filter row, the steppers and the inputs keep
    their own look.
  - The picture cards in `cards.css` and the spotlight in `spotlight.css` must not
    override the border or shadow. If one does, that rule must read the same two
    properties. The builder checks this.
- **Ruling 560 — hover.** No new hover or press effect. If the session card already
  changes its shadow on hover, that rule must also read the custom property, so a bold
  card does not lose its offset on hover. The builder checks this.
- **Ruling 561 — where it does not apply.**
  - Print: the existing `.card { box-shadow: none; }` stays. A bold card prints with its
    2px outline and no shadow.
  - Forced colours: browsers drop box shadows and draw borders in CanvasText, so no rule
    is needed.
  - Emails, the printable programme, the poster, the share picture, the organiser area
    and `500.html` are unchanged.
- **Ruling 562 — the previews.** `card_style` joins the editor script's `looks` list, so
  both previews follow at once. The preview view reads it like `corners`. The editor
  script's size cap rises by the bytes this adds (rounded up to the next 40), and its
  SHA-256 pin in `tests/test_own_styles.py` and `tests/test_editor_sections.py` is
  updated. That is the only script change.
- **Ruling 563 — the earlier-look description.** The short description names the card
  style when it is not soft: «outlined cards» or «bold cards», each with the
  `"earlier look"` context like the other parts.
- **Ruling 564 — the size caps.** site.css may grow by the two `var()` fallbacks only,
  about 40 bytes. It stays under the 20200 cap of Ruling 551. No test cap changes for
  site.css.
- **Ruling 565 — German.**

  | English | German |
  |---|---|
  | Cards | «Karten» |
  | Soft shadow | «Weicher Schatten» |
  | Outlined | «Umrandet» |
  | Bold | «Kräftig» |
  | the help text | «Wie sich die Kästen auf den Seiten der Familien von der Seite abheben.» |
  | outlined cards | «umrandete Karten» |
  | bold cards | «kräftige Karten» |

  The German is added by the main session after landing, proved red first.

## 4. Tests (the implementer writes them first)

- The model, form, `LOOK`, migration and defaults: an old earlier look and an old saved
  style come back as soft.
- Soft renders the home page byte for byte as before, except the `<style>` block. Pin
  this against the rendered page before the change, with the `<style>` contents removed.
- Outlined and bold set exactly the two properties, in light and dark. Bold's shadow is
  the club colour, and the darkened one for a very light club colour.
- The visibility measure of Ruling 556 for the nine ready-made colours, a very light and
  a very dark one, plain and tinted backgrounds, and light and dark palettes.
- The `.card` rule reads the properties. No other stylesheet sets `box-shadow` or
  `border` on a `.card` without them. Print and forced colours are as ruled.
- The editor: the radio in **Shapes and header** after Corners, the preview parameter,
  the script pin, a ready-made style click keeping the card style (a JS unit test if the
  suite has them; otherwise a source check), and the earlier-look description.
- An axe-core run and a browser check of all three styles: 390 and 1280px, light and
  dark, list and picture-card layouts, with the spotlight and the notice on. Check there
  is no sideways scroll; a bold card's shadow must not be clipped at 320px.

## 5. Not in this round

- A per-card choice (only the spotlight bold, say): one choice for the whole site keeps
  the look consistent.
- A glass or blurred style: it costs contrast on pictures and power on old phones.
- Changing the buttons: they follow the corners already. A bold button might come later
  if clubs ask.

## 6. After the builder check (Rulings 566–576)

The read-only builder check compared the spec with the code. Its findings become rulings.
Where one of them contradicts a ruling above, this section wins.

- **Ruling 566 — a select, not radios (corrects 552).** **Corners** is a plain
  `<select>`, and the editor script reads `.options` and listens on the element itself; a
  radio group would give it a `RadioNodeList`. **Cards** is a select like Corners. In
  `AppearanceForm.Meta.fields` it comes right after `corners`, because a test pins
  `fields[:len(LOOK)] == LOOK`. In the Shapes fieldset (theming/admin.py) the order is
  `["corners", "card_style", "header", "pattern"]`.
- **Ruling 567 — where the properties are written (makes 555 exact).**
  - A new `Theme._card_props(palette) -> str` returns "" for soft. Otherwise it returns
    `--card-line:…;--card-shadow:…;`.
  - It is emitted next to `_colours(...)` wherever that is called: the light `:root`,
    the device-dark media block, `css_for_mode` when `text=True`, and round 40's print
    fragment that puts the light colours back for print (its Ruling 540). Without the
    last one, a dark phone printing an outlined page would print the dark-mode line.
  - `css_for_mode` without `text=True` (the programme and the poster) writes nothing
    new.
  - `theme_from` falls back to "soft" for an unknown value, as it does for `pattern`.
    `Theme.card_style` defaults to "soft", so existing `Theme(...)` calls keep working.
- **Ruling 568 — the real colour names (corrects 556 and 557).** There is no `--ink`:
  the page's text colour is `palette.text` (`--text`). Mixes are computed in Python, as
  theme.py does everywhere. The line is written as `rgb(R G B / .NN)` from
  `palette.text`, like site.css's own `rgb(0 0 0 / .07)`.
- **Ruling 569 — Outlined is 30% in light (corrects 556).** Measured against the nine
  ready-made colours, #ffe066 and #111111, plain and tinted: 22% gives a minimum of
  1.39:1 against the page, which fails the 1.5:1 the spec asks for. 26% is the first
  value that passes. Light uses 30% (minimum 1.67:1 against the page, 1.89:1 against the
  card). Dark keeps 28% (minimum 2.18:1).
- **Ruling 570 — Bold's shadow is the outline shade (corrects 557).** `--accent` for
  #ffe066 gives the shadow 1.20:1 against the page, so it would vanish. The shadow uses
  `palette.edge`, the shade the theme already keeps at least 3:1 against page and card
  in both modes (minimum 3.01:1 light, 4.50:1 dark). The 2px outline is
  `palette.text`. For a normal club colour the edge is the club colour itself, so the
  intent (a shadow in the club colour) holds.
- **Ruling 571 — hover (corrects 560).** Nothing changes a card's shadow on hover. The
  session card and the spotlight change only the border colour, to `--link`, on hover
  and focus (site.css:262, spotlight.css:9). That stays: a bold card's outline turns
  link-coloured on hover and its offset shadow stays. No new rule. The 3px focus outline
  (site.css:64) may overlap the 4px shadow. The browser check looks at a focused bold
  session card and accepts the overlap if the focus ring stays fully visible.
- **Ruling 572 — Ruling 559's list, named.** The cards are:
  - the welcome and the calendar box (home);
  - `_session_row.html`, which serves the list, the picture cards and the more-sessions
    rows;
  - `_spotlight.html`;
  - the session page's card;
  - the sent page's steps list;
  - the two boxes of the confirm result;
  - the manage page's two cards.

  `500.html` has no card. Nothing else changes: no other rule sets a card's border or
  shadow, and `overflow: hidden` on the picture and spotlight cards does not clip the
  element's own shadow.
- **Ruling 573 — the earlier-look description (corrects 563).** `_DIFFERENCES` names
  every value of a field whenever it differs among the looks shown. So `card_style` gets
  all three labels with the `"earlier look"` context: «soft cards», «outlined cards» and
  «bold cards» (German «weiche Karten», «umrandete Karten», «kräftige Karten»).
  `_NOT_IN_A_STYLE` gains `card_style`: no ready-made style sets it (Ruling 350).
- **Ruling 574 — saved styles and earlier looks carry it.**
  - `StoredLook` gets `card_style = CharField(max_length=10, default="soft")`, with no
    choices, like its other fields. Old rows read soft.
  - The migration adds the field to `Appearance`, `EarlierLook` and `SavedStyle`. It is
    the next free number after round 40's.
  - `change_form.html` gains `data-card_style="…"` on the saved-style buttons and the
    earlier-look buttons, so one click brings the card style back.
  - The ready-made style buttons do not get it (Ruling 554). The script skips a key a
    button does not carry.
- **Ruling 575 — the script's caps (makes 562 exact).**
  - Adding `"card_style"` to `looks` brings the script to 15367 bytes.
  - The cap rises from 15360 to 15400 in the six tests that pin it: test_theming,
    test_two_colour_styles, test_dark_mode_editor, test_logo_alone, test_text_size and
    test_earlier_looks.
  - The exact size and hash are re-pinned in test_own_styles and test_editor_sections.
  - The `looks` literal is re-pinned in the eight tests that quote it, and the `LOOK`
    tuple in the five that quote it.
  - The section order is updated in test_editor_sections, and `_NOT_IN_A_STYLE` in
    test_text_size.
  - Each change touches only the numbers or the literal.
  - The preview view's `_CHOICES` gains `"card_style": Appearance.CardStyle.values`.
- **Ruling 576 — German help text (corrects 565).** The label says «Karten», so the help
  text says it too: «Wie sich die Karten auf den Seiten der Familien von der Seite
  abheben.»
- **Ruling 576a — the select and the buttons come with the field (moves part of plan task
  3 to task 1).** (Builder.) Once `card_style` is in `LOOK`, two existing checks fail
  until the editor shows it: every look field must sit in a section
  (test_editor_sections), and a saved style's or an earlier look's button must carry the
  whole look (test_own_styles, test_earlier_looks). So the select in **Shapes and header**
  and the `data-card_style` attributes land with the field in task 1, and the suite passes
  at every commit. Task 3 keeps the previews, the earlier-look labels, `_NOT_IN_A_STYLE`
  and the script.
- **Ruling 576b — pins Ruling 575 does not list.** (Builder.) The field in the look also
  reaches these, each changed only in its literal, as round 30 did for the text size:
  - the look dictionaries the tests post and compare gain `"card_style": "soft"`:
    `form_data` in test_appearance_admin, `BASE` in test_earlier_looks, test_heading_font,
    test_own_styles and test_text_size, and `OLD` in test_pattern_band and
    test_picture_cards;
  - test_own_styles counts a style button's data attributes: 11 becomes 12;
  - test_own_styles checks that migration 0015 made `SavedStyle` with every look field; it
    now leaves out `card_style`, which 0018 adds.
- **Ruling 576c — how «byte for byte» is pinned.** (Builder.) The soft theme CSS is pinned
  as one SHA-256 per look over every CSS the theme writes (the page CSS in each dark-mode
  choice, `css`, and `css_for_mode` in both modes with and without `only` and `text`), for
  five looks taken before the change. The soft home page (list, notice and spotlight; and
  picture cards, always dark) and session page are pinned the same way from a fixed
  programme in 2030, with the `<style>` contents, the CSRF token, the `?v=` versions and
  the share picture's version blanked. A later round that changes those pages on purpose
  re-pins them, as it does the script's hash.
- **Ruling 576d — the labels start with a capital.** (Builder.) Ruling 573 writes the
  earlier-look labels in running text. On the button they are parts joined by « · », and
  every other part starts with a capital («Round corners», «Always dark»), so the msgids
  are «Soft cards», «Outlined cards» and «Bold cards» (German «Weiche Karten», «Umrandete
  Karten», «Kräftige Karten»). They come after the corners and before the pattern, the
  look's order: «Modern · Club-colour header · Round corners · Outlined cards · Waves»,
  and after a ready-made style's name «Forest · Bold cards».
- **Ruling 576e — the comment beside `looks`.** (Builder.) The script's comment says the
  ready-made styles «carry none of the other four»; with the card style they are five, so
  it says «five». The word has the same length, so the script is the 15367 bytes of Ruling
  575 and this is still its only change in behaviour.
- **Ruling 576f — the focus ring on a bold card, seen.** (Builder.) In the browser check the
  3px ring (2px away) is painted above the 4px offset shadow. Top and left show the ring
  with its gap; bottom and right, where ring and shadow overlap, they are usually the same
  colour (the link colour and the outline shade are both the club colour for most clubs)
  and read as one wider band, and the card's own outline turns link-coloured as on hover.
  A focused bold card is clearly unlike an unfocused one in light and dark, so the overlap
  is accepted as Ruling 571 allows, and no rule is added.
- **Ruling 576g — README and tour.** (Builder.) The README gets a **Cards** item between
  **Font for headings** and **Header**, the order of the editor's sections, and names
  the cards among what a saved style keeps. The tour folds the step into step 7, as the
  plan allows: «7b.» is not a list number Markdown keeps, so it would join step 7's text.
