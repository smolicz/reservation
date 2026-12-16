# A sign for each category (round 64)

## 1. Why

Categories have a name and, since round 35, an optional colour dot. Families scan a programme
for "their" kind of session: the toddler mornings, the crafts, the forest afternoons. A small
picture next to the name is faster to find than a word in a row of words. It helps children
who cannot read yet, and families still learning German. Unlike a colour, a shape still
tells categories apart for a colour-blind eye. Guides for
family programmes say the same: put icons next to the text, and never rely on icons alone.
Design systems agree that an icon next to its text is decorative: it is hidden from screen
readers, so nothing is read twice.

The organiser picks the sign from a short, fixed set of our own drawings, in the same way as
the colour. There are no uploads: uploads would bring sizes, licences and accessibility to
check. The name stays the meaning, as it does for the colour dot (WCAG 1.4.1).

## 2. Rulings

- **2001 — the field.** Add `Category.sign`: a `CharField(max_length=20, blank=True,
  default="")` whose choices are "" («No sign») and the twelve keys of 2002. It is not part of
  LOOK: a category's sign belongs to the category, not to the club's look. It gets one signups
  migration, numbered after the latest on the branch. A value this version does not know (a
  later version's) is shown as no sign and saves as «No sign», as Ruling 526 does for colours.
- **2002 — the twelve signs.** Each key, its English label and what it shows:
  - `ball` «Ball»: a ball with two seams;
  - `brush` «Brush»: a paintbrush;
  - `note` «Music»: a pair of quavers;
  - `leaf` «Leaf»: a leaf with its vein;
  - `book` «Book»: an open book;
  - `pram` «Pram»: a pram;
  - `waves` «Water»: two waves;
  - `pot` «Cooking»: a pot with steam;
  - `flask` «Science»: a flask;
  - `puzzle` «Games»: a puzzle piece;
  - `tent` «Tent»: a tent;
  - `star` «Star»: a five-pointed star.

  The labels name what an organiser would use the sign for, where that is clearer than the
  object («Music», «Water», «Cooking», «Science», «Games»). They are drawn by hand for this app
  on a 24×24 grid: stroke 2, round caps and joins, no fill, `currentColor`, in the style of the
  existing `signups/icons/*.svg`. They are not copied from an icon set.
- **2003 — one sprite.** The signs live as `<symbol id="sign-KEY" viewBox="0 0 24 24">` in one
  file, `signups/static/signups/signs.svg`, of at most 4,000 bytes. A page refers to them with
  `<svg class="sign" aria-hidden="true" focusable="false"><use href="{% static
  'signups/signs.svg' %}#sign-KEY"/></svg>`. The browser caches the file once, and no page
  repeats the drawings. Using `<use>` on a same-origin external file works in every current
  browser, and `currentColor` passes through `<use>`.
- **2004 — the badge.** Where a category's colour dot shows today, a category with a sign
  shows a badge in its place:
  - With a colour: a disc of the category's colour (1.25em across) with the sign inside it,
    at 0.875em, in the ink that has the higher contrast on that colour: `#000` or `#fff`, worked
    out in Python from COLOUR_HEX, never from a stored value. Each of the seven colours is
    pinned in a test, and each disc-and-ink pair must reach at least 4.5:1. A colour pair
    below that is a test failure, not a tweak.
  - Without a colour: the sign alone, 1.125em, in `currentColor`, with no disc.
  - A category with a colour and no sign keeps today's dot, byte for byte.
  - The badge and the sign are hidden from screen readers (`aria-hidden="true"`): the name
    next to them says it all (WCAG 1.1.1, decorative).
- **2005 — where.** Everywhere `category_dot` is used today: the category row on the home page,
  the category labels on cards and rows, the session page's facts, the admin's session list
  and category list, and the admin's category choices. The month overview keeps its plain dots:
  they are too small for a picture, and a day can hold several sessions.
- **2006 — print.** The printable programme and the poster show the sign, without the disc, in
  black. That makes the categories easy to tell apart on a black-and-white printout, where
  the colour dot cannot help. If the printable pages show no category today, they show none
  after this round either: this round adds no categories where there were none.
- **2007 — the CSS.** The badge's rules go in a new `signups/static/signups/signs.css` of at
  most 900 bytes, linked in `{% block scripts %}`. A page links it only when at least one of
  the categories it shows has a sign, so pages without signs are byte for byte the same.
  site.css (pinned) is not touched. In forced colours the disc becomes a 1px `CanvasText`
  ring and the sign `CanvasText`, so the shape stays. The rule uses `forced-colors: active`.
- **2008 — the admin form.** The category page gets «Sign» after «Colour», as radio buttons
  in a wrapping grid. Each button shows the sign (24px, `currentColor`) and its label, after
  the pattern of `ColourRadios`. «No sign» comes first. The list page gets the sign as a
  narrow column before the colour, with no header text beyond «Sign».
- **2009 — the demo data.** The example categories get fitting signs: a toddler category the
  pram, a crafts one the brush, a nature one the leaf, and so on. Look up the example
  categories in the demo-data code and choose for each one.
- **2010 — the German.** The main session writes the German: «Bildzeichen», «Kein
  Bildzeichen», «Ball», «Pinsel», «Musik», «Blatt», «Buch», «Kinderwagen», «Wasser»,
  «Kochen», «Forschen», «Spiele», «Zelt», «Stern».
- **2011 — no JavaScript.** Nothing here needs a script. The admin's radio grid works
  without JavaScript.
- **2012 — copying.** Copy and Repeat (rounds 19 and 55) copy a session, not its categories'
  signs. Nothing changes there. The look code, earlier looks, saved styles and «Try a new look»
  are untouched (Ruling 2001).

## 3. The builder check (Rulings 2021–2030)

These amend §2; where they differ, they win.

- **2021 — seven colours, and the ink for each.** COLOUR_HEX has seven colours
  (`signups/models.py`). WCAG contrast of the disc with black / white ink:
  orange `#E69F00` 9.32 / 2.25 → `#000`; sky `#56B4E9` 9.10 / 2.31 → `#000`; green
  `#009E73` 6.14 / 3.42 → `#000`; yellow `#F0E442` 15.88 / 1.32 → `#000`; blue `#0072B2`
  4.05 / 5.19 → `#fff`; red `#D55E00` 5.43 / 3.87 → `#000`; purple `#CC79A7` 6.86 / 3.06 →
  `#000`. The ink function lives in `signups/templatetags/categories.py`, takes COLOUR_HEX
  values only, and a test pins this table and checks every ratio is at least 4.5.
- **2022 — the dot functions stay.** `colour_dot` and `day_dot` are not changed (the month
  overview, `ColourRadios` and the category list use them). A new function builds the badge.
  `category_dot` returns the badge when the category has a known sign, else today's dot, byte
  for byte. `Category.sign_key` returns "" for a value this version does not know, like
  `colour_hex`, and the markup is built from the key found in the fixed twelve, never from
  the stored string.
- **2023 — where (replaces 2005).** Swap the tag in `_category_row.html` and
  `_category_labels.html`; that covers the home row, the cards and rows, the session facts
  and «More sessions». In the admin: the category list's new column, the new Sign radios, and
  the session form's category boxes (`CategoryBoxes`, `option["dot"]`). The admin's session
  list shows no categories, so nothing changes there. The month overview keeps its dots.
- **2024 — loading signs.css.** `home.html` and `session_detail.html` add
  `{% if has_signs %}<link rel="stylesheet" href="{% static 'signups/signs.css' %}">{% endif %}`
  in `{% block scripts %}`, as spotlight.css and month.css are linked. The views work out
  `has_signs` from categories already loaded, with no new query. On the home page, use the
  categories of the shown sessions (not `home_filter`'s list, which is empty below two
  categories) plus the chosen category. On the session page, use the session's categories
  and those of «More sessions» (and, once round 63 has landed, «Other dates» if it shows
  categories). Pages without a sign get no new bytes; the whole-page hashes in
  `test_card_style` and `test_motion` must stay green.
- **2025 — signs.css (replaces the cap in 2007).** At most 1,400 bytes, one file for the
  members' pages and the admin. It holds the badge's and the sign's sizes, the spacing after
  them (`margin-inline-end: .3em`, as the dot has), `.category-label:has(.sign)` kept on one
  line with its name (`display: inline-block`), the admin's radio grid, and a
  `forced-colors: active` block: the disc becomes a 1px `CanvasText` ring, and the sign
  `CanvasText`. The disc's colour and the ink stay inline `style`, as the dot's colour is
  today. site.css is not touched. The cap is tested with `<=`.
- **2026 — the admin.** `SignRadios(AdminRadioSelect)` reuses the category-box option
  templates with `option["dot"]` set to the bare sign. It uses `attrs={"class": "radiolist
  inline"}` and `LabelWithId`, after `ColourRadios`. `CategoryAdmin.fields` becomes
  `["name", "order", "colour", "sign"]`, with `sign` in `radio_fields`. `get_object` also
  resets an unknown sign to "". The list gets `sign_column` (header «Sign») after the name:
  the bare sign and its label in one `<span class="nowrap">`, or the empty value display
  when there is none. `list_editable` stays `["order"]`. signs.css reaches the admin through
  `Media` on `SignRadios`, `CategoryBoxes` and `CategoryAdmin`. It does not go into the inline
  `<style>` of `admin/base_site.html`: a test counts one `.dot{…}` rule there.
- **2027 — print (replaces 2006).** The programme, the poster, the year page, the emails, the
  link card and the share picture show no categories, so this round changes none of them.
- **2028 — the migration.** `signups/migrations/0017_category_sign.py`, depending on
  `0016_session_question_signup_answer`, with the choices list, as `0012_category_colour.py`
  carries one. `makemigrations --check` must stay clean.
- **2029 — the demo.** Toddlers get `pram`, School children `book`, Whole family `star`.
  `_category()` in `signups/demo.py` gains a `sign` argument in its `defaults`, so a club's
  own category of that name keeps its own sign, as it keeps its colour.
- **2030 — the sign works without its CSS.** The outer `<svg class="sign">` carries the paint
  as attributes, as the other icons do: `fill="none" stroke="currentColor" stroke-width="2"
  stroke-linecap="round" stroke-linejoin="round"`, which `<use>` passes to the symbol. It also
  carries `width="1em" height="1em"`, plus `aria-hidden="true" focusable="false"`. The symbols
  have no paint of their own. A sign that shows up where signs.css was not linked is still a
  small line drawing, never a 300×150 black shape. The sprite's cap stays at 4,000 bytes,
  and a test checks it holds the twelve ids and nothing else.

## 4. Sources

- An icon next to a text label is recognised faster and with fewer errors, and a tooltip should
  not be used to define an icon (dubbot.com, "Icons vs text labels").
- A chip's leading icon is `aria-hidden`, to avoid double reading (ux4g.gov.in, chip).
- A decorative icon repeats nearby text (lucide.dev, accessibility).
- Family programme materials: put icons next to text, never icons alone (eequ.org guide).
