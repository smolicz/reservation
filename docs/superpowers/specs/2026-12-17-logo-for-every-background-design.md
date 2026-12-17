# Round 77: a logo for every background, one edge on a laptop

Two things the tour saw on the families' home page that a club would notice on its first
day: a dark logo disappears on a dark page, and on a laptop the welcome card ends at a
different right edge from everything under it.

## 1. A dark logo stays readable on a dark page (Ruling 3201)

The demo's logo (red disc, dark blue «FV Sonnenberg» on a transparent background) is
readable in the header only where the header gives it a light plate (the club-colour
header). On the dark welcome card («Always dark», or a device in dark mode) and on the dark
band under a light header, the blue words vanish (tour shots 17-glow-dark-zoom.png,
25-alwaysdark-home-laptop.png).

- The builder check finds how the header decides on its plate today (logo colours from
  round 3? a fixed rule per header style?) and what the app knows about a logo: its main
  colours (round 3 swatches), whether it has transparency, how dark it is.
- Rule: wherever a logo with transparency is drawn on a dark surface (dark welcome card,
  dark header band, dark email? no, emails are light only), and the logo itself is mostly
  dark (its main colours' contrast with that surface below 3:1), it sits on the same light
  plate the club-colour header uses. A light logo (white words) on a dark surface gets no
  plate. Decided once on the server from the logo's colours, stored or cached with the
  logo, exposed on the Theme as `logo_needs_plate_on_dark` (name to be set by the check).
- Light pages: unchanged.
- The editor's previews show the same (the dark preview).

## 2. One right edge on a laptop (Ruling 3202)

At 1280 in the cards layout the welcome card is 42rem wide while the spotlight, the month
box and the card grid are 72rem (tour shot 43-home-1280-half.png): the welcome card ends
about 350px short of everything under it. In the list layout the builder check measures
the same.

- The welcome card takes the full width of the column the sections under it use, in both
  layouts; its text keeps a reading measure (about 65 characters a line) inside it, so a
  long welcome does not run 1100px wide. With a logo, the logo stays at the start.
- The beside layout (round 58, Rulings 1427–1445, and round 73's 2070) is a grid of its own
  and already spans the column (3228).
- On a phone nothing changes.

## 3. Picture cards and empty columns (Ruling 3203, declined)

A month with two sessions fills two of the three card columns at 1280, leaving the third
empty. The grid keeps its columns, so cards line up from month to month and a card never
stretches to half the page; the empty column is the grid's rhythm, not a gap.


## 4. The builder check (Rulings 3221–3228)

- **3221 — knowing a dark logo.** The server knows nothing of a logo's colours today (the
  round 3 swatches are drawn in the browser). New `logo_needs_plate_on_dark(data) -> bool`
  in `theming/logo.py`, using the upright, shrunk RGBA image that `theming/icons.py`
  already opens (`_open_logo`, moved or re-exported so logo.py can use it):
  not drawable → False; fewer than about 2% of pixels transparent (alpha < 128) → False
  (it carries its own background; a JPEG always does); else, among the ink pixels
  (alpha ≥ 128), the share whose contrast with the dark card colour (`palette` DARK_CARD)
  is below 3:1; True when that share reaches a threshold calibrated on the demo logo (red
  disc, dark blue words: must come out True) and on a white-on-transparent logo (must come
  out False). A few milliseconds at save time.
- **3222 — stored once.** `Appearance.logo_dark_plate = BooleanField(null=True,
  editable=False)`, migration `theming/0030_logo_dark_plate` with a RunPython step that
  computes it for a logo already saved (null = not known = no plate). Set beside
  `logo_type` when a logo is saved, reset when it is removed. Not in LOOK. A logo chosen
  but not saved shows in the previews (Ruling 3022) without a plate until it is saved:
  accepted, and said in one line of the README's notes on the editor.
- **3223 — on the Theme:** `logo_plate` (a logo and `logo_dark_plate`).
- **3224 — the plate, only where it is dark.** In the theme's generated CSS, only when
  `logo_plate`: inside the dark `@media (prefers-color-scheme: dark)` part of `Theme.css`
  and in `css_for_mode("dark", …)` (so «Always dark» and the editor's dark preview get it),
  `.brand img,.welcome>img{background:#fff;padding:4px;border-radius:min(var(--radius),8px)}`
  (the coloured header's own plate, site.css:88). Never in the light CSS: the programme
  and the poster stay as they are. The child combinator keeps the beside cover's picture
  out. Themes without the flag emit their CSS byte for byte as today (Rulings 1524, 2325).
- **3225 — the help text.** The dark mode help's «(with the light header, your logo then
  sits on a dark band and must read on dark)» is no longer true for a dark logo. It ends
  «… or “Always dark” if the club's look is dark. A dark logo gets a white plate on dark
  pages.» (new msgid; German by the main session). Ruling 545 is amended: with the light
  header, «Always dark» shows a dark logo on its plate.
- **3226 — one edge.** The list layout already spans the column; only cards.css limits the
  welcome card (34rem, then two columns' width from 55rem, Ruling 327). After the 55rem
  block cards.css gains `.welcome,.subscribe{max-width:none}` (the pinned rules stay
  untouched; the later rule wins), so the welcome card and the calendar card end at the
  grid's right edge. Ruling 327 is replaced for both.
- **3227 — a reading measure.** `.welcome>p,.welcome-words{max-width:65ch}` in cards.css
  (≈ 50 bytes; cards.css 3108/3500). The list layout with a wide spotlight (main 64rem)
  keeps an unlimited measure: known, deferred (welcome.css is round 74's).
- **3228 — the beside layout** already spans the column from 48rem (cover.css). Unchanged.
