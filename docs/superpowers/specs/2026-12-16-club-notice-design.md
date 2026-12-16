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

(Filled in after the read-only builder check.)
