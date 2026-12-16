# Round 31: a header with the logo alone

Status: spec. Rulings 351–358. No questions were asked; every open point is decided
below as a ruling. Built after round 30 (larger text), because both add a migration to
`theming`.

## 1. Why

Many club logos already contain the club's name: a crest with the name round it, or a
wordmark. The header of every member page shows the logo at 40 px with the club name
beside it, so such a club reads its name twice, and the logo stays too small to read.
Site builders treat this as the usual case: Squarespace shows a logo in place of the
site title, and designers write guides for putting the title back
([by Crawford](https://by-crawford.squarespace.com/blog/how-to-add-a-site-title-next-to-your-logo-on-squarespace)).
The club's own emails already show the logo alone, with the club name as its
alternative text (`signups/templates/signups/email/base.html`).

For screen readers the name must not be lost: a linked logo's alternative text is the
link's name, and for a logo the organisation's name is enough
([University of South Carolina](https://sc.edu/about/offices_and_divisions/digital-accessibility/toolbox/best_practices/alternative_text/logo-alt-text/),
[HTMHell](https://htmhell.dev/adventcalendar/2024/1/)).

## 2. What the organiser sees

Below the logo on the Appearance page, a new tick box:

> **Logo only in the header**
> Tick this if your logo already contains the club name. The header then shows the logo
> larger, without the name beside it; screen readers still read the name. Without a logo
> the header shows the club name.

The previews follow the tick at once. Members see a header with the logo alone, 56 px
tall instead of 40 px.

## 3. Rulings

- **Ruling 351 — the field.** `Appearance.logo_alone`, a `BooleanField`, default `False`;
  migration `theming/0013_logo_alone` after round 30's `0012_text_size`. It sits in the
  form right after the logo's own fields (upload, remove) and before the club name, for
  every user who can change the page; a view-only user sees it as text, like the others.
- **Ruling 352 — not part of the look.** Like the logo and the club name it is part of the
  club's identity, not its style: it is not in `LOOK`, not recorded in earlier looks, not
  set by ready-made styles, and changing it does not count for the first-steps card.
- **Ruling 353 — only with a logo.** With no logo saved (or the logo removed in the same
  save) the header shows the club name as today, whatever the tick says. The tick is kept,
  so a new logo later brings the choice back.
- **Ruling 354 — the markup.** With a logo and the tick, the brand link holds only the
  image, with `alt="{{ club_name }}"` (the name in use, so the default when the field is
  blank) and `height="56"`; the `<span>` with the name is left out, not hidden, so nothing
  is read twice. Without the tick the markup stays byte-for-byte as today.
- **Ruling 355 — the size.** A class on the link (`brand-alone`) sets the image to 56 px
  tall, `width: auto`, `max-width: 100%` and `object-fit: contain`, so a very wide wordmark
  shrinks to the header's width instead of scrolling sideways. The coloured header's white
  plate behind the logo stays.
- **Ruling 356 — where it applies.** Every page that uses the member header: the home
  page, session pages, the sign-up pages, the privacy page, the error pages that use the
  header, and the editor's previews. Not the printed programme, the poster, the share
  picture, the link card or the home-screen icons: they name the club in text, where a
  logo may be too small or missing.
- **Ruling 357 — the previews.** The editor's script sends the tick to the previews as
  `logo_alone=1` (or nothing), like the club name; the preview view reads it. A logo
  chosen but not yet saved does not show in the previews today, and that stays.
- **Ruling 358 — scope.** One field, one template branch, one CSS rule, the preview
  parameter, the README and German. The emails need nothing: they already show the logo
  alone.

## 4. Tests

- Model and migration: default `False`; the migration follows `0012_text_size`.
- Form: the field's place (after the logo's fields, before the club name), label and help.
- Header: with a logo and the tick, no name span, `alt` equal to the name in use (also with
  a blank club name), `height="56"`, the `brand-alone` class; without the tick the header
  is byte-for-byte as before; without a logo the tick changes nothing.
- CSS: the rule exists and keeps `site.css` under its cap.
- Not a look: not in `LOOK`, an earlier look is not recorded when only the tick changes,
  the first-steps card does not count it.
- Previews: `logo_alone=1` in the preview address shows the logo alone; the script sends
  it (string pins on the script, within its size cap).
- German: label and help.

## 5. Out of scope

- A logo size slider or other sizes.
- A different logo for dark mode.
- Logo alone on the printed programme, the poster or the pictures.

## 6. Numbers

At 390 px the header's inner width is about 358 px. A 56 px tall logo fits whole up to an
aspect ratio of about 6.4:1; a wider one shrinks with `max-width: 100%`.

## 7. Builder check (folded in before planning)

A read-only check against the code after round 28; rounds 29 and 30 taken into account.

1. **One template.** The member header is only in `signups/templates/signups/base.html`;
   every member page and the 404 and CSRF pages extend it. `500.html` has no header.
   Wrap the whole brand link in `{% if theme.logo_url and theme.logo_alone %}…{% else %}`
   with the old line unchanged inside the `else`, so tests that pin the old markup hold.
2. **No logo** is `theme.logo_url is None`; removing the logo in the same save clears
   `logo_type`, so the next page shows the name (Ruling 353) with no extra code.
3. **CSS.** `.brand-alone img { height: 56px; max-width: 100%; object-fit: contain; }`
   after `.brand img`; equal specificity, later wins; `width: auto` carries over. A
   percentage `max-width` clamps a flex item's minimum size, so no `min-width: 0` is
   needed. In the coloured header the white plate's 4 px padding is inside the 56 px
   (`box-sizing: border-box`), so the logo itself is 48 px tall there. A very wide logo
   can reach the header pattern's strip, which sits behind it: harmless.
4. **Form and fieldsets.** In `Meta.fields` the field goes after the look fields (tests
   pin `Meta.fields[:len(LOOK)] == LOOK`), before `club_name`; its place on the page
   comes from `get_fieldsets`: `[*LOOK, *logo, "logo_alone", "club_name", …]`. The model
   field goes after `club_name`. A view-only user sees Django's yes/no icon, not text.
5. **Theme.** `Theme.logo_alone: bool = False`, set in `theme_from`. The cached
   appearance carries the new field; saving clears the cache.
6. **Script.** The tick joins the fields read at the top of the preview code and the
   change listeners of the cover focus and remove box (a checkbox fires `change`). The
   script has about 176 bytes left under its cap and round 30 adds to it: raise the cap to
   16384 bytes in the three tests that pin it if needed (round 30 §8 allows 1024-byte
   steps), with the reason in the tests' comments.
7. **`site.css`** has about 214 bytes left before round 30; the rule is about 73 bytes.

### Rulings from the check

- **Ruling 357 (amended) — the previews.** The script always sends `logo_alone=1` or
  `logo_alone=0`; the preview view changes the saved value only when the parameter is
  present, so a preview address without it (the email preview, a direct link) shows the
  saved choice. The page's first preview addresses (built on the server) carry the saved
  value the same way.
- **Ruling 359 — first steps.** The look step already counts any save of the Appearance
  page (the admin's change log), so ticking the box and saving counts too, like saving
  the club name. Ruling 352 holds for the look fields themselves: the tick alone, set
  without the admin, does not count. The test sets it through the model.

## 8. After the build

The builder's browser check found two older problems, fixed with this round:

- **Ruling 438 — the logo once.** A logo with no welcome text and no cover picture is in
  the header already; the home page no longer repeats it in a card of its own. With
  welcome text, or over a cover (where it marks the club like a badge), the card stays.
- **Ruling 439 — a wide logo beside the name.** `.brand img` takes at most half the
  header's width (`max-width: 50%; object-fit: contain`): an 11:1 wordmark beside the
  name pushed the page 104 px sideways at 390 px. The logo alone (`.brand-alone img`)
  keeps the whole width. Checked at 320, 390 and 1280 px, light and dark: no sideways
  scroll.
