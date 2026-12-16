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
