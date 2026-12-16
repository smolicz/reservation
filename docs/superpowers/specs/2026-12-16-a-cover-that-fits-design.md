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
