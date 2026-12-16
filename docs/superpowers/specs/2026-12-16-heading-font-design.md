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
