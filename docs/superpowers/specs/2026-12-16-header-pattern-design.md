# Round 23: a pattern for the header — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here). The user asked for design work and
for clubs to shape their own look.

## 1. Problem

Clubs can choose colour, background, font, corners, header style and dark
mode. Many still end up with pages that look alike: a flat band with the
club name. A playgroup and a seniors' choir want a different feel, and the
quickest way to give a band character is a quiet pattern.

Research:
- 2026 roundups describe a turn to texture and restraint as an answer to
  generic, machine-made sameness
  ([Bubble: Web design trends](https://bubble.io/blog/web-design-trends/)),
  and to SVG shapes that loosen rigid layouts
  ([Elementor: Web design trends 2026](https://elementor.com/blog/web-design-trends-2026/)).
- The same sources warn that textured backgrounds can make text
  unreadable; text contrast must hold against the worst-case background
  ([DesignRush: Web design trends](https://www.designrush.com/trends/web-design-trends)).

## 2. What families see

On the members' pages the header band can carry a quiet pattern in a tone
of its own colour: **Dots**, **Waves** or **Confetti**. The pattern fades
out behind the club name and logo, so the name always sits on the plain
band. Without a choice nothing changes (**No pattern** is the default).

## 3. Rulings

- **Ruling 206 — the choice.** A new Appearance field `pattern` with
  `none` (default), `dots`, `waves`, `confetti`, shown on the Appearance
  page right after **Header**, as a select like the others. It is part of
  the look: earlier looks (round 16) keep it, the preview follows it live,
  and the first-steps look step counts it. The ready-made styles leave it
  as it is (as they do dark mode).
- **Ruling 207 — where.** Only the header band of the members' pages
  (`.site-header` in signups/templates/signups/base.html), in both header
  styles and both colour schemes; also on the error pages, which share the
  base. Not in emails (many mail programs drop background images), not on
  posters, share pictures or icons, not in the organiser area. Not printed.
  Gone in forced-colours mode.
- **Ruling 208 — how it is drawn.** Three static SVG tiles under
  `theming/static/theming/patterns/` (`dots.svg`, `waves.svg`,
  `confetti.svg`), each a single-colour shape set on a transparent tile
  (24–48 px), used as a CSS mask on a pseudo-element of the header filled
  with `var(--pattern)`. A second mask layer, a gradient, keeps the left
  part of the band clear (transparent to 35 %, full from 60 %; mirrored
  for right-to-left), so the club name and logo never sit on the pattern.
  No JavaScript; no extra request beyond the cached tile.
- **Ruling 209 — the colour never costs readability.** Each palette (light
  and dark) gets `pattern`: a blend of the band colour towards a contrast
  colour (on a light band: the club colour; on a coloured band: the
  band's text colour), starting at 18 % and stepping down by 1 % until the
  band's text keeps at least 4.5:1 against the blended colour (the worst
  case, should text ever cross the pattern). Below 6 % the pattern is
  dropped for that palette (`pattern` = the band colour). Tested for every
  preset and a sweep of club colours.
- **Ruling 210 — earlier looks and labels.** `pattern` joins `LOOK`;
  `EarlierLook` gets the field (migration, default `none`). Its label part,
  when patterns differ in the row: "No pattern", "Dots", "Waves",
  "Confetti" (context "earlier look": "Dots pattern" etc. is not needed;
  the words are distinct).
- **Ruling 211 — the preview.** The Appearance preview iframes (light and
  dark home page) use the form's unsaved pattern, like the other look
  fields (`preview_appearance`).
- **Ruling 212 — motion and size.** The pattern does not move. The tile is
  sized in CSS pixels and scales with zoom; the band's height does not
  change.

## 4. Translations (German)

| English | German |
|---|---|
| Pattern | Muster |
| No pattern | Kein Muster |
| Dots | Punkte |
| Waves | Wellen |
| Confetti | Konfetti |
| A quiet pattern in the header band, in a tone of its own colour. It stays clear of the club name. | Ein dezentes Muster im Kopfbereich, in einem Ton seiner eigenen Farbe. Der Vereinsname bleibt frei. |

## 5. Tests (high level)

- The field, its default, the migration; the select on the Appearance page
  after Header, with the help text.
- The theme: `--pattern` for light and dark; contrast of the band text
  against it at least 4.5:1 for every preset × both header styles × both
  schemes and a sweep of 24 hues × 3 lightnesses; dropped below 6 %.
- The page: `site-header-pattern-<kind>` class only when not `none`; the
  CSS rules for mask, gradient, print and forced colours.
- The tiles: valid SVG, one colour, transparent background, no scripts,
  served by whitenoise.
- Earlier looks keep and restore the pattern; labels when patterns differ.
- The preview follows an unsaved pattern.
- First steps: a pattern alone completes the look step.
- Emails, posters, the share picture and the admin are unchanged.

## 6. Out of scope

Uploading one's own pattern; patterns elsewhere on the page; animated
patterns; a pattern in emails.

## 8. Builder check amendments (binding; they win over earlier sections)

The builder read the code at 6b504c9 and measured the colour rule with the app's own palette code
(scripts in the scratchpad, r23-check).

- **§8.1 The colour (replaces Ruling 209's targets).** Blending a light band towards the club
  colour left pale colours nearly invisible (1.04:1 at worst over a 72-colour sweep). New rule, a pure
  function `pattern_colour(header, on_header, ...)` in theming/palette.py, reusing `mix` and
  `contrast`, stepping by 1 %:
  - light-style band: blend towards the palette's `link` colour;
  - coloured band: try `on_header`, black and white as targets; for each, step from 18 % down to
    6 % until the band text keeps ≥ 4.5:1 against the blend; take the target with the highest
    pattern/band contrast;
  - minimum visibility `PATTERN_VISIBILITY = 1.15` (pattern against band); below it, or when no step
    keeps the text at 4.5:1, the palette has no pattern (`pattern` = band colour). Readability is
    never traded for visibility.
  Measured over all 288 palettes (6 presets and 72 colours, both header styles, both schemes): none
  dropped, lowest visibility 1.21. `Palette` gains `pattern`, set in `_light` and `_dark`.
- **§8.2 Where on the band (replaces Ruling 208's gradient).** A percentage of the full band put the
  name on the pattern on phones and left wide screens half bare. The pattern is drawn only in an end
  strip: `.site-header::before { position:absolute; inset-block:0; inset-inline-end:0;
  width:min(45%, 28rem) }`, with a second mask layer `linear-gradient(to right, transparent 0,
  #000 60%)`. `.site-header` gets `position:relative; isolation:isolate`, `.brand`
  `position:relative`, so the name paints above. The app has no right-to-left languages; the RTL
  clause is struck. The 4.5:1 rule remains the guarantee for a long name reaching the strip.
- **§8.3 Browser support.** Both `-webkit-mask-*` (with `-webkit-mask-composite: source-in`) and the
  standard `mask-*` (`mask-composite: intersect`), standard last; `mask-size` explicit (the tile's
  size). Everything inside `@supports ((mask-image: url(x)) or (-webkit-mask-image: url(x)))`, so a
  browser without masks shows the plain band, never a solid slab. Tiles carry explicit `width`,
  `height` and `viewBox`.
- **§8.4 Serving.** No site-wide CSP exists (only the picture responses set one); a future
  `img-src 'self'` would cover the tiles. Tiles are ordinary static files, referenced from site.css as
  `url("../../theming/patterns/dots.svg")`; no claim about caching beyond that.
- **§8.5 Print and forced colours.** `@media print, (forced-colors: active) { .site-header::before {
  content:none; display:none } }` after the `@supports` block.
- **§8.6 Theme plumbing.** `_colours` gains `--pattern`; `Theme` gains `pattern` (validated against
  the choices, an unknown stored value falls back to `none`); base.html line 24 adds
  `site-header-pattern-<kind>` only when not `none`. Posters, emails and the admin have no
  `.site-header` and stay unchanged.
- **§8.7 Model and history.** `Appearance.Pattern` choices and field (default `none`, help text);
  `EarlierLook.pattern` (no choices, default `none`); a hand-written migration with the two
  `AddField`s only (`0007_pattern`, renumbered if another theming migration lands first).
  `LOOK = ("accent", "background", "font", "corners", "header", "pattern", "dark_mode")`, so the
  select follows Header. First steps needs no code change (it loops over `LOOK`), only a test.
- **§8.8 Admin, form, script.** forms.py `Meta.fields` gains `pattern` after `header`; admin.py
  `_CHOICES` and `_DIFFERENCES` gain it (labels "No pattern", "Dots", "Waves", "Confetti" in context
  "earlier look"); `_preset_named` ignores it, as it does dark mode; appearance-admin.js adds
  `"pattern"` to its field names (presets skip it, earlier-look buttons set it); the earlier-look
  button gets `data-pattern`. These admin edits are made after the round 16/17 fix wave is merged.
- **§8.9 German.** "Pattern" → "Muster"; help text: "Ein dezentes Muster im Band zuoberst, in einem
  Ton seiner eigenen Farbe. Der Vereinsname bleibt frei." (the catalogue already calls the header
  "das Band zuoberst").
- **§8.10 Tests.** As §5, made concrete: model defaults and choices; the select's order (header,
  pattern, dark mode) with help; text contrast ≥ 4.5:1 and visibility ≥ 1.15 (or dropped, then equal
  to the band) over presets × styles × schemes and the 72-colour sweep; presets ≥ 1.2; blend never
  below 6 %; the class only when not `none` (home, session, 404 page); `--pattern` in the light and
  dark CSS; site.css string checks for the `@supports` block, both composite forms, print and forced
  colours; tiles parse as SVG with size attributes, no script, image, href, style or event
  attributes, no full-tile background; whitenoise serves them as `image/svg+xml`; earlier looks keep
  and restore the pattern, label only when patterns differ, `data-pattern` on the button; the preview
  follows an unsaved pattern and ignores an invalid one; presets leave it; a pattern alone completes
  the look step; poster, email and admin unchanged. Mask rendering itself is checked in Chrome
  (screenshots at 360 px with a long club name, and at 1440 px), not in Python.
- **§8.11 Placement.** New files where possible; site.css gets one delimited "Header pattern" block
  before the print section; base.html one line; theming/admin.py two small hunks and change_form.html
  one attribute, after the fix wave. No edits to signups/views.py, urls.py, admin.py, _meta.html or
  the email templates (rounds 20 and 22).

## 9. Final review follow-ups (binding)

- **Ruling 262 — honest help text.** On a phone a long club name reaches the
  pattern (it stays readable). The help text says what happens: "A quiet
  pattern at the end of the header band, in a tone of its own colour. It
  fades out towards the club name." German: "Ein dezentes Muster am Ende
  des Bands zuoberst, in einem Ton seiner eigenen Farbe. Zum Vereinsnamen
  hin wird es schwächer." (A model help-text change: migration
  `theming/0008_alter_appearance_pattern`; round 25's layout migration
  becomes 0009.)
- **Ruling 263 — the strip sits on the physical right.** The fade is drawn
  "to right", so the strip uses `right: 0`, not a logical inset, and cannot
  fade the wrong way in a right-to-left page.
- **Ruling 264 — say when a colour drops the pattern.** For a few saturated
  colours on the club-colour band the pattern would be too faint and is
  left out. The Appearance page then shows a note under the field: "With
  this club colour the pattern would hardly show, so it is left out."
