# Round 82: dark pages that keep the club's colour

The critique of round 79 found that dark mode is where looks break: the club colour in the
header turns muddy (rust became #43251e brown, amber an olive-brown), the edge shape runs
into a grey-brown notice band and disappears, and the «Club colours» duo-tint cover is the
brightest, greyest block of the dark page. The builder check (findings 3721–3730) measured
today's colours, prototyped all three changes in a copy and confirmed that light pages stay
pixel-identical.

## 1. The dark header keeps its colour (Ruling 3701)

Today (theming/palette.py `_dark`) the coloured header in dark mode is 30% of the club
colour in the page colour, lifted until it is 1.2:1 from the page: chroma falls to about
0.04–0.08 and lightness to about 0.3, so every colour turns brown-grey.

- The dark header is worked out in OKLCH: the club colour's hue; its chroma as the sRGB gamut
  allows at the new lightness; lightness the lowest of three: the club colour's own, 0.45, and
  the highest at which the header's text (#e7ecea) reads at 4.5:1.
- **The 0.45 cap (3701a).** Without it most dark headers equal the light ones (L about .5), the
  brightest, most saturated block of a dark page. Dark themes calm large coloured areas; 0.45
  keeps the colour plainly the club's (rust stays rust, blue stays blue) while sitting a step
  below the light header.
- A grey club colour (chroma < 0.02) stays grey: no hue is invented.
- **Floor (3701b).** The header stays at least 1.2:1 from the page (as Ruling 2 of the header
  style required) and now also at least 1.5:1 from the card colour, because the notice band
  under it becomes the card colour (3702); a black club colour gives a mid-dark grey.
- The header's text keeps today's rule (it already passes; by construction at least 4.5:1).
- Nothing else follows: dark links, buttons, chips and the second colour have their own
  colours; the email, share picture, link card and icons use the light palette. The meta
  theme colour (always dark) and the look thumbnail read the palette and follow by
  themselves. Light palettes do not change at all.
- The OKLCH conversion (Ottosson's OKLab, the standard sRGB transfer) lives in palette.py,
  which already holds contrast, mix and stepping.

## 2. The notice band does not swallow the edge (Ruling 3702)

- On dark pages the notice band is the card colour (`:root .notice-band{background:var(--card)}`,
  which beats site.css's `.notice-band`), so the header and its edge shape (curve, slant,
  wave) stand 2.6–3:1 from it instead of 1.0–1.7:1. Without an edge the band was as muddy, so
  the rule does not depend on the edge.
- The rule is in the theme's dark CSS only when the club has a notice: a look without a notice
  is byte-for-byte as before. A notice that ends at midnight leaves the rule behind until the
  next save; it styles nothing then.
- site.css and edge.css do not change. Light pages do not change.

## 3. The duo tint on dark pages (Ruling 3703)

Today the «Club colours» cover keeps its pale ground (25% colour in white) on dark pages and
is only dimmed to .85: mean luminance 0.375, the brightest block of the page.

- On dark pages the duo's ground is an off-white with a hint of the club colour
  (`color-mix(in oklab, var(--accent) 10%, #cfccc6)`), its deep layer the club colour in black,
  and the whole cover is dimmed to .7.
- **The deep layer (3703a)** is the club colour at 30–45% in black: the builder picks the highest
  share that keeps the cover's mean luminance at most 0.25 on the check database at 1280 (30%
  gave 0.176), so the club colour shows in the darks as much as the brightness allows.
- **Dimmer than the other pictures (3703b).** The duo is dimmed to .7, not .85 like photos: its
  ground is light by design, and at .85 the off-white would have to be a grey. The aim is the
  reading of the page, not the number: the cover is no brighter than the page's other
  pictures and at most about 0.25 mean luminance.
- tint.css may grow to 1400 bytes. Light pages, «always light» and forced colours are as
  before.
