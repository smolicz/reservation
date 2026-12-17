# Round 85: a header in the second colour

Date: 2026-12-17. Rulings 4001–4010; builder check 4021… (§3); built 4050a… (§4).

## 1. Why

Round 27 gave a club a second colour and kept it to the small things: the date tile and
the chosen chip. It left the header band out of scope (round 27, §5). Since then the header has
grown a pattern (round 23), an edge (round 61) and a logo plate (round 77), and the
two-colour ready-made styles (round 29) put both colours on the page. A club whose second
colour is its real brand colour (a football club in navy and gold, with gold as the
buttons' colour and navy the jersey) cannot put the navy on top. Brand kits in today's site
builders keep a palette, not one colour, and let each part of the page take any of its
colours; Wix's site styles and Odoo's theme colours both do.

## 2. Rulings

- **4001 — the choice.** The header setting gets a third value, «Second colour»
  («Zweitfarbe»), after «Club colour». It is offered when a second colour is chosen; the
  radio is there but disabled, with the help «Choose a second colour first.», when none is.
- **4002 — the effective header.** Decided once in `theme_from`, as the edge is
  (Ruling 1702): `second` with no second colour shows as `colour`. The stored value is
  kept, so choosing a second colour again brings it back. Look codes, saved styles,
  planned looks and earlier looks keep the stored value.
- **4003 — everything the coloured header does, in the second colour.** The band, its
  words (`--on-second`), the pattern drawn in the second colour's own ink, the edge
  (Ruling 1702: shapes show with a coloured header — now either), the logo plate rule of
  round 77 measured against the second colour, the theme colour of the browser bar
  (`<meta name="theme-color">`) and the home-screen manifest's theme colour.
- **4004 — buttons and links stay with the club colour.** Nothing else changes colour:
  buttons, links, the focus ring and the date tile keep their colours. A date tile in the
  second colour right under a header in the second colour is fine (it sits on a card).
- **4005 — dark pages.** Dark mode follows what the coloured header does in dark mode
  after round 82 (dark pages keep the colour), with the second colour's dark values.
- **4006 — the cover.** With a cover, the header sits above it as today; a cover tinted
  «in the club's colours» (round 62) keeps using the club colour.
- **4007 — the editor.** The preview shows it at once; the style thumbnails (round 69)
  draw a second-colour header when a style has one; «Compare with the saved look» names
  it; «Try a new look» may draw it only when it draws a second colour too.
- **4008 — ready-made styles.** The two-colour ready-made styles keep their header; none
  is changed (existing clubs keep their look).
- **4009 — the look check.** If round 78's look check has a tip about the header (logo
  contrast, plate), it measures the second colour when that is the header's colour.
- **4010 — tests.** The effective rule (with and without a second colour, stored value
  kept); the header's colours, pattern and edge in the second colour; the logo plate
  decided against the second colour; the browser-bar colour; contrast of the header's
  words in light and dark for a range of second colours (measured in Chromium); German.

## 3. Builder check (Rulings 4021–4037) and what it settles

The read-only builder check binds over §2 where they differ. In short:

- **The control is a select (4021, 4026).** The header is a `<select>` with Light and
  Club colour; «Second colour» is a third option. **Ruling 4038 (main session): no
  disabled option and no new script.** A selected disabled option is not posted, so a
  disabled option would lose the stored value. Instead the option is always there and a
  note «Choose a second colour first.» shows under the header field only while the second
  colour is empty and «Second colour» is chosen, by one rule in the editor's inline style
  block: `#appearance_form:has(#id_second_colour:placeholder-shown):has(#id_header
  option[value="second"]:checked) .appearance-header-note{display:block}` (the note is
  `display:none` otherwise). The effective rule (4022) makes the choice harmless meanwhile.
  `appearance-admin.js` is not touched.
- **The effective value (4022).** `header_of(appearance)`: "second" only with a second
  colour, else "colour"; unknown → "light". `Theme.header`, `edge_of`, the thumbnails and
  the palette flags use it; the stored value is never rewritten.
- **Look code (4023).** No version bump: `look3/` keeps its fifteen slots; the header slot
  gains a value. An older reader refuses it loudly.
- **No CSS change (4021, 4036.3).** The band hangs on `site-header-colour` and the
  `--header`, `--on-header`, `--pattern` variables; base.html tests `theme.header !=
  'light'`. The edge needs no colour of its own.
- **Palette (4028, 4029).** Light: the band is the nudged second colour with
  `on_second`, the pattern as for the club colour, set by `_second_header()` after
  `_with_second` and before glow and paper. Dark: `dark_band(second, dark.bg)` with its
  own text colour (round 82's guarantees carry over). The dark date tile keeps the chosen
  colour.
- **Pale second colours (4031).** Accepted, as a pale club colour is; one look-check tip
  when the effective second header stands below 1.3:1 from the light page or cards.
- **Logo plate (4032).** Unchanged: the coloured header's plate is unconditional; the
  draft's «measured against the second colour» is struck. README notes a white logo on
  its plate.
- **Browser bar and manifest (4033).** `theme_color_light` is the band's colour with a
  second header; `theming/views.py:127` reads `theme.theme_color_light`. Icons keep the
  club colour.
- **Cover and notice (4034).** No change; the builder measures wave edge + notice + cover
  for gold and navy, light and dark.
- **Shuffle (4025).** `look-mix.js` tests `!= "light"`; clamps "second" without a second
  colour to "colour"; cap about +100; the frozen 1200-look digest stays.
- **Compare (4027).** Nothing to add (the draft's 4007 «names it» is struck).
- **German (4035).** «Zweite Farbe» (not «Zweitfarbe»), «Wählen Sie zuerst eine zweite
  Farbe.», «Kopfzeile in zweiter Farbe», the edge help «Sichtbar bei der Kopfzeile in
  Vereinsfarbe oder zweiter Farbe.», the pattern note and the tip as in 4035.
- **Migration (4036.12).** `0033_header_second` (after round 84's 0032), with the header's
  choices and the edge's new help.
- **Ruling 4039 (main session).** Round 85 is built on top of round 84.
- **Ruling 4040 (main session, after round 82's review).** The dark notice band takes the
  cards' colour only under a coloured header (Ruling 3752a, `self.header == "colour"` in
  `Theme._notice`). The second-colour band is a coloured header too: that test becomes
  `self.header != "light"`, with a test for the second-colour band, so 4034's notice
  numbers hold.

The builder check's full text follows.


Read-only. Worktree `wt/integ` was at 31e954b (round 83 landed while I was reading; round 84 not built). Line numbers are from
that commit; round 84 shifts models.py/admin.py/theme.py/forms.py by a few lines (migration 0032, `look3/`, `buttons`).
Scratch: `bc85/calc.py`, `calc2.py`, `calc3.py` (numbers), `header-second.js` (the proposed ~550-byte script, tried in Chromium on a mock form),
`t1.js`/`t2.js` (two browser facts). No file in any worktree touched.

### 4021 - How the header is stored and read today, and every place a third value touches

Stored: `Appearance.header` CharField(max_length=10, choices=Header, default "light") (theming/models.py:238-241; `Header` at :164-166:
LIGHT "light", COLOUR "colour"). The same string in `StoredLook.header` (:442, no choices, so EarlierLook/SavedStyle/PlannedLook need no
migration) and in `LOOK` (:21, position 9). "second" is 6 characters: no length change.

Read (all of it; nothing else in .py/.html/.css/.js reads the value):
1. `theme_from` (theming/theme.py:473): `"coloured_header": appearance.header == Header.COLOUR` (:484) goes into `build_palettes` (twice: the pages' palettes and `admin_palettes`); `header=appearance.header` (:529) is copied raw into `Theme.header` (:217, comment "light or colour"); `edge=edge_of(appearance)` (:557).
2. `edge_of` (theme.py:453-459): `appearance.header == Header.COLOUR and edge known`, else "straight". **The draft misses this one: with a stored "second" the edge would silently turn straight.**
3. `signups/templates/signups/base.html:27`: `{% if theme.header == 'colour' %} site-header-colour{% endif %}`. That class is the only CSS hook: site.css:83 (`border-top:0`), :88 (white logo plate), :89 (focus ring in `--on-header`). Everything else is the variables `--header`, `--on-header`, `--pattern` (site.css:80, :86, :339; print :368) that `Theme._colours` writes from the palette (theme.py:170-171). Edge (edge.css) and pattern (site.css:336-363) are masks on the band, so they take its colour. 500.html is hand-written light.
4. `theming/palette.py`: `_light` :257-274 and `_dark` :277-292 take `coloured_header`; `_pattern_targets` :251; `build_palettes` :386-402.
5. `theming/thumbs.py:37` (`coloured = values.get("header") == COLOUR`), :39 (to `build_palettes`), :46 (`edge_of(Appearance(header=..))`), :57 (`thumb-light` class).
6. `theming/admin.py`: `_CHOICES["header"] = Header.values` (:53) so the preview accepts the new value by itself; `_HEADER_LABELS` (:129-132, used by `earlier_looks_for_row` :305 in every non-style, non-ready-made label; an unknown key would print the raw word "second"); `_preset_named` (:242, header compared raw, never equals a ready-made one); `pattern_left_out` (:193-197, reads `theme.light.pattern == theme.light.header`, so it follows by itself) and its note (:200-210, says «this club colour»).
7. `theming/forms.py:183-184` (`Meta.fields`, plain Select; no widget set for header). The editor's header is a `<select id="id_header">`, not radios (tests/test_card_style.py:147 asserts no radio).
8. JS: `appearance-admin.js:92` (`names` incl. "header", generic, no value test); `look-mix.js:4, :54, :57` (`look.header == "colour"` twice: the edge is only drawn / only counted as seen with the colour header: **a "second" header would never get an edge in Try a new look**); `look-code.js` (generic, `has(n, v)` looks at the form's real options).
9. Templates: change_form.html:136/145/155 (`data-header` on ready-made, saved-style, earlier-look buttons; generic).
10. Views: `theming/views.py:127` manifest `theme_color` (see 4033). `Theme.theme_color_light/dark` theme.py:288-293.
11. Nothing in emails, share picture, link card, icons, poster, programme reads the header (round 27 Ruling 280 stays: they keep the club colour).
12. Not touched: `look_check.py` (no header tip today), `plans.py`, `history.py`, `compare.js`, `pick.js`, `look_preview.py`, `context.py` (all generic over LOOK or URL-driven).

The full change list (a builder's checklist):
- models.py: `Header.SECOND = "second", _("Second colour")` after COLOUR; `edge` help (:254) «Seen with the header in the club colour.» is now wrong -> «Seen with the header in the club colour or the second colour.»; **migration `0033_header_second`** (AlterField `header` choices + AlterField `edge` help_text; no data step; recheck the number after round 84's 0032; `makemigrations --check` must be clean).
- theme.py: `header_of()`, `Theme.header` = effective, `edge_of` via `header_of`, `coloured_header` + new `second_header` in `colours`, `theme_color_light`.
- palette.py: `build_palettes(..., second_header: bool = False)` (last keyword, so every positional/keyword caller and the 3008-palette hash pins are unchanged).
- base.html:27 `theme.header != 'light'` (keep the one class `site-header-colour`; no new class, no CSS change: site.css is byte-pinned and edge.css/pattern/plate all hang on that class).
- thumbs.py (effective header), admin.py (`_HEADER_LABELS`, pattern note, optional tip), forms.py (the disabled option, 4026), views.py:127, look-mix.js, new `header-second.js` + one `<script>` line in change_form.html, locale, README + docs/test-tour.md.

### 4022 - The effective value (Ruling 4002 confirmed, with the exact shape)

`theming/theme.py`, next to `edge_of`:
```python
def header_of(appearance) -> str:
    """"light", "colour" or "second" as the pages draw the band, decided once (Ruling 4002): "second" only with a second
    colour; without one the club colour. A value this version does not know is light, as it always was."""
    if appearance.header == Header.SECOND:
        return "second" if second_colour_of(appearance.second_colour) else "colour"
    return "colour" if appearance.header == Header.COLOUR else "light"
```
- `Theme.header = header_of(appearance)` (so the template, tests and `theme_color_light` read one value; change the field's comment).
- `edge_of`: `if header_of(appearance) != "light" and appearance.edge in Edge.values`.
- `theme_from`: `coloured_header = header != "light"`, `second_header = header == "second"` (computed once, passed to both `build_palettes` calls).
- `thumbs.py:37-46`: build `Appearance(header=..., second_colour=..., edge=...)` and call `header_of` / `edge_of`, so a style button and the page cannot disagree.
- The stored value is never rewritten: not in `Appearance.save`, not in the form, not in `normalise_look`. The editor keeps showing "Second colour" selected after the second colour is cleared, with the note of 4026; the pages show the club colour; choosing a second colour again brings the band back.
- A second colour that is stored but unreadable (`second_colour_of` returns "") counts as none: same function, same result as the date tile.

### 4023 - The look code: no version bump

Decision: **no bump; `look3/` (round 84) stays the prefix.** Reasons: (a) the prefix marks the *shape* of the code (how many values), which is what lets an older reader refuse rather than drop a setting (look_code.py docstring, :76-80 `ValueError`). A new value in an existing slot is refused by an older reader's strict `part in CHOICES[name]` ("not a value this version offers"): loud, nothing silently dropped or misread. (b) `CHOICES` is built from the model at import (look_code.py:20-22): `look_code()` writes and `read_look_code()` reads "second" as soon as the model has it; `look-code.js` `has(n, v)` tests the form's real `<select>` options, so it needs no byte. (c) A bump to `look4/` would make every older site refuse every new code, including the ones that have no second header. (d) Codes of looks without the new value stay byte for byte.
- A code may hold `.../second/...` with `-` for the second colour: read as given, stored as given, shown as the club colour (4022). Not an error (the stored value is kept everywhere).
- Pin: `tests/test_look_code.py` gets a code with "second" (round trip, `look_code(read_look_code(c)) == c`) and the older-reader behaviour is documented, not tested. README's list of what a code holds: say the header has three values.

### 4024 - Saved styles, earlier looks, planned looks, thumbnails

- Saved styles, earlier looks, planned looks (`StoredLook`, models.py:424-448; plans.py; history.py): carry the stored string, no choices, no migration, no code change. `_look_changed` (admin.py:~158) compares raw values, so "second without a second colour" and "colour" are different looks to the history even though they draw the same: accepted (one extra earlier look, harmless, and the stored value is what Ruling 4002 keeps).
- A plan that wears a "second" style on a day when the club's own look has no second colour: planned looks carry their *own* second colour (it is in LOOK), so the effective rule is applied to the planned look's values, not the club's. Test it.
- Earlier-look label: `_HEADER_LABELS["second"] = pgettext_lazy("earlier look", "Second-colour header")` (admin.py:129-132). Ready-made styles: none changes (`_preset_named` compares header raw, never equal). Pressing a ready-made style sets `header` to the preset's light/colour and clears the second colour, so it leaves no ghost.
- Thumbnails (thumbs.py:24-67): effective header; `--thumb-band` is `palette.header`, so a second band is drawn from the same palette numbers as the page. No CSS change in look-thumb.css (the `thumb-dot` sits at the card's foot, not on the band). Pins: tests/test_look_thumb.py gets one second-header look in light and one always-dark; preset thumbs unchanged.

### 4025 - Try a new look (look-mix.js) and its byte cap

Today 7742 of 7800 bytes (test_look_mix.py:379); round 84 raises the cap by 250 and uses some of it. Needed here:
1. :54 `look.header == "colour"` -> `look.header != "light"` and :57 `l.header != "colour"` -> `l.header == "light"` (each 1 byte shorter). Without this a second band never gets an edge.
2. After the three shape picks (`for (const name of GROUPS.shapes.slice(0, 3))`) and before `look.pattern`: `if (look.header == "second" && !look.second_colour) look.header = "colour";` = **82 bytes**. Rule: Try a new look never draws a second band without a second colour (draft 4007 right). It uses `look.second_colour`, which is already the drawn one when the colours are free and the form's when they are kept. The options come from the real `<select>`, so "second" is drawn about 1/3 of the time among the free headers; `disabled` is ignored on purpose (`.options` map, look-mix.js:~66).
3. Cap: raise by the least step of 50 that fits, with a comment (as Ruling 1710 did), expect +100.
4. tests/test_look_mix.py:~744 `FROZEN["header"]` stays `["light","colour"]` on purpose (the 1200-look sha pin is of the draw with frozen options, and the two predicate edits do not change it for those options). Add a second suite with `header: [light, colour, second]`: never "second" with an empty second colour; an edge is drawn with "second"; a "second"->"colour" switch with no second colour is not counted as new (the clamp makes it one value, `seen` needs no rule).

### 4026 - The editor: the control, and disabling it with no bytes in appearance-admin.js

Facts (Chromium, `bc85/t1.js`): (1) **an option that is both selected and disabled is not submitted**: the select posts nothing and Django answers «This field is required». So `disabled` must never sit on the selected option, or the stored value is lost (4002) or the save fails. (2) `:placeholder-shown` on `#id_second_colour` (it has the placeholder «Club colour», forms.py:234) follows typing and programmatic `.value = ""` live, so CSS `:has()` can see "no second colour" without any event.

Decision:
- **Server (forms.py, Python only):** a `HeaderSelect(forms.Select)` whose `create_option` adds `disabled` to `value == "second"` when `self.unavailable and not selected`; `AppearanceForm.__init__` sets `self.fields["header"].widget.unavailable = not second_colour_of(self["second_colour"].value())` (works bound and unbound; guard `"header" in self.fields and "second_colour" in self.fields` for the view-only user). Register in `Meta.widgets`. A posted "second" with no second colour is accepted (stored value kept).
- **Live (new file `theming/static/theming/header-second.js`, 547 bytes, `bc85/header-second.js`)**, `<script ... defer>` after compare.js in change_form.html inside `{% if has_change_permission %}`: `option.disabled = !second.value.trim() && !option.selected`, run on the form's `input`, `change` and `click` (bubbling) and once at load. This covers typing, the picker, the swatches, «No second colour» (its own handler runs first at the target, so the value is already empty when the form's listener runs), the ready-made/saved/earlier buttons (they set `.value` then are clicked), Try a new look (`put()` dispatches bubbling `input`/`change`), and Back (the `pageshow` loop dispatches events). Tried on a mock form in Chromium (`t2.js`): disabled at start with no colour; enabled on typing; stays enabled and posts "second" when chosen then the colour is cleared; disabled again after switching away; enabled by a dispatched `input`. appearance-admin.js stays at 17544 of 17550 (nothing added). Cap for the new file: 600 bytes, pinned in a new test (not in the three editor-script cap tests).
- **The help «Choose a second colour first.»:** append a `<p class="appearance-header-note">` to the header field's help in `AppearanceForm.__init__` / the admin as `_note_a_left_out_pattern` does for the pattern (admin.py:200-210; the bound field keeps its own help copy, copy that technique), in the markup always, `display:none` by default; in change_form.html's `<style>` (no byte cap): `.appearance-fields form:has(#id_second_colour:placeholder-shown) .appearance-header-note{display:block}` (selector: `#appearance_form:has(#id_second_colour:placeholder-shown) .appearance-header-note`). Zero JS, live, and it also shows while the "second" option is the chosen one with no colour, which is the case the disabled attribute cannot cover.
- Fallback if a new script is refused: CSS-only (the note), the option never disabled; the effective rule already makes it harmless. I recommend the script: the user asked for a disabled choice.
- Position and label: the select keeps its place (corners, cards, motion, celebrate, **header**, pattern, edge; admin.py:572). Options in the order Light / Club colour / Second colour. The field's own help «The band at the top of every page.» stays.

### 4027 - Preview iframe, compare, pick

- The preview needs nothing: `_CHOICES["header"]` takes the new value (admin.py:53), the iframe URL carries `header` and `second_colour` (appearance-admin.js:105-111), `preview_appearance` builds an unsaved Appearance and `theme_from` decides. Typing a second colour with "Second colour" already chosen redraws the band after the 300 ms debounce (`second.addEventListener("input", reloadSoon)`, :191).
- `compare.js` has **no per-field words** (it only swaps the iframes to the saved URL): the draft's «Compare with the saved look names it» (4007) is wrong, delete it.
- `pick.js` (click the header in the preview -> `#id_header`) is generic.

### 4028 - The palette, today, and what a second-colour header is (light)

Today (`palette.py`):
- Light club-colour header (`_light` :257-274): `button` = the club colour if white or ink (#0b0f10) reaches 4.5:1 on it, else stepped towards black until white does; `header = button`; `on_header = on_accent = _better_text(accent)` (white or ink, the higher contrast); `pattern = pattern_colour(header, on_header, (on_header, BLACK, WHITE))`: for each target the strongest blend 18%..6% that keeps `on_header` 4.5:1, of those the one that stands out most from the band, none (= band) if no blend is 1.15:1 from the band. Light header: `header = #fff`, `on_header = #1b2327`, pattern a tone of the link colour. The edge shape has no colour of its own (a mask of the band); `palette.edge` (3:1 outline for buttons/tiles) is only used by the 4px top border of the *light* header (site.css:81; the coloured one has `border-top:0`).
- Dark club-colour header (`_dark` :277-292, round 82): `header = dark_band(accent, bg)` (:193-225: OKLCH, hue/chroma of the club colour, lightness the lowest of its own, 0.45 and the highest at which #e7ecea keeps 4.5:1; grey stays grey; then lifted in OKLCH to >=1.5:1 from the cards (#1b2225) and the page); `on_header = step_until(DARK_TEXT, WHITE, [header])`; pattern as above.
- Second colour (`_with_second` :295-310): `on_second = _better_text(second)`; if even that is below 4.5:1 the colour is stepped away from the text until it is (so `second` can differ a little from the chosen colour: #777777 -> #757575); `second_edge = step_until(second, BLACK|WHITE, [card, bg], 3.0)`. In dark the same rule with the dark backgrounds, **no lightening** (a gold tile stays gold).

Proposal (4028, light): **header = `light.second`, `on_header = light.on_second`, pattern = `pattern_colour(header, on_header, (on_header, BLACK, WHITE))`.** The nudged colour, not the raw one, so the band and the date tiles are the same colour and the text is guaranteed 4.5:1 (same as the club colour). Implementation: a small `_second_header(palette, second, dark)` applied right after `_with_second` in `build_palettes` (before glow and paper, which keep the header: `_with_glow`/`_with_paper` use `replace` and never touch header/pattern), only when `second_header and second`.

### 4029 - Dark

**Reuse `dark_band` with the second colour**: `header = dark_band(second_hex, dark.bg)` (`bg` is the club colour's, tinted or not, exactly as for the club colour, so the cache key and the floor are unchanged); `on_header = step_until(DARK_TEXT, WHITE, [header])`; pattern as above. All of round 82's guarantees carry over (text >=4.5, >=1.5:1 from cards and page, the notice band rule of 3702 still holds because it depends only on the cards). The dark tile keeps `dark.second` (the chosen colour): the band is deepened (gold tile on an ochre band) as the club colour's band is today against its bright dark button: intended, say so in the README.

### 4030 - Real numbers (club #1f6f5c, plain page; contrast ratios; `bc85/calc.py`)

Baseline club-colour header: light #1f6f5c, text #fff 6.02, pattern #3c8271 (1.33 from band), band/page 5.53, band/card 6.02. Dark #0d6451, text 5.94, pattern 1.31, band/page 2.55, band/card 2.27.

Light, second-colour header (`on` = text colour; pattern vis = pattern vs band, needs >=1.15; text on the pattern is >=4.5 by construction, 5.2-12.6 here):

| second | band | on | text | pattern (vis) | band/page | band/card |
|---|---|---|---|---|---|---|
| #f2b705 | #f2b705 | ink | 10.60 | #c69604 (1.49) | 1.67 | 1.82 |
| #1f4e8c | #1f4e8c | white | 8.31 | #476ea1 (1.59) | 7.63 | 8.31 |
| #111111 | #111111 | white | 18.88 | #3c3c3c (1.71) | 17.33 | 18.88 |
| #ffffff | #ffffff | ink | 19.27 | #d1d1d1 (1.53) | **1.09** | **1.00** |
| #8fd14f | #8fd14f | ink | 10.46 | #75ab41 (1.49) | 1.69 | 1.84 |
| #c2185b | #c2185b | white | 5.87 | #9f144b (1.34) | 5.39 | 5.87 |
| #6b6b6b | #6b6b6b | white | 5.33 | #585858 (1.33) | 4.89 | 5.33 |

Dark (`dark_band`, text #e7ecea-or-lighter; page #121719, cards #1b2225):

| second | band | text | pattern (vis) | band/page | band/card |
|---|---|---|---|---|---|
| #f2b705 | #6d5000 | 6.29 | #806721 (1.39) | 2.41 | 2.15 |
| #1f4e8c | #1f4e8c | 6.96 | #456ca0 (1.55) | 2.17 | 1.94 |
| #111111 | #3e3e3e (the floor) | 8.96 | #616161 (1.73) | 1.69 | 1.51 |
| #ffffff | #555555 | 6.24 | #696a6a (1.37) | 2.42 | 2.16 |
| #8fd14f | #396300 | 5.94 | #50751e (1.32) | 2.55 | 2.27 |
| #c2185b | #9f0046 | 6.86 | #b02e67 (1.34) | 2.20 | 1.97 |
| #6b6b6b | #555555 | 6.24 | #696a6a (1.37) | 2.42 | 2.16 |

Also measured: #777777 -> band #757575 (the nudge, 4.61 with white); #ff0000 light: the pattern is left out (vis 1.00 < 1.15; the existing «pattern would hardly show» note applies); #ffff00 light 1.01/1.07 from page/cards; #fff3b0 1.03/1.12. Dark: whites and greys all become #555555, black #3e3e3e, as for a grey club colour in round 82. With a tinted page the light numbers move by about 0.01 (bg #f2f6f5 gives gold 1.67).

Everything the text-contrast rules guarantee holds for all seven; the only weak spot is **light, pale second colours: white 1.09/1.00, #ffff00 1.01, #fff3b0 1.03-1.12** (the band, and the edge shape, vanish into the page and the white cards; no top accent bar either because `site-header-colour` has `border-top:0`). The same already happens today with a pale *club* colour; see 4031.

### 4031 - Pale second colours (missing from the draft)

Accept, as for a pale club colour (no floor, no silent fallback: a fallback would make the editor lie), **and add one look-check tip** (the project's own tool for "a second colour that hides", look_check.py:117-128, Ruling 3329): key `header_second_pale`, shown when the *effective* header is "second" and `min(contrast(light.header, light.bg), contrast(light.header, light.card)) < 1.3` (gold 1.67 and #8fd14f 1.69 pass; #fff3b0 1.03, white 1.00 and #ffff00 1.01 fail), measured on the saved look as the other tips are, links `(_field("second_colour"), _field("header"))`. Text: «The header in the second colour hardly stands out from the page. Pick a deeper second colour or another header.» Only for the second header, so every other look and tip list stays as it is. This is the answer to draft 4009: today there is no header tip, so 4009's «if there is a tip» becomes "one new tip as above"; the logo/plate has nothing to measure (4032). If the main session prefers no new text, strike the tip and keep the README sentence; nothing else depends on it.

### 4032 - The logo plate (round 77)

Nothing is measured for the coloured header today: `.site-header-colour .brand img{background:#fff;padding:4px;...}` (site.css:88) is unconditional, light and dark, any logo (the class is the whole rule). Round 77's computed flag (`logo_needs_plate_on_dark`, stored in `logo_dark_plate`, `Theme.logo_plate`, `PLATE_CSS` theme.py:90-92, **dark CSS only**, selector `.brand img,.welcome>img`) exists for the *light* header on a dark page (header = card colour) and the dark welcome card; on a coloured header it repeats the same white box. With a second-colour header: **no change at all**, because `base.html` keeps `site-header-colour` for it (4021). Draft 4003's «logo plate rule measured against the second colour» is wrong: there is no rule to measure, and measuring would be new behaviour (and would break the pinned `PLATE_CSS` bytes). Known and unchanged: a white-words logo vanishes on its own white plate on any coloured band (round 77 3250a); a dark second colour (#111111) makes that more likely: one README sentence, no code.

### 4033 - `<meta name="theme-color">` and the manifest

Today: `Theme.theme_color_light = light.accent` (theme.py:288) and `theme_color_dark = dark.header` (:292); base.html:10-11 prints them (one meta in a forced mode); `views.py:127` writes `theme.theme_color_dark if dark else theme.light.accent` (it does **not** use the property). For the light header the bar is the club colour over a white band (deliberate, pinned by test_header_style.py:68-72); for the club-colour header light.header == light.accent so they coincide.
Decision: `theme_color_light` returns `self.light.header if self.header == "second" else self.light.accent`; `theme_color_dark` is already `dark.header`, which becomes the second band by 4029 with no change; **views.py:127 must use `theme.theme_color_light`** (else the installed app's bar is the club colour over a second band; the browser tab meta and the manifest then agree). Home-screen icons stay club colour (round 27 Ruling 280, `icons.py:60` reads `light.accent`; the manifest's `background_color` is the page, unchanged). The effective rule applies: "second" without a second colour gives the club colour. Pins that stay: test_header_style.py:66-72, test_always_dark.py:141/169-181/222, test_home_screen.py:492, test_look_for_a_season.py:341 (none has a second header).

### 4034 - Cover and notice band

- Notice band: light `color-mix(accent 12%, card)` (site.css:103-106): the second band stands 1.53 (gold), 7.02 (navy), 15.94 (#111), **1.18 (white)**, 1.55, 4.96, 4.50 from it, #1f6f5c club tint #e4eeeb; the club colour's own band is 5.08. Dark (round 82 3702: `--card`): the second band is 2.15 / 1.94 / 1.51 / 2.16 / 2.27 / 1.97 / 2.16 from it, i.e. what `dark_band` guarantees (>=1.5), the same as for the club colour. The edge shapes show the notice band through the curve/wave: nothing to change, builder measures in Chromium with wave + notice for gold and navy, light and dark.
- Cover tinted in the club's colours (tint.css): `cover-soft` draws `--accent` (club colour) over the picture; `cover-duo`'s light ground is **`var(--second, var(--accent))` 25% in white** and its deep layer the club colour (tint.css:7); dark rules use `--accent` only (round 82). So the draft's 4006 «keeps using the club colour» is half right: duo already uses the second colour's pale tint in light, which sits well under a second-colour band; soft and the dark duo keep the club colour. No CSS change; no new rule. A cover sits under the edge (`.site-header + .cover{margin-top:-var(--edge)}`, edge.css:17); nothing in it depends on the band's colour.
- Cover-less welcome card, date tiles: a date tile in the second colour sits on a card, as the draft says. In dark the tile is the raw second colour and the band its deepened version (gold tile, ochre band).

### 4035 - German

Existing wording (locale/de/LC_MESSAGES/django.po): **«Zweitfarbe» does not occur anywhere**; the app says «Zweite Farbe» / «zweite Farbe»: "Second colour (optional)" -> «Zweite Farbe (optional)» (:3249), "Pick the second colour" -> «Zweite Farbe auswählen» (:3518), "Use %s as the second colour" -> «%s als zweite Farbe verwenden», "No second colour" -> «Keine zweite Farbe», earlier look "Second colour %(colour)s" -> «Zweite Farbe %(colour)s» (:2704), the close-colour tip «Die zweite Farbe liegt nahe an der Vereinsfarbe ...» (:3085). The header: "Header" -> «Kopfzeile»; "Light" -> «Hell»; "Club colour" -> «Vereinsfarbe»; earlier looks «Kopfzeile hell», «Kopfzeile in Vereinsfarbe». The draft's «Zweitfarbe» is out. Proposed (Sie-form as the rest):

| msgid (context) | German |
|---|---|
| `Header.SECOND` label «Second colour» (new msgid, no context) | «Zweite Farbe» |
| «Choose a second colour first.» | «Wählen Sie zuerst eine zweite Farbe.» |
| `earlier look`: «Second-colour header» | «Kopfzeile in zweiter Farbe» |
| edge help «Seen with the header in the club colour or the second colour.» (replaces :3302 msgid) | «Sichtbar bei der Kopfzeile in Vereinsfarbe oder zweiter Farbe.» |
| «With this second colour the pattern would hardly show, so it is left out.» (the note when the band is the second colour; the club-colour one stays) | «Mit dieser zweiten Farbe wäre das Muster kaum zu sehen; es wird deshalb weggelassen.» |
| tip (4031) «The header in the second colour hardly stands out from the page. Pick a deeper second colour or another header.» | «Die Kopfzeile in der zweiten Farbe hebt sich kaum von der Seite ab. Wählen Sie eine kräftigere zweite Farbe oder eine andere Kopfzeile.» |

`pattern_left_out` stays one function; the note picks the sentence by `header_of` (admin.py:200-210). Retire the old edge msgid from the po (a test_german file counts msgids: re-pin). Compile the .mo.

### 4036 - What is wrong, risky or missing in the draft

1. **A select, not radios; `disabled` can lose the choice** (4026): a selected disabled option is not posted. 4001 must say «the option is disabled unless chosen; the help shows while no second colour».
2. **`edge_of` and look-mix.js :54/:57 test `== "colour"`** (4021, 4025): with only the palette changed, a second band has no edge and Try a new look never gives it one. 4003 says «the edge, now either» but names no code.
3. **4003 «`--on-second`» and «pattern in the second colour's own ink»** are loose: the band uses `--header`/`--on-header`/`--pattern` (no CSS change; palette only); `--on-second` is the tile's variable and need not be emitted differently. «The edge (Ruling 1702)» has no colour to compute.
4. **4003 plate «measured against the second colour»** is wrong (4032). 
5. **4006**: the duo cover already uses the second colour in light (4034).
6. **4007 «Compare ... names it»**: compare.js names nothing (4027); «the preview shows it at once»: yes, by itself.
7. **4009**: no header tip exists; if wanted, 4031.
8. **Dark mode**: «with the second colour's dark values» is ambiguous: the tile's dark second is the chosen colour; the band is `dark_band(second)` (4029). Say so.
9. **Browser bar and manifest** need `theme_color_light` *and* the views.py:127 change (4033); the draft names only the meta.
10. **The `edge` help text and the pattern note say «club colour»** (4035): two msgids, one extra migration field.
11. **Pale/white second colours** (4031) and **greys** (dark white/grey/#6b6b6b all #555555) are known looks, not bugs.
12. **Migration 0033 after 0032** (Header choices, edge help). Look code: no bump (4023).
13. **«Zweitfarbe»** is not the app's word (4035).
14. The ready-made styles: none sets "second"; pressing one overwrites header and second colour, so no ghost "second without colour" is created by them (4024). A look code or an old saved style can still hold one: effective rule.
15. Header + `look-mix.js` byte cap: needs an explicit cap line in the spec (≈ +82 bytes, 4025); `appearance-admin.js` unchanged (17544/17550 after round 84).
16. The 500.html page, emails, share picture, link card, poster, programme, home-screen icons stay as they are (round 27 Ruling 280), now stated for the header too: a club with a second-colour band has an emailed look in the club colour.

### 4037 - Tests to re-pin or add

Re-pin / extend (existing):
- tests/test_header_style.py: :88 (class only with colour: now `!= light`, i.e. also second with a second colour; not with "second" and none), :99-106 (editor shows/saves: three options, label in German), :115 (preset buttons carry header), :129 (preview follows header), :66-72 (browser bar: add the second case).
- tests/test_header_edge.py (edge_of: second with and without a second colour; round 83 already touched this file), tests/test_look_thumb.py (a second band; always-dark), tests/test_look_mix.py:379 (cap) and :744 FROZEN (keep) + a new header-options suite (4025), tests/test_look_code.py (CHOICES now include "second"; DEFAULT_CODE/OTHER_CODE pins are `look3/` after 84 and are unchanged by this round), tests/test_dark_band.py (the 3008-palette hash pins must not move: `second_header` defaults False; add the ten colours of the builder check with second_header), tests/test_pattern_colour.py / test_pattern_band.py (the note's two sentences), tests/test_earlier_looks.py (`_HEADER_LABELS["second"]`, `BASE`), tests/test_german_round7.py (label «Kopfzeile» unchanged), a new tests/test_german_round85.py, the migration check (`makemigrations --check`), test_second_colour.py (a test that says the second colour is *not* used in the header must be rewritten: round 27 §5 «Out of scope» is now in scope; grep it).
- Editor script caps: tests/test_theming.py:264, test_dark_mode_editor.py:125, test_earlier_looks.py:404 stay at 17550 (unchanged file); new cap test for `header-second.js` (≤ 600).
New: `header_of` (all of: stored second with/without colour, unknown value, stored value kept after clearing and brought back); palettes: second header light/dark for the seven colours of 4030 (text >=4.5, pattern >=1.15 or left out, band >=1.5 from cards and page in dark, never touches the club colour's `accent`/`link`/`edge` and not the light-header palettes: hash); `build_palettes(second_header=True)` without `second` equals `coloured_header=True` alone; glow/paper keep the band; theme CSS carries `--header` = second in both blocks and in `css_for_mode` and `page_css`; the form's `HeaderSelect` (disabled when no colour and not selected; enabled when selected; a POST with "second" and no colour saves and shows the club colour); `theme_color_light` and the manifest; the look-check tip (appears/not, links, German); thumbs; a plan that wears a second-header style; the script (node/Chromium harness as test_look_mix does, mock form of `t2.js`).
Not suite tests (as Ruling 3750e): Chromium measurements of the band, wave edge + notice band + cover (soft and duo) in light and dark for #f2b705 and #1f4e8c, white plate on the band, and the editor with the real page (not done here).

What I did not do: no Chromium run on the real pages (the change is not built; the two HTML facts of 4026 and the script were checked on mock markup), no server started, no file written outside `bc85/`.

## 4. What the builder decided (Rulings 4050a–4050r)

Built on round 84 (65ffa89), test-first, one commit per plan task. Measured in Chromium on the
dev server with a migrated copy of the check database (the notice «Sommerpause …», paper, the
wave edge and the dots, bold cards, the cover as a band tinted «duo»), at a device pixel ratio of
2; the band, its words and the notice band as the pages drew them:

| Look | Mode | Band | Words | Words : band | Band : notice band | Band : page | theme-color |
|---|---|---|---|---|---|---|---|
| club #f2b705, second #1f4e8c | light | #1f4e8c | #ffffff | 8.31 | 7.72 | 7.63 | #1f4e8c |
| club #f2b705, second #1f4e8c | dark | #1f4e8c | #e7ecea | 6.96 | 1.94 (the cards' colour) | 2.17 | #1f4e8c |
| club #1f4e8c, second #f2b705 | light | #f2b705 | #0b0f10 | 10.60 | 1.50 | 1.67 | #f2b705 |
| club #1f4e8c, second #f2b705 | dark | #6d5000 | #e7ecea | 6.29 | 2.15 (the cards' colour) | 2.41 | #6d5000 |

The same at 390 and 1280 px; nothing scrolls sideways; axe (WCAG 2.0/2.1 A and AA) finds nothing
on the home page in either look, light and dark, at either width. The wave cuts the band over the
notice band, the duo cover sits under the notice as before, the buttons and the chosen chip keep
their colours (the gold club's buttons stay gold under the navy band). Round 4030's numbers are
reproduced exactly by the palette (pinned in tests/test_header_second.py).

- **4050a – The note, as Ruling 4038 says, word for word.** `_note_the_second_header(form)` in
  theming/admin.py appends `<p class="appearance-header-note">Choose a second colour first.</p>`
  to the header's help in `render_change_form`, beside the pattern's note and with its technique
  (the bound field's own copy of the help). It is always in the markup for those who may change
  the look (a viewer has no select and no note) and hidden by `.appearance-header-note{display:
  none;…}` in the editor's inline style block, the pattern note's size and colour; the one rule of
  4038 follows it. No option is ever disabled, no script is added, appearance-admin.js is
  untouched (17,544 bytes, its SHA as pinned). In Chromium (now a suite test) the note shows on
  load with «Second colour» and no second colour, goes when one is typed, comes back when it is
  emptied by hand or by «No second colour», and goes with «Club colour»; the help stays the
  select's description (`aria-describedby`), and a display:none part of it is not read.
- **4050b – `header_of` and where it is read.** In theming/theme.py beside `edge_of`, as 4022
  wrote it. `theme_from` computes it once: `coloured_header = header != "light"` and
  `second_header = header == "second"` go into both `build_palettes` calls (the pages' and the
  organiser area's), and `Theme.header` is the effective value. A stored value this version does
  not know reached the template raw before and drew no class; it is "light" now, the same page.
- **4050c – The band in the palette.** `_second_header(palette, second, dark)` replaces exactly
  `header`, `on_header` and `pattern`: in light the palette's own `second` and `on_second`
  (the date tile's colour, nudged only where its text needed it: #777777 → #757575); in dark
  `dark_band(second, palette.bg)` of the chosen colour, the page's text stepped to 4.5:1, so the
  ten colours of round 82 give their own pins whatever the club colour (added to
  test_dark_band). It runs only with a second colour, after `_with_second` and before the glow
  and paper, which keep it. `Palette` gains no field and `second_header` is the last keyword:
  round 82's 3,008-palette hashes hold, not re-pinned.
- **4050d – The dark notice band (4040).** `Theme._notice` tests `self.header != "light"`; two
  second-colour looks join test_notice_band_dark's looks and a test follows the rule under the
  second band and under «second» without a second colour (the club colour's band).
- **4050e – The browser bar (4033).** `theme_color_light` is `light.header` with the second
  colour's band, else `light.accent` as before; the manifest reads `theme_color_light` (the
  always-dark manifest already read the dark band). Icons and the manifest's page colour unchanged.
- **4050f – base.html.** Exactly `{% if theme.header != 'light' %}`: every page that extends it
  is rendered with the theme's context processor, so the value is never empty and no guard is
  needed. The pinned pages (test_card_style's helpers, test_motion, test_dates_on_one_card) have
  the light or the club colour's header and hold their hashes; no helper changed.
- **4050g – Earlier looks.** `_HEADER_LABELS["second"]` is «Second-colour header» (context
  «earlier look»), read from the stored value as every header label is (the button restores the
  stored value), so a look with «second» and no second colour says so. `_DIFFERENCES` has no
  header entry (the header is named on every label, Ruling 195): plan task 4's «`_DIFFERENCES`
  label» is this one.
- **4050h – The pattern's note.** `pattern_left_out` is unchanged (it reads the light palette,
  so it follows the band by itself); `_note_a_left_out_pattern` picks «With this second colour
  the pattern would hardly show, so it is left out.» when `header_of` the saved look is «second»,
  else the club colour's sentence (also for «second» without a second colour).
- **4050i – The pictures.** thumbs.py builds one unsaved `Appearance(header, second colour as the
  pages read it, edge)` and asks `header_of` and `edge_of`, so a button's picture and the page
  agree; `thumb-light` only for the light band. No ready-made style sets «second»: their
  pictures are unchanged.
- **4050j – Try a new look.** Exactly 4025: the two predicates (`!= "light"` for the edge's draw,
  `== "light"` for an unseen edge) and the clamp after the three shape picks, inside the shapes
  block. So a kept «Shapes and header» keeps the form's header even when the colours drawn anew
  bring no second colour (kept means kept; the pages then show the club colour). No rule in
  `seen` for «second» without a second colour: a press from such a stored value to a drawn «Club
  colour» counts as new (the form changes, the page not), which also clears the ghost; accepted.
  No comment in the script (the cap's tests name the ruling). 8,241 → 8,321 bytes; the cap goes
  from 8,250 to 8,350, the least multiple of 50 that fits, in test_look_mix
  (`test_the_script_is_small`), test_header_edge (`test_try_a_new_look_knows_the_edge`, whose
  pinned line is now `half("edge", "straight", look.header != "light")`) and test_button_style
  (`test_try_a_new_look_knows_the_buttons`). Round 83's 1,200-look digests hold as pinned:
  `FROZEN` keeps two header values and nothing new draws a random number; round 84 pinned no
  digest of its own. One test moved: `test_corners_cards_and_header_take_each_of_their_values`
  asked each header value for more than 0.6 of a third of the 1,200 draws, and «second», drawn
  only with a second colour (half the looks), came to 183; the header is now checked as drawn
  (light 378, club colour 639, second 183: about a third, a half, a sixth).
- **4050k – The look check's tip (4031).** Key `header_second_pale`, right after the second
  colour's own tip, only for the effective second band, measured on the saved look's light
  palette: `min(band : page, band : cards) < 1.3` (`PALE_BAND`). White 1.00, #ffff00 1.01,
  #fff3b0 1.03 and #e0e0e0 1.21 get it on every background; gold 1.67, #8fd14f 1.69, #a8d8ea 1.41
  and #c8c8c8 1.54 do not. Links: «Second colour (optional)» and «Header».
- **4050l – The edge's help and migration 0033.** The model's help is «Seen with the header in
  the club colour or the second colour.»; `0033_header_second` (after `0032_button_style`)
  alters `edge` (that help) and `header` (three choices) as `makemigrations theming` wrote them;
  `makemigrations --check --dry-run` finds nothing. Round 61's field test reads the new help;
  its migration test keeps 0025's old one; test_german_round61 no longer asks for the old German
  help (its successor is in test_german_round85).
- **4050m – The second colour's help is unchanged.** «Used sparingly: for the date of each
  session and the chosen category. Buttons and links stay in the club colour.» still says what
  the second colour does by itself; the header's choice names itself. Changing it would add a
  third field to the migration and retire a translated msgid for no gain. The README says the
  header takes it when chosen.
- **4050n – The look code (4023).** No bump: a code with «second» round-trips, and one with
  «second» and `-` is read as given (tests in test_header_second). README names the header's
  three values and that an older site refuses `second`.
- **4050o – The buttons under the second band (round 84).** On the session page (club #b4462b,
  second #2f5d8a, bold cards, the wave), for each of filled, tinted, outlined and bold, light and
  dark at 390 px: the phone's sign-up bar (at the foot, 52 px) and the form's main button have
  the same computed fill, words, line, shadow and ring under the second colour's band as under
  the club colour's: they depend on the surfaces, not on the band. Dark band #2a5885.
- **4050p – The logo plate (4032).** Unchanged and seen: a dark logo on the navy band sits on
  its 4px white plate, light and dark.
- **4050q – German.** New msgids, English with `# Translators:` comments: «Second colour»
  (the header's choice), «Seen with the header in the club colour or the second colour.»,
  «Second-colour header» (context «earlier look»), «With this second colour the pattern would
  hardly show, so it is left out.», «Choose a second colour first.» and «The header in the second
  colour hardly stands out from the page. Pick a deeper second colour or another header.»; the
  old edge help is no longer used. tests/test_german_round85.py (six tests, xfail «German written
  by the main session») holds 4035's German. No catalogue made or compiled; locale/ untouched.
- **4050r – Not touched.** site.css (SHA-pinned), appearance-admin.js, edge.css, tint.css,
  look-thumb.css, look-code.js, compare.js, pick.js, the emails, the icons and the share
  pictures. Screenshots (scratch, not in the repository): both looks at 390 and 1280, light and
  dark; the session page with each button style under the second band; the editor's note in its
  five states; the plate on the band.

## 5. Code review (Rulings 4051a–4051e)

The review of round 85 as merged (ab3c469 against e7d05eb) found no High or Medium defect beyond
the two merge defects already repaired by Ruling 3452s. Its sweep (16 club colours × 21 second
colours and «equal to the club colour», × four backgrounds × light and dark) kept the words on the
band ≥ 4.60:1 light and ≥ 5.89:1 dark; a second colour equal to the club colour draws exactly the
club colour's band. The main session rules on its Low findings:

- **4051a — no light tip on an always-dark site.** `header_second_pale` is never given when the
  site is always dark: its light palette is never shown (club #1f6f5c, second #ffffff, always
  dark gave the tip for a band of #555555 at 2.42:1). Test: that look gives no tip.
- **4051b — the tip measures what the band touches.** Besides the page and the cards, the tip
  also measures the band against the notice band's colour (`color-mix(accent 12%, card)`,
  computed in Python as the pages mix it) when a notice is shown, and against both glow colours
  with the glow background. Same threshold 1.3. Tests: navy #1f4e8c with #a8d8ea and a notice
  (1.27) gives the tip; #046136 with #4aeee1 on glow (1.05) gives it; a look with no notice and
  no glow is measured as before.
- **4051c — Try a new look keeps a second colour for a kept second header.** When «Shapes and
  header» is kept and the kept header is «second», the draw never empties the second colour.
  The random numbers drawn stay the same, so the seeded 1,200-look digests that do not keep
  that header hold; the script's cap rises by what the line needs (at most 8400). Test: 200
  seeded presses with the header kept at «second» never draw an empty second colour.
- **4051d — two comments.** `Theme.edge` (theming/theme.py) and edge.css's first line say «with
  a coloured header, the club colour's or the second colour's».
- **4051e — the Chromium notice test covers the second band.** tests/test_notice_band_dark.py's
  Chromium test adds a («second», «wave») case with second colour #f2b705.

### What the fixes decided (Rulings 4051f–4051j)

- **4051f — «Always dark» is the theme's mode.** The tip is left out when `theme_from` gives the
  mode "dark" (the stored «Always dark»); «Follow the device», «Always light» and a value this
  version does not know (which follows the device) show the light page and are measured.
- **4051g — the notice band as the pages show it, on the look check's day.** `notice_of` takes an
  optional `now` (the pages call it without one, as before), and the tip measures the notice band
  only when `notice_of(appearance, now)` gives a notice: the last day included, in the club's time
  zone, a blank text none, the day the ended-notice tip also reads. The colour is
  `theming.theme.notice_band(palette)`, `mix(accent, card, NOTICE_TINT)` with `NOTICE_TINT = 0.12`,
  pinned against site.css's declaration; Chromium draws exactly that pixel for 1,000 pairs (600 of
  the palettes' own accent and card pairs, 400 random).
- **4051h — the glow at its two colours.** Measured against `glow_a` and `glow_b` as the palette
  holds them (the glows' full strength, at the top corners under the band), only when the palette
  has a glow (a glow no strength fits draws none). Not the corners of their boxes with the page
  (`_box`, which the text's checks use): over 4,761 pairs (69 colours each way) the two differ for
  one pair at the line (#30f90e with #c7dd01: 1.294 against 1.303). In that sweep the notice band
  adds the tip for 273 looks and the glow for 647; an always-dark site gets none. The sentence
  stays «… hardly stands out from the page»: the notice band and the glow are the page's; no new
  msgid.
- **4051i — Try a new look's line.** `random() < 0.5 && (free.includes("shapes") || look.header !=
  "second") ? "" : …`: the coin is drawn first as before; on a kept «second» its «none» side draws
  the colour instead (the logo's other colour, else the partner of Ruling 1306), so only those
  presses draw more numbers after it. A stored «second» without a second colour is a kept «second»
  too: the press brings a second colour, so the band the form keeps appears. 4050j's assertion that
  a kept second header may come back without a second colour is gone. Proof that nothing else
  moved: round 83's two 1,200-look digests hold; eight new digests (300 seeds each: «second» with
  the shapes free, «colour» and «light» with them kept, with and without a logo) were taken from
  the script before the change and pinned; and in node the scripts before and after drew the same
  looks for all 114 combinations that do not keep «second» (sections, header, second colour, logo;
  600 seeds each), while the 12 that keep it drew no empty second colour. 8,321 → 8,377 bytes; the
  cap 8,350 → 8,400.
- **4051j — the comments and the Chromium case.** 4051d has no test of its own (comments only;
  edge.css 1,526 → 1,556 bytes, cap 1,600). 4051e's case also measures the header's colour, gold's
  dark band, so the case is the second colour's band; with Ruling 4040 undone it fails.
