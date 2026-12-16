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
