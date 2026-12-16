# Round 28: a font for headings

Status: spec. Rulings 311–322. No questions were asked; every open point is decided
below as a ruling. Built after round 27 (a second colour) is on the working branch,
because both add a field to the look, the ready-made styles and the earlier looks.

## 1. Why

Today a club picks one font, and every word on the site uses it. Site builders let an
owner choose one font for headings and another for text, because a clear pairing gives a
page character while the text stays easy to read: Squarespace sets a font for headings
and one for paragraphs in its site styles, and Elementor keeps global heading and body
fonts in its site settings
([Squarespace](https://support.squarespace.com/hc/articles/206545327),
[Elementor](https://www.elementor.com/blog/font-pairing/)).
The common advice is to pair for clear contrast (a serif heading over a sans-serif text,
or the reverse), to keep the text font plain and readable, to stop at two fonts, and to
avoid two fonts with the same feel, which look like a mistake
([Elementor](https://www.elementor.com/blog/font-pairing/),
[Wix](https://www.wix.com/blog/worst-website-font-pairings)).

The site already carries four fonts (Rounded, Classic, Modern, Easy to read) and the
device's own letters (Standard). Of these, Classic (Literata) is the only serif, so the
pairings that help most are Classic headings over a sans-serif text, and a sans-serif
heading over Classic text. Rounded (Nunito) also makes a friendly heading over Standard,
Modern or Easy to read text.

## 2. What the organiser sees

Under **Font** on the Appearance page, a new field **Font for headings**:

- Options: **Same as the text** (the default), then the five fonts, in the same order
  and with the same names as **Font**.
- Help: "For the club name, page titles and session names. A clear contrast works best,
  for example Classic headings with Modern text."
- The preview follows it at once, like every other field.

Members see the club name in the header, the page headings and each session's name in
the heading font. Everything else, including buttons, forms, facts and chips, stays in
the text font.

## 3. Rulings

- **Ruling 311 — the field.** `Appearance.heading_font`, a `CharField(max_length=10)`
  with choices `same` plus the five `Font` values, default `same`. `EarlierLook` gets the
  same field, default `same`, so older entries read as "same". One migration per app
  that holds a model: `theming/0011_heading_font` (after round 27's `0010_second_colour`).
- **Ruling 312 — "same" is the only way to say "same".** Saving a look whose heading font
  equals its text font stores `same`, in `Appearance.save()` and in `EarlierLook` when it
  is recorded. Comparisons (earlier looks, ready-made style names, first steps) then
  never see two spellings of one look. If the text font changes later, `same` follows it.
- **Ruling 313 — what uses it.** On the members' pages: the club name in the header, `h1`,
  `h2`, `h3`, and a session's name in the list, the cards and on its page. Not the date
  tile, the welcome text, buttons, chips, form labels, the footer or the organiser area.
  The headings keep their current weights; the fonts are variable, so no new files are
  needed for weights.
- **Ruling 314 — CSS.** The theme emits `--heading-font:<stack>` only when the heading
  font is not `same` and differs from the text font, in the same place as `--font`. In
  `site.css` the heading selectors use `font-family: var(--heading-font, var(--font))`.
  Without a heading font the page's CSS is byte-identical to today's (a test).
- **Ruling 315 — loading.** When the heading font is one of the four carried fonts and
  differs from the text font, its two `@font-face` rules are added and its latin file is
  preloaded, as the text font's is. A page with Standard headings loads nothing new. A
  page with two carried fonts preloads two files (about 30–50 KB more on the first visit);
  the help text does not mention it.
- **Ruling 316 — the pictures the server draws.** The share picture, the link card and the
  poster draw the session's name and the club name in the heading font, and dates,
  times and places in the text font. The home-screen icons draw the club name's first
  letter in the heading font. Every cache key or version that includes the font also
  includes the heading font, so a change redraws them. Standard as heading font draws
  with Figtree, as Standard does today.
- **Ruling 317 — the printed programme and the poster pages.** Their titles and session
  names use the heading font, through the same CSS property.
- **Ruling 318 — emails.** Emails use the mail-safe stack that matches each font today.
  The heading font's mail stack is used for the club name and the email's title; the
  rest stays in the text font's stack. With `same`, emails are byte-identical to today's.
- **Ruling 319 — the editor.** The field sits right after **Font**. The ready-made styles
  set it to `same` (their buttons carry `data-heading_font="same"`), as round 27's styles
  clear the second colour. The first-steps loop skips it. The live preview treats it like
  the text font.
- **Ruling 320 — earlier looks.** The label of an earlier look adds, only where entries
  differ, "Headings: Classic" (context "earlier look", one msgid per font, as the other
  labels do) or "Same font for headings". It goes right after the font. Restoring an
  earlier look restores the heading font.
- **Ruling 321 — no pairing police.** The site does not warn about a weak pair, such as
  Modern headings over Standard text. The help text names a good pair; the preview shows
  the rest. A rule that judges taste would be wrong as often as right.
- **Ruling 322 — scope.** One field, one migration, no new font files, no change to the
  organiser area's own look, no per-level fonts, no uploaded fonts, no letter-spacing or
  capitals settings.

## 4. Tests

- Model: default `same`; saving with heading font equal to the text font stores `same`;
  `EarlierLook` records it the same way; the migration's default reads old rows as
  `same`.
- Theme: no `--heading-font` and byte-identical CSS for `same`; for Classic over Modern,
  `--heading-font` holds the Literata stack in both colour blocks if `--font` is emitted
  in both, the Literata faces are present and its latin file is preloaded; for Standard
  over Modern, the stack is the system stack and nothing extra is preloaded.
- `site.css`: the heading selectors use `var(--heading-font, var(--font))`; the cap test
  is raised only if needed.
- Pages: the home page (list and cards), a session page, the programme and the poster
  carry the property; the organiser area does not.
- Pictures: the share picture's and the icon's cache keys change when only the heading
  font changes; a share picture drawn with Classic headings differs from one with `same`
  (the existing picture tests show how to compare).
- Emails: byte-identical with `same`; with Classic headings, the club name and title use
  the Literata mail stack.
- Editor: the field's position after Font, its options and help (English); the ready-made
  style buttons carry `data-heading_font="same"`; an earlier look's label and restore;
  the first-steps loop ignores the field.
- German: labels, options, help and the earlier-look labels (written afterwards).

## 5. Out of scope

- Uploaded fonts, fonts from other servers, per-heading-level fonts, italic choices.
- A pairing score or warnings (Ruling 321).
- Changing which elements count as headings beyond Ruling 313.

## 8. Builder check (read-only) and what it settles

The builder read the code before round 27 lands. Its findings amend the rulings above;
where they differ, this section binds.

- **8.1 CSS blocks (amends 314).** `--font` is emitted once, from `Theme._shape()`, in the
  first `:root{}` and in `css_for_mode`; the dark block holds only colours.
  `--heading-font` goes in `_shape()` too, so it is in the base block only and in
  `css_for_mode("light"|"dark", only=True)`. `Theme` gains `heading_font` (resolved, never
  `same`), `heading_stack` and `heading_font_preload`. `font_stack`, `font_faces` and
  `font_preload` keep their meaning; the heading family's two `@font-face` rules are
  appended to `font_faces` only when it differs from the text font and has a face.
  `theme_from` resolves equal fonts to `same` itself, because the preview builds unsaved
  objects.
- **8.2 Preload (amends 315).** `base.html`, `programme.html` and `poster.html` each get a
  second `{% if theme.heading_font_preload %}` link after the first. Order: text file,
  heading file, then the `<style>`.
- **8.3 Selectors (amends 313).** The header's club name is `.brand span`; a session's
  name is `.session-text strong` in the list and cards and `.title` on the confirm and
  manage pages; the session page uses `h1`. There is no `h3` on members' pages. One rule
  after the `h1,h2` rules:
  `h1,h2,.brand span,.session-text strong,.title{font-family:var(--heading-font,var(--font))}`.
  Month headings and "Always up to date" are `h2` and follow it, as intended.
- **8.4 CSS caps.** Measure after round 27 and raise all four `site.css` caps together by
  the least 500 that fits.
- **8.5 Pictures (replaces 316).**
  - The poster is an HTML page; it belongs to 317.
  - No cache key changes: the icons, the link card and the manifest hash `theme.version`
    (`updated_at`), and the share picture is drawn per request with `no-store`. Tests
    save through the model and compare bytes.
  - Share picture: an optional trailing `heading_stem=None` (defaulting to `stem`) is
    threaded through `texts_for`, `layout`, `_title_options`, `_arrange`, `draw_picture`,
    `_plate` and `_club_block`. The title, its lines and the club name use the heading
    stem, including `clean_text`; the tile, when, place, example, sign-up and link use the
    text stem. `share_picture_png` takes both stems from the same theme.
  - Link card: the same split; the club line and title use the heading stem;
    `card_can_show` cleans the title with the heading stem.
  - Icons: `letter_tile` uses the heading stem (only when there is no logo).
  - Standard as a heading font draws with Figtree, as Standard does today.
  - `ICONS_REVISION` and `CARD_RENDERER` are not bumped: `same` draws identically.
- **8.6 Programme and poster (amends 317).** Both pages have their own `<style>`. Add
  `font-family:var(--heading-font,var(--font))` to: programme `.bar`, `h1`, `h2`, `h3`;
  poster `.club` (or `.bar`), `h1`, `.signup h2`. The poster's long-title threshold was
  tuned for Figtree: a test prints a long title with Classic headings and checks it still
  fits one page.
- **8.7 Emails (amends 318).** Emails have no heading element. The club name is the `<p>`
  in `email/base.html` without a logo, or the logo's `<img alt>`; the visible title is the
  session name `<p>` in `_facts.html`. `render_html_email` passes
  `heading_font_stack = EMAIL_FONTS[theme.heading_stack]`, and those elements add
  `{% if heading_font_stack != font_stack %}font-family:…;{% endif %}` to their inline
  style, so a mail with `same` stays byte-identical (a snapshot test taken before the
  change).
- **8.8 Normalising (amends 312).** One helper `normalise_heading(font, heading)` is called
  from `AppearanceForm.clean()`, `Appearance.save`, `EarlierLook.save`, `history._clean`,
  `_look_changed` and `theme_from`, so no comparison ever sees `classic`/`classic`. Lossy
  by design: Classic text with Classic headings, then Modern text, gives Modern headings.
  `form.changed_data` may still list the field; that only affects the admin log text.
- **8.9 Editor (amends 319).** `heading_font` goes into `LOOK` right after `font`; the
  fieldset and `Meta.fields` follow. In the script, `names` stays as it is (two tests pin
  it); `heading_font` joins the `looks` array, which drives the preview parameters, the
  listeners and the style loop. `_CHOICES` gets `"heading_font": ["same", *Font.values]`.
  The ready-made style button carries `data-heading_font="same"`; the earlier-look
  buttons carry `data-heading_font="{{ look.heading_font }}"`. The field is required, so
  every test helper that posts the form adds it.
- **8.10 Earlier-look labels (amends 320).** The heading part is built on its own, with the
  same "differs among the current look and the shown rows" rule, and placed right after
  the font (or after the style name in a row named after a style). Six msgids in
  context "earlier look": "Headings: Standard", "Headings: Rounded", "Headings: Classic",
  "Headings: Modern", "Headings: Easy to read", "Same font for headings".
  `_preset_named` requires `heading_font == "same"` (and, after round 27, no second
  colour).
- **8.11 First steps.** The first-steps check compares with model defaults; the skip for
  `heading_font` is explicit, next to round 27's skip for the second colour, with a test.
- **8.12 Nothing to do:** the organiser area (it never reads `--font`), the hand-written
  500 page, forced-colours and print blocks, demo data.
- **8.13 README.** The fonts paragraph and the emails paragraph mention the heading font.

## 9. Final review (after the build)

An independent review found no bug. Every place applies the "same as the text" rule
through `normalise_heading`, and the fonts load once and in order. The pictures, emails
and printed pages draw in the right faces, and axe-core reports nothing. Its five
findings are settled here.

- **Ruling 370 — the programme's "Example" badge** sits inside the session's `h3` and
  took the heading font. It now sets `font-family: var(--font)`, as Ruling 313 asks of
  every badge, and the programme test checks it.
- **Ruling 371 — a test that read the cache.** The test for "the text font as heading
  font changes nothing" wrote the other spelling with `update()` but read the cached
  appearance. It now clears the cache first. The behaviour was already right.
- **Ruling 372 — the long poster title** was checked by hand in Chromium: one A4 page,
  nothing cut off, with titles of 60 and 115 characters in Classic, Rounded and Easy to
  read headings. A pytest test would need a browser harness that the suite does not have;
  the check is recorded here instead.
- **Ruling 373 — German.** The earlier-look label for "Same font for headings" reads
  «Überschriften wie der Text». It echoes the select's «Wie der Text» and the other labels
  («Überschriften: Klassisch»).
- **Ruling 374 — a stale comment** on `Theme.font` now says the pictures write their facts
  in it, since their names use the heading font.
