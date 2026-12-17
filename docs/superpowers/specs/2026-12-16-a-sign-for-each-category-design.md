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
  - Amended by Ruling 2068 (round 73): a colour's dot brings the link too (`any_sign` is now
    `any_mark`), so it is pages with neither a sign nor a colour that get no new bytes.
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

## 5. What was built (Rulings 2050a–2050q)

**Files.** `signups/models.py` (`SIGN_CHOICES`, `SIGN_KEYS`, `Category.sign`,
`Category.sign_key`); `signups/migrations/0017_category_sign.py`;
`signups/static/signups/signs.svg` (new, 1,899 of its 4,000 bytes);
`signups/static/signups/signs.css` (new, 1,048 of its 1,400 bytes);
`signups/templatetags/categories.py` (`ink_on`, `sign_svg`, `category_badge`;
`category_dot` gives the badge); `signups/categories.py` (`any_sign`); `signups/views.py`
(`has_signs` for the home and session pages); `home.html` and `session_detail.html` (the
link); `theming/admin.py` (`has_signs` for the editor's home preview); `signups/admin.py`
(`SignRadios`, `CategoryBoxes`, `CategoryAdmin`); `signups/demo.py`; `README.md`;
`docs/test-tour.md`; `tests/test_category_signs.py` (new). Re-pinned: three round 35 tests in
`tests/test_category_colours.py` (the field list, the list's columns, the examples' row, whose
colours now fill discs) and one in `tests/test_family_question_words.py`, which looked for the
word "pram" from an example answer and now finds `#sign-pram`; it looks for "a pram for".

**New English strings.** `sign` (the field's name: «Sign:», the list's «Sign»);
`No sign`; with msgctxt `category sign`: `Ball`, `Brush`, `Music`, `Leaf`, `Book`, `Pram`,
`Water`, `Cooking`, `Science`, `Games`, `Tent`, `Star`.

- **2050a — the drawings.** Twelve symbols, drawn by hand on the 24×24 grid with paths and
  circles only, every named point within 2–22: a ball (a circle and two seams bowing
  inwards); an artist's brush (handle, a ferrule band and a comma-shaped tip); two notes on
  one beam, their heads small circles that the stroke closes, so they read as solid; a leaf
  whose stalk runs on into it as the midrib; an open book with curved pages; a pram (a closed
  hood, a bowl body, a hooked handle, two wheels); two gentle waves; a pot with side handles
  and two wavy lines of steam; a flask with a liquid line; a jigsaw piece (knobs at the top
  and right, a hollow on the left); a tent with crossed poles and a door; a five-pointed
  star. Looked at in Chromium at 16, 24 and 48 px and in all seven discs. Redrawn after that
  look: the brush many times (it read as a pen, a feather or a spoon at 16 px until the tip
  became a full comma and the ferrule a band); the jigsaw piece (with two small knobs it read
  as a mug in a 14 px disc; bigger knobs and the hollow made it a puzzle piece); the pot (now
  closed, with side handles and taller steam); the waves (half-circle waves were too busy at
  16 px); the tent (crossed poles and a door added); the notes (solid-looking heads); the
  pram (moved one unit left to keep within the padding). Each symbol is on a line of its own
  in the file; no comments.
- **2050b — the labels' context.** The twelve labels carry msgctxt `category sign`, so
  «Water» or «Games» can mean something else elsewhere; a Translators comment says what
  they are. «No sign» and «sign» have none, as the colours' words have none.
- **2050c — no template swap.** `category_dot` keeps its name and gives the badge when there
  is a sign (Ruling 2022), so `_category_row.html` and `_category_labels.html` needed no
  change (Ruling 2023 is met without touching them). One place builds the markup.
- **2050d — the class names.** The disc is `<i class="sign-disc">`, not `badge`: the admin
  already has `gl-badge`. The sign is `<svg class="sign">`.
- **2050e — on the line of the name.** The disc is an `inline-block` with the sign inside as a
  block (`margin: .1875em`), so its baseline is its bottom edge; `vertical-align: -.25em` puts
  its centre .375em above the baseline, where the dot's centre is. The bare sign
  (`vertical-align: -.1875em`) has the same centre. An `inline-grid` disc was tried first:
  its baseline is the drawing's bottom, and it sat 3.7 px low in the labels.
- **2050f — forced colours.** The disc is `box-sizing: content-box`, so the 1px ring goes
  outside and the sign stays centred (22 px instead of 20). The sign in a disc is
  `CanvasText`; a bare sign keeps `currentColor`, the colour of its name (`LinkText` in the
  chips), so a sign never differs from its own name.
- **2050g — no ring outside forced colours.** The dot has a ring in the text's colour, as a
  yellow dot alone would vanish on white; the disc carries a sign at 4.5:1 or more (Ruling
  2021), so its shape shows on every page colour. signs.css sets no colour of its own.
- **2050h — which categories count.** Home: the row's categories (a chosen one keeps the
  others in the row) and the labels of the listed sessions; not the spotlight's, which
  shows no categories, and not the month overview's dots. Session page: its own and those
  of «More sessions», worked out in one line after the context. Round 63's date chips («More
  dates» on the home page, «Other dates» on a session's page) show no categories, so they
  bring no sign; a gathered card shows its first date's labels, which the home's line
  counts.
- **2050i — the editor's preview.** `home_preview_context` passes `has_signs` too (one line in
  `theming/admin.py`): the preview shows the labels of the real first three sessions, and
  without the CSS a disc would be a coloured box. The session preview's sample session has no
  categories.
- **2050j — the link's place.** home.html: last in the `scripts` block, after cover.css. On
  the session page the link has a line of its own between answer.css and the scripts, inside
  its own `{% if %}`, so a page without signs keeps every byte and the change is whole lines.
- **2050k — spacing.** `margin-inline-end: .3em` after a sign or disc that sits directly in a
  `.category-label`, an admin `label` or the list's `.nowrap`; the chips keep their gap, so
  no double space there.
- **2050l — the admin grid.** `#id_sign` is a grid with `flex: 1` (as a flex item it otherwise
  shrinks to its content: one column of thirteen) and `minmax(10rem, 1fr)` columns: 10rem is
  the admin label's own minimum of 160px, so the columns line up with the colours'. Grid items
  are centred, so «No sign» sits level with the drawings; each label is an `inline-flex` row:
  radio, 24 px sign, name.
- **2050m — one choice field for both.** `CategoryAdmin.radio_widgets` maps `colour` to
  `ColourRadios` and `sign` to `SignRadios`; `formfield_for_choice_field` gives both the
  radio_fields class and `LabelWithId`.
- **2050n — saving.** An unknown stored sign shows as «No sign» (`get_object`), a posted
  unknown key is refused like an unknown colour, and a post without a sign (a form from before
  this round) saves «No sign».
- **2050o — the ink function.** `ink_on` refuses anything that is not a value of COLOUR_HEX,
  even the same colour in small letters.
- **2050p — the sprite test.** It checks the twelve ids in order and nothing else, the
  viewBox, no paint, class, style or transform on any shape, only paths and circles, every
  named point within the 2–22 padding, and the cap with `<=`.
- **2050q — the browser numbers** (Chromium, port 8632, one admin login):
  - Members' pages, home (list and picture cards, all and one category chosen) and two session
    pages, at 390 and 1280 px, light, dark and forced colours: nothing
    scrolls sideways (0 px); every badge is on one line with the start of its name, its
    centre within 0.41 px of the name's (with «Larger text» within 0.45 px); 4.8–5.7 px
    between a badge and its name. Sizes at 16 px text (chips): disc 20×20 with a 14×14 sign,
    bare sign 18×18; at 17 px (labels) disc 21.25 with a 14.88 sign, bare sign 19.13; with
    «Larger text» the chips' disc 22.5 and the labels' 23.91. In forced colours the disc is
    22×22 with its 1 px ring; ring and sign are CanvasText, a bare sign in a chip LinkText.
    Every drawing loads through the external `<use>` (its box is not empty). A long name
    («Camping weekend») may wrap inside its label, with the sign on the first line.
    axe: no violation on any of these pages, with or without signs.
  - Admin: the category page's signs at 24×24 in 4 columns × 4 rows at 1280 and 2 × 7 at 390,
    no overflow; the list's signs 14.6 px (13 px text); the session form's boxes disc 16.25,
    bare sign 14.6 at 1280. axe: nothing on the category page; the list's 14 order boxes without a
    label and one empty table header on the session form are the same without signs.
  - The contact sheet of the twelve, light and dark, plain at 16/24/48 px and in each colour's
    disc at 16 and 24 px text, was looked at at deviceScaleFactor 2.

## 4. Sources

- An icon next to a text label is recognised faster and with fewer errors, and a tooltip should
  not be used to define an icon (dubbot.com, "Icons vs text labels").
- A chip's leading icon is `aria-hidden`, to avoid double reading (ux4g.gov.in, chip).
- A decorative icon repeats nearby text (lucide.dev, accessibility).
- Family programme materials: put icons next to text, never icons alone (eequ.org guide).

## 6. The German (Ruling 2060)

- **Ruling 2060 — the words in German, as 2010 planned.** The field reads «Bildzeichen», its
  first choice «Kein Bildzeichen». The twelve names are «Ball», «Pinsel», «Musik», «Blatt»,
  «Buch», «Kinderwagen», «Wasser», «Kochen», «Forschen», «Spiele», «Zelt» and «Stern»: what
  an organiser would use the sign for, where that is clearer than the object, as in English.
  `tests/test_german_round64.py` pins the form, the list's column and the model, and was red
  before the catalogue had them.

## 7. Code review (Rulings 2061–2066)

The review of this round found five things. Each ruling below says what was found and what was
done; where they differ from §2, §3 or §5, they win.

- **2061 — signs print.** Found: browsers drop backgrounds when they print, so the blue
  category's white sign printed white on white. Chromium's PDF of a session in all seven
  colours (`printBackground: false`) showed six signs and a gap where the blue one was. Done:
  signs.css ends with `@media print{.sign-disc{background:none!important;color:inherit!important}}`;
  the `!important` beats the inline style that `category_badge` writes. Every sign prints bare,
  in its name's colour, as Ruling 2006 meant. In the same PDF afterwards all seven show; with print
  media emulated, each disc's background is transparent and its colour is the label's.
  signs.css: 1,228 of its 1,400 bytes. Test: `test_a_printed_sign_is_bare_in_the_text_colour`.
- **2062 — signs.css only when a sign is drawn.** Found: a card or row draws its first three
  labels, then «+N», but `has_signs` on the session page and in the editor's home preview
  counted every category of each row. A sign behind the «+1» linked signs.css although no sign
  was drawn. Done: `CARD_LABELS = 3` and `drawn_labels(categories, card)` in
  `signups/categories.py` give the labels a session draws. The labels' template takes them
  through two filters, `drawn` and `left_over` (the count behind «+N»). The views use the same
  function, with `card=True` for rows. Tests, with the review's case (Aaa, Bbb red, Ccc order
  0, Zzz order 9 with the puzzle; «Four» has all four, «Plain» only Ccc):
  - Plain's page shows Four under «More sessions» as «Aaa · Bbb · Ccc · +1» and links no
    signs.css. So does the editor's home preview.
  - The home page's row still shows Zzz's puzzle, and the page still links the sheet.
  - With `CARD_LABELS` patched to 4, the cards and the link both follow it.
  Checked in Chromium on a copy of the check database with only Zzz's sign: Plain's page had no
  link and no sign, nor had the preview; the home page had both.
- **2063 — the query test can see a query per row.** Found: `test_signs_cost_no_query`
  compared a club with signs against the same club without, so a query per row cost both runs
  alike and cancelled out. Done: the test also counts the same pages, with the editor's home
  preview as a fourth, while `any_sign` and `drawn_labels` are stubbed to a constant in
  `signups.views` and `theming.admin`. The real runs must cost as much. With the review's plugin
  (`r64break`, which gives `any_sign` a query per group; run with its folder on `PYTHONPATH` and
  `-p r64break`), the test fails at [7, 5, 9, 7] queries against [2, 2, 5, 4]. Without the
  plugin it passes.
- **2064 — two drawings, clearer at 1×.** Found: at 1× in a 14 px disc the brush read as a pen
  or a syringe, and the tent's door and crossed poles merged. Done: new drawings, which replace
  2050a's brush and tent; the other ten are unchanged.
  - The brush: a handle from the top right, an open ferrule band, and a bristle bulb wider than
    both that tapers to a point at the bottom left. Two bristle lines and a centre line fill the
    bulb.
  - The tent: a triangle on a ground line with a door 5 units wide, and no poles.

  Tried and left on the contact sheets:
  - bulbs drawn only in outline: a spoon, a racket or a guitar at 1×;
  - an upright flat brush: a bottle;
  - a diagonal flat brush: a broom or a comb;
  - a tent with a gap in its base and no ground line: the letter A.

  The contact sheet shows all twelve, bare and in the seven discs, light and dark, before and
  after, at 1× and 2×; both new drawings read at 1×. The sprite is 1,936 of its 4,000 bytes.
  Test: `test_the_tent_is_a_triangle_without_crossed_poles` (the apex is the tent's top).
- **2065 — the admin sign grid's gap.** Found: in the sign grid the drawing was 7.8 px from its
  word, the label's `gap` and the sign's own `margin-inline-end` added together; a colour dot
  is 3.9 px from its word. Done: `#id_sign .sign` sets `margin:0`, so the grid's `gap: .3em`
  (the dot's margin) alone spaces them. Measured: 3.89 px at 1280 (colours 3.89) and 4.8 px at
  390 (colours 4.8). Test: `test_the_admin_grid_spaces_a_sign_as_a_colour_dot`.
- **2066 — what was decided on the way.**
  - **2066a — one count, in one place.** `CARD_LABELS` and `drawn_labels` live in
    `signups/categories.py`, next to `in_shown_order`. The filters call `drawn_labels` at render
    time and never copy the number, so a change to the constant moves the cards and the link
    together.
  - **2066b — `card` defaults to False.** The labels' template sets it in its own `with`
    (`card=card|default:False`). In Django a filter argument that does not exist raises
    `VariableDoesNotExist`, and the facts' include passes no `card`. The markup of every page
    is unchanged: `test_card_style`'s and `test_motion`'s whole-page hashes stay green.
  - **2066c — the home page counts the same way.** It takes `drawn_labels` for its listed
    sessions too, so there is one rule everywhere. Its link does not change: from two
    categories in use, its row holds every one of them; below two, a session has at most one
    label.
  - **2066d — print in the text's colour.** A printed sign takes its name's colour
    (`inherit`), not black. The names print in that colour, and on a black-and-white printer
    both come out dark. The forced-colours block is untouched.
  - **2066e — the query test keeps both comparisons.** With and without signs: a query in the
    badges' markup would show. Against the stubs: a query in the views' sign work would show.
    The stubs are set inside `monkeypatch.context()`, so they never undo a patch made
    elsewhere.
  - **2066f — solid by stroke.** The brush's bristles look solid because the strokes fill
    them, as the notes' heads do (2050a). No shape has paint of its own (Ruling 2030), and
    2050p's sprite test is unchanged. No test pinned the sprite's bytes or hash. The drawings
    were judged by eye on the contact sheet; the one thing a test can check is that no pole
    rises above the tent's apex.
  - **2066g — the grid keeps its gap.** In the admin grid the sign drops its margin, and the
    label keeps its gap. So the space from radio to sign stays as before (7.89 px; the colour
    row has 7.66).
  - **2066h — axe and the width.** On the session pages, the home page and the category form,
    at 390 and 1280 px, axe found nothing and nothing scrolls sideways. On the category list,
    axe again reports the 14 order boxes without a label, as 2050q recorded.

## 8. A dot at a line's end (Ruling 2067)

- **2067 — no dot before a sign.** Seen in round 71's critique at 390 px: in a card's category
  line, «☆ Ganze Familie ·» wrapped with its dot and «⚠ Draussen» began the next line. A label
  with a sign is one inline block and site.css draws the «·» inside the label before, so the
  dot always travelled with the word before the break. `signs.css` now drops the dot from a
  label whose next label has a sign (the sign separates them) and puts a `.55em` space in its
  place: `.categories .category-label:has(+* .sign)`, (0,3,1) against site.css's (0,2,1).
  Between two labels without a sign the dot stays. The dot was decoration (`content: "·" /
  ""`), so screen readers hear the same list. Measured: at 1,280 the gap is 14 px; at 390 the
  line breaks after «Ganze Familie» with nothing after it. `signs.css` is 1,399 bytes of its
  1,400. Colour dots (round 35) wrap the same way; they live in the pinned site.css and stay
  as they are (deferred).
  - Ruling 2068 (round 73) does the same before a colour's dot, in signs.css:
    `:has(+* :is(.sign,.dot))`.
