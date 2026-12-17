# Round 80: a status that speaks for itself

The critique found that the chips telling a family whether they can still come depend on
the club's colour: «Heute» is a filled pill in the club colour with an icon and looks like
the «Anmelden» button though it cannot be tapped; with an amber club colour «Heute» and
«Ausgebucht, Warteliste offen» are the same hue; with a green one «Heute» and «Noch 13
Plätze frei» are; and in every look «few places left» and «full, waiting list» share one
amber chip. A parent's first question — can we still come? — should be answered the same
way in every look.

## 1. Fixed meanings, not the club colour (Ruling 3501)

Each state has its own chip: a shape, an icon and a colour that never come from the club
colour: places free (quiet, outline), few places left (amber), full with a waiting list
(its own colour and the clock icon, different from «few left»), full without a waiting
list, called off (red), past (grey). Each colour reads at 4.5:1 as text and 3:1 as an edge
on every page background (plain, glow, paper, the four card styles), light and dark,
forced colours keep the words. The builder check finds the chips' markup and CSS and
proposes the exact colours; the families' and editor's previews follow.

## 2. «Today» is a label, not a button (Ruling 3502)

«Today» (and «Tomorrow», if it exists) is a quiet outlined or text label with its icon, in
the ink colour, never a filled club-colour pill.

## 3. «More sessions» show whether there is room (Ruling 3503)

The «More sessions» cards on a session page show the same availability chip as the home
page's cards, so a full session does not look open.

## 4. When the club colour is close to a status colour (Ruling 3504)

If the club colour's hue is within about 30° of a status colour's (amber, green, red), the
status chip keeps its icon and outline so that it cannot be mistaken for a club-coloured
element. The builder check says whether more is needed.

## 5. Builder check (Rulings 3521–3526)

A read-only builder check walked the code. Its corrections stand: only the day words
(«Today», «Tomorrow», «Happening now», `.chip-soon`) take the club colour; the other chips
already use fixed tokens (`--ok`, `--warn`, `--bad` in site.css), but «few left» and «full,
waiting list» share `--warn`, and «places free» is green, which clashes with a green club
colour. There is no «full without a waiting list» (the waiting list is always open), and
no chip for «called off» or «past» (those pages use notices): this round adds none (3525).
The session page's facts show no chip. The date chips (`_date_chip.html`, «Other dates»,
«All N dates», under picture cards) use the same classes and follow. The month overview,
emails, programme and poster show no status. The editor's home preview renders the real
home page and follows by itself. There are three card styles, and the card is #fff / #1b2225.

- **3521 — a new sheet, fixed colours.** `signups/static/signups/status.css`, linked in
  `signups/templates/signups/base.html` right after site.css (site.css and the theme's
  `<style>` stay byte for byte). Its own cap: 2300 bytes. Nothing in it reads `--accent`,
  `--second`, `--link`, `--accent-edge` or `--on-accent`. The tokens are repeated in the
  three blocks as site.css does (light; `prefers-color-scheme: dark` on screen without
  `data-mode="light"`; `data-mode="dark"` on screen), so print stays light:

  | state | class | icon | light fill / text / edge | dark fill / text / edge |
  |---|---|---|---|---|
  | places free (>3) | chip-free | users | none / var(--text) / var(--border) | same |
  | few left (1–3) | chip-few | alert | var(--warn-bg) / var(--warn) / #8f6400 | var(--warn-bg) / var(--warn) / #d6a02f |
  | full, waiting list | chip-wait | clock | #f1e8fb / #5a2a8c / #7b46b8 | #2c2140 / #dcc6f5 / #b394e2 |

  Every text ≥ 6:1 on its fill; every edge ≥ 3.15:1 on the darkest and lightest page
  background any look can give (67 light and 65 dark backgrounds computed over 8 club
  colours × tint × plain/glow/paper × second colours; the check's numbers are the test's
  expectations). Edges are borders, not inset shadows, so forced colours and print keep
  them. The words are unchanged; the threshold stays 3 (Ruling 580). Rulings 580/581's
  «the same amber, the people icon» and dates-on-one-card's «chip-wait for three or fewer»
  are superseded.
- **3522 — the day words as a quiet label.** `.chip.chip-soon{color:var(--text);background:none;box-shadow:none;padding-inline:0;font-weight:700}`
  in status.css (site.css's pinned rule stays; this one wins). Ink text, its icon in
  `currentColor`, no fill, no edge. Rulings 104/105 («filled with the club colour») are
  reversed.
- **3523 — «More sessions» show whether there is room.** The rows use `chips="all"`; a
  new context key `more_rows` pairs each session with its `places_left` from the rows the
  view already has (no new query); `more_sessions` keeps its type and order. Ruling 518
  («no day word, no places left») is reversed: these rows never have started, so they show
  «Today»/«Tomorrow» when it applies, the availability chip, and «Example».
- **3524 — no hue rule.** Fixed colours, icons and borders make a clash with the club
  colour impossible to mistake; a test asserts the sheet reads no club colour, and a
  screenshot with the amber club colour at 390 shows the three as different things.
- **3525 — no new chips** for «called off» or «past» (notices say it); `chip-ok` and
  `chip-bad` stay in site.css unused by the families' pages after this round.
- **3526 — the manage page.** «On the waiting list» (`.status-waiting`) takes the violet
  of 3521, so «waiting list» looks the same on every page; «waiting for confirmation»
  stays amber.
