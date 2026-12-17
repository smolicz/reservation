# Round 58: a cover that fits (design spec)

Date: 2026-12-16. Status: decided without questions; every choice is a numbered Ruling.

## 1. Why

Today a cover picture is always one band across the page, `clamp(8rem, 30vw, 20rem)`
high, with the welcome card lifted 3rem onto its lower edge. That suits a wide landscape
photo. It does not suit a portrait of the club's hut, or a club that wants its photo to
be the first thing a family sees. Site builders give the same picture several *layouts*:
a full-width image with the text on it, a taller "full-height" hero, and a split with the
picture on one side and the text on the other (Isomer, Kajabi, Oxford's Fresco pattern
book, UNC's half-image block). PhotoBiz warns that a filling layout crops the picture on
some screens and keeps a "No Crop" layout for when the whole picture must show; Pixel
Union lets the person set the focal point, as `cover_focus` already does here.

Round 58 adds one choice in the *Cover picture* section: **how the picture sits**.

Sources:
[Isomer: editing your home page](https://intercom.help/isomer/en/articles/10390602-editing-your-home-page),
[Kajabi: add a hero section](https://help.kajabi.com/en/articles/17174816-add-a-hero-section-to-a-page),
[Oxford Fresco pattern book: banner](https://frescopatternbook.site.ox.ac.uk/banner),
[UNC web guide: image blocks](https://www.med.unc.edu/webguide/cells/single-cell-blocks/image-blocks),
[PhotoBiz: banner blocks](https://support.photobiz.com/blog-post/how-to-use-banner-blocks),
[Pixel Union: image focal point](https://support.pixelunion.net/hc/en-us/articles/4461509607571).

## 2. Rulings

- **1401 – The field.** `Appearance.cover_style`, a `CharField(max_length=8)` with
  choices `band` "Band across the page" (today's, the default), `tall` "Large picture",
  `beside` "Beside the welcome text". Migration `theming/0023`. Shown in the *Cover
  picture* section right after `cover_focus`, as radio buttons like the other choices
  there (check how `cover_focus` renders and match it).
- **1402 – Not part of the look.** Like `cover_focus` and `month_overview`, the field
  belongs to the club's content, not to `LOOK`: styles, planned looks, earlier looks and
  the look code neither carry nor change it, so the code's format (`look1/` with 13
  parts) stays. A planned look leaves it as saved.
- **1403 – Band.** Exactly today's page: no change in markup or CSS. Every existing page
  hash and test stays.
- **1404 – Large picture.** The picture is `clamp(14rem, 60vw, 34rem)` high, and never
  more than `70svh`, so the first session's heading is still in view on a phone held
  upright. The welcome card rests *inside* the picture's lower edge (the card overlaps the
  picture by its whole height plus 1rem from the bottom, keeping the card's own
  background), so no text is ever written straight onto the photo and the contrast is the
  card's as today. With no welcome card (no text and no logo) the picture is shown alone
  at the same height.
- **1405 – Beside the welcome text.** From 48rem wide, the welcome card and the picture
  share one card-width row: the picture on the inline-end side, `aspect-ratio: 4 / 3`,
  `object-fit: cover`, the focus point kept; the card's text vertically centred. Below
  48rem it falls back to the band (1403), so a phone never gets a thin column of photo.
  With no welcome card it falls back to the band at every width.
- **1406 – One picture element.** The `<img>` keeps its `srcset`, `width`/`height`,
  `alt=""`, `fetchpriority="high"`, `decoding="async"` and `object-position` in every
  style; `sizes` says what the picture really takes: `100vw` for band and large, `(min-width:
  48rem) 50vw, 100vw` beside. It stays decorative (`alt=""`): the welcome text, not the
  photo, carries the meaning.
- **1407 – Its own CSS file.** `site.css` is at 20190 of its 20200 bytes. The new rules go
  in `signups/static/signups/cover.css` (at most 1500 bytes, a test pins it), linked in
  `home.html`'s `scripts` block only when there is a cover and the style is not band, as
  `cards.css` and `month.css` are.
- **1408 – Dark and print.** The dark-mode dimming (`filter: brightness(.85)`) applies to
  the picture in every style (the same `.cover img` selector must match). Print hides the
  picture in every style and leaves the welcome card in the flow, as today.
- **1409 – The preview.** The editor's home preview takes `cover_style` from the form like
  `cover_focus` (`theming/admin.py` preview params, and `previewUrl` in
  `appearance-admin.js`). That script is at 15564 of 15600 bytes and a test pins its hash:
  this round raises the cap to 15800 and re-pins the hash, by this ruling. The email
  preview does not change.
- **1410 – Motion.** No new motion. The view transition between pages is unchanged.
- **1411 – Only the home page.** The session page and the other pages have no cover
  today; that stays.
- **1412 – No cover, no choice.** Without a cover the field is not shown (the section is
  not shown, as today), and a stored style does nothing.

## 3. Words

| English | German |
|---|---|
| How the picture sits | Darstellung des Titelbilds |
| Band across the page | Band über die ganze Breite |
| Large picture | Grosses Bild |
| Beside the welcome text | Neben dem Begrüssungstext |
| help: "On a phone, “Beside the welcome text” shows the band." | «Auf dem Handy zeigt «Neben dem Begrüssungstext» das Band.» |

## 4. Tests

Model and migration; the form field in the cover section (only with a cover); the
look code, styles and plans untouched; the three home page markups and `sizes`; cover.css
linked only for tall and beside and its cap; the band page byte-identical to today
(existing hashes); the preview param; the raised cap and new hash; German; a browser check
at 390, 768 and 1280, light and dark, for all three styles, with axe and no sideways
scroll, and the first session heading in view at 390×844 for tall.

## 5. Builder check (Rulings 1421–1438)

A read-only check of this draft against the code found the following; each is settled
here and overrides §2 and §3 where they differ.

- **1421 – A select, saved like the focus (replaces 1401's radio buttons).** `cover_focus`
  is a declared form `ChoiceField` with a select, `required=False`, where empty means
  "unchanged" (`_cover_focus_before`, `_apply_cover`), and not in `Meta.fields`.
  `cover_style` copies that exactly: `Appearance.CoverStyle(TextChoices)` and a model
  `CharField(max_length=8, choices=…, default="band")`; on the form a declared
  `ChoiceField(choices=Appearance.CoverStyle.choices, required=False)`, its "before" kept in
  `__init__`, and `_apply_cover` sets `appearance.cover_style = data.get("cover_style") or
  before`. Not in `Meta.fields`, not in `OPTIONAL_FIELDS`. A select also keeps the editor
  script's per-element listeners working.
- **1422 – Shown like the focus (replaces 1412).** Editors see `cover_upload, cover_focus`
  even with no cover yet; `cover_style` goes right after `cover_focus`, in the same lists.
  Viewers see only the cover previews, as today. With no cover, a stored style does
  nothing. `tests/test_editor_sections.py` pins the section lists: re-pin them, naming this
  ruling.
- **1423 – The theme carries it.** `Cover` (theme.py) gets a `style: str = "band"` field
  after `focus` (with the default, so the positional call in admin.py keeps working);
  `theme_from` sets it. It also decides the *effective* style once (1430).
- **1424 – The preview.** In admin.py: the preview `Appearance(...)` gets
  `cover_style=saved.cover_style`; after the `cover_focus` param, `if
  params.get("cover_style") in Appearance.CoverStyle.values: preview.cover_style = …`; and
  the first-preview dict gets `"cover_style": obj.cover_style`. In `appearance-admin.js`,
  three additions only: `const style = form.elements.cover_style;` near the other field
  lookups; `params.set("cover_style", style.value);` after `cover_focus`'s; and `style`
  listened to for `change` → `reloadPreviews`, like the focus. Do not touch the
  destructuring line or the `[focus, remove, alone]` loop (`tests/test_logo_alone.py` pins
  them as strings). A missing `style` (a viewer) must not break the script: guard it.
- **1425 – The script's cap and hash, everywhere (makes 1409 exact).** The cap rises from
  15600 to 15800 and the length and hash are re-pinned in every test that pins them:
  caps in `test_month_overview.py`, `test_card_style.py`, `test_dark_mode_editor.py`,
  `test_earlier_looks.py`, `test_logo_alone.py`, `test_text_size.py`,
  `test_two_colour_styles.py`; length and hash in `test_card_style.py`, `test_motion.py`,
  `test_own_styles.py`; hash in `test_editor_sections.py` (grep `15600`, `15564` and
  `SCRIPT_SHA256` to find them all). Each re-pin names this ruling.
- **1426 – Large: a fixed pull (replaces 1404's "whole height").** CSS cannot know the
  card's height, and the card lives in `<main>` while the cover is before it. So the
  markup stays: `<div class="cover cover-tall">` in the cover block, `clamp(14rem, 60vw,
  34rem)` high with `max-height: 70vh; max-height: 70svh` (the first for browsers without
  `svh`), and `.cover-tall + main .welcome-over-cover` pulled up by a fixed 5rem instead of
  3rem. The card keeps its own background, so the contrast is the card's as today.
- **1427 – Beside: the picture moves into the card (replaces 1405's "band below
  48rem").** The cover block emits nothing; the welcome section becomes `<section class="card
  welcome welcome-beside">` holding the logo and text as today plus `<div class="cover
  cover-beside"><img …></div>`. From 48rem the card is a two-column grid, the picture on the
  inline-end side with `aspect-ratio: 4 / 3`; below 48rem the picture sits on top of the
  card's content, full card width, `aspect-ratio: 16 / 9`, as the card's header picture —
  not the page-wide band. The help sentence says so.
- **1428 – The class `cover` stays on every wrapper**, so the dark-mode dimming
  (`.cover img`), the print rule (`.cover { display: none }`) and the editor script's
  `.cover img` source swap keep working in every style.
- **1429 – Band stays byte-identical.** The template emits exactly today's
  `<div class="cover">` and `sizes="100vw"` for band (two tests pin those strings); the new
  classes appear only for tall and beside. `site.css` is not touched (a test pins its hash).
- **1430 – The effective style, decided once.** In `theme_from`: beside with no welcome
  card (no welcome text, and not a logo with a cover — the condition `home.html` uses)
  becomes band. Tall with no card is the tall picture alone. The template reads only the
  effective style.
- **1431 – cover.css loads last and only on screen.** Linked last in `home.html`'s
  `scripts` block (after `cards.css`, whose `.welcome { max-width: 34rem }` beside must
  override with its own width), only when there is a cover and the effective style is not
  band. Every rule in it is inside `@media screen`, so print keeps site.css's rules. At
  most 1500 bytes, pinned by a test.
- **1432 – `sizes` for beside.** `(min-width: 48rem) 50vw, 100vw` overstates; the card is
  at most the column wide. Use `(min-width: 48rem) min(50vw, 24rem), min(100vw, 40rem)`,
  or what the built widths really are — the builder measures and records it.
- **1433 – Preview width.** The editor's home preview frame is narrower than 48rem on most
  screens, so beside shows its stacked form there. Accepted; the help sentence says how
  it looks on a phone.
- **1434 – Not in LOOK.** A test pins that `cover_style` is not in `LOOK`, and that the
  look code, a saved style and a planned look leave it as it is.
- **1435 – German (replaces §3's help).** «Darstellung des Titelbilds»; «Band über die
  ganze Breite»; «Grosses Bild»; «Neben dem Begrüssungstext»; help: «Auf dem Handy steht
  das Bild bei ‹Neben dem Begrüssungstext› über dem Text.» (single guillemets inside a
  sentence, never nested «»). English help: "On a phone, “Beside the welcome text” puts the
  picture above the text."
- **1436 – The notice band.** For band and tall the order stays header, notice, cover,
  main. For beside the picture is inside main by definition.
- **1437 – The heading test at 390.** 60vw at 390 is 234 px, so 70svh binds only in
  landscape; the browser check also checks a 844×390 landscape phone for tall.
- **1438 – The cards layout.** With picture cards, cards.css widens `.welcome`; beside
  must look right in both layouts, and the browser check covers both.

## 6. What was built (Rulings 1440a–1440i)

- **Where it is:**
  - `Appearance.CoverStyle` and `Appearance.cover_style` (migration `theming` 0023), right
    after `cover_focus` in the model. Not in `LOOK`, `Meta.fields` or `OPTIONAL_FIELDS`.
  - `AppearanceForm.cover_style`, declared and saved like the focus (`_cover_style_before`,
    `_apply_cover`); in the editor's *Cover picture* section right after the focus.
  - `Cover.style` (default `"band"`) after `focus`; `theme.cover_style_of()` decides the
    effective style once and `theme_from` stores it.
  - `signups/templates/signups/home.html` and the new partial
    `signups/templates/signups/_cover_picture.html`.
  - `signups/static/signups/cover.css`: 1205 of 1500 bytes. `site.css` is unchanged.
  - `theming/admin.py`: the preview's parameter, the first previews, and the new file's
    placeholder cover.
  - `appearance-admin.js`: 15743 of 15800 bytes, the three lines of Ruling 1424.
  - README (the cover picture's paragraph) and `docs/test-tour.md` (a new step 12; the
    later steps move up by one).
- **Tests:** `tests/test_cover_style.py`, 74 tests. Re-pinned by Ruling 1422: the
  section lists and the field order in `test_editor_sections.py`, the rows after the focus
  in `test_reach_the_club.py`. Re-pinned by Ruling 1425: the cap in
  `test_month_overview.py`, `test_card_style.py`, `test_dark_mode_editor.py`,
  `test_earlier_looks.py`, `test_logo_alone.py`, `test_text_size.py`,
  `test_two_colour_styles.py` and `test_theming.py` (not in the ruling's list; the grep
  found it); the length and SHA-256 in `test_card_style.py`, `test_motion.py` and
  `test_own_styles.py`; the SHA-256 in `test_editor_sections.py`.
- **The browser check** (Chromium, a check server with the demo, a 1600 × 900 and a
  900 × 1200 JPEG):
  - 84 page views: band, tall and beside in both layouts with the landscape cover; tall
    and beside with the portrait one; beside and band with a logo; beside and band with
    larger text; each at 390 × 844, 768 × 1024 and 1280 × 900, light and dark. In all
    84: nothing scrolls sideways, axe (WCAG 2.1 A/AA and best practice) finds nothing,
    the welcome text has the band's contrast on an opaque card (15.95 light, 13.50 dark),
    the picture is dimmed to `brightness(.85)` in dark and only there, and print emulation
    shows no cover and keeps the card.
  - Tall at 390 × 844: the picture is 234 px high and the heading «Kommende Anlässe» ends
    at 475 px. At 844 × 390 the picture is 273 px, exactly 70 % of the height (Ruling
    1437).
  - Beside: at 767 px the picture is above the text, at 768 px beside it (Ruling 1427).
  - In the editor, choosing each style in the select reloads both home previews with it
    (cover.css linked for tall and beside); the email preview is not sent it. A cover file
    chosen but not saved shows in the beside card. The preview frame is 515 px wide, so
    beside shows its stacked form there (Ruling 1433).
- **Ruling 1440a — the sample flag.** A new style does not clear `cover_is_sample`, as a
  new focus does. The style is how any cover sits, not a choice about this picture: `demo
  --remove` still removes a sample cover, and the style stays for the next one.
- **Ruling 1440b — one picture element.** `_cover_picture.html` draws the `<img>` for
  both places; the caller passes `sizes`. It ends without a newline, like
  `_session_row.html`, so the band's page stays byte for byte (a test renders round 57's
  cover block, sheets and welcome card from the same context and compares).
- **Ruling 1440c — beside's width.** From 48rem the beside card takes the whole column
  (`max-width: none`, over cards.css): 34rem in the list layout, as before, and the 64rem
  column with picture cards. Below 48rem cards.css's 34rem stays.
- **Ruling 1440d — beside's shape.** The picture runs to the card's edges, as a picture
  card's does: negative margins of the card's 1.25rem padding and `overflow: hidden`,
  which rounds its corners with the card's. Below 48rem it is the card's first line at
  16 / 9, and the logo and the text share the next line when they fit (a longer text goes
  under the logo). From 48rem the grid is `1fr auto auto 1fr / 1fr 1fr`: the logo above
  the text, both centred, and the picture fills the inline-end half from top to bottom,
  taller than 4 / 3 when the text is.
- **Ruling 1440e — a new file in the preview.** The placeholder cover for a file chosen
  but not saved gets `cover_style_of()` of the preview's appearance, so it sits as the
  form says, as a saved cover would.
- **Ruling 1440f — `sizes` for beside, measured (Ruling 1432).** Below 48rem the picture
  is the card's width, 356 px at 390. From 48rem it is 261 px in the list layout and 357
  px (768) to 501 px (1280) with picture cards. So `sizes` follows the layout: list
  `(min-width: 48rem) 16.5rem, min(100vw - 2rem, 34rem)`, cards `(min-width: 48rem)
  min(50vw - 1.5rem, 31.5rem), min(100vw - 2rem, 34rem)`. A screen with two pixels per
  point now takes the 640 px file for the list's 261 px picture; the spec's suggestion
  would have sent the 1600 px one.
- **Ruling 1440g — no row gaps.** The first build left site.css's `.welcome { gap: 1rem }`
  as the grid's row gap: three gaps around the empty rows made the card 48 px taller and
  the text sit low, and the picture, stretched only in height, took its width from 4 / 3
  and ran 67 px past the card's end. `gap: 0 1.25rem` and `place-self: stretch` fix both;
  a test pins them.
- **Ruling 1440h — left as they are.** The editor's two cover frames («On wide screens»,
  «On phones») keep showing the band's crops, and the upload's help keeps «It is shown
  across the top of the home page»: changing it would change a translated text outside
  this round's words. The live home previews show the chosen style.
- **Ruling 1440i — "the first session's heading".** Read as the sessions' heading, «Kommende
  Anlässe», which is in view at 390 × 844 in every style. The demo's first session is in
  the spotlight, whose title is below its own picture: at 859 px with the band and 933 px
  with the large picture, below the fold in both.

## 7. The German (Ruling 1441)

- **1441 – The words of Ruling 1435, as written.** «Darstellung des Titelbilds», «Band über
  die ganze Breite», «Grosses Bild», «Neben dem Begrüssungstext», and the help «Auf dem
  Handy steht das Bild bei ‹Neben dem Begrüssungstext› über dem Text.»: the style's name
  inside the sentence takes the inner Swiss quotes, as a quotation inside a quotation
  would. `tests/test_german_round58.py` was red on the catalogue before and is green.

## 8. Code review (Rulings 1442–1447)

A code review of the round's diffs measured the three styles in Chromium at 390, 768 and
1280 with a 16:9 cover and welcome texts up to the limit of 1000 characters.

- **1442 – Beside is never stretched (amends 1440d and 1440g).** From 48rem, a long
  welcome text made the card tall, and the picture stretched with it. At 1000 characters it
  was 261 × 1015 px, showing 14% of the photo's width, scaled up 2.8 times from the 640 px
  file. The preview frame is 515 px wide, so the editor never showed it. Now
  `place-self: start stretch` keeps the picture its column wide and 4 / 3 high, at the top
  of the card, bled to its top and end edges. With a short text the card is as high as the
  picture, as before. A longer text runs on beside it and below its level. The row gaps of
  1440g stay at 0.
  - Amended by Ruling 2070 (round 73): the picture now fills the card's height, from 4 / 3 of
    its width at least to 4 / 5 at most; past that it keeps its height at the top, as here.
- **1443 – `sizes` is the width the picture is drawn at (amends 1440f).** A photo cropped
  by its height is drawn wider than its box. `sizes` now assumes the common 16:9 photo.
  - **Beside from 48rem.** The 4 / 3 box draws a 16:9 photo at 4/3 of the box's width:
    - list: `22rem` (4/3 of 16.5rem);
    - picture cards: `min(66.7vw - 2rem, 42rem)`.

    Below 48rem the box is 16 / 9, so the width is unchanged.
  - **Large picture.** On a phone it is cropped by its 14rem minimum height. The value
    `max(100vw, min(107vw, 60.5rem), 25rem)` covers that minimum (25rem), the 60vw middle
    (107vw) and the 34rem maximum (60.5rem), and never less than the screen.
  - **The band.** It is never cropped wider than the screen, so it keeps `100vw`, and its
    page stays byte for byte as before.

  A portrait photo would be drawn wider still. The browser then takes the next file up at
  most, which is accepted.
- **1444 – Picture cards on an empty home page: accepted.** The cards value assumes the
  64rem column. That column only applies with session cards or a wide spotlight, so with
  neither, a two-pixel screen may load the 1600 px file for a 261 px picture. This happens
  only on a club's empty page and is left as it is.
- **1445 – Larger text and `sizes`: accepted.** `rem` in `sizes` is the browser's initial
  16px, not the page's 18px with larger text. The browser picks at most one file up, which
  is left as it is.
- **1446 – The focus point is up and down only (amends 1405's wording).** The focus
  setting chooses which part stays visible when the picture is cropped top and bottom. Where
  a landscape photo is cropped at the sides (beside, and the large picture on a phone), it
  stays centred sideways.
- **1447 – The upload's help (replaces 1440h's second half).** It now says «It is shown on
  the home page.», in German «Das Bild erscheint auf der Startseite.». The rest of the help
  is unchanged. `tests/test_german_round58.py` was red on the catalogue before and is
  green.
