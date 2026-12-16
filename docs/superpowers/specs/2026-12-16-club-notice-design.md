# Round 38: a notice from the club

Status: spec. Rulings 481–494. No questions were asked; every open point is decided
below as a ruling.

## 1. Why

Clubs regularly need to tell every family one short thing at once: «Summer break until
12 August», «From March we meet in the new gym», «Sign-ups for the camp open on
1 May». Today the only places are the welcome text (home page only, and it stays until
someone remembers to remove it) and a note to one session's families (round 22).
Website builders offer an «announcement bar» for this. Guidance agrees on a few points:
one notice at a time, above the main content (eBay's page notice); short enough to read
without expanding, with its purpose obvious (Shopify's announcement-bar UX); readable
contrast and the same content for everyone (WCAG AA; TBH Creative on alert banners).

## 2. What changes

- In the Appearance editor, a section **Notice** with a short text and an optional last
  day.
- On every members' page, a band under the header with the text and an info icon, in a
  tint of the club colour, until the end of the last day; then it disappears by itself.

## 3. Rulings

- **Ruling 481 — the fields.** `Appearance.notice_text`, `CharField(_("Notice"),
  max_length=160, blank=True, default="")`, help «One short line shown at the top of
  every page, for example «Summer break until 12 August». Leave empty for none.»; and
  `Appearance.notice_until`, `DateField(_("Show until"), null=True, blank=True)`, help
  «Optional. The notice disappears by itself after this day.» Migration after the
  newest theming migration on the branch it lands on.
- **Ruling 482 — plain text.** The text is shown escaped, on one paragraph; line breaks
  are folded into spaces when saved (the form strips and joins them), so the band stays
  one line on wide screens. No links: the notice says one thing; a link would compete
  with the page's own action (Getsitecontrol: one call to action). Where to read more
  belongs on the session page or the club's website (round 32's links).
- **Ruling 483 — when it shows.** Text not empty, and `notice_until` empty or today or
  later (`timezone.localdate()`, the club's time zone). Checked when the page renders,
  never cached as shown/hidden: the cached appearance holds the fields, the check runs
  per request. So the notice goes away at midnight after the last day without a save.
- **Ruling 484 — where.** Every members' page that extends `signups/base.html`: home,
  session page, sent, confirm result, manage, privacy, error pages that use the base.
  Directly after `</header>` and before the cover block. Not in the organiser area, not
  in emails, the calendar feeds, the poster, the share picture or the printable
  programme (round 18 prints the sessions; a notice there would be stale on paper).
- **Ruling 485 — the markup.** `<section class="notice-band" aria-label="Notice from
  the club">` containing `<p>` with the info icon (`aria-hidden`) and the text. A labelled
  region, so screen-reader users can jump to it and it is read first after the header.
  No `aria-live` and no `role="alert"`: the notice is there when the page loads, not a
  change; announcing it on every page would be noise.
- **Ruling 486 — the look.** Full width under the header (like the header band), inner
  text in the page column. Background: the club colour mixed 12% into the card colour
  (`color-mix(in srgb, var(--accent) 12%, var(--card))`), text in `--text`, a 1px
  bottom line in `--line`, padding `.6rem 1rem`, font size `.95rem`, the icon in
  `--link`. The text must meet 4.5:1 against the band in light and dark for every
  ready-made style and for the extreme colours `#ffe066` and `#1f1f1f`; a test computes
  the mixed colour and checks the ratio (the mix is kept low so it always passes; if a
  colour fails, the band falls back to `--card`). In forced colours: a 1px border in
  `CanvasText`, no background.
- **Ruling 487 — not dismissable.** No close button: the club sets an end date instead,
  and a dismissed notice that comes back changed would need storage on the family's
  device for little gain. The band is one short line, so it costs little space.
- **Ruling 488 — print.** Hidden in print (`@media print`), like the header's pattern.
- **Ruling 489 — not part of the look.** Content, like the contact address: not in
  `LOOK`, styles or earlier looks; saving a style or going back to an earlier look never
  changes the notice.
- **Ruling 490 — the editor.** A section **Notice** (its own fieldset, after **Your
  club** if round 36's sections are present, else after the club name fields) with the
  two fields; the date with Django's admin date widget. A notice whose last day has
  passed shows a quiet line under the field «This notice ended on 12 August and is no
  longer shown.» so the organiser is not puzzled. The previews show the band live as the
  organiser types (the preview JS sets the text; an empty text hides the band); the
  previews ignore the date (they show what the text looks like).
- **Ruling 491 — validation.** Text stripped; 160 characters at most (counted after
  folding line breaks); a date in the past is allowed (it simply hides the notice) but
  the form says so after saving (Ruling 490's line).
- **Ruling 492 — the first steps card.** Unchanged: a notice is not a first step.
- **Ruling 493 — the size cap.** The band's rules go into `site.css` (it shows on every
  page, so a separate file would cost a request everywhere). `site.css` is 19396 bytes
  with a cap of 19400 in the tests that pin it; the cap is raised to 19800 in each of
  them, with this ruling as the reason in the commit.
- **Ruling 494 — the examples.** **Add examples** does not set a notice (it would stay
  after **Remove examples** removed the sessions, or the club would have to clear it).

## 4. Words

| English | German |
| --- | --- |
| Notice | Hinweis |
| One short line shown at the top of every page, for example «Summer break until 12 August». Leave empty for none. | Eine kurze Zeile zuoberst auf jeder Seite, zum Beispiel «Sommerpause bis 12. August». Leer lassen für keinen Hinweis. |
| Show until | Anzeigen bis |
| Optional. The notice disappears by itself after this day. | Optional. Der Hinweis verschwindet nach diesem Tag von selbst. |
| Notice from the club | Hinweis des Vereins |
| This notice ended on %(day)s and is no longer shown. | Dieser Hinweis ist am %(day)s abgelaufen und wird nicht mehr angezeigt. |

## 5. Tests (minimum)

- Fields, defaults, help texts, migration.
- Shown on home, session page, sent page, privacy; not in the organiser area, emails,
  feeds, programme.
- Until-date: yesterday hidden, today shown, tomorrow shown, none shown (with a frozen
  local date around midnight in the club's time zone).
- Line breaks folded; 161 characters rejected; text escaped (`<b>` shown as text).
- The region's label; no `aria-live`/`role="alert"`.
- The contrast test over all ready-made styles plus the extreme colours, light and dark.
- Not in `LOOK`; saving a style or restoring an earlier look leaves it.
- The editor's ended line; the preview updates live (JS test or browser check).
- `site.css` under 19800; caps raised in every pinning test.
- Browser check: 320/390/1280, standard and larger text, light and dark, with a
  160-character notice: wraps cleanly, no sideways scroll; axe 0 violations.

## 6. Builder check

A read-only builder check compared the spec with the code. Its findings are decided here;
where a ruling below differs from §3, this section wins. (Rulings 495–505 belong to
round 39's spec, written meanwhile, so this section continues at 506.)

- **Ruling 506 — where the check runs.** In `theming.theme.theme_from()`: the `Theme`
  gets `notice: str`, the stripped text when `notice_until` is empty or not before
  `timezone.localdate()`, else `""`. `Theme` is rebuilt per request from the cached row,
  so the band goes at midnight without a save and without a query. `LOOK` is untouched.
- **Ruling 507 — the preview.** The previews are iframes reloaded from a GET query.
  `appearance-admin.js` sends `notice_text` with the other content fields and reloads on
  its input like the welcome text; `preview_appearance` reads it (folded and cut to 160)
  and always sets `notice_until = None`, so the preview shows the text whatever the date
  (Ruling 490). When the preview URL would pass 8000 characters, `notice_text` is dropped
  along with the welcome text (Ruling 49's fallback). The JS pin in
  `tests/test_own_styles.py` (length and SHA-256) is updated to the new file, with this
  ruling as the reason.
- **Ruling 508 — which pages.** The band shows on every page that extends
  `signups/base.html`: home, session, sent, confirm result, manage, privacy,
  `csrf_failure.html` and `404.html`. `500.html` is standalone and rendered without
  context, so it has no band, on purpose. In preview mode the band is `inert` like the
  header, main and footer.
- **Ruling 509 — the band's box.** Inline padding as the page column
  (`max(1rem, (100% - var(--col)) / 2)`, the `.site-header, main, .site-footer` rule),
  block padding `.6rem`; logical properties throughout (`padding-inline`,
  `border-block-end`); `overflow-wrap: anywhere` so a 160-character word cannot widen
  the page; the icon keeps `.icon`'s `flex: none`.
- **Ruling 510 — its colours.** `background: var(--card); background: color-mix(in srgb,
  var(--accent) 12%, var(--card));` (the `cards.css` pattern with a plain fallback first).
  The bottom line is `1px solid var(--border)`, not the faint `--line`, so the band is
  set off under a light header. Ruling 486's fallback clause is dropped: the builder
  computed every ready-made style plus `#ffe066`, `#1f1f1f`, white, black, red and blue,
  plain and tinted background, light and dark, and the lowest text ratio is 9.27:1. The
  icon in `--link` is held to 3:1 (a non-text element), not 4.5:1.
- **Ruling 511 — forced colours and print.** Forced colours: `background: none;
  border-block-end: 1px solid CanvasText`. Print: `.notice-band` joins the existing
  `display: none` list in `site.css`'s print block.
- **Ruling 512 — the contrast test.** Uses `theming.palette.mix` and `contrast` with
  `build_palettes` over `PRESETS` plus the extreme colours, plain and tinted, light and
  dark; text ≥ 4.5, icon ≥ 3.
- **Ruling 513 — the date widget.** The `DateField` gets Django's admin date widget
  through `ModelAdmin`; a test checks the editor page carries `vDateField` and the
  calendar script. The ended line (Ruling 490) is computed in `AppearanceAdmin` from a
  fresh read of the row (not the cached one), with the date in the active language's
  `DATE_FORMAT`.
- **Ruling 514 — the caps.** The 19400 cap is raised to 19800 in every test that pins
  it (re-grep after rounds 36 and 37 land), and `site.css` is re-measured then.
- **Ruling 515 — more tests.** **Add examples** and **Remove examples** leave the notice
  untouched; 404 and csrf failure pages show the band; 500 does not; the `aria-label` is
  translated.
- **Ruling 515a — no forced-colours rule of its own (builder, task 2).** Ruling 511's
  forced-colours rule is left out. The band's tint is a background colour and its line a
  border colour, and forced colours replace both by themselves: the band shows on `Canvas`
  with a `CanvasText` bottom line (checked in Chromium with forced colours emulated). With
  the band's other rules, the 110 bytes of a rule that says the same did not fit under the
  19800 cap. Print still hides the band (Ruling 511's second half).
- **Ruling 515b — 16 px, not .95rem (builder, task 2).** Running text on the members' pages
  is never below 16 px (a design test, `test_design.py`); `.95rem` is 15.2 px. The band's text is
  `1rem`: a step below the page's 17 px, as Ruling 486 meant, and still 16 px.
- **Ruling 515c — the text may shrink instead of `anywhere` (builder, task 2).** The site
  keeps `overflow-wrap: anywhere` for addresses, which have no words to wrap at (Ruling 303,
  a design test). In the band the text's `<span>` gets `min-width: 0`, the `.meta > span`
  pattern: the flex item can then shrink below its longest word, and the page's
  `overflow-wrap: break-word` breaks a 160-character word, so it cannot widen the page
  (Ruling 509's aim).

## 7. German

- **Ruling 547 — German words.** «Hinweis» (field and section), «Anzeigen bis», the
  band's label «Hinweis des Vereins», and «Dieser Hinweis ist am 12. August 2026
  abgelaufen und wird nicht mehr angezeigt.». The help's example is quoted with «», as
  Swiss German writes it.

## §8 Review (note)

The review found no defect in the notice. One reasoning in Ruling 482 does not hold: a
notice of the full 160 characters takes about three lines in the page column at
1280px, not one. Folding line breaks is still right (one paragraph, no empty lines),
and the band wraps cleanly at every width.
