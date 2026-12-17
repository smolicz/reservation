# A welcome that speaks up (round 71)

## 1. Why

The welcome text is the club's first words to a family, and today it is set like any other
paragraph: 16 px, the text font, inside its card. Next to a cover picture («Beside the
welcome text», round 58) a two-line welcome leaves a box of white beside a 380 px picture
(seen at 1,280 px in this round's critique), and on «Large picture» the card that rests on
the photo reads as a caption rather than a greeting.

Design writing for 2026 agrees on one move for a page's opening: large type. Figma's trend
guide names large headlines as the way brands make a first impression; Wix pairs a very large
headline with small body text, the big words anchoring the page; Lovable keeps the effect to
the opening and key messages, never the body. A family club does not need moving letters,
but a greeting set large, in the club's heading font, is the same idea at its calmest.

This round lets the organiser show the welcome text's **first line as a headline**: large, in
the font for headings, with the lines after it in the usual size below. It is a choice, off by
default, so every club's page stays as it is until someone picks it.

## 2. Rulings

- **2701 — the choice.** A new field `Appearance.welcome_style`, `max_length=8`, choices
  `WelcomeStyle.PLAIN = "plain"` («Plain text») and `WelcomeStyle.HEADLINE = "headline"`
  («First line as a headline»), each with a translator comment; default `plain`. Label
  «Style of the welcome text». Help text: «With “First line as a headline”, the first line of
  the welcome text is shown large, in the font for headings; the lines after it follow in the
  usual size. A short first line works best.» Migration `theming/0028_welcome_style`.
- **2702 — not part of the look.** Like how the cover sits (Ruling 1402) and its colours
  (Ruling 1802), it depends on the text, so it is not a LOOK field: the shuffle, the look
  code, own styles, ready-made styles, seasons and earlier looks do not carry it.
- **2703 — the split.** The first line is the text up to the first line break, stripped; the
  rest is everything after it, stripped. A welcome with no line break is all first line. A
  first line that is empty (the text starts with a blank line) means the headline is skipped
  and the text shows as plain. A `Theme` property gives both parts, so the template does no
  string work.
- **2704 — the markup.** With «headline» and a welcome text, the card's `<p>` becomes
  `<div class="welcome-words"><p class="welcome-lead">first line</p><p>rest with line
  breaks</p></div>` (the second `<p>` only when there is a rest). The first line is a `<p>`,
  not a heading: the page's outline stays «Upcoming sessions» first. With «plain», the
  markup is byte for byte today's.
- **2705 — the size.** In a new stylesheet `signups/static/signups/welcome.css` (at most
  700 bytes), linked on the home page only when the headline shows: `.welcome-lead` in
  `var(--heading-font, var(--font))`, weight 700, `font-size: clamp(1.4rem, 1rem + 1.8vw,
  2rem)` (never larger than the page's `h1` at the same width), `line-height: 1.2`,
  `text-wrap: balance`, `letter-spacing: -.01em`; the rest `margin-top: .5rem`. A first line
  longer than 90 characters gets `welcome-lead long` and a calmer size, `clamp(1.15rem,
  1rem + .6vw, 1.35rem)`: a whole paragraph set at 2rem shouts. «Larger text» (round 30)
  scales it with everything else, through rem.
- **2706 — the three cover styles and none.** The words sit where the paragraph sat: in the
  plain card, in the card on the band, on the large picture, and beside the picture, where
  `.welcome-words` takes the paragraph's grid place (`.welcome-beside > p` today). The logo
  in the card keeps its place. Nothing about the cover changes.
- **2707 — dark, forced colours, print.** Colours come from the palette as now (the text
  colour), so dark and «Always dark» need nothing. In forced colours nothing special. On
  paper the first line prints at 14 pt.
- **2708 — the editor.** The field sits under «Welcome text» in its section. The previews
  show the choice live: the preview address carries `welcome_style` as it carries
  `cover_style` (one more name in `appearance-admin.js`'s list of non-look fields; its pinned
  size and SHA move). The «point at the preview» mark on the welcome card (round 65) leads to
  the welcome text as today.
- **2709 — the phone preview link** (round 54): see 2726 (nothing changes).
- **2710 — where else.** Only the home page. Emails, the printable programme, the poster and
  the share picture do not show the welcome text, or show it as today.
- **2711 — German.** See 2733. The main session writes it.
- **2712 — the test tour and README.** Step 12 (the welcome and cover) gains one sentence;
  the README's appearance list gains the choice.

## 2b. Builder check (Rulings 2721–2733, folded in; they win over §2 where they differ)

- **2721 — markup and CSS.** Keep the plain branch byte for byte on its one line of
  `home.html` (line 16): `{% if theme.welcome_text %}{% if <headline> %}…{% else %}<p>{{
  theme.welcome_text|linebreaksbr }}</p>{% endif %}{% endif %}`, no new newline or space.
  `.welcome-beside > p{grid-area:3 / 1}` does not match a `div`, so `welcome.css` carries the
  beside grid's rule. `.welcome p{margin:0}` is (0,1,1), so the rest's margin is
  `.welcome .welcome-lead + p` (0,2,1). `welcome.css` (cap **800** bytes, a test):
  ```
  /* The welcome text's first line as a headline (round 71). */
  .welcome-words { min-width: 0; }
  .welcome-lead { font-family: var(--heading-font, var(--font)); font-weight: 700; font-size: clamp(1.4rem, 1rem + 1.8vw, 2rem); line-height: 1.2; letter-spacing: -.01em; text-wrap: balance; overflow-wrap: break-word; }
  .welcome-lead.long { font-size: clamp(1.15rem, 1rem + .6vw, 1.35rem); line-height: 1.3; }
  .welcome .welcome-lead + p { margin-top: .5rem; }
  @media screen and (min-width: 48rem) { .welcome-beside > .welcome-words { grid-area: 3 / 1; } }
  @media print { .welcome-lead { font-size: 14pt; } .welcome-lead.long { font-size: 12pt; } }
  ```
- **2722 — the link.** In `home.html`'s scripts block (line 7), **before** the tint link (a test
  asserts the block ends with it, after cover.css): `{% if <headline shows> %}<link
  rel="stylesheet" href="{% static 'signups/welcome.css' %}">{% endif %}`.
- **2723 — Theme.** `welcome_style_of(appearance)` (a known value, else `"plain"`) beside
  `cover_style_of`/`cover_tint_of` (`theme.py:368-385`); `Theme.welcome_style: str = "plain"`,
  filled next to `welcome_text=` in `theme_from`. A property `welcome_words` returns
  `(lead, rest, long)` with `long = len(lead) > 90`, or `None` unless the style is headline
  and there is a first line; line ends normalised so `\r\n` splits too. The empty-first-line
  case (2703) cannot come from the form, which strips the text; it stays as a defensive branch.
  The template uses `theme.welcome_words` for both the markup and the link.
- **2724 — the form.** Not in `Meta.fields`: a declared `forms.ChoiceField(required=False)`
  like the cover's (`forms.py:122-135`), its `initial` in `__init__`, and saved where the
  cover's fields are (`_apply_cover`): empty means unchanged, so existing admin POST tests that
  omit it keep passing. The form's field order matches the fieldsets
  (`test_editor_sections.py:150`).
- **2725 — the editor preview.** `preview_appearance` copies `welcome_style=saved.welcome_style`
  (beside `cover_tint` at `admin.py:361`); `_CHOICES` gains `"welcome_style":
  Appearance.WelcomeStyle.values` (a bad value is ignored and the saved one stays); the first
  preview address's `text` dict (`admin.py:766-769`) carries it. `appearance-admin.js:103`'s
  list becomes `["cover_style", "cover_tint", "welcome_style"]` (its comment may name Ruling
  2702); new size and SHA in `test_card_style.py`, `test_editor_sections.py`, `test_motion.py`,
  `test_own_styles.py`, `test_header_edge.py`, and the `COVERS` string with its counts in
  `test_cover_tint.py`; the 16800 caps stay.
- **2726 — the phone preview link** carries only the look code and its end
  (`look_preview.py:87`), and `preview_theme` keeps every other saved field, so it shows the
  saved welcome style already. Nothing changes.
- **2727 — the section.** «Your club» becomes `[…, "welcome_text", "welcome_style"]`; the four
  «Your club» lists in `test_editor_sections.py` and its field-name order list move.
- **2728 — migration** `theming/0028_welcome_style`, choices and help text spelled as in the
  model.
- **2729 — not a look**, by not being in `LOOK`: a test that `"welcome_style" not in LOOK` and
  that neither `look-mix.js` nor `look-code.js` names it.
- **2730 — print.** The welcome card prints today (only the cover is hidden); the print rules
  in `welcome.css` are enough. Short lead 14 pt, long 12 pt.
- **2731 — sizes.** The lead stays below the `h1` at every width (320: 22.4 vs 25.6 px; 768:
  29.8 vs 33.6; 1,280: 32.0 vs 33.6). Kept.
- **2732 — plain pages byte for byte**, so the pinned page hashes (`test_dates_on_one_card`,
  `test_card_style` PAGES_BEFORE, `test_motion` PAGES_NONE) do not move.
- **2733 — German** follows the site's words: «Welcome text» is «Begrüssungstext», so the
  label is «Darstellung des Begrüssungstexts»; «Schlichter Text»; «Erste Zeile als
  Überschrift»; the help text with «gross» and «Schrift für Überschriften».

## 3. Out of scope

Moving or animated type, a separate headline field, a headline on other pages, changing the
club name's size in the header.

## 4. Testing

- Model and migration; default plain; the choices and labels.
- The split (no break, a break, a leading blank line, Windows line ends, a long first line).
- Home page: plain byte for byte; headline markup in each cover style and without a cover;
  welcome.css linked only with the headline; the long class.
- Preview: `welcome_style` in the preview address changes the preview; the saved value is used
  without it; a bad value falls back to the saved one.
- `appearance-admin.js` re-pinned; a node or browser check that the list sends the field.
- Browser: 390 and 1,280, light and dark, each cover style and none, a short and a long first
  line; axe on the home page; no sideways scroll; the beside layout's box at 1,280 measured
  (text block height vs picture height).

## 5. Sources

- [Figma: web design trends](https://www.figma.com/resource-library/web-design-trends/) — large headlines for a first impression.
- [Wix: web design trends](https://www.wix.com/blog/amp/2020/12/web-design-trends) — a very large headline over small body text.
- [Lovable: website design trends 2026](https://lovable.dev/es/guides/website-design-trends-2026) — big type for the opening and key messages, not the body.
- [IONOS: web design trends](https://www.ionos.com/digitalguide/websites/web-design/webdesign-trends/) — oversized words opening home pages.

## 6. What was built (Rulings 2750a–2750i)

**Files.** `theming/models.py` (`Appearance.WelcomeStyle`, `welcome_style`);
`theming/migrations/0028_welcome_style.py` (new, one `AddField` after `0027_background_paper`);
`theming/theme.py` (`welcome_style_of`, `Theme.welcome_style`, `Theme.welcome_words`, `theme_from`);
`signups/templates/signups/home.html` (the welcome's line and the scripts block's link);
`signups/static/signups/welcome.css` (new, 792 bytes); `theming/forms.py` (the declared field, its
initial, `_apply_cover`); `theming/admin.py` (`_CHOICES`, `preview_appearance`, «Your club», the
previews' `text`); `theming/static/theming/appearance-admin.js` (one name in the list of fields
that are not looks; 16,770 bytes); `README.md` and `docs/test-tour.md` (step 12);
`tests/test_welcome_headline.py` (new, 119 tests). Re-pinned: the script's size and SHA in
`test_card_style.py`, `test_editor_sections.py`, `test_header_edge.py`, `test_motion.py` and
`test_own_styles.py`; its line in `test_cover_tint.py` (`COVERS`) and `test_cover_style.py`;
«Your club» and the field-name order in `test_editor_sections.py`; the row order in
`test_club_notice.py` (2750h). site.css, look-mix.js, look-code.js, the emails, the pictures, the
poster, the programme and `locale/` are unchanged; the pinned page hashes (`test_dates_on_one_card`,
`test_card_style` PAGES_BEFORE, `test_motion` PAGES_NONE) hold.

**Tests** (`tests/test_welcome_headline.py`). The field, its choices, label, help and place; the
migration; no missing migration; not in `LOOK`, no stored look has it, neither look script names
it. `welcome_style_of` with stored values this version does not know; the split (no break, `\n`,
`\r\n`, a lone `\r`, several breaks and a blank line kept in the rest, both parts stripped, 90 and
91 characters, counted once stripped); no first line, no text, plain or unknown: none; a plan and
a previewed look keep the saved style. The home page: plain (and an unknown value) byte for byte
against today's template less this round's additions, in eight states and both layouts; a
headline without a first line likewise; the headline in no cover, band, large picture and beside,
with and without a logo, the rest of the page as plain's; one line, no second paragraph; the long
class at 91; HTML escaped in both parts; no heading in the card, «Upcoming sessions» first; the
sheet after cover.css and before tint.css; other pages, the page description. welcome.css: within
800 bytes, every rule and its context, beside and print; the lead below the `h1` at six widths.
The editor: the declared select, saving each value, a post without it or empty keeps it, an
unknown value refused, no earlier look, no style or code carries it; its row after the welcome
text; a viewer sees it read only. The previews: `_CHOICES`, `preview_appearance`, the home preview
in light and dark and in the three cover styles, the saved value without the parameter, a bad one
falls back; the first addresses carry the saved or typed value, the email's none; the phone link
shows the saved style; the script's line.

- **2750a — the field's place.** In the model after `cover_tint`, with the other choices of how
  the home page shows the club's content (round 39 pins `welcome_text`, `contact_email` and
  `links` as neighbours). `Theme.welcome_style` is the dataclass's last field (it has a default);
  `welcome_style_of` follows `cover_tint_of`. The form declares the field after `remove_cover`;
  the admin's form follows the fieldsets, so its order is «Your club»'s.
- **2750b — the script's line.** `const covers = ["cover_style", "cover_tint",
  "welcome_style"]…; // not looks (Rulings 1402, 1802, 2702)`: 16,770 bytes, SHA-256
  `9c9a31491c522565733a10dd4000422ad3e6070f7265a2c28daeb7ab79e4649d`, within this branch's 16,800.
  A commit in between shortened the comment to `// not looks` to keep a merge with Ruling 2365
  (commit 7573038, three more lines, 16,796 bytes) under 16,800; that ruling raises the caps to
  17,000, so the next commit put the rulings back. Merged with that script the file is 16,819
  bytes, SHA-256 `a29fec012b90adc5ee3c8c9fcac2532d1f0374f7efd813d031d0d4228d9727b0`; both sides
  re-pin the same test lines, so the merge takes Ruling 2365's caps and these two values.
- **2750c — a viewer sees the style.** The four «Your club» lists of Ruling 2727 include the
  viewer's: the model field shows read only, by its label («Plain text», «First line as a
  headline»). `test_editor_sections.py`'s `FORM_ONLY` leaves it out: it is declared only so that
  a post without it keeps the stored style.
- **2750d — beside the picture, the column decides.** At 2rem the lead broke into three lines,
  hyphenated («Willkommen / beim Fami- / lienverein!»), in the beside grid's 241 px column (the
  list layout's card is 544 px at every width from 48rem), and the card grew to 271 px where the
  plain one is 200. In that grid the words are now a container (`container-type: inline-size`) and
  the lead `clamp(1.4rem, 11cqi, 2rem)`, about sixteen letters a line; a long lead
  `clamp(1.15rem, 7.5cqi, 1.35rem)` under `.welcome-beside .long` (0,2,0, last). The cards
  layout's 481 px column keeps 2rem. A browser without container units keeps the general size.
  Measured at 1,280: list, lead plus two lines: 26.5 px, two lines, text block 177 px beside a
  196 px picture, card 219 px (plain 200); lead plus one line: 124 px, card 198 px; long lead:
  18.4 px, five lines, card 275 px (324 before). Cards: 32 px, two lines, text block 137 px beside
  a 376 px picture, card 378 px. Print and the phone layout are unchanged by it.
- **2750e — long words as in the body.** `.welcome-lead` drops `overflow-wrap: break-word`: the
  property inherits and site.css's `body` sets it, with `hyphens: auto`. That keeps welcome.css at
  792 bytes, within 800, with 2750d's rules.
- **2750f — one wording.** The form field's label and help text are the model field's, so each
  string has one msgid and one note for translators (in `models.py`). The template takes the
  words once, `{% with words=theme.welcome_words %}`; the link asks `theme.welcome_words` itself.
- **2750g — looked at and kept.** At 320 px with a logo in the card the words have 158 px: the
  lead runs to four lines («Willkommen / beim / Familien- / verein!»), as the plain paragraph
  shares that column; nothing scrolls sideways. A first line over 90 characters reads as a bold
  paragraph (18.4 px at 320 and 390, 21.6 px at 1,280, 12 pt printed); beside the picture it runs
  on past it, as round 58 lets long texts (Ruling 1442). Hyphenation is the browser's for the
  page's language (in one long lead «Famili- / enverein»), as in every paragraph.
- **2750h — the notice's row test.** `test_club_notice.py` pinned the three rows after the welcome
  text; it now pins `welcome_style` first, then the notice's two and the club colour.
- **2750i — line ends.** `welcome_words` turns `\r\n` and a lone `\r` into `\n` before it splits,
  so the rest's breaks are `\n` (`linebreaksbr` would have read either).

**Browser check** (own server on port 8672, Chromium, deviceScaleFactor 1, the sample cover,
German page, screenshots in the scratchpad's `r71shots/`). At 320, 390 and 1,280 px, light and
dark, no cover, band, large picture and beside, a short first line («Willkommen beim
Familienverein!») and a 104-character one, each with a rest of two lines; with a logo in the card
(beside at 390 and 1,280, band and no cover at 320, 390 and 1,280); «Larger text» with Classic
headings at 390 and 1,280.

| width | short lead | long lead | `h1` | rest | lines (short / long) |
|---|---|---|---|---|---|
| 320 | 22.4 px | 18.4 px | 25.6 px | 17 px | 2 / 5 |
| 390 | 23.0 px | 18.4 px | 25.6 px | 17 px | 2 / 4 |
| 1,280 | 32.0 px | 21.6 px | 33.6 px | 17 px | 2 / 3 |
| 1,280 beside (list) | 26.5 px | 18.4 px | 33.6 px | 17 px | 2 / 5 |
| 390, «Larger text» | 25.2 px | — | 28.8 px | 19.1 px | 2 / — |
| 1,280, «Larger text» | 36.0 px | — | 37.8 px | 19.1 px | 2 / — |

The lead is in the font for headings (Literata with Classic headings, as the `h1`), weight 700;
the rest starts 8 px below it. No page scrolls sideways (68 pages). axe finds nothing in 50 runs
(390 and 1,280, light and dark, with and without a logo, the plain baseline's eight included),
nor in the editor. Printed (print media): 14 pt for a short lead, 12 pt for a long one, the cover hidden. In
the editor (1,500 px window) choosing «First line as a headline» reloads both previews with
`welcome_style=headline` (the light preview's lead 25.8 px in its narrow frame's phone layout,
welcome.css linked); choosing «Plain text» takes it away; after a reload the select still shows the saved
«Plain text».

**Suite.** The whole suite in the round's worktree at commit 77738f0: 8,707 passed in 866.63 s
(`DEBUG=1 python -m pytest tests/ -q -p no:cacheprovider`).

## 7. German (Ruling 2760)

Written by the main session after Ruling 2733, test first (`tests/test_german_round71.py`, seen
failing): the choice «Darstellung des Begrüssungstexts», its values «Schlichter Text» and «Erste
Zeile als Überschrift», and the help «Mit «Erste Zeile als Überschrift» erscheint die erste Zeile
des Begrüssungstexts gross, in der Schrift für Überschriften; die weiteren Zeilen folgen in der
üblichen Grösse. Eine kurze erste Zeile wirkt am besten.» Swiss «ss» throughout; «Schrift für
Überschriften» is the heading-font field's own name. The catalogue has 860 messages, none fuzzy.

## 8. The review (Rulings 2761–2763)

- **2761 — two lines beside the picture in every font.** With «Classic» (Literata) beside the
  picture in the list layout, `11cqi` (26.4 px in a 240 px column) still split «Willkommen /
  beim Fami- / lienverein!» over three lines (card 252 px), because «Willkommen beim» is 246 px in
  Literata; 2750d had been measured in the standard font. Now `clamp(1.4rem, 10cqi, 2rem)`: the
  reviewer measured 24 px and two unbroken lines in all five fonts.
- **2762 — the translator's note reaches the catalogue.** The help text's string now starts on
  the `_(` line, so `makemessages` attaches «help for that choice; the quoted words are the
  choice's name» (2750f). The msgid is unchanged; no migration.
- **2763 — accepted.** Two test assertions repeat or approximate others (the `SavedStyle` check,
  sizes from numbers in the test); the browser measurements cover the beside and larger-text
  sizes. Nothing else was found: plain output byte for byte for sixteen texts, escaping, the
  fallbacks, the form without the field, and round 72's migration on top.
