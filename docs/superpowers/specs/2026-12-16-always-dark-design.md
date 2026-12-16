# Round 40: always dark

Status: spec. Rulings 528–537. No questions were asked; every open point is decided
below as a ruling.

## 1. Why

Round 10 gave the club two choices for dark mode: follow the device, or always light
(for logos and covers that do not suit a dark page). The opposite case is missing: a
club whose logo is light on dark, whose pictures are night skies or campfires, or which
simply wants its pages dark (a youth club, an astronomy group, a band). Website builders
let a site be dark as its own design, not only as the visitor's setting. The dark
palette exists already (it serves dark devices and the editor's dark preview, through
`data-mode="dark"`), so the choice costs little.

## 2. What changes

- **Dark mode** gets a third choice, **Always dark**.
- With it, every members' page is dark on every device: the same dark palette the
  editor's dark preview shows.

## 3. Rulings

- **Ruling 528 — the choice.** `Appearance.DarkMode.ON = "on", _("Always dark")`, after
  `AUTO` and `OFF`. The field keeps `max_length=4`; the migration only changes the
  choices (also on `EarlierLook` and `SavedStyle` if their field lists choices; they
  store the key). The help text becomes «Phones and computers set to dark mode get a dark
  version of the pages. Choose “Always light” if your logo or cover picture does not
  suit a dark page, or “Always dark” if the club's look is dark (your logo must then read
  on a dark background).»
- **Ruling 529 — the Theme.** `Theme.dark_mode: bool` becomes `Theme.mode: str`, one of
  `"auto"`, `"light"`, `"dark"`; templates and the context processor read it.
  `theme_css` for `"dark"` is the dark palette only (`css_for_mode("dark", only=True,
  text=True)`, as `"light"` does for always light).
- **Ruling 530 — the page.** `base.html` sets `data-mode="dark"` on `<html>` when the
  mode is dark (preview mode still wins: the editor's light preview stays light). `site.css`
  gets `:root[data-mode="dark"] { color-scheme: dark; }` so form controls and scroll bars
  are dark too, and the picture dimming the device-dark pages have (thumbnails, the
  session hero, the cancelled hero) for `data-mode="dark"` as well, so a forced-dark
  page looks exactly like a device-dark one.
- **Ruling 531 — the browser colour.** With always dark, one `<meta name="theme-color">`
  with the dark header colour (no media variants); the web manifest's `theme_color` and
  `background_color` are the dark ones.
- **Ruling 532 — what stays light.** Emails (mail apps choose for themselves), the
  printable programme, the poster, the share picture, print of any page (`@media print`
  already forces light where it matters; the builder checks), the organiser area (it
  follows Django's own setting) and `500.html` (standalone).
- **Ruling 533 — the editor's previews.** Both previews stay, light and dark, so the
  organiser can compare; with always dark the light preview's heading reads «Light mode
  (not shown)» and with always light the dark preview's heading reads «Dark mode (not
  shown)», so the organiser sees which one families get. The order stays light first.
- **Ruling 534 — styles and earlier looks.** `dark_mode` is already in `LOOK`; a style
  or earlier look keeps «on» like any value. The earlier-look description names it
  «Always dark», as it names «Always light».
- **Ruling 535 — the ready-made styles.** Unchanged (all follow the device).
- **Ruling 536 — contrast.** The dark palette already meets 4.5:1 for every club colour
  (rounds 1 and 10 tests); nothing new is computed.
- **Ruling 537 — the cover's colour suggestion and logo plate.** Unchanged: the logo
  plate in the coloured header (white behind the logo) also serves dark pages.

## 4. Words

| English | German |
| --- | --- |
| Always dark | Immer dunkel |
| Phones and computers set to dark mode get a dark version of the pages. Choose “Always light” if your logo or cover picture does not suit a dark page, or “Always dark” if the club's look is dark. | (the builder extends the existing German help with: … oder «Immer dunkel», wenn der Auftritt des Vereins dunkel ist.) |
| Light mode (not shown) | Heller Modus (nicht angezeigt) |
| Dark mode (not shown) | Dunkler Modus (nicht angezeigt) |

## 5. Tests (minimum)

- The choice, help text, migration; `Theme.mode` for each value.
- Always dark: `data-mode="dark"`, one theme-color meta with the dark colour, the
  manifest's dark colours, the dark CSS only; preview mode still overrides.
- Always light and follow the device unchanged (existing tests pass).
- The previews' headings in each mode.
- Earlier-look description «Always dark».
- Emails and the programme unchanged.
- Browser check: home, session page, sent page at 390 and 1280 with always dark, light
  device and dark device: identical dark rendering; form controls dark; axe 0
  violations.

## 6. Builder check

A read-only builder check compared the spec with the code. Its findings are decided here;
where a ruling below differs from §3, this section wins.

- **Ruling 538 — `Theme.mode`.** Ruling 529 stands: `mode: str = "auto"` (one value,
  never a contradictory pair of flags); any unknown stored value reads as `"auto"`, as
  today. Six references change, no test.
- **Ruling 539 — no new site.css rules for the page.** `:root[data-mode="dark"]` already
  carries every rule the device-dark block has (status colours, lines, shadow, picture
  dimming), and the inline theme CSS from `css_for_mode("dark", only=True, text=True)`
  sets `color-scheme: only dark` on `:root` without a media query. Ruling 530's new
  rules are dropped; `base.html` only sets `data-mode="dark"`, and adds
  `<meta name="color-scheme" content="only dark">` as always light adds `only light`.
- **Ruling 540 — print is always light, in every mode.** Today nothing makes a dark page
  light on paper: a family whose phone is dark could print light text on white paper
  (browsers leave out backgrounds by default). The theme CSS of every mode ends with
  `@media print{:root{color-scheme:light;<the light colours>}}`, and `site.css` wraps its
  `:root[data-mode="dark"]` block and the device-dark block in `@media not print` /
  `screen` so the status colours do not stay dark (about 20 bytes, within round 38's
  cap). This replaces Ruling 532's mistaken «already forces light».
- **Ruling 541 — the manifest.** With always dark, `theme_color` is the dark header
  colour and `background_color` the dark page colour.
- **Ruling 542 — the preview headings.** From the saved value, server-side only (the
  editor's script is pinned and the live note for «off» already exists): «Light mode (not
  shown)» when always dark is saved, «Dark mode (not shown)» when always light is
  saved. They update on the next save; the spec accepts that.
- **Ruling 543 — the earlier-look label.** `_DIFFERENCES["dark_mode"]` gains
  `"on": pgettext_lazy("earlier look", "Always dark")`, a msgid with that context.
- **Ruling 544 — migration.** `0016` (or the next free number after round 38's) alters
  only `Appearance.dark_mode` (choices and help); `StoredLook` has no choices. The tests
  pinning the old help text (`test_dark_mode_editor.py`) change with it.
- **Ruling 545 — logos on a dark light-header.** Ruling 537 holds only for the coloured
  header, which puts a white plate behind the logo. With the light header, always dark
  shows the logo on the dark header colour, as a dark device does today. The help text
  says so: «Always dark» suits a logo that reads on dark.
- **Ruling 545a — the headings after a failed save.** (Builder.) Ruling 542 reads the
  headings from the saved value. After a save that fails, the form, the dark-mode note and
  the first previews show the typed choice; the headings follow that same value, so the page
  never contradicts itself. On every other load it is the saved value.
- **Ruling 545b — print, in practice.** (Builder.) Three details of Ruling 540. (1) site.css's
  `:root:not([data-mode]) { color-scheme: light dark; }` goes into the screen-only block too:
  it outweighs the theme's `:root` in specificity, so on paper a dark device would otherwise
  keep the dark colour scheme for the browser's own colours. (2) The editor's previews carry
  no print block: they are never printed. (3) The change costs 91 bytes, not 20, past round
  38's cap: site.css is 19885 bytes and the cap is raised to 20200 (it also stays under
  test_cover_home's own 20000).

## 7. Review of rounds 40 and 41 (Rulings 655–657)

A code review of the always-dark, few-places and card-style diffs found no bugs. It
found one minor problem and two nits, decided here. They are built after round 42
lands, because the help text needs a migration and round 42 takes number 0019.

- **Ruling 655 — the logo advice names its header.** The help text said, with no
  condition, that with «Always dark» the logo must read on a dark background. But the
  coloured header's white plate, the home-screen icons, emails and print all keep the
  logo on white. A white logo chosen on that advice would vanish in all of them. The
  help text now ends: "…or “Always dark” if the club's look is dark (with the light
  header, your logo then sits on a dark band and must read on dark)." This matches the
  README and Ruling 545. A migration (0020) carries the new help text, and the German
  follows.
- **Ruling 656 — each preview shows what that device gets.**
  - Always light forces the dark preview light, so "Dark mode (not shown)" stood above
    the light page that dark devices *do* get. Always dark did not force its light
    preview, so it showed a palette nobody gets.
  - Now both follow one rule: each preview shows what a device in that mode gets. Always
    dark forces the light preview dark, as always light already forces the dark one
    light.
  - The heading of the preview that is forced says so: "Dark mode: shows the light
    page" and "Light mode: shows the dark page". German: «Dunkler Modus: zeigt die
    helle Seite» and «Heller Modus: zeigt die dunkle Seite».
  - The "(not shown)" msgids go. The README sentence follows: "Both previews stay: each
    shows what a phone in that mode gets."
- **Ruling 657 — the bold outline's colour.** README and the Translators comment said "a
  thick dark outline". In dark mode the bold outline is the light text colour. Both now
  say "a thick outline in the text colour".
