# Round 62: a cover in the club's colours

Date: 2026-12-16. Rulings 1801–1815; builder check 1821–1845 (§3); built 1850a… (§4).

## 1. Why

A club's cover is often a phone photo: bright T-shirts, a car park, a sky that has nothing to
do with the club's colours. Site builders let the owner tint such a picture in the brand's
colours, most often as a *duotone* that maps the photo's shadows and lights onto two colours.
The tint is applied as a filter in the browser, so the file itself is never changed. Tinted,
any photo looks as if it belongs to the site, and a busy picture calms down.

This round gives the cover picture that choice: as taken, a soft tint in the club colour, or
the club's two colours.

## 2. Rulings

- **1801 – The choice.** A new field «Colours of the picture» in the cover section of the
  editor, right after «How the picture sits». It has three values:
  - **As taken**, the default. The picture is unchanged, as today.
  - **Soft tint.** The photo keeps its light and shade, and its colours lean towards the
    club colour.
  - **Club colours.** A duotone: the photo's dark parts take a deep shade of the club
    colour, its light parts a pale shade of the second colour. Without a second colour, the
    light parts take a pale shade of the club colour.

  The help says «Drawn by the browser: the file stays as it is, and link previews show it as
  taken.».
- **1802 – Not part of a look.** The tint belongs to the picture, as its focus and how it
  sits do. Saved styles, planned looks, earlier looks and look codes neither carry nor change
  it. A ready-made style leaves it alone. «Try a new look» does not draw it.
- **1803 – Only where the picture is drawn on the page.** The tint shows on the home page's
  cover in every style (band, large, beside) and in the editor's home previews. It does not
  show in these places, which use the file as it is:
  - the editor's two crop frames («On wide screens», «On phones»);
  - the share picture, the link card and the poster;
  - print, where the cover is hidden anyway.
- **1804 – How it is drawn.**
  - **Where the rules go.** The rules live in `signups/static/signups/tint.css`. The file is
    linked from home.html's scripts block, after cover.css, when the tint is not «As taken».
    It is linked from nowhere else: `_meta.html` and the cover views stay as they are.
  - **The wrapper.** The cover wrapper gets the class `cover-soft` or `cover-duo`. It gets
    `position: relative; isolation: isolate` and no `z-index`, so the welcome card that rests
    on it still paints above it.
  - **The layer.** An `::after` layer (`content: ""; position: absolute; inset: 0;
    pointer-events: none`) lies over the picture.
  - **Duotone (`cover-duo`).** The wrapper's background is the pale colour, which replaces
    site.css's placeholder `var(--border)`. The picture is grey and multiplied onto it:
    `filter: grayscale(1) contrast(1.1); mix-blend-mode: multiply`. The `::after` layer is the
    deep colour with `mix-blend-mode: screen`, so the shadows ramp smoothly from the deep
    colour up to the pale one. `lighten` would flatten every shadow below the deep colour
    into one blotch (1823).
  - **Soft tint (`cover-soft`).** The `::after` layer is the club colour with
    `mix-blend-mode: color` at about a third of its strength.
  - **The colours.** They are mixes of the palette's own custom properties, per mode, so
    nothing new goes into `Theme.css`:
    - deep: `color-mix(in oklab, var(--accent) 65%, #000)`;
    - pale: `color-mix(in oklab, var(--second, var(--accent)) 25%, #fff)`.

    `--second` is only defined when the club has a second colour. The fallback form is the
    one site.css already uses.
  - **Guards.** Every rule sits inside `@media screen` and an
    `@supports (color: color-mix(in oklab, red, red))` guard. Without colour mixes, the
    picture shows as taken; in print the cover is hidden anyway.
  - **Forced colours.** The browser would turn the layer into an opaque system colour, so a
    `@media (forced-colors: active)` block resets it: no layer, the placeholder background,
    and the picture unfiltered and unblended. The sheet does not gate on
    `forced-colors: none`, because a browser that lacks the feature would then never show
    the tint (1824).
  - **Size.** At most 1,000 bytes.
- **1805 – Dark mode (a deliberate exception to Ruling 1408).** site.css dims the picture in
  dark mode with two rules of specificity (0,3,1):
  - `:root:not([data-mode="light"]) .cover img { filter: brightness(.85); }`, inside
    `@media screen and (prefers-color-scheme: dark)`;
  - `:root[data-mode="dark"] .cover img { filter: brightness(.85); }`, inside
    `@media screen`.

  A plain `.cover-duo img` would lose to them and drop the grey. tint.css therefore repeats
  both, with `.cover-duo` in place of `.cover`, in the same media, with
  `filter: grayscale(1) contrast(1.1) brightness(.85)`. The soft tint keeps site.css's
  dimming; its layer sits above the dimmed picture and is not dimmed itself.
- **1806 – The page without a tint.** With «As taken», every page is byte for byte as before.
- **1807 – The editor's previews.**
  - Choosing a tint reloads the home previews with it, the way «How the picture sits» does.
  - `_CHOICES` gets `cover_tint`, so the preview checks it against the three values. The
    preview's `Appearance(...)` copies the saved `cover_tint`, the `text` dict that refills
    the previews after a failed save carries it, and the placeholder cover for a new file
    gets it (Ruling 1440e).
  - In appearance-admin.js, `cover_style` and `cover_tint` are handled as one list of
    cover fields that reload the previews and are sent as parameters. That costs about 80
    bytes, so the script's cap rises from 16,700 to 16,800 in every test that pins it, and
    its pinned length and hash are updated where they are pinned (1827).
- **1808 – Accessibility.** The picture is decoration (`alt=""`). The welcome card is opaque in
  every card style, so no text ever sits on the tinted photo. Nothing moves.
- **1809 – Storage.**
  - **The field.** `Appearance.CoverTint` (NONE "none", SOFT "soft", DUO "duo") and the field
    `cover_tint`, `CharField(max_length=10, default="none")`, beside `cover_style`.
  - **The form.** The form field follows `cover_style` exactly: a select, where empty means
    unchanged.
  - **Not a look.** It is not in `LOOK`, as Ruling 1434 says of `cover_style`.
  - **The theme.** `Cover.tint` defaults to "none" and is filled by
    `cover_tint_of(appearance)`. An unknown stored value counts as none.
  - **What keeps it.** Removing or replacing the cover keeps the tint, and the sample flag is
    untouched (Ruling 1440a).
  - **Migration.** One theming migration, numbered after round 61's.
- **1810 – The German.** «Farben des Bilds»; «Wie aufgenommen», «Sanft getönt», «In den
  Vereinsfarben»; the help «Der Browser färbt das Bild: Die Datei bleibt, wie sie ist, und
  Link-Vorschauen zeigen es wie aufgenommen.». The main session writes it after the code
  lands.
- **1811 – Out of scope.** Session pictures (they are each session's own), other filters
  (blur, black and white alone), a tint strength slider, and tinting the files themselves.

- **1812 – The markup.**
  - home.html's two wrappers append
    `{% if theme.cover.tint == "soft" %} cover-soft{% elif theme.cover.tint == "duo" %} cover-duo{% endif %}`
    inside their class attribute.
  - The sheet's link is added last in the scripts block.
  - With «As taken» every tag renders empty.
  - The test that looks for the literal `<div class="cover cover-beside">` in the source is
    updated to the new form.
  - The new file's name does not contain «cover.css», since tests assert that this name is
    absent.

## 3. Builder check (folded in)

- **1821 – Dark-mode selectors.** Their specificity is (0,3,1). → 1805.
- **1822 – The wrapper.** `position: relative; isolation: isolate`, no `z-index`, the
  `::after` rules, and the wrapper's background overridden. → 1804.
- **1823 – Duotone blend.** `screen` instead of `lighten`. → 1804.
- **1824 – Forced colours.** An active reset instead of a `none` gate. The `@supports` guard
  is valid. Support: `mix-blend-mode` in Chrome 41, Firefox 32 and Safari 8; `color-mix` in
  Chrome 111, Safari 16.2 and Firefox 113. → 1804.
- **1825 – The pale colour.** `--second` is undefined without a second colour, so the pale
  colour uses the fallback form. → 1804.
- **1826 – Editor wiring.** The form field, the fieldset list in admin.py, `_CHOICES`, the
  preview's constructor, the `text` dict and the placeholder. → 1807, 1809.
- **1827 – Script bytes.** About 80 bytes in the editor script with the generic cover list.
  The cap rises to 16,800, and the pinned length and hash are updated (test_own_styles,
  test_card_style, test_motion, test_editor_sections). → 1807.
- **1828 – Never leaks.** Emails, the share picture, the link card, the poster, the manifest
  and the editor's crop frames never render the home cover markup. → 1803.
- **1829 – The theme.** `Cover.tint` and `cover_tint_of`. → 1809.
- **1830 – home.html.** Lines 4, 5 and 12. → 1812.
- **1831 – Tests.**
  - The band page stays byte for byte (OLD_COVER).
  - The literal for the beside wrapper is updated.
  - site.css is untouched, since it is pinned.
  - New absence checks for tint.css and the two classes.
  - tint.css has its own size pin.
  - A Ruling 1434 style test: `cover_tint` is not in `LOOK`, codes or saved styles.
- **1832 – Migration.** The latest is 0023 now. Number the new one after the rounds that land
  first. → 1809.
- **1833 – Existing rulings.** No conflict. 1805 is a stated exception to 1408. Colours
  suggested from the cover (design studio, Rulings 46 and 57) are read from the file and are
  unchanged.

## 4. What was built (Rulings 1850a–1850n)

**Files.** `theming/models.py` (`Appearance.CoverTint`, `Appearance.cover_tint`);
`theming/migrations/0026_cover_tint.py` (new); `theming/forms.py`; `theming/theme.py`
(`Cover.tint`, `cover_tint_of`); `theming/admin.py` (fieldset, `_CHOICES`, the preview, the
placeholder cover, the `text` dict); `signups/templates/signups/home.html` (the two wrappers
and the link); `signups/static/signups/tint.css` (new, 999 of its 1,000 bytes);
`theming/static/theming/appearance-admin.js`; `README.md`; `tests/test_cover_tint.py` (new)
and the re-pinned tests named below. site.css, cover.css, `_meta.html`, the cover views,
`Theme.css`, `LOOK`, the look codes, look-mix.js, look-code.js and the emails are unchanged.

**Tests** (`tests/test_cover_tint.py`, 98). The field, its three choices, label and help,
its place after `cover_style`; the migration and no missing migration. The form: the select
after «How the picture sits», saved, empty kept, an unknown value refused, kept when the
cover is replaced or removed, the sample flag untouched, no earlier look recorded. Not a
look: not in `LOOK`, the codes, the saved and ready-made styles or a plan; a preview look
keeps it. `Cover.tint`, `cover_tint_of` for each value and an unknown one, every cover style
keeping its tint. The editor: `_CHOICES`, the preview's `Appearance`, the iframe sources (the
email frame without it), the refill after a failed save, the placeholder for a new file. The
page: home.html has each addition once; with «As taken» the home page is byte for byte what
home.html renders with this round's additions taken out, for eight sets of fields in two
layouts (each cover style, with and without welcome text, a logo, a notice, the coloured
header with an edge); without a cover a stored tint does nothing; the wrapper's class for
every style and tint; the sheet order (… cover, tint, edge, motion); a session page, privacy,
«My sign-ups», a manage page, the poster and the programme never show it; emails, the
manifest, the share picture, the link card, the cover files and the session page are the same
bytes with and without a tint. tint.css: the cap, the name, every rule inside `@media screen`
and the `@supports` guard, no `!important`, print, `z-index`, `forced-colors: none` or
left/right word, the wrapper and layer, the duotone, the soft tint's strength, site.css's two
dark rules as 1805 quotes them and their `.cover-duo` copies, the forced-colours block after
the rules it undoes. The previews draw the tint in each style and mode. The script: the cover
list, its two loops, the pinned lines of earlier rounds, its cap and size.

**English msgids** (all without context, each with a Translators comment): "Colours of the
picture"; "Drawn by the browser: the file stays as it is, and link previews show it as
taken."; "As taken"; "Soft tint"; "Club colours". The label and the help are shared by the
model and the form.

- **1850a – The migration** is `0026_cover_tint`, after round 61's `0025_edge`: one
  `AddField` on `Appearance`, with its choices, label, help, `default="none"` and
  `max_length=10`. The stored looks get no column, since the tint is not a look (1802).
- **1850b – The words** are plain `_()` with Translators comments, like the cover style's.
  None needs a msgctxt: no other msgid in the code is spelt the same.
- **1850c – The form field** is declared on the form, like `cover_style`'s, and saved by
  `_apply_cover` from `_cover_tint_before` when the post is empty. In admin.py the tint is
  last in `_CHOICES` with a note that it is the picture's, not a look's; an unknown value in
  a preview keeps the saved tint, like every other choice.
- **1850d – The markup.** Both wrappers in home.html append the classes of 1812. The link
  is the scripts block's last tag, under `theme.cover and theme.cover.tint != "none"`, so a
  page without a cover links nothing even when a tint is stored. With «As taken» every page
  renders the same bytes as before.
- **1850e – The duotone's grey is a custom property.** Written out as 1804 and 1805 give it,
  tint.css came to 1,633 bytes; this, 1850f and 1850g bring it to 999. `.cover-duo img` sets
  `--grey: grayscale(1) contrast(1.1)` and `filter: var(--grey)`, and the two dark rules say
  `filter: var(--grey) brightness(.85)`. The selectors, media and computed filters are
  exactly 1805's: Chromium computes `grayscale(1) contrast(1.1)` in light and
  `grayscale(1) contrast(1.1) brightness(0.85)` in both dark cases.
- **1850f – Forced colours.** The block is
  `.cover::after { content: none; } .cover-duo img { --grey: ; mix-blend-mode: normal; }`.
  `.cover::after` takes both layers off with one selector. The empty `--grey` makes
  `var(--grey)` invalid at computed-value time, so the picture's filter is `none` in light
  and site.css's own `brightness(.85)` in dark: the picture is exactly as taken in both modes,
  which a plain `filter: none` would not give in dark. The placeholder background is not
  reset: measured in Chromium, forced colours paint the wrapper's background with the
  system's canvas colour (white or black) with and without a reset, so the reset only cost
  bytes.
- **1850g – The size and strength.** tint.css is 999 of 1,000 bytes: rules one to a line,
  no indentation, a one-line comment. The soft layer's opacity is .35.
- **1850h – appearance-admin.js** is 16,747 of its new 16,800 bytes (+133, not about 80):
  `const covers = ["cover_style", "cover_tint"].map(…).filter(Boolean)` replaces the
  `style` constant, `previewUrl` sets each as a parameter, and each reloads the previews on
  `change`. Nothing else was shortened. Its length and hash are re-pinned in test_own_styles,
  test_card_style, test_motion and test_header_edge, the hash in test_editor_sections; the
  cap is 16,800 in eleven test files; test_cover_style's script test now reads the list.
  test_editor_sections and test_reach_the_club list `cover_tint` after `cover_style`.
- **1850i – The browser matrix** (Chromium, port 8642, a scratch database; the home page with
  a landscape photo; band, large and beside × as taken, soft and duo × 390 and 1280 wide ×
  light, dark and `data-mode="dark"`: 54 views):
  - The class, `position: relative`, `isolation: isolate` and `z-index: auto` with a tint,
    none of them without; the layer's `content: ""`, with blend `color` at 0.35 in soft and
    `screen` in duo; the picture's blend `multiply` in duo.
  - The cover's size is the same with every tint: band 390×128 and 1280×320, large 390×234
    and 1280×544, beside 356×200 and 261×196. The welcome card paints above the picture in
    every view; beside, whose picture sits inside the card, was probed at the welcome text
    instead, at 390, 767, 768 and 1280 wide, with every tint.
  - Nothing scrolls sideways; tint.css is linked only with a tint, and last.
  - axe-core (WCAG 2.0/2.1 A and AA, best practice): no violation in any view.
- **1850j – The colours, sampled** (a calibration chart as the cover, the editor's light and
  dark band previews at 1280, all nine ready-made styles; OKLab ΔE × 100):
  - The duotone's darkest area (black) is the deep colour, ΔE 0.0 in all 18 cases, e.g.
    forest (12, 59, 48) in light and (46, 81, 72) in dark. Its lightest area (white) is the
    pale colour screened with the deep one (in dark, the pale colour times .85 first), ΔE
    0.0; against the pale colour itself that is ΔE 1.4–2.4 in light and 4.6–6.5 in dark.
  - The soft tint turns mid grey to the accent's hue, 0.1° to 10.1° away (most under 5°),
    chroma 0.8 to 6.7, exactly the `color` blend (ΔE 0.0); e.g. forest's grey (128, 128, 128)
    becomes (109, 137, 130). A red patch's hue comes closer to the accent's (the gap goes
    from 137.0° to 114.7° in lake, 40.7° to 31.3° in berry, 113.0° to 93.8° in meadow);
    harbour's accent is the red's complement, so there the red only loses colour.
  - Forced colours (forest and alpine, light and dark, soft and duo): the cover is pixel for
    pixel the as-taken cover, largest difference 0; the chart's white is 255 in light and 217
    in dark, site.css's dimming kept.
  - The editor: the three options in order; each choice reloads both home previews with
    `cover_tint` (class and sheet present, gone with «As taken»); the email frame's source
    never has `cover_tint`; a new, unsaved file shows tinted; a ready-made style, five
    presses of «Try a new look» and Back all leave the tint.
- **1850k – The look.** The contact sheet (the demo cover and three photos of very different
  tones: a landscape with sky, a warm, dark portrait and a car park with bright T-shirts;
  each style, light and dark, as taken, soft and duo, at twice the pixel density) was looked
  at. The duotone calms the busy car park and suits the landscape and the portrait.
  The demo cover is a light picture, so its duotone is pale and quiet. In dark mode the
  duotones are lighter and a little hazier, because the dark palette's accent is lighter;
  that follows from 1804's mixes and was left as specified. Sunshine's duotone is golden
  rather than yellow. The soft tint is gentle, as 1801 asks.
- **1850l – The README** has one paragraph on **Colours of the picture** in the cover
  picture's item, and the previews' paragraph names how the cover sits and its colours.
- **1850m – Rebased** onto the main line after round 64. home.html met round 64's
  `signs.css` link in the scripts block; both were kept, round 64's first, so tint.css is
  still the block's last tag. Checked again after the rebase, the large cover in duo with a
  category sign, light and dark, 390 and 1280 wide: the sheets are site, spotlight, cover,
  signs and tint; the filters as in 1850e; no axe violation and no console error.
  The whole suite, run once after the rebase: 8163 passed.
- **1850n – Not done here.** The German (1810) is the main session's; no `makemessages` or
  `compilemessages` was run and `locale/` is untouched. `docs/test-tour.md` is unchanged: the
  plan does not ask for a step. The browser check used port 8642, the brief's, not the
  plan's 8612. No real photos were at hand, so the three photos were made with Pillow to
  stand in for them.

## 5. The German (Ruling 1860)

- **Ruling 1860 — the words in German.** The field reads «Farben des Bildes», its help «Vom
  Browser gezeichnet: Die Datei bleibt, wie sie ist, und Linkvorschauen zeigen das Bild wie
  aufgenommen.» The choices say what happens to the picture, as an organiser would put it:
  «Wie aufgenommen», «Sanft getönt», «In den Vereinsfarben» (the club colour is
  «Vereinsfarbe» everywhere else). `tests/test_german_round62.py` pins them on the model, the
  form and the editor, and was red before the catalogue had them.

## 6. The review (Rulings 1861–1864)

A read-only code review of the round (caabceb..70a1193) found no functional, privacy or
accessibility bug. Byte for byte, «As taken» is the page as before; 72 views (three ways the
picture sits × three tints × light and dark × 390 and 1,280 px × forced colours) behave.

- **Ruling 1861 — the duotone dimmed whole in dark mode (amends 1805, 1850e, 1850f).** In
  dark mode only the photo was dimmed; the pale ground and the deep layer were not, and the
  dark palette's lighter deep colour lifted the shadows, so the duotone came out brighter
  and flatter than the dimmed photo (grey mean 177 against 170, range 79 levels against
  123). Now the two dark rules dim the wrapper `.cover-duo` with `filter: brightness(.85)`,
  and the photo's own rule is `:root .cover.cover-duo img` (specificity (0,3,1), after
  site.css), so the grey is kept in dark mode without a variable. Forced colours: the
  photo's filter is `none` at that specificity; in dark mode the wrapper's dimming stands
  for site.css's. Measured on the demo cover at 1,280 px: the duotone's grey mean is 193 in
  light and 162 in dark, against 206 and 166 for the photo as taken. tint.css is 974 bytes.
- **Ruling 1862 — a translator comment** for the help text as well as the label.
- **Ruling 1863 — the README** says forced-colour modes (such as Windows' contrast
  themes), not high-contrast modes: macOS's «Increase contrast» keeps the tint.
- **Ruling 1864 — noted.** One run of seven test files in the main checkout failed in
  `test_header_edge` while the checkout moved under it; it passed twice after and alone.
  Not a fault of the round.

Also: round 65's marks for pointing at the preview reach the cover's wrapper in the
editor's previews; this round's tests now leave them out, as round 65 ruled (2150b).
