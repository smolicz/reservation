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
