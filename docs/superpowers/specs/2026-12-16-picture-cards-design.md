# Round 25: picture cards on the home page — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

The home page is one narrow column of session rows with a small square
picture at the side. That is right for finding a date, and it is what most
clubs want. But a club with good pictures (a forest day, a lantern walk, a
toddler gym) shows them as 112 px thumbnails, and on a laptop two thirds of
the screen stay empty. Clubs that care about their look ask for "bigger
pictures, like event sites".

Research:
- Lists suit scanning and comparing (dates, times, places); cards suit
  visual, exploratory browsing and grouping
  ([Nielsen Norman Group: Card View vs. List View](https://www.nngroup.com/videos/card-view-vs-list-view/);
  [Webdesigner Depot: Cards vs. lists, how they impact UX](https://www.webdesignerdepot.com/2017/01/cards-vs-lists-how-they-impact-ux/)).
  So the list stays the default and cards are the club's choice.
- Grid auto-placement must not take items out of source order (no `dense`
  packing), so keyboard and screen reader order match what is seen
  ([MDN: Grid layout and accessibility](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_Grid_Layout/CSS_Grid_Layout_and_Accessibility)).
  Moving a decorative picture visually above a card's title does not change
  its meaning
  ([WebAIM: Flexbox and the screen reader experience](https://webaim.org/blog/flexbox-and-the-screen-reader-experience/)).

## 2. What families see

With **Picture cards** chosen, each coming session is a card with its
picture large on top, the date tile overlapping the picture's lower left
corner, and title, time, place and chips below. On a phone the cards stack
in one column; on wider screens two, at most three, sit side by side under
the same month headings. A session without a picture gets a quiet panel in
the club's tone instead, with the header pattern if the club chose one, so
the grid stays even.

## 3. Rulings

- **Ruling 239 — the choice.** `Appearance.layout`: **List** (default, as
  today) or **Picture cards**. On the Appearance page after Pattern, with
  help text: "Picture cards show each session's picture large, in up to
  three columns on wide screens. Best when most sessions have a picture."
  Part of the look (`LOOK`), so earlier looks keep it and the first-steps
  look step counts it. The live preview follows it.
- **Ruling 240 — the grid.** Only the home page's session lists change. A
  card grid with `repeat(auto-fill, minmax(min(100%, 17rem), 1fr))`, no
  dense packing, the same DOM order as the list. Month headings span the
  grid. The home page's content area widens in this layout (about 64rem
  wide at most) so two or three cards fit; the welcome card, the
  "Always up to date" card and headings keep a readable line length. The
  header band's inner width follows the page's content width so the club
  name lines up with the content below.
- **Ruling 241 — the picture.** The picture fills the card's top at one
  fixed ratio (3:2) with `object-fit: cover` and the saved focus. It uses the
  small rendition (640 px) with the large one in `srcset` and `sizes` that
  match the grid, lazy loaded except the first row. Its view transition to
  the session page stays.
- **Ruling 242 — without a picture.** The same 3:2 area as a calm panel:
  the accent blended lightly into the card background (both schemes), with
  the header pattern's tile when the club chose one. Decorative only
  (`aria-hidden`).
- **Ruling 243 — the date tile.** It sits over the lower left of the
  picture area, half on the picture and half on the card, with a ring in
  the card's background colour so it reads on any picture.
- **Ruling 244 — everything else stays.** The session page, emails,
  posters, share pictures, link cards, the programme and the calendar feed
  are unchanged. Dark mode, every corner style, both header styles and the
  pattern work in both layouts. Category labels (round 24) sit in the card
  text as in the list.
- **Ruling 245 — cost.** No new queries: the list already loads the picture
  facts. No new image sizes.

## 4. Translations (German)

| English | German |
|---|---|
| Layout of the home page | Darstellung der Startseite |
| List | Liste |
| Picture cards | Bildkarten |
| help text | Bildkarten zeigen das Bild jedes Anlasses gross, auf breiten Bildschirmen in bis zu drei Spalten. Am besten, wenn die meisten Anlässe ein Bild haben. |
| List / Picture cards (earlier look labels) | Als Liste / Als Bildkarten |

## 5. Tests (high level)

- Model default, choices, migration; part of `LOOK`; earlier looks keep and
  label it; the first-steps look step counts it.
- Home page: the list markup unchanged by default; with cards, the grid
  class, pictures with srcset/sizes and focus, panels for sessions without a
  picture (aria-hidden), month headings, the same order of sessions.
- The preview follows an unsaved layout and ignores an invalid one.
- Session page, emails and poster unchanged.
- Browser (controller): screenshots at 375, 900 and 1440 px, light and dark,
  both header styles, with and without pictures and pattern; axe.

## 6. Out of scope

A layout per month or per category; a family-side switch between list and
cards; a featured (larger) first card; masonry layouts.

## 7. Merge order

Built after round 24 (categories) is on the working branch: both edit
`home.html` and `upcoming_sessions`.

## 8. Builder check (binding over §1–§6)

8.1 **Migration, model, look.** `theming/migrations/0009_layout.py` (0008 is the pattern help text, Ruling 262) on
`("theming", "0008_alter_appearance_pattern")`, adding `appearance.layout` and
`earlierlook.layout` (like 0007). `Appearance.Layout`: `LIST = "list"`
("List"), `CARDS = "cards"` ("Picture cards"); field label "Layout of the
home page", `max_length=10`, default list, after `pattern`. `EarlierLook.layout`
without choices, default list. `LOOK = (…, "pattern", "layout",
"dark_mode")`; `AppearanceForm.Meta.fields` the same order. The first-steps
look step counts it without code changes. `makemigrations --check` clean.

8.2 **Theme, preview, editor.** `Theme.layout: str = "list"`, taken from
`Appearance.Layout.values` only (it ends up in class names). `_CHOICES` gains
`layout`; `_DIFFERENCES` gains `layout` with `pgettext_lazy("earlier look",
…)` "List" / "Picture cards". The earlier-look button gets `data-layout`;
the ready-made styles carry none, so they leave the layout alone. The JS:
`const looks = [...names, "pattern", "layout", "dark_mode"]`. The preview
iframes are narrow, so they show one column of cards; with no coming
sessions the change is not visible there (the help text need not say so).

8.3 **Width.** Header, main and footer already share one inner width through
`--col: 34rem`. The cards stylesheet sets `body:has(.session-cards) { --col:
64rem }`, which widens all three on a home page with a card grid only (no
template change; browsers without `:has()` keep one narrow column; a fourth
column would need about 70.6rem, so at most three). `.welcome` and
`.subscribe` keep `max-width: 34rem`. Each month keeps its own `<ul>` under
its heading. Ruling 240's last sentence is already true.

8.4 **Picture.** `crop_to_ratio` keeps the upload's ratio (between 3:1 and
1:3); the 3:2 box is a CSS crop (`object-fit: cover`, the saved vertical
focus). `upcoming_sessions` adds the large width and URL in the same query
(`pic_large_w=F("picture__width")`, `pic_large_url` in the loop). `srcset`
lists small and large with their real widths, and only when large is wider.
`sizes` (binding): `(min-width: 55rem) min(20.75rem, calc((100vw - 4rem) /
3)), (min-width: 37rem) calc((100vw - 3rem) / 2), calc(100vw - 2rem)`. The
first three cards of the first month load eagerly (no `loading`), the rest
`loading="lazy" decoding="async"`; no `fetchpriority` (the cover has it).
The `<img>` keeps `class="session-thumb"` (dark-mode dimming, print, pins)
and its view-transition name and class; the cards stylesheet overrides size
and ratio with a two-class selector.

8.5 **Panel, tile, pattern.** The panel is `<span class="session-panel"
aria-hidden="true"></span>` in the picture's place: `background: var(--bg);
background: color-mix(in srgb, var(--accent-edge) 12%, var(--card))`. The
pattern tile on it (shape only, not `--pattern`, which is the band's tone)
is `color-mix(in srgb, var(--accent-edge) 28%, transparent)`, via
`session-cards-pattern-<kind>` on the list, `--tile`/`--size` per kind
(24×24, 48×32, 48×48, the same SVG files), one `@supports` mask rule on
`.session-panel::before`; none in forced colours; in print the panel is
hidden and the grid becomes a block. The header pattern rules are not
refactored. The date tile shares grid cell 1/1 with the picture
(`align-self: end; justify-self: start; translateY(50%)`,
`position: relative; z-index: 1`, an outer ring of `--card` added to its
existing inset ring); the text row gets the room it needs below. The card
is a grid with `overflow: hidden` and no padding; reading order unchanged.

8.6 **Stylesheet.** `site.css` is not touched. The block lives in a new
`signups/static/signups/cards.css` (about 2 KB, capped at 3000 bytes by a
test), linked from `home.html` in `{% block scripts %}` only when
`theme.layout == "cards"`, after `site.css`. List clubs load nothing more.

8.7 **Existing tests to update.** The `LOOK` pin and look dicts
(`test_pattern_band.py`, `test_earlier_looks.py` `BASE`); the form helpers
in `test_appearance_admin.py`, `test_cover_admin.py`,
`test_dark_mode_choice.py`, `test_fonts_everywhere.py`,
`test_header_style.py` (`"layout": "list"`); the `looks` string and field
order pins in `test_appearance_admin.py` and `test_dark_mode_editor.py`; a
`{"layout": "cards"}` case in `test_first_steps.py`. The list markup stays
byte-identical (`<ul class="session-list" role="list">`); cards add classes
to that line only.

8.8 **Tests** (`tests/test_picture_cards.py`):
`test_layout_field_defaults_to_list_and_offers_two_choices`,
`test_migration_only_adds_the_two_fields`,
`test_models_need_no_further_migration`,
`test_layout_is_part_of_the_look_after_pattern`,
`test_earlier_look_keeps_and_labels_layout`,
`test_first_steps_look_step_counts_layout`,
`test_list_markup_unchanged_by_default`,
`test_cards_class_and_pattern_class`,
`test_card_picture_has_srcset_sizes_focus_and_transition_names`,
`test_srcset_omitted_when_large_is_not_larger`,
`test_first_three_cards_are_eager_and_the_rest_lazy`,
`test_session_without_picture_gets_an_aria_hidden_panel`,
`test_sessions_keep_order_and_month_headings`,
`test_no_extra_queries_in_cards_layout`,
`test_cards_stylesheet_linked_only_for_cards`,
`test_preview_follows_unsaved_layout_and_ignores_invalid_one`,
`test_editor_shows_layout_select_after_pattern_with_help`,
`test_script_sends_layout_and_presets_leave_it`,
`test_session_page_emails_and_poster_unchanged_with_cards`,
`test_cards_css_stays_within_budget`,
`test_cards_css_widens_only_with_a_grid`,
`test_panel_tile_sizes_match_the_svg_files`,
`test_panel_pattern_is_drawn_only_where_masks_work`,
`test_no_dense_packing`. German: `tests/test_german_round25.py`
(controller).

8.9 **Where the edits go.** `home.html`: a `{% block scripts %}` after the
cover block, the `<ul class="session-list" …>` line, and the final picture
line becomes an `{% if cards %}…{% elif %}…` branch (round 24's row and
labels sit elsewhere). `views.py`: the two annotations and one loop line in
`upcoming_sessions`. Create the migration, `cards.css`, the tests. Change
the theming files named above, `views.py`, `home.html`, the tests in 8.7.

8.10 **Corrections.** Ruling 241: "a CSS crop to 3:2" and "the first three
cards of the first month". Ruling 242: the tile shape only, coloured from
the accent edge. Known and accepted: a very wide picture is enlarged more
than its slot suggests; a portrait picture loads the large file.

## 9. Final review and what it settles

The final review (browser at 320–1440 px, axe, print, forced colours, full suite) found
no correctness bug. Its findings are settled here.

- **Ruling 323 — shorter cards on phones (amends 241).** In one column
  (`max-width: 36.99rem`) a picture is cropped to 2:1 and a panel without a picture to
  4:1. At 390 px the first session's name then shows without scrolling under a welcome
  text, and a session without a picture no longer spends a screen's third on a tint. In
  two and three columns the 3:2 crop stays, so the rows stay even. Event sites use wide
  pictures for the same reason.
- **Ruling 324 — a long word breaks.** `.session-text > * { min-width: 0; }` in
  `site.css`, for the list and the cards: a 60-letter German compound breaks inside the
  card instead of being cut off (cards) or pushing the page sideways (list).
- **Ruling 325 — forced colours.** In the cards the date tile gets
  `outline: 2px solid CanvasText`, because forced colours drop its rings.
- **Ruling 326 — chips stay neat when they wrap.** Every chip's radius becomes `1.1em`
  instead of `999px`: one line still looks like a pill; two lines look like a rounded
  box, not a lozenge.
- **Ruling 327 — the welcome and calendar cards line up.** From 55rem (three columns), in
  the cards layout, they are as wide as two columns and their gap:
  `max-width: calc((200% - 1rem) / 3)`.
- **Ruling 328 — German labels of an earlier look.** "Startseite als Liste" and
  "Startseite mit Bildkarten", so the row says what the choice is about.
