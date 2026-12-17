# A font of your own — design

Date: 2026-12-17. Rulings 5001–5012; builder check 5021… (§3); main session 5040…; built 5060a… (§4).

## 1. Why

Every club that has a logo has a lettering it is known by. The editor offers four bundled
families plus the device's own letters, for the text and, since round 28, for the headings
(«Font for headings»), and round 88 gave the headings a style (Standard, Large, Capitals). What
it cannot do is the one thing website builders all offer: upload the club's own font (Wix,
HubSpot's theme settings and Webflow all take an uploaded font file for headings and text). The
research behind rounds 89–94 named brand typography as the clearest sign of a site of one's own.

This round lets the organiser upload one font file and use it **for the headings only**. The
text stays one of the bundled, tested families: a display font chosen for a logo is rarely a good
text face at 17 px on a phone, and the text must keep every German letter, every weight and its
measured contrast.

## 2. Rulings

- **5001 — the upload.** In the editor's Letters section, under «Font for headings», a file field
  «Your own font» («Eigene Schrift») takes one file: WOFF2, WOFF, TTF or OTF, at most 400 KB. Help
  text: «For the headings only. Upload only a font whose licence allows its use on a website.»
  A clear checkbox removes it, as the logo's does.
- **5002 — checked on the server.** The file is accepted only if Pillow's FreeType reads it
  (`ImageFont.truetype` on the bytes), its first four bytes are one of `wOF2`, `wOFF`,
  `\x00\x01\x00\x00`, `OTTO` or `true`, and it draws every character of
  «AaBbÄäÖöÜüÉéÈèÀàÇç«»–—’0123456789?!&» with a glyph of its own (the missing-glyph probe of
  theming/fonts.py). Otherwise a field error names what is wrong in plain words: not a font file,
  too big, or «It has no letters for: ä ö ü» (the missing ones, at most ten).
- **5003 — the choice.** «Font for headings» gains «Your own font» («Eigene Schrift»), offered
  only when a file is stored. Uploading a file also selects it (the organiser can choose another
  heading font afterwards and keep the file). Removing the file while it is chosen falls back to
  «Same as the text».
- **5004 — stored like the logo.** `Appearance.heading_font_file` (BinaryField, not editable),
  `heading_font_type` (the format), `heading_font_name` (the family name FreeType reports, for
  the editor and the sheet only). Served at `/brand/heading-font` with the right content type
  (`font/woff2`, `font/woff`, `font/ttf`, `font/otf`), `X-Content-Type-Options: nosniff`, the
  same versioned, long-cached URL pattern as the logo, `require_safe`, 404 without a file.
- **5005 — on the pages.** One `@font-face` with the family name «Club headings», `font-weight:
  100 900` (so a single static file is used as drawn and never thickened by the browser),
  `font-display: swap`, no `unicode-range`. The heading stack is `"Club headings", <the text
  font's stack>` so a missing letter falls back to the text font. The file is preloaded only on
  the pages that show a heading in it (all members' pages do). Pages of a club without its own
  font are byte for byte the same.
- **5006 — what it covers.** Exactly what «Font for headings» covers today, with round 88's style
  on top. The share picture and the home-screen icon letters, which the server draws with the
  heading font, draw with the club's file. Emails keep their fonts (mail programs do not load
  web fonts reliably).
- **5007 — looks.** Saved styles, earlier looks and plans store «own» like any heading font; a
  look that says «own» when no file is stored shows «Same as the text». Look codes carry no file:
  a code from a club with its own font reads as «Same as the text» elsewhere (the code stays
  look4/; the receiving editor says «This look used its club's own font for the headings.»).
  «Try a new look» and ready-made styles never pick «own».
- **5008 — the editor.** The previews follow as for any heading font once the file is saved. The
  field shows the stored font's name and a sample «Spielgruppe Sonnenberg — Ä Ö Ü» in it.
- **5009 — the look on one sheet** names it: «Your own font: <name>», with a download link of the
  file as uploaded, as the logo has.
- **5010 — tips.** The look check (round 78) adds a tip when the own font is chosen and its
  letters are much wider or narrower than the text font's (measured by FreeType at the same
  size), because long session names then wrap oddly.
- **5011 — German.** «Eigene Schrift»; help «Nur für Überschriften. Laden Sie nur eine Schrift
  hoch, deren Lizenz die Verwendung auf einer Website erlaubt.»; errors in plain Swiss German.
- **5012 — tests.** Each format accepted (use the bundled WOFF2 files and a TTF made from one of
  them if the toolchain allows; otherwise a TTF fixture checked in under tests/fixtures with its
  OFL licence), each rejection, the served response's headers, byte-for-byte pages without the
  file, the fallback when the file is removed, the look code, axe and no overflow in Chromium with
  a wide display font at 320 px.

## 3. Builder check (Rulings 5021–5039) and what the main session decided

The read-only builder check binds over §2 where they differ; the main session's rulings bind over both.


Checked against the read-only checkout /tmp/claude-0/s/869182837240/scratchpad/wt/integ. HEAD is
4b0846f, which adds one spec document on top of c60871a and changes no code. Rounds 91–94 are
specified (r91–r94-spec-final.md) but not built yet. Where this round touches their work, these rulings
follow their final specs. Measured with Pillow 13.0.0 / FreeType 2.14.3 (with Brotli) and
Chromium 158.0.8127.88. The probe scripts are in /tmp/claude-0/s/869182837240/scratchpad/r95-check/m/
and the test pages in /tmp/claude-0/s/869182837240/scratchpad/r95-check/web/. These rulings are
binding over 5001–5012 where they differ.

**5021 — What the draft has right and wrong.** These claims are true: round 28 (Rulings 311–322) and
round 88 (Standard/Large/Capitals); four bundled families plus the device's own letters (`standard`
= system-ui); the server draws the heading font through `fonts.stem_for(theme.heading_font)` at
theming/icons.py:59, signups/share_picture.py:672 and signups/link_card.py:118 and 339; the logo has
a download link on the sheet (sheet.html:369); `brand_logo` is `require_safe`, returns 404 without a logo,
and sends nosniff, `Content-Security-Policy: default-src 'none'` and the `?v=` cache headers
(theming/views.py:59–76, 148–166).
These claims are wrong:
- (a) «the missing-glyph probe of theming/fonts.py» cannot check an upload. `has_glyph(stem, char)`
  takes a bundled stem, and `load()` always calls `set_variation_by_axes([weight])`, which raises
  `OSError: invalid argument` on every static TTF or OTF (measured: LiberationSans, DejaVuSans, Inter-Black).
  Its reference character U+E000 is also a code point that icon fonts map.
- (b) The draft says «Emails keep their fonts», but that does not happen by itself. signups/messages.py:82
  `EMAIL_FONTS[theme.heading_stack]` raises KeyError for any new stack, so every email would fail (5031).
- (c) The draft forgets `BLOB_FIELDS` (theming/models.py:19). Without it, `Appearance.load()` caches
  the font bytes for every page (5022).
- (d) After round 94 the heading font is a group of radio cards, not a select (5029).
- (e) Nothing in the draft breaks `font_rows` with a crash. Because `theme.heading_font` stays a bundled key,
  the sheet would quietly print «Text und Überschriften» in the text font instead (5035).

**5022 — Stored like the logo; migration 0036.** On `Appearance`, right after `logo_height` and
before the cover fields, add `heading_font_file` (BinaryField, null, editable=False),
`heading_font_type` (CharField 20, blank, editable=False: `font/woff2`, `font/woff`, `font/ttf` or
`font/otf`) and `heading_font_name` (CharField 100, blank, editable=False).
`BLOB_FIELDS = ("logo", "cover_large", "cover_small", "heading_font_file")`. All six `defer(*BLOB_FIELDS)` call
sites, the editor test (`selected_blobs`) and `test_tips_for_your_page.py:940` then cover the font with
no further change. `demo.py` saves a deferred row, so it writes only loaded fields and cannot clear the file.
Add `HeadingFont.OWN = "own", _("Your own font")` as the last choice; it fits `max_length=10`.
The migration is `theming/migrations/0036_heading_font_file.py`, which depends on `0035_heading_style`
(rounds 91–94 add none). It has one AlterField (appearance.heading_font choices; the verbose name and
help are unchanged) and three AddFields. The stored looks have no choices, so they get no operation.

**5023 — Served like the logo.** Use `path("brand/heading-font", views.brand_heading_font,
name="brand_heading_font")`. The view is `@require_safe` and reads `_saved_heading_font()` with one
`values_list("heading_font_file", "heading_font_type", "updated_at")`. It returns 404 without bytes or
type, and otherwise `_image_response` (version, `immutable` only under the current `?v=`, nosniff,
`default-src 'none'`) plus `response.drop_vary = True`. The font is the same file in every language,
and a long-cached file must not vary on Accept-Language or Cookie. It is served even when it is not
chosen, so the editor's sample works. The URL in the theme is `/brand/heading-font?v={base}`, with the
same `base` as the logo. As with the logo, any save makes browsers fetch it again.

**5024 — What counts as a font file.** The checks run in order, and the first failure is the field's one error:
1. Django's FileField already refuses an empty file.
2. Check `upload.size > MAX_FONT_BYTES` (400 × 1024), then `read(MAX + 1)`.
3. The first four bytes must be `wOF2`, `wOFF`, `00 01 00 00` or `true` (both mean `font/ttf`), or `OTTO`
   (`font/otf`). `ttcf` (a collection) and anything else are refused as «not a font file».
4. For WOFF and WOFF2, the header must hold `length` (bytes 8–11) equal to the file size and
   `totalSfntSize` (bytes 16–19) at most 4 MB (5025).
5. `ImageFont.truetype(io.BytesIO(data), 64)` must open the file; catch `OSError` and `ValueError`.
6. The letters check comes last (5026).

Measured: the 8 bundled WOFF2 files open in 0.4–5 ms. Truncated WOFF2 files fail with «broken
table». A PNG renamed to .woff2, 5 MB of random bytes (2.7 ms), 5 MB of zeros, and OTTO or 00010000
followed by garbage are all refused, and so is `ttcf`. A 'true'-signature TTF opens in both FreeType and
Chromium. Keep the cap at 400 KB, because the file is preloaded on every page. The bundled latin files
are 20–52 KB. LiberationSans-Regular.ttf is 410,820 bytes, so it is refused, and the error message
points to WOFF2.

**5025 — The inflation guard is required.** FreeType does not limit WOFF1 (zlib) inflation.
Measured: a 311,688-byte WOFF inflates to 100 MB (149 ms, +102 MB RSS); 597,060 bytes inflate to
380 MB (RSS 501 MB); files of about 413 KB inflate to 200 MB. Under the 400 KB cap, one upload could
make a worker allocate about 400 MB. FreeType does enforce `totalSfntSize`: a header that understates
the table sizes is refused as «broken table». So checking `totalSfntSize ≤ 4 * 1024 * 1024` in the
header before FreeType runs caps the memory. FreeType ignores WOFF2's `totalSfntSize`: patched to
64 MB or 0xFFFFFFF0, the file still opened with no memory growth. FreeType's own source caps WOFF2
output at 30 MB (WOFF2_DEFAULT_MAX_SIZE). That is from the source, not measured, because there is no
Brotli encoder here to build a WOFF2 bomb. Apply the same header rule to WOFF2 anyway. FreeType parses
uploads only here (staff, POST, CSRF) and never while serving pages (5032).

**5026 — Which letters are required.** The required set is A–Z, a–z, ÄÖÜäöü and 0–9. Do not use the
draft's set. Its É È À Ç « » – — ’ ? ! & are not required. Chromium falls back per character to the
next family in the stack (measured: a font without ä drew ä in the fallback font, 65.8 px, and the
rest in the file), so a missing «» or – shows in the text font and nothing breaks. Requiring them
would refuse many display fonts for a cosmetic gain. Write the probe as
`fonts.missing_letters(font) -> list[str]` next to `has_glyph`. It compares each character's ink
with that of the unassigned U+0378, not U+E000: icon fonts map private-use code points (OpenSymbol
maps U+E001, U+E010 and U+E0A0), and U+0378 drew the same ink as the missing glyph. It takes ≤25 ms
per font. Measured: the bundled latin files, DejaVuSans, LiberationSans and Inter-Black (CFF) pass;
OpenSymbol fails on every letter and umlaut but has the digits; the latin-ext subsets fail, as
expected. Name at most ten missing characters, then «…».

**5027 — The stored name.** `name = getname()[0] or ""`. Drop every character whose Unicode
category starts with "C" (this removes bidi and control characters), collapse whitespace, and cut
to 100. If nothing is left, use the upload's file name without its extension, cleaned the same way.
The name is shown only in the editor and on the sheet, autoescaped. It never goes into CSS: the
family is always `"Club headings"`. Variable fonts report their default instance (Figtree →
«Figtree Light», Nunito → «Nunito ExtraLight»). That is acceptable, because the name is only a label.

**5028 — The form.** Add `heading_font_upload` (FileField, not required, label «Your own font»,
`accept=".woff2,.woff,.ttf,.otf"`), `remove_heading_font` (BooleanField, label «Remove your own
font»), and a readonly admin field `current_heading_font` (label «Current font», 5034). The Letters
section for editors is: font, heading_font, [current_heading_font], heading_font_upload,
[remove_heading_font], heading_style, text_size. The bracketed fields appear only with a stored file,
as the logo's do. Viewers get current_heading_font only, and only with a file. In `clean()`:
- A valid upload sets `heading_font = "own"`. A new file wins over the remove tick, as the logo's
  does (forms.py `save()`).
- A remove tick while "own" is chosen sets "same".
- If "own" is posted with no stored file and no upload (a pasted code, a style or a plan from
  elsewhere), store "same" and add a `messages.info` (5037). This message replaces 5007's JavaScript
  message.

Because the change goes through `clean()`, `save_model` records the earlier look as for any font
change.

**5029 — «Own» is always in the form, hidden without a file.** Render the option every time, and
give it `hidden` when no file is stored: in a Select subclass's `create_option` today, and on the
card's `<label>` after round 94's ChoiceCards. Removing it from the page would break more:
look-code.js `read` refuses a code whose value is not one of `form.elements[n]`'s options, and the
style and preset buttons in appearance-admin.js (lines 367–394) set a value only when its option
exists. With the option present, appearance-admin.js (17,576/17,600 bytes, SHA pin `9ef511cc…` in
test_button_style:923; 17,556 after round 94), look-code.js (cap 3,900 pinned in 4 places; 3,940/3,950
after round 94) and look-mix.js (PAIRS never contain "own") need **no change**, so no script cap or pin
changes. A hidden radio is not focusable. A hidden `<option>` is skipped by Chromium and Firefox; if
older iOS Safari still offers it, choosing it without a file falls back on save as in 5028.

**5030 — On the pages.** `Theme.heading_font` stays the resolved bundled key, which is the text
font's key when the choice is "own". Pictures, icons, the link card and thumbnails (`thumbs.py:52`
already falls back) therefore keep drawing as before. New Theme fields:
- `heading_file`: the URL, or None.
- `heading_file_name`.
- `heading_font_preload_type`, default `"font/woff2"`.

When the choice is "own" and `heading_font_type` is one of the four types:
`heading_stack = '"Club headings", ' + font_stack`, and `font_faces` appends exactly
`@font-face{font-family:"Club headings";font-style:normal;font-display:swap;font-weight:100 900;src:url(URL)}`,
with no `format()` and no `unicode-range`. `heading_font_preload` is the URL, and its type is the stored MIME type.
In every other case ("own" without a valid type, or a file that is stored but not chosen) the theme
is exactly today's. `_shape()` already writes `--heading-font` when the stacks differ, and site.css
applies it to `h1, h2, .brand span, .session-text strong, .title`, so site.css, signup-bar.css and
headings.css do not change, and neither do their SHA pins.
The four preload lines change from `type="font/woff2"` to `type="{{ theme.heading_font_preload_type }}"`:
signups/base.html:18, admin/signups/poster.html:10, programme.html:10 and sheet.html:11. For bundled
fonts they render the same bytes.
Measured in Chromium with LiberationSans Regular at 750, the count of ink pixels:
- With `font-weight:100 900`: 2,808, the same as at 400. No faux bold.
- With no weight descriptor: 3,952 (faux bold).
- Variable Figtree in the same rule: 2,632 → 4,395, real bold from its axis.
- WOFF1: also no faux bold.

So no `font-synthesis` is needed. Preloads with `type="font/ttf"` and `type="font/woff"` each made
one request and no console warning (measured). `font/otf` was not measured; if a browser does not
know the type, it skips the preload and @font-face still loads the file.
`preview_appearance` copies `heading_font_type` and `heading_font_name` from the saved row (the
bytes never), and `_CHOICES["heading_font"]` (admin.py:52) gains "own".

**5031 — Emails stay as they are.** Change signups/messages.py:82 to
`EMAIL_FONTS.get(theme.heading_stack, EMAIL_FONTS[theme.font_stack])`. With "own", the HTML part is
then byte for byte the same as with "same", and the text part has no fonts. Without this change,
every confirmation email raises KeyError. Test both parts.

**5032 — Pictures are not in this round (overrides 5006).** The share picture, the link card and
the home-screen icon letter keep the text font when the choice is "own". The draft's version would
need all of the following:
- `fonts.load` would have to stop calling `set_variation_by_axes`, which raises on static files (measured).
- The `lru_cache`s on `load` and `has_glyph` (keyed by stem) would serve the old font after a
  replacement unless the version became part of the key.
- `link_card.picture()` «reads nothing from the database» and would need the bytes passed in.
- The latin/latin-ext subset logic does not apply to one file.
- FreeType would parse the upload on public requests.

That is a round of its own. Headings only is confirmed: text needs every letter and weight.

**5033 — Looks (adjusts 5007).**
- Codes write and read "own" because `look_code.CHOICES` comes from the model, and they stay
  `look4/`. Codes carry no file.
- Saved styles, earlier looks and plans keep "own". While no file is stored, they show the text font.
- «Try a new look», the ready-made styles and the frozen look-mix pins never pick "own", with no change.
- `_HEADING_FONT_LABELS["own"] = _("Headings: Your own font")`. Today `.get(heading, heading)`
  would print the raw "own".
- No JavaScript message on paste (look-code.js has 10 bytes spare after round 94). The save message
  in 5028 says it once, in the right place.

**5034 — The editor's sample (5008).** `current_heading_font` shows the stored name and a sample in
the font. The sample is the existing msgid "Games afternoon for young and old" («Spielnachmittag
für Jung und Alt»), not «Spielgruppe Sonnenberg», which is an invented club. It is drawn by
`.heading-font-sample{font-family:"Club headings",var(--font)}`. The `@font-face` and the sample rule
go in a **second** `<style>` in `extrastyle`, emitted only when a file is stored. The first style,
which starts with `.appearance-presets{` and is pinned by test_look_thumb 736–738, test_editor_sections
335 and test_header_second 412, stays byte for byte the same. The previews follow the font only after
saving, as the draft says.

**5035 — The sheet (overrides 5009).** `font_rows` gets a branch keyed on `theme.heading_file`. When
it is set, the Headings row shows the stored name followed by «(Eigene Schrift)», the heading sample
in the font, and the note in 5037. Do not call `Appearance.Font("own")`, which would raise ValueError.
There is **no download link and no «Where to get it»**. The sheet is made for helpers who make print
material, and many web-font licences forbid desktop and print use. The organiser has the original
file anyway. The poster and the programme follow the font through the preload and the theme CSS.

**5036 — No width tip (drops 5010).** Comparing widths would read the font bytes on every editor
load, but the editor is pinned to read no blobs (`test_the_editor_reads_no_picture_bytes_…`). The
«standard» text font is the device's system-ui, so the server has no file to measure it against. And
`overflow-wrap: break-word; hyphens: auto` on the body already keeps long words in place. The 320 px
test in 5039 proves that instead.

**5037 — German (Swiss ss, formal Sie, «»).**
- «Your own font» → «Eigene Schrift»
- «Current font» → «Aktuelle Schrift»
- «Remove your own font» → «Eigene Schrift entfernen»
- Help: «Nur für die Überschriften. WOFF2, WOFF, TTF oder OTF, höchstens 400 KB. Laden Sie nur eine
  Schrift hoch, deren Lizenz die Verwendung auf einer Website erlaubt.»
- Too big: «Die Schrift darf höchstens 400 KB gross sein. Eine WOFF2-Datei derselben Schrift ist
  meist viel kleiner.»
- Not a font: «Bitte wählen Sie eine Schriftdatei: WOFF2, WOFF, TTF oder OTF.» (This is also the
  message for a collection, a bomb header or a file FreeType refuses.)
- Missing letters: «In dieser Schrift fehlen diese Zeichen: %(characters)s»
- Save message: «Es ist keine eigene Schrift gespeichert. Die Überschriften erscheinen deshalb in
  der Schrift des Textes.»
- Earlier look: «Überschriften: Eigene Schrift»
- Sheet note: «Vom Verein hochgeladen. Ob sie auch für Drucksachen verwendet werden darf, hängt von
  ihrer Lizenz ab.»

Each string needs a translators' comment. `test_every_string_is_translated` and
`test_our_catalogue_has_no_sharp_s` guard them.

**5038 — Security and accessibility.**
- The upload is the admin's CSRF POST, limited to staff with the change permission.
- The new URL is GET/HEAD only and changes nothing, so link prefetchers are harmless.
- The font is served with nosniff, its font type and `default-src 'none'`, so it can never render
  as HTML.
- The name is autoescaped and never placed in CSS.
- FreeType parses an upload once, behind the 5025 guard. Browsers run their own sanitiser (OTS in
  Chromium; the generated TTF and WOFF fixtures passed it).
- WCAG 2.2 AA: the errors are text in Django's errorlist next to the field (3.3.1, 3.3.3). The help
  is linked with `aria-describedby` as for every field. The hidden option or card is neither shown
  nor focusable. Colours are unchanged, so contrast is as measured. Reflow at 320 px (1.4.10) is
  tested with a wide font (5039). The sample is real text, not a picture.

**5039 — Tests and fixtures (replaces 5012).** fontTools is not installed and must not be. Copy
`/tmp/claude-0/s/869182837240/scratchpad/r95-check/m/fontfile.py` (a dependency-free TrueType
builder: a box glyph per character, an empty .notdef, the tables OS/2, cmap 4, glyf, head, hhea,
hmtx, loca, maxp, name and post, with correct checksums) and `.../m/woff.py` (a WOFF1 wrapper that
stores a table raw when zlib does not make it smaller) into `tests/fontfile.py`. Generated files open
in FreeType and in Chromium. Use:
- the bundled latin WOFF2 for the `font/woff2` case;
- a generated TTF ('\x00\x01\x00\x00' and 'true') and its WOFF;
- OTF only through the signature, with a stubbed open;
- a generated WOFF whose `totalSfntSize` is above 4 MB (refused before FreeType);
- a generated font without ÄÖÜ (the error names «Ä Ö Ü ä ö ü»);
- a font that maps U+E000, which must still be refused when letters are missing;
- 400 × 1024 + 1 bytes; a `ttcf` header; a renamed PNG.

New tests:
- the response headers, 404 and HEAD of `/brand/heading-font`;
- `BLOB_FIELDS` and the editor reading no blobs with a font stored;
- the migration's operations;
- the theme CSS and the preload with "own";
- a stored but not chosen file leaves the pages and CSS byte for byte the same (use the
  test_card_style helpers; no new `before_round_95` helper is needed, because nothing changes without
  "own");
- emails with "own" (both parts);
- a code with "own" from a club without a file (the save message and "same");
- remove versus upload;
- the sheet's own row with no download link;
- in Chromium, a 1,400-unit-wide generated font at 320 px with no horizontal overflow on the home,
  session and sign-up pages, plus axe on the editor with and without a file.

### Existing tests to update

These are named as they stand at 4b0846f. Round 94 rewrites some of them for radio cards first.
Apply this round's change to whatever round 94 leaves.

- tests/test_heading_font.py
  - `test_the_field_offers_same_then_the_five_fonts`: the values become `["same", *Font.values, "own"]` and the labels gain «Your own font».
  - `test_the_editor_shows_the_field_right_after_the_font`: names[start:start+5] gains `heading_font_upload`. `OPTIONS` gains the hidden `("own", "Your own font")`; assert its `hidden`.
  - `test_the_font_select_offers_the_same_names_in_the_same_order`: `OPTIONS[1:]` becomes `OPTIONS[1:-1]`.
  - `test_six_labels_in_the_context_of_earlier_looks`: becomes seven labels, with `"own": "Headings: Your own font"`.
- tests/test_editor_sections.py
  - `LETTERS` is split: editors get `["font", "heading_font", "heading_font_upload", "heading_style", "text_size"]`, and viewers keep today's list.
  - `test_an_editor_without_logo_cover_or_styles` and `test_an_editor_with_logo_cover_and_styles` use the editors' list.
  - `test_a_viewer_without_logo_or_cover` and `test_a_viewer_with_logo_and_cover` use the viewers' list.
  - `test_every_form_field_is_in_exactly_one_place`: `unshown` gains `"remove_heading_font": True`.
  - `test_the_page_names_its_fields_in_the_new_order`: `heading_font_upload` goes after `heading_font`.
- tests/test_heading_style.py
  - `test_the_select_follows_the_font_for_headings_in_letters`: `sections["Letters"]` gains `heading_font_upload`.
- Optional: tests/test_cover_admin.py `INPUTS` gains `heading_font_upload` and `remove_heading_font`, so the viewer check covers them.

Checked and not breaking:
- the `concrete_fields` order tests (the new fields follow `logo_height`, which no test pins);
- `test_look_code.py:519` (no other column changes);
- the look-mix `FROZEN`/`BEFORE` pins;
- `test_heading_style.py::test_the_migration_adds_the_field_to_the_four_models`;
- `test_tips_for_your_page.py:940` (it uses `BLOB_FIELDS` symbolically);
- `PAGES_BEFORE` and the page-hash helpers in test_card_style.py;
- the `makemigrations --check` tests (they pass once 0036 exists);
- the SHA pins of appearance-admin.js, site.css and signup-bar.css.

### What the main session decided

- **5040 — the builder check stands.** Rulings 5021–5039 are accepted in full, including the
  cuts: no server-drawn pictures in the club's font (5032, a round of its own if ever), no download
  link on the sheet (5035, licences), no width tip (5036). The WOFF1 inflation guard (5025) and
  `BLOB_FIELDS` (5022) are the two lines a reviewer will check first.
- **5041 — order: built beside round 91, before round 94.** Round 95 is built on the tree with
  rounds 88 and 90 (select options, 5029's «today» branch). Round 94's radio cards, built later,
  carry the hidden «own» card as 5029 describes; round 94's builder gets that as a main-session
  ruling (4943). The migration is 0036; if round 91–93 claims it first, renumber.
- **5042 — README and tour.** A short README paragraph «Your own font for headings» after
  «Headings», saying what is checked (format, size, letters), that the share picture, link card,
  icons and emails keep the text font, and the licence sentence. One step in docs/test-tour.md
  (upload one of the bundled WOFF2 files from theming/static/theming/fonts/, see the headings
  change, remove it).
- **5043 — German.** The implementer writes 5037's English with xfail tests holding 5037's German;
  the main session writes the catalogue.
- **5044 — merged after round 91 (found on merge).** The round was built beside round 91, so two
  of its tests met round 91 only when merged. The byte-for-byte page test undoes round 91 too
  (`before_round_91`, as test_card_style does). The wide-font test counted the «Sign up» heading
  as covered by a control when round 91's fixed sign-up bar sat over it at 320 px with Large
  headings and Larger text; a bar fixed at the screen's foot lies over the page as it scrolls by
  design (4606), so fixed controls are left out of that overlap check. Nothing else changed.

## 4. Built (Rulings 5060a…)

- **5060a — the facts of §3, re-measured.** appearance-admin.js is 17,576 bytes (sha256 9ef511cc…),
  look-code.js 3,878 of 3,900, look-mix.js 8,377; messages.py:82, admin.py:52, icons.py:59,
  share_picture.py:672, link_card.py:118 and 339 and sheet.html:369 are as quoted. The last
  migration is 0035, so this round's is 0036. Round 94 is not in this tree: the heading font is
  still a select, so 5029's «today» branch (a hidden option) is what was built. No cap and no pin
  moved: site.css, signup-bar.css, headings.css, month.css and every script are untouched.
- **5060b — the name FreeType gives.** FreeType reports a family name in ASCII and turns every
  other character into «?» (measured: «Club\u202e Sans» reads «Club? Sans?», «Grünberg»
  «Gr?nberg»). A family with a «?», or none, gives way to the file's stem, cleaned the same way
  (control and format characters dropped, spaces collapsed, at most 100 characters); with no stem
  either, the family stays. The bundled Figtree latin file reads «Figtree Light», Literata's
  «Literata».
- **5060c — `selected_blobs` has its own list.** tests/test_cover.py's `BLOBS`, which the editor's
  no-bytes tests use, gains `heading_font_file`; §3 took it to follow `BLOB_FIELDS`.
- **5060d — tests updated beyond §3's list.** test_editor_sections' «the form follows the
  sections» stores a font so that **Remove your own font** is shown; test_text_size's Letters
  order and test_heading_font's preview `_CHOICES` gain the upload and "own".
- **5060e — where the checks live.** theming/own_font.py: `read_upload` raises `Refused(code)` in
  5024's order: the declared size, a read of at most 400 KB + 1 byte, the signature, the WOFF or
  WOFF2 header (at least 44 or 48 bytes, `length` equal to the file, `totalSfntSize` at most
  4 MB), FreeType, then the letters. `missing_letters` sits in theming/fonts.py beside the bundled
  probe: a character is missing when FreeType cannot draw it or draws it as U+0378. Every refusal
  but size and letters is «not a font».
- **5060f — the editor's sample.** The admin has no `--font`; `var(--font)` would make the whole
  declaration invalid at computed-value time and the sample would never be in the file, so it falls
  back to `var(--font-family-primary)`. Django's base.css `.form-row p` (0,1,1) sets the font, its
  size and weight on every paragraph of a row, so the rule is `.readonly .heading-font-sample`
  (0,2,0), with `padding:0` to stand under the name. Measured in Chromium (a test): «Club headings»,
  700, 20 px, loaded, for editors and viewers. The face is the pages' `own_font_face_css` under
  `/brand/heading-font?v=` of the row's `updated_at`, built from the type and the version alone
  (never the bytes) and marked safe because nothing in it comes from the upload. With a cover, the
  font's style follows the cover's; the first style is byte for byte as before.
- **5060g — axe.** axe-core is no part of the project and is not installed. The test reads
  axe.min.js from `AXE_CORE` or node's global packages and is skipped elsewhere. Run with the
  scratch copy (axe-core 4.14.1, the WCAG 2.0–2.2 A and AA tags, frames left out): no violation in
  the editor with or without a file, at 320 and 1280 px (35 rules passed; colour contrast and
  `th-has-data-cells` left for review on both).
- **5060h — a word wider than its box (corrects 5036).** At a true 320 px the 1,400-unit font
  broke two things that `overflow-wrap: break-word` on the body does not reach: the club's name is
  a flex item and a month's name a table's caption, and break-word never lowers their min-content
  width. The name «Familien- und Freizeitverein …» scrolled every page sideways, by up to 66 px, and in
  the month overview a month grew to 302 px in a 272 px strip: its name ran under the arrows and
  Sunday was cut off. With "own" only, the theme's CSS adds
  `.brand span,.month-grid caption{overflow-wrap:anywhere}` after the face; every other theme is
  byte for byte as before. The Chromium test visits the home page, a session page (its sign-up
  form), the page after signing up and a confirmation, in the three heading styles and both text
  sizes, at 320 px (the page's scrollbars hidden: `clientWidth` is 320) and 1280 px: no sideways
  scroll, no text in the file past its own content box or under a button or link (the next month
  peeking into the strip under its arrow, faded, as with every font, is left out), no month wider
  than its strip, the face loaded and first. Without the caption in the rule it fails.
- **5060i — no faux bold, measured.** In Chromium at 64 px the generated TTF and its WOFF draw 2,752
  ink pixels at 400, 750 and 800 under the page's face; the same file declared with no weights draws
  3,128 at 800 (thickened). The wide font: 7,174 against 7,858. The test fails without
  `font-weight:100 900`.
- **5060j — the guard's numbers.** A 388,604-byte WOFF (under 400 KB) whose zero-filled extra table
  declares a 398,463,124-byte font: FreeType alone opens it in 528 ms and the process grows by
  380 MB; `read_upload` refuses it at the header in under 0.1 ms and never calls FreeType. At
  100 MB: 134 ms and 100 MB against nothing.
- **5060k — the sheet's row.** `font_rows` builds the own row itself (key "own", the label of
  `HeadingFont.OWN`, the stored name as family; a file without a name shows the label alone), so
  `Appearance.Font("own")` is never called; the template shows 5037's note in place of «Where to
  get it» and the licence. The file's address appears only in the preload and the face, never in
  a link. A stored but unchosen file leaves the sheet byte for byte the same (tested).
- **5060l — the earlier look's label** is `pgettext_lazy("earlier look", "Headings: Your own font")`
  like its siblings, not `_()` as 5033 wrote: a module-level dict needs a lazy string, and the
  context keeps it apart from the editor's «Headings».
- **5060m — German.** tests/test_german_round95.py holds 5037's ten strings (and «Spielnachmittag
  für Jung und Alt», already in the catalogue) on the real pages and messages, marked xfail until the
  main session writes the catalogue; run as English, the same checks pass. Screenshots of the
  editor with Literata uploaded and of the home page in the wide font at 320 and 1280 px were
  taken at device scale 2 on the dev server.

## 5. Code review (Rulings 5061a…)

A read-only review at d2b4566 found no High or Medium findings and three Low ones. It confirmed:
- refused uploads and 1,200 damaged files (only `Refused`, never an exception);
- serving (bytes, types, nosniff, CSP, caching per `?v=`, 404 after removal);
- names escaped, one request per page from the preload;
- pages byte for byte the same when the file is not chosen;
- every fallback, emails, poster/programme/sheet, 320 px with a very wide font, axe-core, German, README and tour.

The main session rules:

- **5061a — A WOFF2 file is measured by its table directory (L1).** `header_fits` trusted the
  `totalSfntSize` a WOFF2 states about itself; FreeType ignores it, so an 872-byte file that says
  4 MB but unpacks to 29 MB was stored, and Chromium's sanitiser then refused it while the editor
  named it. For WOFF2, read the table directory before FreeType sees the file: flags, the
  optional tag, the base-128 `origLength` and, for transformed tables, `transformLength`. The
  unpacked size is 12 + 16 × tables + each `origLength` padded to 4. Refuse the file with the
  existing «too big» words when that size is over `MAX_UNPACKED_BYTES` or over the size the
  header states; a header that overstates is harmless. A bad directory (truncated, a base-128
  number over five bytes or with a leading zero byte) is refused as a damaged file. A small
  committed fixture (the reviewer's 872-byte case, or one the test builds) proves it, and the
  damaged-file sweep includes WOFF2 directories.
- **5061b — Type-ahead can reach the hidden «own» option (L2).** 5029 and 5038 said a hidden
  option is neither shown nor reachable. Arrows and End skip it, but typing its first letter in
  the closed select picks it in Chromium («y», «e»). Saving still falls back with 5028's message.
  `disabled` would stop the value being posted and break the fallback for pasted codes, so the
  option stays. While no file is stored its words say so: «Your own font (none uploaded)» /
  «Eigene Schrift (keine hochgeladen)». With a file it reads as before. 5029/5038's wording is
  corrected here. A Chromium test types the letter with no file and saves; the page falls back
  and the message shows. Round 94's cards (4943) make the hidden card unreachable: there the
  words return to the plain ones.
- **5061c — The letters check asks the font's own map (L3).** The check compared each letter's
  drawing with the drawing of U+0378. A font that maps U+0378 passed with every letter missing.
  A letter counts as present only when the font's character map gives it a glyph other than
  glyph 0 *and* its drawing differs from glyph 0 (.notdef) drawn directly. There is no unassigned
  code point to rely on. A test font mapping only digits and U+0378 is refused with the existing
  «these characters are missing» words.

## 6. What the fixer decided (Rulings 5062a…)

- **5062a — the stream is measured too.** FreeType unpacks a WOFF2 file's Brotli stream before it
  rebuilds the font: each table's `transformLength` when the table is transformed, else its
  `origLength`. A transformed glyf can give 1,000 bytes as `origLength` and 5 MB as
  `transformLength`, which 5061a's sum would let through. So the stream is held to
  `MAX_UNPACKED_BYTES` as well, with the same «too big» words. The header's own `totalSfntSize`
  over 4 MB stays «not a font» (5025, 5037); the directory's measure gives «too big» (5061a). The
  eight bundled WOFF2 files unpack exactly to what their headers say (tested), so none is refused.
- **5062b — a WOFF2 collection is not a font.** A WOFF2 file whose flavor is `ttcf` is refused
  before FreeType: its directory measures no single font, and 5024 refuses collections.
- **5062c — glyph 0 drawn directly is its outline.** Pillow names no glyph numbers and draws no
  glyph by its number, so the map and the glyphs are read through FreeType's own functions on a
  face it opens from the bytes. `FT_Get_Char_Index` reads the Unicode map FreeType chooses on
  opening, which Pillow's drawing uses too. `FT_Load_Glyph` with `FT_LOAD_NO_SCALE` loads glyph 0
  and each letter's glyph: the points in the font's units, the kind of each point and where each
  contour ends, neither scaled nor hinted. The functions are found through Pillow's own module
  (`ctypes.CDLL` on `PIL._imagingft`, which links the FreeType it draws with: the bundled one in
  the wheels, the system's in a distribution's Pillow). No other library is loaded and no path is
  guessed. Comparing drawings does not work: FreeType's auto-hinter hints the glyphs the map
  reaches from Latin letters unlike glyph 0. A letter mapped to a copy of the missing glyph drew
  33 × 45 px at 64 px against glyph 0's 32 × 45 (measured with an unhinted TrueType file, as many
  are). FreeType's records are read as its public headers lay them out. A slot that does not point
  back at its face, or holds no outline, gives no outline, and the map alone decides for that glyph.
  A letter that draws nothing at all is still missing. One consequence: a file that draws «Ä» only
  as «A» with a combining diaeresis (as the bundled latin-ext subsets do) now lacks «Ä», because
  the map is what 5061c asks about. The check was measured on the 8 bundled files, one OTF (CFF)
  and about 80 system and display TrueType files. It agreed with the earlier check on every file
  but the latin-ext subsets' «Ä», and it took at most 62 ms a file.
- **5062d — without FreeType's functions, the check is the one before.** Where Pillow has FreeType
  built into its module (as on Windows), a letter that draws as U+0378 draws counts as missing.
  This is tested by taking the functions away.
- **5062e — 5061b's words and test.** The words are
  `pgettext_lazy("font for headings", "Your own font (none uploaded)")`, with a translators'
  comment. The hidden option takes them in `create_option` while no file is stored. The German
  test is a separate xfail test in tests/test_german_round95.py, whose other tests pass with the
  committed catalogue. The Chromium test runs the editor on the live server (the helper of
  test_previews_follow_the_form), with «Classic» chosen and no file: «y» picks «own» (hidden,
  «Your own font (none uploaded)»), and Save stores «same» and shows 5028's message.
- **5062f — the fixture and the sweep.** tests/fixtures/woff2-says-4-mb-unpacks-29.woff2 (884
  bytes) was made with the review's script from the tests' TrueType file and a table of 29 MB of
  zeros. Its header says 4,000,000, and FreeType alone opens it. The sweep makes 60 damaged copies
  each of a TrueType, a WOFF and two WOFF2 files (cut short or with bytes changed, the length
  mended), and sets every byte of each WOFF2 file's directory to five values: 605 files in 0.6 s.
  It finds only `Refused` and takes nothing made from the bomb. Every cut inside a WOFF2
  directory is «not a font» before FreeType.

**5063 — the main session on §6.** 5062a–f stand. On 5062c (FreeType through `ctypes`), the main
session checked the structs against FreeType 2's public `FT_FaceRec`, `FT_GlyphSlotRec`,
`FT_Bitmap` and `FT_Outline`. Their layout is FreeType's documented ABI and has held through the
2.x series: `glyph_index` replaced `reserved` with the same size, and `n_contours`/`n_points` kept
two bytes when they became unsigned. The check runs only on a staff member's upload, and 5062d's
fallback covers a Pillow whose FreeType symbols cannot be found. The German for 5061b is
«Eigene Schrift (keine hochgeladen)».
