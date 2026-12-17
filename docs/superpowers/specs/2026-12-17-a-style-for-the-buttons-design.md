# Round 84: a style for the buttons

Date: 2026-12-17. Rulings 3901–3912; builder check 3921… (§3); built 3950a… (§4).

## 1. Why

A club can choose its colours, fonts, corners, cards, header, edge, pattern and cover, but
every button on its pages is the same block of club colour. Site builders now treat the
button as part of the brand: Odoo offers Fill, Outline or Flat for each kind of button,
Wix Studio keeps «styled buttons» next to the palette and fonts, and SendPulse adds hover
and shadow options. A calm club page with soft cards and a pale header looks shouty with a
solid block on every session; a playful club with bold cards wants a button that matches.

The button style is a look setting like the corners or the card style. The club chooses it
in the editor; it travels with a saved style, a planned look, an earlier look, a look code
and a preview link, and «Try a new look» can draw it.

## 2. Rulings

- **3901 — the choice.** A new look setting, «Buttons» («Schaltflächen»), has four values:
  - **Filled** («Gefüllt»): the default, as today: the club colour with its text colour.
  - **Tinted** («Getönt»): a pale tint of the club colour, the words in the club's link
    colour, no visible line.
  - **Outlined** («Umrandet», the card style's word): no fill, a 2px line and the words in
    the club's link colour.
  - **Bold** («Kräftig», the card style's word): the club colour, a thick line in the text
    colour and a solid offset shadow, as the bold cards.

  In the editor it sits in «Shapes and header» right after «Corners», whose rounding the
  buttons keep.
- **3902 — which buttons.** The families' main buttons: every `button`/`.button` that is
  drawn in the club colour today. Not the secondary (grey outline) or danger buttons, the
  steppers, the language switch, link-like buttons, the organisers' admin pages or the
  emails (an email client cannot be trusted with a tint, and the one link in an email must
  be unmistakable).
- **3903 — the main action stays the main action.** With Tinted or Outlined, a page's main
  action and a secondary button must still be told apart at a glance: the main button's
  words and line are in the club's link colour, the secondary's in the text colour and the
  grey line. The builder check measures both side by side on the session page and decides
  whether the main button also needs a heavier line or weight.
- **3904 — contrast is computed, not hoped for.** The tint and its words are computed in
  Python with the palette (light and dark), as the link colour is: the words reach 4.5:1
  on the tint and the tint 1.1:1 or more against the card it sits on (so it reads as a
  button); the outline reaches 3:1 against the card and the page. For a club colour where
  no tint passes, the tint darkens or lightens until it does (the builder check measures
  yellow, light green, mid grey, near-black and the ready-made styles' colours).
- **3905 — dark pages.** In dark mode each style keeps its shape with the dark palette's
  colours (Ruling 3701 of round 82 keeps the club colour on dark pages; the builder check
  says how the two rounds meet).
- **3906 — hover and press.** Each style has a hover that the pointer can see (the tint a
  step deeper, the outline filling with the tint, the bold shadow growing by 1px) and the
  press of today (`translateY(1px)`); the bold button's shadow shrinks on press. No hover
  with reduced motion beyond a colour change.
- **3907 — the phone sign-up bar.** The bar at the bottom of a session page on a phone has
  its own background; its button follows the style. The builder check confirms the bar
  still reads as a bar over a picture.
- **3908 — forced colours and print.** In forced-colours mode every style becomes the
  system's button (a line, the system's colours); in print the buttons are hidden as today
  or printed as text with a line.
- **3909 — where it travels.** Saved styles, planned looks, earlier looks, the look code,
  the preview link, «Compare with the saved look» (its own label), «Try a new look»
  (draws all four, Bold only together with the bold cards), the look check if a
  tip applies. Ready-made styles keep Filled.
- **3910 — the editor's preview.** The live preview shows the chosen style at once; the
  thumbnails of the styles show their own (Filled for all ready-made ones).
- **3911 — the field's help.** «How the main buttons look on your pages.» («Wie die
  Hauptschaltflächen auf Ihren Seiten aussehen.»)
- **3912 — tests.** The four styles on the session page in light and dark measured for
  contrast in Chromium; a look code with and without the setting (an old code reads as
  Filled); the migration's default; the shuffle's rule; German.

## 3. Builder check (Rulings 3921–3941) and what it settles

The read-only builder check binds over §2 where they differ. In short:

- **Position (3931).** «Buttons» sits right after «Cards» in «Shapes and header» (corners,
  cards, buttons, motion, …), not after «Corners»: cards and buttons read as one family.
- **Help (3932).** «How the main buttons look on the families' pages.» («Wie die
  Hauptschaltflächen auf den Seiten der Familien aussehen.»), third person as the cards'
  help.
- **Ready-made styles (3941.1).** Pressing a ready-made style leaves the buttons as they are
  (as with the cards and the edge): `_NOT_IN_A_STYLE`, no `data-buttons` on those buttons.
  Their thumbnails draw Filled.
- **Compare and look check (3941.2, 3937).** Nothing to add to compare.js; no look-check
  tip.
- **Look code (3926).** `look3/` with fifteen values; `look2/` reads as Filled, `look1/`
  as straight and Filled; `look4/` refused. `look-code.js` cap 3800 → 3900.
- **CSS (3924, 3925, 3925a).** A new `signups/static/signups/buttons.css` (cap 2400),
  linked from base.html after the edge sheet and before motion, only when the style is not
  Filled; `<html data-buttons="…">` only then. A Filled page is byte for byte as before.
  `site.css` untouched. Hover only in `@media (hover:hover)`; Filled keeps none. Print as
  today (the sheet is screen-only). Forced colours: one block, a 2px ButtonText line.
- **Colours (3928–3930).** `--btn-tint`, `--btn-hover`, `--btn-ink` computed in Python by
  `button_tint` (in `theming/palette.py`) against card, page, glow corners and paper grain,
  emitted by `Theme._button_props` in the light and dark blocks for Tinted and Outlined
  only, in `css`, `page_css` and `css_for_mode(text=True)`. Outlined's line is
  `--accent-edge`; Bold uses `--text` and `--accent-edge`. Round 82 changes none of the
  colours used here.
- **The main action (3927).** With Outlined the sheet sets `.secondary{border-width:1px}`
  so the main line is always twice the secondary's; the grey/black/white clubs' limit is
  accepted.
- **Phone bar (3925a).** Outlined bar on `--card`; Bold bar keeps the bar's shadow; the
  focus ring of a Tinted or Outlined bar is `--btn-ink` (`--on-accent` would vanish).
- **Editor (3938, 3939, 3933).** `"buttons"` added to `looks` in appearance-admin.js
  (17544 of 17550; no other byte may be added to that file this round); `_CHOICES`,
  `_DIFFERENCES` (after `card_style`), the fieldset, the saved-style and earlier-look
  buttons' `data-buttons`; look-mix.js draws it (Bold only with the bold cards; cap +250);
  thumbnails get `thumb-tinted`/`thumb-outlined`/`thumb-bold-button`.
- **Migration (3935).** `0032_button_style.py` (recheck the number when building).
- **German (3932).** «Schaltflächen», «Gefüllt», `pgettext("button style", "Tinted")`
  «Getönt», «Umrandet» and «Kräftig» reused, earlier-look labels «Gefüllte / Getönte /
  Umrandete / Kräftige Schaltflächen».
- **Ruling 3942 (main session).** Round 84 is built on top of round 83 (both touch
  look-mix.js and its cap).

The builder check's full text follows.


Scratch: `bc84/colours.py`, `table.py` (numbers), `buttons.css` (draft sheet, 2,118 bytes), `shots.py`/`shots.js`
(Chromium run of the draft sheet on a copy of the pages' buttons; `montage.png`), `table.md` (full colour table).
Nothing in any worktree was touched. Line numbers are from `wt/integ` (HEAD e2fb091).

### 1. Where the field goes (following `edge`)

**3921 - Name and choices.** Field `buttons`; `Appearance.ButtonStyle` TextChoices FILLED="filled", TINTED="tinted",
OUTLINED="outlined", BOLD="bold" (max_length 10). It is the fifteenth and last of `LOOK`.
No effective-value rule (see 3922).

**3922 - What `edge` did that `buttons` must NOT do.**
- `edge_of()` (theme.py:443, "only with the colour header") - no. Buttons have no dependency; the stored value is the shown value.
  Only normalise unknown -> "filled" in `theme_from` (as `card_style`, theme.py ~line 600, "only a known value": it becomes an attribute).
- No `if header == colour` in the shuffle (look-mix.js:44), no "unseen" rule in the `seen()` helper (look-mix.js:47).
- Not "straight" CSS-only: edge is never in `Theme.css` (1703); the button's three computed colours MUST be in the theme CSS (3930).
- No new static folder, no SVGs.

**3923 - The full list (edit/add).** (T = test to re-pin, see 3940)
1. `theming/models.py`: `LOOK` line 21-22 gets `"buttons"` last (after `"edge"`; update the comment at 19-20); `Appearance.ButtonStyle` beside `Edge` (l.174-183);
   `Appearance.buttons` after `edge` (l.251-256) with label «Buttons», help (3936); `StoredLook.buttons = CharField(max_length=10, default="filled")` after l.448 (comment "kept before round 84 are filled").
2. `theming/migrations/0032_button_style.py` - see 3935.
3. `theming/forms.py:183-184` `Meta.fields`: `"buttons"` right after `"edge"`, before `"month_overview"` (ten tests assert `fields[:len(LOOK)] == LOOK`, like 1723). The loops at forms.py:253 and :459 are generic over `LOOK`.
4. `theming/theme.py`: `Theme.buttons: str = "filled"` (beside l.240); `buttons_of(appearance)` (known value else "filled") beside `edge_of` (l.443); `buttons=` in `theme_from` return (l.547 area);
   `Theme._button_props(palette)` beside `_card_props` (l.303) and its three call sites `css` (l.337), `page_css` inherits, `css_for_mode(text=True)` (l.377) - never with `text=False` (poster, programme); docstrings "fourteen" at l.567/570 -> fifteen. `preview_theme` (l.566) is generic over `LOOK`.
5. `theming/palette.py`: new `button_tint(palette, towards)` (3930), or the same logic in theme.py (builder's choice; palette.py already holds `step_until`/`mix`/`contrast`).
6. `theming/look_code.py` + `static/theming/look-code.js` (3926); `theming/look_preview.py:69` comment; `README.md:470-480` example code and the lists of what a style/code keeps.
7. `theming/admin.py`: `_CHOICES` l.55 (`"buttons": Appearance.ButtonStyle.values` - this is what makes the preview iframes show it); `_DIFFERENCES` l.95-103 (new `"buttons"` entry, 4 labels, `pgettext_lazy("earlier look", ...)`, see 3934); `_NOT_IN_A_STYLE` l.135 and the two docstrings l.232, 266-270; fieldset l.571-572 (3931).
8. `theming/templates/admin/theming/appearance/change_form.html:145` and `:155`: `data-buttons="{{ style.buttons }}"` / `{{ look.buttons }}` on the saved-style and earlier-look buttons only. Ready-made buttons (l.~130) carry none, so pressing one leaves the buttons alone (the draft's "Ready-made styles keep Filled" must read: **pressing a ready-made style does not touch the buttons**, as for `card_style`/`edge`; its thumbnail shows Filled).
9. `static/theming/appearance-admin.js:94`: add `"buttons"` to `looks` (3938). That one array drives the preview URL (l.110), the change listeners (l.352) and the saved-style/earlier-look buttons (l.371).
10. `static/theming/look-mix.js:4` and :43-47 (3939).
11. `theming/thumbs.py:44-60` + `static/theming/look-thumb.css:25` (3933).
12. `signups/templates/signups/base.html`: `<html ... data-buttons>` (line 3) and the sheet link (line 23); `signups/static/signups/buttons.css` (new; 3924-3925).
13. Nothing in `theming/look_check.py`: no tip (3937). Nothing in `plans.py`, `history.py`, `compare.js`, `pick.js`, `context.py`, `views.py` - all generic over `LOOK` or URL-driven.
14. `docs/test-tour.md` (a step) and README (item **Buttons** after **Edge of the header**).

### 2. The button CSS

**3924 - Where.** New `signups/static/signups/buttons.css` (site.css stays byte-pinned). Linked in `base.html` at line 23, right after the edge link and before `{% block motion %}`:
`{% if theme.buttons and theme.buttons != "filled" %}<link rel="stylesheet" href="{% static 'signups/buttons.css' %}">{% endif %}`.
Consequences: it comes after every sheet in the `scripts` block (signup-bar.css, spotlight.css, cover.css, welcome.css, tint.css - tint.css stays the last sheet *of that block*, Ruling 1804 /test_cover_tint.py:389) and before motion.css. Linked in the editor's previews too. 404, csrf_failure, look_ended (all `base.html`) get it; `500.html` links only site.css and stays Filled.
`<html>` gets `data-buttons="tinted|outlined|bold"` only when not filled (like `data-motion`), so Filled pages are byte-for-byte as before (no attribute, no link, no custom properties). I prefer one sheet keyed by that attribute (shared forced-colours/bar/hover rules) over three sheets.
**Cap: 2,400 bytes** (draft `bc84/buttons.css` is 2,118). Everything inside `@media screen` (print is exactly as today: `form` buttons hidden, `.signup-bar` hidden, `.spotlight .button` hidden by home-print.css) except the forced-colours block. No `forced-colors: none` gate (Ruling 1746).

**3925 - Selectors (exact).** One compound, reused in every rule:
`[data-buttons="X"] :is(main button[type="submit"], .button):not(.secondary, .danger)` - specificity (0,3,2), beats `.signup-bar`/`.spotlight .button` (0,1,0/0,2,0) whatever the order; the bar-specific rules use `.button.signup-bar:not(.secondary, .danger)` (0,4,0) to beat it.
Primary (restyled):
- `a.button` in confirm_result.html:18 «Add to calendar» and :30 «Change or leave the waiting list»; csrf_failure.html:9; 404.html:9; theming/look_ended.html:9;
- `span.button` in `_spotlight.html:16` (aria-hidden pseudo-button; the card's title link covers it, so `:hover` on the span never fires - the hover rules also list `.spotlight-card:hover .button`);
- `a.button.signup-bar` (session_detail.html:30);
- `button type=submit`: session_detail.html:59 (Sign up / Join the waiting list), my_signups.html:15, manage.html:48 («Sign up again»).
Not primary (untouched): `.secondary` (all `a.button.secondary`, manage.html:57 Save), `.danger`, `.step` (steppers.js, month nav), `.lang button` (footer, outside `main`), `.mail-hint button` (`type=button`), `button.cal-link` (`type=button`, link-like), admin `fs-hide-button`/`cancel-link` (admin pages never load base.html), the emails' `_button.html` table button, share picture, link card.
`main button[type="submit"]` is deliberate: `.lang button` is also `type=submit` but sits in the footer; every in-`main` submit that is not `.secondary/.danger` is primary.

**3925a - Rules per style (draft in `bc84/buttons.css`, verified in Chromium 390 px, no sideways scroll, same 52 px height in all four):**
- tinted: `color:var(--btn-ink); background:var(--btn-tint); border-color:var(--btn-tint)` (the 1.5px border stays, so the size equals Filled).
- outlined: `color:var(--btn-ink); background:transparent; border:2px solid var(--accent-edge)`; plus `[data-buttons=outlined] .secondary{border-width:1px}` (3927).
- bold: `border:2px solid var(--text); box-shadow:3px 3px 0 var(--accent-edge)` (the card's recipe, site/theme.py:313, a little smaller).
- `@media (hover:hover)`: tinted -> `--btn-hover`; outlined fills `--btn-tint`; bold shadow 4px. Press: bold `box-shadow:1px 1px 0` (site.css:323 keeps the 1px `translateY` under `no-preference`; nothing else moves, so no reduced-motion rule is needed - delete the draft's «No hover with reduced motion...» sentence). Note Filled has no hover today and keeps none (the sheet is not linked for Filled).
- Phone bar (signup-bar.css:5-12): outlined bar `background:var(--card)` (transparent would show the page scrolling under a sticky bar); bold bar keeps the bar's own `0 -2px 12px` shadow instead of the offset one (a shadow at the screen edge is clipped); tinted/outlined bar ring `outline-color:var(--btn-ink)` - signup-bar.css:16 draws the ring in `--on-accent`, which is white or ink on a pale tint (invisible; this is a real bug the draft misses). Tinted bar is opaque, so it still reads as a bar over a picture; the bar's shadow stays (it carries the separation in light; in dark the 1.12-1.38 tint plus the text does).
- forced colours: `@media (forced-colors:active){[data-buttons] :is(...):not(...){border:2px solid ButtonText;box-shadow:none}}` (precedent: spotlight.css:48, signup-bar.css:18). The browser forces the colours; this keeps a visible line for tinted, and removes bold's shadow. Draft 3908 says what it should: «every style is the system's button with a 2px line»; print: «as today» (the sheet is screen-only).

### 3. The colours

**3928 - Palette facts (theming/palette.py).** Light: `button=accent` (if white or ink reaches 4.5, else darkened), `on_accent`=white/ink, `link=step_until(accent, BLACK, [bg, card])` (4.5), `edge=step_until(button, BLACK, [card, bg], 3.0)` (l.175-189). Dark: `accent=link=step_until(accent, WHITE, [bg, card])`, `on_accent`=better of white/ink, `edge=step_until(link, WHITE, [card, bg], 3.0)` (l.192-205). Page bg `#f7f5f0` (tinted: accent 6% in white), card `#ffffff`; dark bg `#121719` (tinted: accent 8%), card `#1b2225`. Glow/paper re-step `link`/`edge` against the glow corners/the grain's strongest pixel (l.230-293). `--accent-edge` is `palette.edge` (theme.py:171), already 3:1 on card and page.
**Round 82 does not change this**: its palette diff touches only the dark coloured header (`dark_band`), plus the dark notice-band rule and tint.css; dark `accent/link/edge/on_accent` are unchanged, so every number below holds for 3701-3703. Only a textual merge point: r82 edits the same `css`/`css_for_mode` dark lines in theme.py (`{self._card_props(dark)}}}{self._plate}{self._notice}}}`); put `_button_props` right after `_card_props` and expect a trivial conflict.

**3929 - Outline and Bold need no new colour.** Outline line = `--accent-edge` (3:1 on card and page by construction, glow and paper included). Bold = `--text` line + `--accent-edge` shadow, as the bold cards. Only Tinted/Outlined need computed colours.

**3930 - The tint and its ink, computed in Python (the algorithm the numbers below used).** Surfaces S = `[card, bg]` (+ for glow the `_box` corners of both glows, for paper `mix(towards, bg, alpha)`, exactly the list `_with_glow`/`_with_paper` build).
```
def button_tint(pal, towards, surfaces, lo=1.1):          # towards = BLACK (light) / WHITE (dark)
    for base in (pal.accent, pal.link):                    # the club colour; if no tint of it passes, its readable link colour
        for p in range(10, 41, 2):                         # share of the colour in the card colour, in 2 % steps
            tint = mix(base, pal.card, p/100)
            if all(contrast(tint, s) >= lo for s in surfaces): break
        else: continue
        break
    hover = mix(base, pal.card, min(p + 8, 70)/100)        # one step deeper (tinted hover)
    ink = step_until(pal.link, towards, [tint, hover, *surfaces], 4.5)   # link colour, nudged until 4.5:1 on the tint, its hover and the surfaces
    return tint, hover, ink
```
`--btn-tint`, `--btn-hover`, `--btn-ink` are emitted by `Theme._button_props(palette)` in both the light and the dark block (like `_card_props`), only for tinted and outlined, only in `css`/`page_css`/`css_for_mode(text=True)` (never the poster/programme). Ink is the same colour the link already is, nudged further, so it also holds on the plain surfaces (outlined, transparent fill). `lo` stays 1.10 against BOTH card and page (the page is the binding one in light: cream `#f7f5f0`).
Results over 15 club colours x light/dark x plain/tinted page (62 rows, `table.md`): tint/card >= 1.12, tint/page >= 1.10, ink/tint >= 4.73, ink/hover >= 4.50, line/card >= 3.03, line/page >= 3.01. Ruling 3904 holds everywhere, including white (needs the link fallback: 16 % of #707070 on a plain page, 10 % on a tinted page).

| club colour | mode | share | tint | ink | tint/card | tint/page | ink/tint | ink/hover | line | line/card | line/page |
|---|---|---|---|---|---|---|---|---|---|---|---|
| yellow #f5c400 | light | 36% | #fbeaa3 | #7c6400 | 1.21 | 1.11 | 4.73 | 4.54 | #ac8900 | 3.32 | 3.04 |
| yellow #f5c400 | dark | 10% | #313221 | #f5c400 | 1.24 | 1.38 | 7.94 | 6.51 | #f5c400 | 9.81 | 10.99 |
| lgreen #8fd14f | light | 30% | #ddf1ca | #4c6f2a | 1.20 | 1.10 | 4.84 | 4.64 | #6a9b3a | 3.30 | 3.03 |
| lgreen #8fd14f | dark | 10% | #273429 | #8fd14f | 1.24 | 1.38 | 7.08 | 5.87 | #8fd14f | 8.76 | 9.81 |
| grey #808080 | light | 18% | #e8e8e8 | #616161 | 1.23 | 1.12 | 5.05 | 4.60 | #808080 | 3.95 | 3.62 |
| grey #808080 | dark | 10% | #262c2f | #9b9b9b | 1.14 | 1.28 | 5.09 | 4.53 | #888888 | 4.55 | 5.10 |
| near-black #111111 | light | 10% | #e7e7e7 | #111111 | 1.24 | 1.13 | 15.27 | 12.74 | #111111 | 18.88 | 17.33 |
| near-black #111111 | dark | 10% | #262c2f | #9b9b9b | 1.14 | 1.28 | 5.09 | 4.53 | #888888 | 4.55 | 5.10 |
| blue #2563eb | light | 14% | #e0e9fc | #2157cf | 1.22 | 1.12 | 5.18 | 4.62 | #2563eb | 5.17 | 4.74 |
| blue #2563eb | dark | 10% | #212c39 | #7099f2 | 1.14 | 1.28 | 5.07 | 4.52 | #5585ef | 4.60 | 5.15 |
| forest #1f6f5c | light | 14% | #e0ebe8 | #1e6b58 | 1.22 | 1.12 | 5.22 | 4.61 | #1f6f5c | 6.02 | 5.53 |
| forest #1f6f5c | dark | 10% | #212d2f | #74a599 | 1.14 | 1.27 | 5.12 | 4.51 | #599486 | 4.61 | 5.17 |
| lake #1d5fa8 | light | 14% | #dfe9f3 | #1d5fa8 | 1.23 | 1.13 | 5.25 | 4.62 | #1d5fa8 | 6.45 | 5.92 |
| lake #1d5fa8 | dark | 10% | #222d35 | #79a1cb | 1.15 | 1.29 | 5.20 | 4.65 | #5c8cc0 | 4.58 | 5.13 |
| berry #a23b72 | light | 12% | #f4e7ee | #a23b72 | 1.20 | 1.10 | 5.14 | 4.55 | #a23b72 | 6.17 | 5.66 |
| berry #a23b72 | dark | 10% | #2b2a31 | #c789a9 | 1.14 | 1.27 | 5.13 | 4.59 | #bc7299 | 4.61 | 5.17 |
| sunshine #f2b705 | light | 30% | #fbe9b4 | #816203 | 1.21 | 1.11 | 4.73 | 4.53 | #b38704 | 3.29 | 3.02 |
| sunshine #f2b705 | dark | 10% | #303122 | #f2b705 | 1.22 | 1.37 | 7.27 | 6.02 | #f2b705 | 8.87 | 9.94 |
| coral #e4572e | light | 16% | #fbe4de | #a94022 | 1.22 | 1.12 | 5.01 | 4.54 | #e4572e | 3.68 | 3.38 |
| coral #e4572e | dark | 10% | #2f2827 | #e97856 | 1.12 | 1.25 | 5.01 | 4.50 | #e55e36 | 4.60 | 5.15 |
| slate #3d4a5c | light | 12% | #e8e9eb | #3d4a5c | 1.21 | 1.11 | 7.41 | 6.48 | #3d4a5c | 9.00 | 8.26 |
| slate #3d4a5c | dark | 10% | #252c30 | #979ea8 | 1.14 | 1.27 | 5.25 | 4.61 | #838b97 | 4.69 | 5.25 |
| alpine #1f4e8c | light | 12% | #e4eaf1 | #1f4e8c | 1.21 | 1.11 | 6.86 | 5.99 | #1f4e8c | 8.31 | 7.63 |
| alpine #1f4e8c | dark | 10% | #232c33 | #839dbf | 1.14 | 1.27 | 5.10 | 4.50 | #6b8ab3 | 4.54 | 5.09 |
| meadow #2e7d32 | light | 14% | #e2ede2 | #286e2c | 1.20 | 1.10 | 5.20 | 4.62 | #2e7d32 | 5.13 | 4.71 |
| meadow #2e7d32 | dark | 10% | #212e2a | #73a875 | 1.14 | 1.28 | 5.10 | 4.54 | #58975b | 4.60 | 5.16 |
| harbour #0e6f7c | light | 14% | #ddebed | #0d6875 | 1.22 | 1.12 | 5.28 | 4.66 | #0e6f7c | 5.86 | 5.38 |
| harbour #0e6f7c | dark | 10% | #202d31 | #69a6ad | 1.14 | 1.27 | 5.17 | 4.61 | #48929b | 4.50 | 5.04 |
| white #ffffff | light | 16% of link | #e8e8e8 | #606060 | 1.23 | 1.12 | 5.13 | 4.63 | #8a8a8a | 3.45 | 3.17 |
| white #ffffff | dark | 10% | #32383b | #ffffff | 1.36 | 1.52 | 11.90 | 9.01 | #ffffff | 16.13 | 18.07 |

### 4. Ruling 3903

**3927 - Decided: yes for Tinted and Bold always; yes for Outlined with one change and one accepted limit.**
Measured in Chromium (`bc84/montage.png`, yellow and grey, light and dark): Tinted (a fill, no line) and secondary (no fill, 1px line in `--border`, text colour) differ in kind; Bold differs by fill, thick line, shadow. Outlined is the weak one: main = 2px `--accent-edge` + `--btn-ink`, secondary = 1px `--border` + `--text`. The hue differs for coloured clubs (OKLab distance ink-vs-text 0.2-0.3, line-vs-border 0.1-0.3), but for grey, black, slate and white clubs it is 0.02-0.07 (line) and 0.07-0.25 (ink): there only the line weight and the ink tell them apart.
Rule: (a) in the Outlined style the sheet sets `.secondary{border-width:1px}` (Chrome rounds the secondary's 1.5px down to 1px on a 1x screen, to 3 device px on a 2x phone; against the main's 4, a 1px secondary is 2, so the main's line is always twice the secondary's); (b) the achromatic case is accepted, not engineered (no extra weight or size rules: the Filled style of such a club is also just grey; the editor's live preview shows it). The builder check does not need to decide anything further; the browser check pins "main border-width = 2x secondary's" for Outlined.

### 5. The look code and the stored looks

**3926 - Version bump: yes, `look3/`, 15 values** (same step as Ruling 1708). Today (look_code.py:1-9, 14-16, 62-66): `PREFIX="look2/"`, 14 values in `LOOK` order, `/`-joined; `read_look_code` takes `look2/` as-is and `look1/` by appending "straight", then demands `len == len(LOOK)`; any other head raises `ValueError("not a look code of this version")`. A fifteenth value under `look2/` would be indistinguishable from a wrong count, so:
- `PREFIX="look3/"`; `OLD_PREFIXES`: `look2/` -> append `"filled"`; `look1/` -> append `"straight","filled"`; count error message "fifteen values, or fewer after look1/ and look2/"; `look4/` and a `look3/` without fifteen are refused with the old messages. An old code therefore decodes as Filled (and straight for look1) - nothing else changes. Comments/docstring "fourteen" (look_code.py:3,7,8,15,66, look_preview.py:69, theme.py:567,570) updated.
- `look-code.js` (l.16 `"look2/"`, l.22-23): `const v = /^look([123])$/.exec(head)?.[1]; if (v < 2) parts.push("straight"); if (v < 3) parts.push("filled"); if (!v || parts.length !== names.length) return null;` and `make` writes `"look3/"`. **Size: 3,784 now, cap 3,800 (test_look_code.py:587)** - the change costs about 50 bytes: raise the cap to **3,900**.
- Preview links: the signed token holds the code string; an old `look2/`/`look1/` link still opens (Filled), as 1709 did. Round-trip tests: look3 written, look2 and look1 read as Filled.
- Saved styles, earlier looks, planned looks are NOT JSON here: they are real columns of `StoredLook` (models.py:425-448, abstract: `EarlierLook`, `SavedStyle`, `PlannedLook`). Rows saved before get the column default "filled" in the migration; `normalise_look` (models.py:46) and `StoredLook.save` are generic over `LOOK`, so nothing to add. Plans copy `LOOK` (plans.py:47,58); history.py:9 and admin.py:139,144,171,257,274,278,330 are generic. An unknown stored value must still load (no choices on `StoredLook`; `buttons_of` maps it to filled on the page; `look_code()` returns "" for it, like the other fields).

### 6. Migration number, caps, the editor's preview

**3935 - Migration `theming/migrations/0032_button_style.py`.** Latest in integ, r82-t1 and r83-t1 is 0031_logo_height (r82 and r83 add no migration and no model field; checked `git diff integ-wt` of both). Dependency `("theming", "0031_logo_height")`; 4 `AddField`: `appearance.buttons` (choices, `default="filled"`, help_text, label, max_length=10) and `earlierlook`/`plannedlook`/`savedstyle` `buttons` (`default="filled", max_length=10`), as `0025_edge.py`. Re-check the number when merging if any other round has landed.

**3938 - appearance-admin.js (cap 17,550; 17,533 now; hash-pinned).** The preview is a server-rendered iframe: `previewUrl()` (l.110) sends every name in `looks`; `preview_appearance` (admin.py:376) applies it through `_CHOICES`; `theme_from` -> `base.html`. So the only JS change is `"buttons"` in `looks` (l.94): +11 bytes = **17,544** (r82-t1 is 17,494 -> 17,505; r83-t1 is 17,533). It fits under 17,550 with 6 bytes to spare; raise the cap to 17,600 in the same test edit anyway (cap tests in test_card_style:693, test_cover_style:666, test_cover_tint:697, test_dark_mode_editor:125, test_earlier_looks:404, test_header_edge:734, test_logo_alone:455, test_month_overview:200, test_motion:638, test_text_size:354, test_theming:264, test_two_colour_styles:247) or leave them: if left, nothing else may be added to that file, and the "seven" in the comment at l.93 becomes "eight" (same length). The length+SHA pins to re-pin: test_card_style:692, test_motion:637, test_own_styles:564, test_editor_sections (SCRIPT_SHA256 l.213) and test_header_edge:734 (`== 17533`). No editor notes go in JS. The save-style / earlier-look buttons need no JS: l.371 loops over `looks` and skips a missing `data-` (ready-made buttons carry none).

**3939 - look-mix.js.** integ: 5,491 / cap 5,500 (test_look_mix.py:378, test_header_edge.py:744). r83-t1: 7,742 / cap 7,800 (its test l.379). The change: `GROUPS.shapes` gets `"buttons"` last (l.4; `slice(0,3)` unchanged); in `draw` after the edge line: `look.buttons = half("buttons", "filled"); if (look.buttons == "bold" && look.card_style != "bold") look.buttons = "filled";` (about 150 bytes with the group entry). Raise the cap by 250: **5,750 on integ, 8,050 on top of r83**. The `seen()` helper (l.47) needs nothing. The shuffle's extra `random()` call moves later draws in seeded tests of test_look_mix.py; re-pin those results. `fields.buttons` must exist or the shuffle disables itself (l.~58).
Other capped files touched: look-code.js 3,900 (3926). look-thumb.css has no cap test (3,652 B; +~330 B, 3933). edge.css untouched.

**3931 - The fieldset.** Put `"buttons"` right after `"card_style"` in «Shapes and header» (admin.py:572): corners, card style, buttons, motion, celebrate, header, pattern, edge. (The draft says «right after Corners»; cards then buttons read as one family of shapes and the form order does not matter, but the tests that pin the order change either way: test_card_style:136,140 (`names[corners:corners+3] == [corners, card_style, motion]`), test_motion:166, test_editor_sections:25,161.) `_DIFFERENCES`' key order (pinned test_header_edge:672) puts `"buttons"` after `"card_style"` too.

### 7. German (locale/de/LC_MESSAGES/django.po)

**3932.** The app's word for «button» is «Schaltfläche» (po l.3256). Cards help is third person («auf den Seiten der Familien»), so use the same instead of «Ihren» in the draft.
- Field label «Buttons» -> **«Schaltflächen»**.
- Help (English changed to match the cards' help: «How the main buttons look on the families' pages.») -> **«Wie die Hauptschaltflächen auf den Seiten der Familien aussehen.»** (pin exactly, full stop included, like 1745).
- «Filled» -> **«Gefüllt»** (new msgid).
- «Tinted»: the msgid already exists for the page background (po l.3107, «Leicht getönt»). Same English, different thing: use `pgettext_lazy("button style", "Tinted")` -> **«Getönt»** (a button is not «leicht»).
- «Outlined» -> reuse the card style's msgid, **«Umrandet»** (l.3181); «Bold» -> reuse **«Kräftig»** (l.3185). Same English word, same meaning in German (a line; a thick line and a shadow); no `pgettext` needed. Only the Translators comments say «cards»: add a second Translators comment on the new choices.
- Earlier-look labels (`pgettext_lazy("earlier look", ...)`, as the card ones l.2583-2589): «Filled buttons» **«Gefüllte Schaltflächen»**, «Tinted buttons» **«Getönte Schaltflächen»**, «Outlined buttons» **«Umrandete Schaltflächen»**, «Bold buttons» **«Kräftige Schaltflächen»**.
- A new `tests/test_german_round84.py` pins them (as test_german_round61.py).

### 8. The editor's thumbnails (round 69)

**3933.** `theming/thumbs.py:44-60` builds each button's picture from the look's palette: add `BUTTONS = {"tinted": "thumb-tinted", "outlined": "thumb-outlined", "bold": "thumb-bold-button"}` to the class list (l.55-61) and `("tint", tint)` to `colours` (computed by the same `button_tint` with the picture's palette: light, or dark when always dark). `look-thumb.css:25` (`.thumb-bar`, the 10x4 px "button" in the picture): `.thumb-tinted .thumb-bar{background:var(--thumb-tint)}`, `.thumb-outlined .thumb-bar{background:none;box-shadow:inset 0 0 0 1px var(--thumb-line)}`, `.thumb-bold-button .thumb-bar{box-shadow:inset 0 0 0 1px var(--thumb-text),1px 1px 0 var(--thumb-line)}`; forced-colours block at the end already outlines `.thumb-bar`. Ready-made thumbnails (`preset_thumbs`, values have no `buttons`) are Filled: `values.get("buttons")` -> no class. The picture's «Aa» card class names must not clash (`thumb-bold` is the card style's: hence `thumb-bold-button`).

### 9. Look check

**3937.** No tip: nothing blocks and nothing judges taste (Ruling 321), the colours are computed to pass, and `edge` has none either. The draft's «the look check if a tip applies» becomes «no tip».

### 10. Tests to write or re-pin (3940)

Pin: `Meta.fields`/`LOOK` order (ten tests, 3921 item 3); every look dict with 14 keys gains `"buttons"` where `normalise_look`/`record_earlier_look` index them (test_pattern_band `OLD` etc.); the `data-` count 14 -> 15 on the style buttons; the migration field lists of 0015/0021 (as 1750a); the `looks` line in the 14 test files that spell `"pattern", "edge", "layout"`; look codes in test_look_code (l.11-20: DEFAULT_CODE/OTHER_CODE become `look3/.../straight/filled`), test_look_on_a_phone, test_month_overview, test_cover_style, test_cover_tint, test_paper, test_soft_glow, test_welcome_headline, test_header_edge (its `look3/` refusal becomes `look4/`); the caps and hashes of 3938/3939/3926; `_NOT_IN_A_STYLE` (test_header_edge:700) and `list(_DIFFERENCES)` (:672).
New (`tests/test_button_style.py`): field + four choices + pinned help; migration default and no missing migration; `buttons_of` unknown -> filled; look3 written, look2/look1 read as Filled, wrong counts, look4 refused; Filled page byte-for-byte as before (no attribute, no link, no `--btn-*`); the sheet link after edge.css and before motion.css, the attribute set; `Theme.css` has `--btn-*` in light and dark only for tinted/outlined, never in `css_for_mode(text=False)`; buttons.css cap 2,400, everything inside `@media screen` except the forced-colours block, no `!important`; Python contrast: for ~15 colours x light/dark x plain/tinted/glow/paper, tint >= 1.10 on card and page, ink >= 4.5 on tint/hover/card/page; a Chromium measurement of the four styles on the session page in light and dark (computed colours = the theme's), the phone bar (outlined opaque, ring visible), main/secondary line widths 2:1 in Outlined, no sideways scroll; ready-made buttons without `data-buttons`; saved style/earlier-look/plan round trips; shuffle rules; German.

### 11. What is wrong, risky or missing in the draft

**3941.**
1. 3909 «Ready-made styles keep Filled»: wrong direction. Pressing one must leave the buttons alone (`_NOT_IN_A_STYLE`, no `data-buttons`); only their thumbnails are Filled (3923.8, 3933).
2. 3909 «Compare with the saved look (its own label)»: compare.js is URL-driven and generic (compare.js:7-8); nothing to add. «The look check if a tip applies»: none (3937).
3. 3901 position «right after Corners»: put it after Cards (3931). 3911 help: use «families' pages», not «your pages» (3932).
4. 3902 list is right in spirit; the exact list is 3925. Missing: the spotlight's `span.button` (hover is dead there, use the card's), `look_ended.html`, `404.html`, `csrf_failure.html`; `.lang button` is `type=submit` (hence `main`).
5. 3906 «No hover with reduced motion beyond a colour change»: meaningless; there is no hover on buttons today and nothing moves. Hover rules go in `@media (hover:hover)`; Filled gets none.
6. 3907: the phone bar needs three explicit rules (opaque outlined bar, own shadow for bold, ring colour); signup-bar.css:16 ring is `--on-accent` = invisible on tint/white (3925a).
7. 3908: print is «as today» (sheet is `@media screen`); forced colours: one block, 2px `ButtonText` (3925a).
8. 3904 holds but is bound by the page colour in light, not the card (tint/page 1.10-1.13); white needs the link fallback; the algorithm must include the glow/paper surfaces (3930). WCAG 1.4.11: a Tinted button's fill (1.10-1.2:1) is not a 3:1 boundary; the label text and position identify the control, which is acceptable, but Tinted is the weakest style - say so in the help or leave it (the draft's 1.1:1 is what the spec allows).
9. 3909 «Try a new look (draws all four, Bold only together with the bold cards)»: fine, but costs look-mix.js 150 bytes -> raise cap (3939).
10. 3912 look code: the draft never says `look3/`; it must (3926).
11. 3910: the live preview needs no work beyond `_CHOICES` + `looks` (3938); the thumbnails need CSS in look-thumb.css (3933). The preview's submit button has `data-pick="accent"` (session_detail.html:59): leave it (club colour still decides the colours).
12. Bold's offset shadow is not clipped anywhere on the families' pages (spotlight card has `overflow:hidden` but 1.25rem padding); scrollWidth = innerWidth at 390 px in all 32 test pages.
13. Merge points: r82 edits the same `Theme.css` dark lines; r83 raises look-mix.js to 7,742 (cap 7,800). Build after both, or expect trivial conflicts in theme.py and test_look_mix.py.

## 4. What the builder decided (Rulings 3950a–3950n)

Measured in Chromium (the suite's `test_in_chromium_the_four_styles_light_and_dark`, and the
dev server on a copy of the check database), the colours the pages showed equal the ones
`button_tint` computes; the contrasts are the least over every surface the button sits on
(card, page, glow corners, paper grain):

| Look | Tint | Hover | Ink | Ink : tint | Ink : hover | Ink : surfaces | Tint : surfaces | Outlined line : surfaces |
|---|---|---|---|---|---|---|---|---|
| #e4572e light, glow, club-colour header | #f7cdc0 | #f5bfb0 | #95381e | 5.05 | 4.53 | 5.59 | 1.11 | #db542c 3.01 |
| #e4572e dark, paper, light header | #2f2827 | #3f2d28 | #ec8669 | 5.63 | 5.06 | 4.61 | 1.12 | #e55e36 3.38 |
| #b4462b light, paper, club-colour header | #f4e5e1 | #eed6d0 | #943923 | 5.98 | 5.29 | 4.60 | 1.12 | #b4462b 3.42 |
| #b4462b dark, paper, club-colour header | #2c2a2b | #3a302f | #d29080 | 5.46 | 4.89 | 4.54 | 1.13 | #c6725e 3.37 |

All four styles: 52 px high, nothing scrolls sideways at 390 and 1280 px, the phone bar opaque
(tinted: the tint, outlined: the card) with its 3px ring at 5.05–7.34 : 1 on it.

- **3950a – The look code came with the field.** A fifteenth value in `LOOK` breaks every
  look code at once (tests build codes at import), so plan tasks 1 and 2 were built and
  committed together, as round 61 did (Ruling 1750a).
- **3950b – Where `buttons` stands.** Right after `card_style` wherever this round chooses an
  order: the fieldset (3931), `_CHOICES`, `_DIFFERENCES`, `_NOT_IN_A_STYLE` and `looks` in
  appearance-admin.js (where the order only orders the preview's address). Last where the order
  is the stored one: the model field and `LOOK` after `edge`, `Meta.fields` after `edge`, the
  look code's fifteenth value, `data-buttons` after `data-edge` on the style buttons,
  `GROUPS.shapes` in look-mix.js. On `<html>` the attribute comes after `data-motion`.
- **3950c – `button_tint` as 3930 wrote it, no further fallback.** Over 7,520 palettes (a
  216-colour grid and 19 named colours × the four backgrounds × both headers × with and without
  a second colour × light and dark) and a dense sweep of 65,840 (4,096 colours), the club
  colour's tint or else the link's always passed: the link was needed 762 and 4,806 times,
  neither never. The closest calls: tint to a surface 1.10000, ink to the tint 4.595, to the
  hover 4.50004, to a surface 4.50007, the outlined line 3.00001. `button_surfaces` builds the
  surfaces (card, page, both glows' `_box` corners, paper's `mix(towards, bg, PAPER_ALPHA)`),
  `button_tint(palette, towards, paper)` is cached like the palettes.
- **3950d – No `--btn-*` in print.** `page_css`'s print block stays as it was: the sheet is
  screen-only, so print shows the buttons as before (3924).
- **3950e – The bar keeps its shadow on hover and press too.** The bold hover and press rules
  leave out `.signup-bar` (3925a gave the bar its own shadow; a 4px or 1px offset would replace
  it under a finger or a mouse).
- **3950f – The pictures' bar in one rule, inside look-thumb.css's cap.** 3933's three rules
  would take look-thumb.css from 3,652 to 3,900 bytes; its cap is 3,800 (test_look_thumb,
  Rulings 2527, 2567 — the builder check thought there was none), not one this round may raise.
  So one class, `thumb-button`, and one rule,
  `.thumb-button .thumb-bar{background:var(--thumb-fill);box-shadow:inset 0 0 0 1px var(--thumb-ring,#0000),1px 1px var(--thumb-drop,#0000)}`
  (3,790 bytes), with thumbs.py giving the colours: tinted the pages' own tint (`button_tint`
  with the picture's palette, light or always dark, paper counted); outlined the card through it
  and a line in `--thumb-line` (the pages' `--accent-edge`); bold the club colour, a line in the
  text colour and a 1px shadow in `--thumb-line`. Filled and unknown values add nothing, so the
  ready-made pictures and every filled one are as before. Should the three classes of 3933 be
  wanted after all, the cap has to go to 3,900.
- **3950g – Unknown stored values.** An earlier look with a value the form does not offer is
  named as stored (as the edge, Ruling 1725); the pages, the pictures and the shuffle read it
  as filled.
- **3950h – The bold press beats the hover.** On the dev server Chromium showed the 4px hover
  shadow while a mouse pressed: the hover rule, listing `.spotlight-card:hover .button`, was
  (0,5,0), the press (0,4,2). The press now lists the same three, each `:active`, and follows
  the hover: (0,5,0) both, the later wins; pressed, the shadow is 1px (2,375 of 2,400 bytes).
- **3950i – The shuffle.** 3939's line as two statements on two lines (7,936 of 8,050
  bytes). Round 83's pin of 1,200 seeded draws stays as it was rather than being re-pinned: a
  form that offers only filled buttons draws no random number for them (`half` stops at an
  empty rest), so with `"buttons": ["filled"]` in the frozen options and the new key set aside
  the digests are round 83's exactly. The four styles are tested by how often they come:
  filled about 61 %, tinted and outlined about 17 % each, bold about 6 % and only with the bold
  cards. Where a test held every other shape to the form's, it holds the buttons too.
- **3950j – `_CHOICES` in task 4.** The editor's previews are the page with `buttons=` in the
  address, so the sheet's tests needed it before the editor task.
- **3950k – appearance-admin.js's cap stays 17,550.** 3938 allowed 17,600; the file is 17,544
  bytes, the two lines of 3938 and nothing else, so six bytes remain for the next round.
- **3950l – Tests renamed with their meaning.** In test_header_edge,
  `test_codes_are_written_as_look2_with_the_edge_last` became
  `test_codes_are_written_with_the_edge_after_dark_mode` and `test_look2_round_trips`
  `test_the_edge_round_trips`; test_look_on_a_phone's refused prefix moved to `look4/` and its
  cap test is `test_the_scripts_cap_is_3900_bytes`. The `look2/` codes pasted in test_cover_tint
  and test_welcome_headline stay: they still read, now with filled buttons.
- **3950m – In Chromium at a device pixel ratio of 1** the site's 1.5px line is drawn 1px wide,
  so the suite compares lines as Chromium reports them: outlined's main line 2px against the
  secondary's 1px; the other styles' secondary as the filled page draws it.
- **3950n – What the suite cannot do, the scratch run did.** The suite's Chromium has no pointer
  and no forced colours, so hover, press and forced colours were measured on the dev server:
  tinted hover the deeper tint, outlined hover filled with the tint, bold hover 4px and pressed
  1px; forced colours a 2px line in the system's text colour on every styled button, no shadow;
  printed, the form's button and the bar hidden as before.

## Merged onto rounds 79–83 (Rulings 3953a–3953k)

Round 84 was built on round 83 as it was first merged (31e954b), without round 82's and round
83's review fixes, round 80 (a status that speaks), round 81 (the small things) and round 79
(the session page). Its seven commits were picked onto them; git stopped once, on the cap of
look-mix.js in test_look_mix and test_header_edge. For every file round 84 touched, its change
on the merge is the change it made on 31e954b, line for line, apart from the rulings below.

- **3953a — the pictures' button.** Ruling 3950f is accepted: one class, `thumb-button`, and
  one rule in look-thumb.css, 3,790 of its 3,800 bytes. No later round touched look-thumb.css
  or thumbs.py.
- **3953b — the shuffle.** look-mix.js keeps round 83's code whole (the logo's colours, twin
  swatches lent once, a pale cream not lent: 8,047 bytes) and adds round 84's 194: «buttons»
  last in `GROUPS.shapes` and the two lines of the draw. 8,241 bytes; the cap goes to 8,250,
  the least multiple of 50 that fits, in each test that pins it: test_look_mix
  (`test_the_script_is_small`), test_header_edge (`test_try_a_new_look_knows_the_edge`) and
  test_button_style (`test_try_a_new_look_knows_the_buttons`), each with a comment naming this
  ruling. Round 83's digests of the 1,200 seeded draws hold as pinned, nothing re-pinned: as
  3950i says, a form that offers only filled buttons draws no random number for them. Round
  83's review tests (twins, cream) press with the letters and the shapes kept, so they draw no
  buttons either.
- **3953c — appearance-admin.js.** No later round changed the file, so the merged file is
  round 84's byte for byte: the `looks` line and the comment («eight») are its only changes
  from integration's; 17,544 bytes, SHA-256
  `e3125c4997214a2215c73e381d6cd52053e5525ce0ddb50153e0c0ecb47a59d7`, the cap 17,550. Round 84
  had already re-pinned every pin (test_card_style, test_motion, test_own_styles,
  test_editor_sections, test_header_edge, test_button_style); no test of a later round pinned
  17,533 or the old SHA, so nothing else moved.
- **3953d — palette and theme.** Merged without a conflict. The dark block of `Theme.css`
  reads `{_card_props(dark)}{_button_props(dark)}}}{_plate}{_notice}}}`; `_notice` keeps round
  82's `self.notice and self.header == "colour"` (Ruling 3752a); palette.py keeps `dark_band`;
  tint.css's dark duo `var(--second, var(--accent))` (Ruling 3752b) is untouched;
  `button_tint`, `button_surfaces` and `_button_props` are as round 84 built them. Round 84
  moves no palette pin: test_dark_band's 3,008 palettes and every page hash hold; the only hash
  it moves is appearance-admin.js's (3953c).
- **3953e — base.html.** Merged without a conflict: `data-buttons` after `data-motion` on
  `<html>`; site.css, status.css, lines.css, then the preview's pick.css and pick.js; the page's
  own block (with round 79's session-columns.css and signup-bar.js); edge.css; buttons.css; the
  motion block. buttons.css does not move up between lines.css and pick.css: Ruling 3924 puts it
  after the edge's and before motion.css, after every sheet of the page's own block, and its
  rules are written to win from there (the bar's ring and its opaque outlined fill over
  signup-bar.css). Round 79's `style="--col:64rem"` stays on the look-preview band, the header,
  the notice band and the footer. A filled page has neither the attribute nor the link: the
  pinned pages of test_card_style, test_motion and test_dates_on_one_card, all filled, keep
  their hashes. test_button_style's order test now reads `site, status, lines, cards,
  spotlight, month, welcome, edge, buttons, motion`.
- **3953f — the page-hash helpers.** Round 84 adds none and changes no pinned page. In
  test_card_style `before_round_74` (home) or `session_page_before_round_74` (session page),
  then `before_round_80`, `before_round_81` and `before_round_79` run as the later rounds left
  them, each finding exactly what it removes; round 84's edits of that file (`BASE` with
  `buttons`, the fieldset order, the script's pin) are elsewhere in it.
- **3953g — the tests.** Both sides kept. No later round added a fourteen-key look dict or a
  `look2/` code, so none gained `buttons`; the renames of 3950l touch no test a later round
  changed. One meeting of behaviours: round 79 hides the phone's sign-up bar while the form is
  on screen (Ruling 3422), and on the short session page of round 84's Chromium test (390 ×
  900) the form was on screen, so the bar could not take the keyboard's focus. That page's
  session now has round 79's long description (`LONG` from test_the_session_page): the form
  starts below the screen, the bar shows and is measured as a keyboard reaches it.
- **3953h — German.** tests/test_german_round84.py stays xfail (seven); no catalogue was made
  or compiled and locale/ is as integration has it.
- **3953i — seen in Chromium.** The dev server on a migrated copy of the check database
  (#b4462b, second colour #2f5d8a, paper, club-colour header with the wave and dots, bold
  cards, the notice), at a device pixel ratio of 2: the session page (full, so the waiting
  list's button) at 1280 and 390 px with tinted, outlined and bold buttons, light and dark, at
  1280 also scrolled; the home page in dark with outlined buttons, at 1280 and 390, at the top
  and at the spotlight. The colours are 3950's table for #b4462b (light: tint #f4e5e1, hover
  #eed6d0, words #943923, line #b4462b; dark: #2c2a2b, #3a302f, #d29080, #c6725e). At 1280 the
  sign-up card stands beside the details and stays in view when scrolled, its button 52 px with
  the style; bold's 3px shadow is not clipped by the card's `overflow-y: auto`. At 390 the bar
  shows at the foot when the page opens (the form is below the screen): tinted on the tint,
  outlined on the card, bold with the bar's own shadow, the ring's colour the words' for tinted
  and outlined. Dark under the club-colour header, the notice band is the cards' colour (round
  82) and the spotlight's outlined button reads on the card. No sideways scroll anywhere.
  Nothing looked wrong.
- **3953j — README and the test tour.** Merged without a conflict. Round 84's tour step («the
  bar at the bottom stays solid») needs no word about the bar hiding by the form: round 79's
  own step says it.
- **3953k — the migration.** No later round added a migration: `0032_button_style` follows
  `0031_logo_height`, and `makemigrations --check` finds no change.

## The code review (Rulings 3954a–3954f)

A read-only code review of 23d56f6..65ffa89 found no high or medium bug. A sweep of 78,848
palettes held every guarantee: the tint stands at least 1.10:1 from every surface, the words
at least 4.5:1 on the tint, its hover and every surface, and the outline at least 3:1. axe found no
contrast problem on seven looks. The shuffle, the look codes and the migration held. Its findings,
ruled:

- **3954a — the phone bar is the system's button in forced colours (low).** With Tinted or
  Outlined, buttons.css's colours outranked the bar's forced-colours rule, so in a Windows
  contrast theme the bar's words turned link-blue. buttons.css's forced block gives the bar
  `ButtonText` on `ButtonFace`, as Filled and Bold already show it (Ruling 3908). The sheet
  may grow to 2450 bytes. A Chromium test with forced colours checks the bar's colours in
  all four styles.
- **3954b — Bold's focus ring clears its shadow (low).** For most clubs the ring and the offset
  shadow are the same colour, so on two sides they fused into one band that looked like the
  hover. On a bold button the ring sits 5 px out (`outline-offset`), clear of the 3 px shadow.
- **3954c — the thumbnail's tint on paper.** The style thumbnails build the tint with the
  paper's palette, as the page does. In 1,066 of 16,384 paper cases the two differed.
- **3954d — words.** README and the test tour say printed pages show the buttons «as before»
  (print hides only the form, the bar and the spotlight's button). The tour compares the lines
  on the confirmation page, where «Add to calendar» and «Change or deregister» stand together.
- **3954e — German word order.** The earlier-look labels read «Schaltflächen gefüllt /
  getönt / umrandet / kräftig», like «Karten kräftig» and «Ecken rund» before them (the main
  session's German).
- **3954f — a stale docstring.** `tests/test_german_round84.py` no longer says its tests are
  expected to fail.

## What the fixes decided (Rulings 3954g–3954l)

One commit per ruling on b8c39f9, in the order 3954c, 3954a, 3954b, 3954d, then this
section; 3954e was the main session's, 3954f needed nothing.

- **3954g — the bar in forced colours (3954a).** One rule at the end of buttons.css's forced
  block, in the sheet's own bar selector: `[data-buttons] .button.signup-bar:not(.secondary,
  .danger) { color: ButtonText; background: ButtonFace; }`. Its (0,4,0) outweighs the tinted
  and outlined colours (0,3,2) and, coming later, ties and beats the outlined bar's card (0,4,0);
  signup-bar.css is untouched and still says what Filled shows. Chromium's emulated forced
  colours resolve ButtonFace to the canvas colour, so only the words showed the fault: before,
  the tinted and outlined bar's words were LinkText (rgb(0, 0, 159) in the light system
  colours, yellow in the dark), now all four styles equal Filled (black on white, white on
  black). The suite can now do this much in forced colours (3950n said it could not):
  `test_in_forced_colours_the_bar_is_the_systems_button_in_every_style` runs the suite's
  visit with `page.emulateMedia({ forcedColors: "active", colorScheme })` at 390 px on a
  session page with the bar showing, the light look in the system's light colours and the dark
  look in its dark ones, and checks the bar's words, fill and 2px line against Filled's ButtonText and
  ButtonFace. It fails on the sheet before 3954a.
- **3954h — the cap: 2,450.** The cap test is now `test_the_sheet_stays_within_its_cap_of_2450_bytes`.
  The header comment became one line (193 bytes to 64): 2,384 bytes after 3954a. 3954b's 46
  bytes and its comment took three other comments shorter (the press, the bar, the forced
  block): 2,450 of 2,450. Nothing more fits; the next rule needs a new cap.
- **3954i — Bold's ring (3954b) in the bold rule itself.** `outline-offset: 5px` is a declaration
  of `[data-buttons="bold"] :is(main button[type="submit"], .button):not(.secondary, .danger)`,
  not a rule of its own with `:focus-visible`: the site draws an outline on a button only on
  `:focus-visible` (site.css:64), so the result is the same, and the separate rule (140 bytes)
  did not fit beside 3954g's under 2,450. The bar needs its ring inside: the bold bar's rule
  (0,4,0) puts back signup-bar.css's `outline-offset: -.35rem` (pinned in
  `test_the_phone_bar_stays_a_bar`); 5px out, its `--on-accent` ring would lie on the page
  (white on a light page) and below the screen's foot. In Chromium: the focused main button's
  offset 5px with Bold at 390 and 1280, light and dark, 2px with the other three; the bar's
  -5px in all four, as Filled's (-.35rem, which Chromium snaps to whole pixels at a ratio of
  1). On the dev server (#b4462b, paper, a ratio of 2) the ring stands clear of the 3px shadow
  with a gap, light and dark, and the sign-up card does not clip it (22px from the button to
  the card's edge, the ring reaches 8px).
- **3954j — the picture's tint on paper (3954c).** For a tinted bar on paper, thumbs.py builds
  paper's palette (`build_palettes(accent, coloured_header=…, second=…, paper=True)`, light or
  always dark) and takes the tint from it; every other colour of the picture stays the plain
  palette's, as before. A diff of the old and new `look_thumb` over 377,408 looks (4,096 club
  colours × the four backgrounds × both headers × auto and always dark × the four styles,
  with and without a second colour wherever paper or a tinted bar is drawn) moved only `--thumb-fill`, only for tinted on paper, in
  2,132 looks, and the fill equals the page's tint in every look. Of the review's 16,384 paper
  cases, 1,066 differed before, none now. No pin of tests/test_look_thumb.py moved (none draws
  a tinted bar on paper). In test_button_style, `test_each_style_draws_the_bar_in_its_colours`
  takes the expected tint from paper's palette (a comment names 3954c; for #e4572e the value
  is the same), and `test_on_paper_the_pictures_tint_is_the_pages` pins #00ff88 on paper to the
  page's #e0ece7 (it was #dbede5), with both headers, the other colours unchanged.
- **3954k — the words (3954d).** Print leaves out every form (site.css's print block hides
  `form`: the sign-up form, and also «Sign up again» and the numbers on the manage page and
  the form of «My sign-ups»), the bar and the spotlight's button; README says «the forms», the
  tour «only the forms, the phone's bar and the spotlight's button are left out». The tour's
  outlined comparison is on the page the confirmation link opens: «Change or deregister» has
  a thinner line than «Add to calendar» above it. No test pinned the README's or the tour's
  sentences.
- **3954l — the docstring (3954f).** tests/test_german_round84.py's docstring was already
  rewritten with 3954e and no test there is marked xfail; nothing to do.
