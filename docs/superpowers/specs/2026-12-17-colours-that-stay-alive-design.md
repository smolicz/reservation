# Round 92: colours that stay alive («Farben, die lebendig bleiben»)

Date: 2026-12-17. Rulings 4701–4706; builder check 4721… (§3); main session 4740…;
built 4760a… (§4); code review 4761a… (§5); what the fixer decided 4762a… (§6).

## 1. Why

On dark pages and in the «Getönt» buttons the club's colour turns grey, olive or brown.
Computed with the project's own functions (theming/palette.py at the round's base, by a prototype
of this round's functions patched over it),
the critique's findings 5–7 hold:

- **The dark link greys.** `_dark` steps the club colour towards white in sRGB, 2 % at a time,
  until it has 4.5:1 on the page and the cards (`step_until`). White has no hue, so every
  step takes chroma: navy #1f3a5f keeps 52 % of its OKLCH chroma (#79899f), plum 57 %,
  burgundy 55 % with its hue 7° off (#af7980, a pink-grey), slate 58 %, alpine 62 %, steel
  blue #2f5d8a 67 %, lake and berry 71 %. The dark accent, buttons and edges are the same
  colour, so the whole dark page goes grey.
- **The dark header of a light yellow or orange is olive or brown.** Round 82 (Ruling 3701a)
  caps the dark band at OKLCH lightness .45 for every hue. Red, pink, blue, green and violet
  have dark versions that read as themselves (rust #97280b, raspberry #9f0046, navy #233f64).
  Yellow and orange have none: #f2c400 becomes #685300 (olive), #ff9f1c #7a4800 (brown), the
  sunshine preset #6d5000, amber #754b00 (round 82's check accepted «amber an ochre»).
- **The tint loses the hue.** On a light page the tint is a share of the club colour in the
  card, which keeps its hue; where no share stands out (pale and very light colours, and a
  yellow with the glow) it falls back to the link colour's share, a darker, greyer tone:
  #f2c400 with the glow gives #e5e0cc (16 % of its chroma). On a dark page the share is mixed
  into the card #1b2225, itself a blue-green grey, and at 10–20 % the card's hue wins:
  burgundy's dark fill #2a2b2e is 107° off with 5 % of its chroma, plum 67°, berry 58°,
  forest 35°.
- **The phone's bar follows the button style** (Ruling 3907): Outlined draws it as a
  card-coloured box with a line, Tinted as a pale fill. It is the one control that floats over
  the page, and the weakest style wins there.

Where this round departs from the critique:

- The dark link keeps **the club's own chroma**, not `max(C, .09)`: that would invent colour
  for a grey-blue like slate (C .035).
- The light band is only for **light yellow to orange** (OKLCH hue 50°–120°, lightness .70 or
  more). Pink, coral and light blue darken into colours that are still theirs.
- The tint takes **half** the club's chroma, not .6: on a plain page yellow's share keeps
  53 %, so half is where the old rule already was; and its lightness starts from the card's,
  not from .95.
- No look-check tip about lost chroma (the critique's item 5): the loss is fixed by
  construction, and a tip about a defect the code no longer has is noise.

## 2. Rulings

- **4701 — the dark link keeps the club's hue and chroma.** A new
  `lift_until(colour, backgrounds, minimum=TEXT_MIN)` in theming/palette.py: the colour
  itself if it has `minimum` against every background; otherwise, in OKLCH, its hue and its
  chroma (a grey, chroma below GREY_CHROMA, stays grey), at the lowest lightness above its own
  that reaches `minimum` against every background, found by 24 bisection steps on the colour
  as drawn (`_oklch_colour`, which lowers the chroma only where the sRGB gamut ends). White
  passes against every dark background, so the result always passes. It replaces
  `step_until(…, WHITE, …)` for the link wherever a dark palette steps it: `_dark` (so the
  dark accent, its text, the edge and the light band's pattern follow), and `_with_glow` and
  `_with_paper` when `towards` is WHITE (one private helper picks `lift_until` for WHITE and
  `step_until` for BLACK). Light palettes are untouched. The admin's dark links
  (theme.py:127) still step from `dark.link`, now a livelier start. Amends the «by the rule it
  follows without one» of Rulings 1522–1523 (glow) and 2305/2322 (paper) for dark pages.
  Numbers (old → new; chroma kept; contrast on the card, the lower of page and card):

  | colour | dark link | dark tinted fill (hue off) |
  |---|---|---|
  | forest #1f6f5c | #599486 80 % → **#499580** 101 %, 4.53 | #212d2f 20 %, 35° → **#0e2f26** 51 %, 1° |
  | lake #1d5fa8 | #5c8cc0 71 % → **#498ad6** 100 %, 4.52 | #222d35 16 %, 14° → **#102b4a** 49 %, 0° |
  | berry #a23b72 | #bc7299 71 % → **#ce6399** 100 %, 4.51 | #2b2a31 9 %, 58° → **#471b32** 50 %, 0° |
  | sunshine #f2b705 | unchanged (reads already) | #303122 15 %, 26° → **#382700** 35 %, 2° |
  | coral #e4572e | #e55e36 96 % → **#e75930** 100 %, 4.51 | #2f2827 6 %, 9° → **#511605** 50 %, 0° |
  | slate #3d4a5c | #838b97 58 % → **#7a899d** 101 %, 4.53 | #252c30 35 %, 24° → **#252b33** 49 %, 1° |
  | alpine #1f4e8c | #6b8ab3 62 % → **#5889cc** 100 %, 4.50 | #232c33 16 %, 15° → **#162b46** 49 %, 1° |
  | meadow #2e7d32 | #58975b 82 % → **#4a984c** 100 %, 4.52 | #212e2a 14 %, 30° → **#0f3010** 50 %, 0° |
  | harbour #0e6f7c | #48929b 90 % → **#3f93a0** 100 %, 4.53 | #202d31 23 %, 9° → **#092d33** 50 %, 1° |
  | navy #1f3a5f | #79899f 52 % → **#6b89b4** 101 %, 4.50 | #242c31 20 %, 21° → **#1f2b3d** 51 %, 2° |
  | plum #6b2d5c | #a37d9a 57 % → **#b671a3** 101 %, 4.52 | #292b31 10 %, 67° → **#3e2236** 49 %, 1° |
  | burgundy #7a1f2b | #af7980 55 % → **#cd6a6f** 101 %, 4.52 | #2a2b2e 5 %, 107° → **#471e21** 50 %, 1° |
  | steel blue #2f5d8a | #6d8ead 67 % → **#5c8bbb** 100 %, 4.50 | #232d33 20 %, 15° → **#182c40** 51 %, 0° |
  | yellow #f2c400 | unchanged | #303221 17 %, 22° → **#352900** 34 %, 0° |
  | orange #ff9f1c | unchanged | #322e24 11 %, 23° → **#402200** 39 %, 2° |

  (101 %: the hex rounding.) Yellow's and orange's dark fills keep 34–39 %: at lightness .29
  the sRGB gamut allows no more for those hues; a dark yellow is olive whatever one does, and
  their words (the club colour itself, 7.1–8.6:1) carry the colour.
- **4702 — a light band for light yellow and orange on dark pages.** A new
  `dark_header(colour, bg) -> (band, words)`: for a colour with OKLCH chroma ≥ GREY_CHROMA, hue
  from 50° to 120° (LIGHT_BAND_HUES) and lightness ≥ .70 (LIGHT_BAND_FROM), the band is
  `_oklch_colour(min(lightness, .78), chroma, hue)` (LIGHT_BAND_LIGHTNESS) with INK words;
  for every other colour it is `dark_band` as round 82 made it, with the page's text stepped
  to 4.5:1 as today. `_dark` and round 85's `_second_header` call it, so a yellow second colour's
  band follows too; `dark_band` itself is unchanged and keeps its tests. The pattern follows by
  the coloured band's own rule. The cap of .78 keeps the band a little calmer than the light
  page's (yellow .84 → .78); the floor (Ruling 3701b) holds by far. The header's logo already
  sits on a white plate on every coloured header (site.css `.site-header-colour .brand img`);
  the notice band below stays the cards' colour (Ruling 3752a); the dark `theme-color` is the
  band, so the browser's bar matches. Of the 743 colours of round 82's sweep, 62 take the light
  band (the oranges, ambers, golds, yellows, khakis and yellow-greens that are light); their
  words have 7.6:1 at least. Numbers: sunshine #6d5000 → **#e6ad00** (ink 9.5:1), yellow
  #685300 → **#ddb200** (9.6), orange #7a4800 → **#fe9e1a** (9.3), amber #754b00 →
  **#f4a300** (its own lightness, .77; 9.25); the other eleven of the table keep their band.
  Amends 3701a (the .45 cap holds for every other colour) and 4029 (the second colour's dark
  band).
- **4703 — the tint keeps the club's hue.** `button_tint` (Rulings 3904, 3930):
  - On a light page, as today: the first share of the club colour, 10–40 %, that stands 1.1
    from every surface; its hover 8 % more.
  - Where no share stands out (light page), and always on a dark page: the tint is drawn in
    OKLCH with the palette accent's hue and half its chroma (BUTTON_TINT_CHROMA = .5; a grey
    stays grey), its lightness moved from the card's towards `towards` in steps of .01
    (BUTTON_TINT_STEP) until it stands BUTTON_TINT_MIN from every surface; the hover four steps
    further (BUTTON_HOVER_LIGHTNESS = .04).
  - The words as today: the link colour stepped until 4.5:1 on the tint, the hover and every
    surface.

  The link-colour fallback goes (3930's «takes its link colour's instead», and 3954c's
  explanation of it). Light tints change only where the fallback was used: yellow with the glow
  #e5e0cc → **#f6e0a0**, sunshine with the glow #e6e0cd → **#f7da9f**, orange with the glow
  #e7dbca → **#ffd5ad**, #00ff88 on paper #e0ece7 → **#a9fbc0**, white #e8e8e8 (the same, a
  grey) with hover #dddddd → #dbdbdb. Every dark tint changes (the table in 4701).
- **4704 — the phone's bar is always filled.** In buttons.css every
  `:not(.secondary, .danger)` becomes `:not(.secondary, .danger, .signup-bar)` (the three style
  rules, their hovers, Bold's press, the forced-colours line), and the four rules for the bar
  go: Outlined's card fill, Bold's shadow and inset offset, Tinted's and Outlined's ring
  colour, and the forced-colours colours of 3954a (signup-bar.css's own forced rule, ButtonText
  on ButtonFace with a line, then applies alone, as on a filled page). `:not()` counts its most
  specific argument, so the rules keep (0,3,2) and nothing else moves. The bar is drawn as
  signup-bar.css and site.css draw it with Filled: the club colour, its text, the shadow, the
  inset ring in `--on-accent`. buttons.css shrinks from 2,450 to 2,030 bytes; its cap goes
  from 2450 to 2100. Replaces 3907 (the bar follows the style) and the bar parts of 3925a,
  3950h, 3954a and 3954b.
- **4705 — the proof: the same sweeps.** All computed by the prototype; the builder reruns them
  on the code:
  - Light palettes byte for byte: test_dark_band's `LIGHT_BEFORE` (3,008 palettes) is
    unchanged. `DARK_REST_BEFORE` is re-pinned (the prototype gives
    `39202681a5b6ded7a12d9a9ce0f0ba76a569c2f2e65f2edb0f181b644a282414`; the builder takes it
    from the code and says so).
  - Dark links: round 82's 743 colours × plain and tinted × plain, glow and paper (4,458
    palettes): the link has 4.5:1 and the edge 3:1 against the cards, the page and every glow
    corner and grain pixel; where lifted, its hue is within 2.3° of the club colour's, its
    lightness not below it, and its chroma at least 99 % of the club's unless the gamut
    stops it (pure blues and violets, down to 48 %); a grey stays a grey.
  - Dark headers: 1,486 palettes: words ≥ 4.5:1 (7.6 with ink, 5.8 with light words),
    the floor 1.5 from page and cards, the pattern 4.5 under the words.
  - Tints: test_button_style's 21 colours × 4 backgrounds × both headers × with and without a
    second colour × light and dark (672): the tint 1.1 from every surface, the words 4.5 on
    tint, hover and every surface, the hover a step further, the edge 3:1. None fails; 72
    light tints change (all fallback cases) and all 336 dark ones. Round 84's dense sweep
    (65,840 palettes, Ruling 3950c) is rerun.

  Pinned values that change, and only these:
  - test_dark_band: PINS amber → `("#f4a300", "#0b0f10", "#c88600")`, the other nine as they
    are; the hue-and-read test takes `min(club lightness, .78)` for a light band; the sweep
    expects INK words on a light band and DARK_TEXT elsewhere; `dark.header ==
    dark_header(accent, dark.bg)[0]`; the constants test adds .70, .78 and (50, 120).
  - test_button_style: TABLE's dark pairs: #f5c400 (#362900, #f5c400), #808080 (#2a2a2a,
    #9d9d9d), #1f6f5c (#0e2f26, #6aa897), #e4572e (#511605, #ec7e5e), #ffffff (#2a2a2a,
    #ffffff); the light pairs as they are. The share test keeps its light half; its dark half
    becomes the OKLCH rule; `test_white_falls_back_to_its_link_colour` becomes «white's tint is
    a grey»; `test_on_paper_the_pictures_tint_is_the_pages`'s #e0ece7 → #a9fbc0.
  - Dark links pinned as hex: test_paper (#7daba0 → #63ae98, #8ba3c3 → #70a2e6, and the
    `link == step_until(…)` assertions become `lift_until` for dark), test_soft_glow's palette
    table, test_card_style `DARK_BOLD` (#599486 → #499580) and the dark light-header pattern
    (#263736 → #233735), test_always_dark's and test_second_colour's CSS strings. Pages pinned
    by hash blank the theme's `<style>` (test_card_style's `VARYING`), so no page hash moves
    for the colours; the bar's rules leave every page's bytes alone (a static sheet).
- **4706 — what does not change.** Light palettes and every light-page colour except the five
  fallback tints above; the look and its codes (no new field, no migration); the editor, its
  JavaScript and the look check; the email and printed pages (light). Words: none new; no
  German test file. README: the dark-mode paragraph («On dark screens the club colour keeps its
  hue; a light yellow or orange header stays light, with dark words») and the button-style
  paragraph («The bar at the foot of a phone's screen is always filled»).

## 3. Builder check (Rulings 4721–4739) and what the main session decided

The read-only builder check binds over §2 where they differ; the main session's rulings bind over both.


Port of the draft built in `bc92/work`; targeted run of 60 theming/hash test files: 414 failed, 6587 passed; the checkout was not touched.

**4721 — The draft's numbers reproduce.** Dark link/tint table for 15 colours (navy #79899f→#6b89b4, fill #242c31→#1f2b3d, words #869ec2; yellow band #685300→#ddb200; sunshine #e6ad00; orange #fe9e1a), the TABLE pins (#f5c400 (#362900,#f5c400), #808080 (#2a2a2a,#9d9d9d), #1f6f5c (#0e2f26,#6aa897), #e4572e (#511605,#ec7e5e), #ffffff (#2a2a2a,#ffffff)), light fallback tints (yellow glow #f6e0a0, sunshine glow #f7da9f, orange glow #ffd5ad, #00ff88 paper #a9fbc0, white hover #dbdbdb) and the new `DARK_REST_BEFORE` digest `39202681a5b6ded7a12d9a9ce0f0ba76a569c2f2e65f2edb0f181b644a282414`.

**4722 — Dark link (4701) `lift_until` accepted.** Sweep of 743 colours × plain/tinted/glow/paper (2,972 dark palettes): link ≥ 4.5:1 and edge ≥ 3:1 against card, page, glow corners and paper pixel, 0 failures (worst 4.502); worst hue shift 2.29°; chroma kept ≥ 97% except pure blues/violets (min 48%, gamut limit). All nine presets and 25 named colours pass.

**4723 — Light header band on dark pages (4702): lower `LIGHT_BAND_FROM` from .70 to .64.** At .70, oranges/ochres at L .55–.699 (hue 50–120, e.g. #c98000, #d18500, Material #f57c00) fall into the brown band #774a00. Ink contrast on the light band for hue 50–120: L .56→3.91, .60→4.61, .62→4.97, .64→5.40, .66→5.81, .70→6.76; .64 is the first value with ≥5.4. With .64: 73 colours get the light band, min ink 5.81, min band-vs-page 5.45; checked on 4,458 header palettes incl. second colours: words ≥4.5, pattern ≥4.5, floor ≥1.5, 0 bad. Keep `LIGHT_BAND_LIGHTNESS` .78 (yellow band Y≈.46 is dimmer than the page text Y≈.83 and than the club's own accent chips; screenshot at 390 not glaring). No chroma limit beyond GREY_CHROMA and gamut. Beware hex rounding at the threshold (#cf8d60 has L .6998).

**4724 — Tinted button (4703).** Share rule on light first, OKLCH otherwise, always OKLCH on dark. Sweep 32 colours × 4 backgrounds × header × second × light/dark = 1,024 cases: tint ≥1.1 vs every surface, words ≥4.5, hover lighter than tint on the card, 0 failures; 124 light and 512 dark cases change; light palettes of the unchanged cases are byte-identical.

**4725 — Bar always Filled (4704) via `:not(.secondary, .danger, .signup-bar)`.** Verified in Chromium in all four button styles, light and dark: bar stays Filled (accent bg, ink text, shadow). Forced colours: bar is ButtonFace/ButtonText with a 2 px border in all four styles, from signup-bar.css's own forced rule — so fix 3954a's forced-colours bar rule in buttons.css is unnecessary: drop it. Specificity of the main rules stays (0,3,2). buttons.css measured 2030 B; tighten the cap test from 2450 to 2100.

**4726 — Light palettes stay byte-identical.** `LIGHT_BEFORE` (45e5b149…) passes unchanged; only dark blocks move.

**4727 — Pins that change (draft was incomplete).** CSS digests (dark blocks): `CSS_BEFORE` in test_card_style, test_motion, test_heading_font; test_paper `BEFORE`; `DARK_REST_BEFORE`. Page hashes: test_dates_on_one_card's three `before_round_63` pins (`VARYING_1964` does not blank `<style>`) and test_lists_that_fit `INDEX_BEFORE` (organiser area `admin_links` steps from `dark.link`). **Correction: no look_thumb pin changed** (test_look_thumb, test_year, test_status_chips do not fail). Round 91 must be built first because both rounds re-pin test_dates_on_one_card.

**4728 — Pin values.** Re-derive every pinned dark hex from the new palette functions, not by hand; the TABLE pins in 4721 are the expected results.

**4729 — Ripples.** `signups/year.py` lines 222–223 (ripple from the lifted accent) changes colour, no test fails; r87 dark picture filters read `theme.dark.accent`: re-pin dark hexes it pins; r86 look sheet dark values move; r90 status fills use muted/few/wait edges and are unaffected; `theming/theme.py` `admin_links` is affected (INDEX_BEFORE).

**4730 — Accessibility.** Dark link ≥4.5 on page/card/glow/paper; edge ≥3; tinted button words ≥4.5; bar fill is the accent with ink text as before; forced colours unchanged; no motion added.

**4731 — Docs.** README ~614–627 (buttons paragraph mentions the bar: now «always Filled») and docs/test-tour.md ~115 («bar at the bottom stays solid») updated.

**4732–4739 — Test update list** (existing tests to change; all hex-literal consumers are inside these files):
- test_always_dark: `test_follow_the_device_and_always_light_are_as_before`
- test_button_style: `test_each_style_on_the_main_buttons`, `test_every_rule_is_on_screen_but_the_forced_colours_one`, `test_forced_colours_draw_the_systems_button_with_a_line`, `test_forced_colours_give_the_bar_the_colours_filled_gives_it`, `test_hover_only_where_a_pointer_hovers_and_never_for_filled`, `test_in_chromium_the_four_styles_light_and_dark` (bar fill = palette accent in all styles), `test_on_paper_the_pictures_tint_is_the_pages[light/colour]`, `test_the_builder_checks_numbers[#f5c400,#808080,#1f6f5c,#e4572e,#ffffff]`, `test_the_phone_bar_stays_a_bar`, `test_the_tint_is_the_club_colours_share_and_the_hover_eight_more`, `test_white_falls_back_to_its_link_colour`; `MAIN` constant gains `.signup-bar`; cap 2450 → 2100
- test_card_style: `test_bold_on_the_default_look_light_and_dark`, `test_outlined_on_the_default_look`, `test_soft_writes_the_css_byte_for_byte_as_before` (3)
- test_dark_band: `test_a_second_colours_band_is_deepened_as_the_club_colours`, `test_the_light_palettes_and_the_rest_of_the_dark_ones_are_as_before`, `test_the_sweep` (2), `test_the_ten_colours` (2; amber pin → #f4a300 band), `test_the_text_bisection_keeps_the_text_and_the_hue` (6)
- test_dates_on_one_card: `test_the_pages_without_kinds_are_served_as_before_round_63` (3 page hashes; missed by draft)
- test_header_second: `test_always_dark_draws_the_dark_band`, `test_only_the_band_changes` (×18), `test_the_browser_bar_follows_the_second_band`, `test_the_dark_band_is_the_second_colour_deepened_as_round_82_deepens_the_club_colour`, `test_the_glow_and_paper_keep_the_band_in_the_theme`, `test_the_manifest_names_the_band_and_the_icons_keep_the_club_colour`
- test_heading_font: `test_with_same_the_css_is_byte_for_byte_as_before`
- test_lists_that_fit: `test_the_index_is_the_same_page_but_for_the_moved_rules_and_the_link`
- test_motion: `test_the_theme_css_is_the_same_whatever_the_motion` (2)
- test_paper: `test_every_colour_on_the_page_reads_on_the_grain` (×149, `link == step_until` → `lift_until`), `test_plain_tinted_and_glow_css_are_byte_for_byte_as_before` (×9), `test_the_default_colour_on_paper`, `test_the_organiser_area_keeps_the_plain_colours`
- test_second_colour: `test_a_stored_value_that_is_not_a_colour_is_ignored` (×4), `test_with_a_second_colour_both_blocks_declare_all_three`, `test_without_a_second_colour_the_css_is_byte_for_byte_as_before`
- test_soft_glow: `test_links_lines_and_edges_are_stepped_against_the_glows` (×124), `test_plain_and_tinted_palettes_are_as_before` (×40), `test_the_glow_palettes_of_the_pinned_colours_are_as_before` (×20)

### What the main session decided

- **4740 — the builder check stands.** Rulings 4721–4739 are accepted in full: the light band
  from L .64 (4723), the phone bar always Filled with no extra forced-colours rule (4725), the
  pins 4726 lists, and the dark colours that rounds 86 and 87 read (4729).
- **4741 — order.** Round 92 is built after round 91; it changes only dark palettes, so every
  light page and light palette stays byte for byte the same, proved by the existing hashes.
- **4742 — what a club sees.** The README's look section and the test tour get one sentence:
  in dark mode the club colour now keeps its own hue (a navy stays blue, a yellow header stays
  yellow with dark words) instead of greying out.

## 4. Built (Rulings 4760a…)

Built test-first in six commits on eef1f93, round 95 included (358c0e0 here before: corrected by
Ruling 4761c), one per plan task (the seventh is this section).
Every pin, digest and cap the builder check quotes was re-measured on this tree; where it
differs, a ruling below says so.

- **4760a — the dark link (4701), measured.** `lift_until` and `_reach` as 4701; `_dark`,
  `_with_glow` and `_with_paper` use them. Round 82's 743 colours × plain and tinted × plain,
  glow and paper (4,458 dark palettes): the link 4.5000 at worst, the edge 3.0006, the hue
  2.29° at worst, 2,419 lifted. Where the gamut allows, the chroma kept is at least 97.05 % of
  the club's, not 99 %: a hex's 8-bit rounding takes up to .002 off a low chroma, so the test
  asks for `.99 × club − .002`; the gamut's limit goes down to 48.2 % (pure blues and violets).
  `LIGHT_BEFORE` (3,008, `45e5b149…`) unchanged; `DARK_REST_BEFORE` re-pinned from the code,
  `39202681a5b6ded7a12d9a9ce0f0ba76a569c2f2e65f2edb0f181b644a282414`, the prototype's.
- **4760b — test_soft_glow's tables re-derived, dark lines only.** A script wrote the dark lines
  from the code and left every light line: of the plain and tinted table 36 of 52
  link/accent/edge values, 24 second/second-edge and 18 patterns moved; of the glow table 18 of
  26, 12 and 9. Task 2 then moved the sunshine and pure yellow headers to their light bands
  (#e6ad00 with pattern #bd8e00; #bfbf00 with #9d9d00), ink words.
- **4760c — the digests and page hashes, each proved by a diff.** Every one was taken at
  358c0e0 and on this tree and the two compared declaration by declaration: the theme's CSS
  differs only in the dark `--accent`, `--accent-edge`, `--link` (and `--pattern` under a
  light header, a tone of the link); the organiser area only in the dark `--link-fg`,
  `--link-selected-fg` and the four `--button-*bg`. Re-pinned: test_card_style `CSS_BEFORE`
  default `ebde79a8…`, berry `0cda8b23…`, alpine `81c8a632…`, `DARK_BOLD` #599486 → #499580,
  the dark pattern #263736 → #233735; test_paper's nine `BEFORE` and three `ADMIN_BEFORE`
  digests, its links #7daba0 → #63ae98 and #8ba3c3 → #70a2e6; test_dates_on_one_card's three
  page pins (`023abc33…`, `aa773a01…`, `92b5d39a…`); test_lists_that_fit `INDEX_BEFORE`
  (`3cee12af…`); test_always_dark's, test_second_colour's (#499580, #233735) and
  test_session_picture_colours' dark accent (4729). test_motion and test_heading_font (4727)
  read test_card_style's `CSS_BEFORE` and have no pin of their own. test_text_size reads
  test_second_colour's CSS; test_button_style's TABLE took interim dark pairs in task 1
  (#202e2e/#6aa897, #2f2826/#eb7755) before task 3's final ones.
- **4760d — the light band (4702, 4723).** `dark_header` is cached like the palettes (64
  entries); test_dark_band's fixture that caps the band clears that cache too. 4723's #f57c00
  has OKLCH L .712, so it took the light band at .70 already; the tests' «from .64» oranges are
  #c98000, #d18500, #e07a2e and #cf8d60. On the gamut grid the ink on a light band is 5.38 at
  worst (L .64, hue 51°; 4723 rounded it to 5.40), so the test's floor is 5.3. Measured: 73 of
  743 colours take the light band, ink ≥ 5.81 on them, the band ≥ 4.86 from page and cards
  (4723 said 5.45; ≥ 1.5 is the rule), light words on a deep band ≥ 5.81. A gold second colour
  (#f2b705) now draws #e6ad00 with ink words, #6d5000 before (test_header_second,
  test_notice_band_dark, the browser bar, the manifest).
- **4760e — the OKLCH tint (4703).** From the card's OKLCH lightness, steps of .01 towards white
  (dark) or black (light) until the tint stands 1.1 from every surface; the hover .04 further
  from the card than the tint, clamped to 0–1; chroma half the club's (none below
  GREY_CHROMA), its hue, `_oklch_colour` keeping it in gamut. On light pages the share rule
  comes first, from the club colour only: where none stands out the OKLCH rule replaces the
  link's share. Pins: TABLE's dark pairs as 4705; the share test's dark half #362900/#423200;
  white's tint #e8e8e8, hover #dbdbdb (#dddddd before); the paper picture #a9fbc0. 672 cases:
  tint ≥ 1.1000, words ≥ 4.5016, edge ≥ 3.0000; the hue within 1.77° where the tint's chroma is
  .02 or more (2.72° at .018, the hex); 72 light fallbacks.
- **4760f — round 84's dense sweep rerun (3950c).** 4,096 colours (each channel 00, 11, … ff)
  and test_button_style's 21 named ones × 4 backgrounds × both headers × light and dark: 65,872
  palettes (3950c's 65,840 counted 19 named). No failure; closest calls: tint 1.10000, words on
  the tint 4.59512, on the hover 4.50003, on a surface 4.50000, the edge 3.00001. 4,814 light
  palettes take the OKLCH tint (3950c: the link's share 4,806 times), all 32,936 dark ones. Of
  the 36,198 OKLCH tints with chroma .02 or more, 466 are more than 2° from the club's hue,
  4.61° at worst (#ccaaaa with glow, chroma .020), 2.49° from chroma .04: a dark, nearly grey
  tint's hex. This is 4703's «where its chroma allows»; the code is as 4703 says.
- **4760g — buttons.css (4704, 4725).** 2,035 bytes, not 2,030: its two comments name Ruling
  4704. Cap 2100. Its selectors in test_look_on_one_sheet (4151g) follow the new `:not()`
  (missing from 4732–4739's list). test_button_style's bar tests became
  `test_the_phone_bar_is_always_filled` and `test_forced_colours_leave_the_bar_to_its_own_sheet`;
  its Chromium tests see the bar filled in every style, and in forced colours ButtonText on
  ButtonFace with a 2px line in every style, unchanged.
- **4760h — screenshots.** Dark, at 390 and 1280, home and session page, device scale 2, before
  and after, in `/tmp/claude-0/s/869182837240/scratchpad/r92/shots/`:
  `{before,after}-{navy,yellow,green-second}-{home,session}-{390,1280}.png` (navy tinted, yellow outlined with dots, green with a yellow second colour's band, glow,
  tinted, bold cards).
- **4760i — every dark pair in Chromium.** test_colours_that_stay_alive's walk: the seven
  colours of the round with burgundy and orange, with and without a second colour, always dark
  and auto-dark, home at 390 and the session page at 390 and 1280, the scrollbars hidden up to
  430 px (4371a); 108 pages. Lowest found: words on the band 5.94, on the bar 5.38, on tinted
  buttons 5.27, chips 8.83, date tiles 5.38, links and other buttons 4.50, body text 6.96;
  fills and lines: the bar 5.04, filled 4.50, outlined 4.52, bold 13.5 (the tinted fill 1.11,
  3904); focus rings: band 5.94, bar 5.38, the rest 4.50. Large text is held to 3:1 (WCAG): the
  spotlight's date in a navy second colour's `--second-edge` reads 3.02 at worst (yellow with a navy
  second colour on a plain dark page), as before this round (3.21 here before: corrected by Ruling
  4761b).
- **4760j — not done.** The second colour's dark edge (`--second-edge`) is still stepped in sRGB,
  so a navy second's spotlight date greys a little (#646e92); lifting it in its hue as 4701
  lifts the link is left for a later round (done by Ruling 4761b). No new words, no German test file
  (4706).

The full suite on this tree, once, without `-n`, as the review ran it on 6cae641: «11551 passed,
1 skipped» (Ruling 4761c, which takes the review's run; the line here before was «2 failed, 11346
passed in 1813.68s»).

## 5. Code review (Rulings 4761a…)

A read-only review of 6cae641 (the full suite there: 11551 passed, 1 skipped) found no High
finding, one Medium and five Low. It confirmed:
- light palettes unchanged (48,114 compared);
- a dark sweep of 87,480 palettes at every floor;
- bounded loops, and a pure cache key;
- 432 Chromium visits and axe-core, with no contrast failure;
- the light band, the phone bar in every style and in forced colours, every re-pinned hash, and
  the README and tour.

The main session rules:

- **4761a — Creams and warm greys keep the dark band (M1).** `dark_header` gave the light band to
  any colour of chroma ≥ .02 in hues 50–120°, so `#989888` got a light band while `#989898` got a
  dark one, and so did ivory against cream. The light band needs its own floor:
  `LIGHT_BAND_CHROMA = .06`, which tan `#d2b48c` (C .064) still passes. Below it the dark band of
  round 82 applies. A sweep case covers near-greys and off-whites, and pairs closer than ΔE .02
  get the same kind of band. 4723's lemon cap at L .78 stands.
- **4761b — The second colour's dark edge keeps its hue (L1, and 4760j).** On dark pages
  `second_edge` is lifted in its own hue with the same function as 4701's link
  (`_reach(second, WHITE, [card, bg], UI_MIN)`, or the round's own name for it). It is no longer
  stepped towards white in sRGB. The floor stays 3:1: the spotlight date (19 px, weight 700) is
  large text. The spec's 3.21 is corrected to the measured worst case, 3.02 (yellow with a navy
  second colour on a plain dark page). The test walks that combination. Dark page pins move
  only in `--second-edge`.
- **4761c — §4 names its true base (L2).** The commits sit on eef1f93 (round 95 included), not
  358c0e0, and the suite line is the reviewer's, 11551 passed.
- **4761d — thumbs.py tidied (L3).** The stale «the tint's fallback» comment and the paper
  palette that now equals the plain one go.
- **4761e — The look sheet names the phone bar (L4).** Under «Buttons», one line with the two colours
  the bar uses:
  - English: «On phones the sign-up button at the foot of the screen is always filled.»
  - German: «Auf dem Handy ist die Schaltfläche zum Anmelden unten am Bildschirm immer gefüllt.»
- **4761f — The year chart keeps the hue too (L5).** `signups/year.py` lifts with
  `lift_until(club, backgrounds, 7.0)` instead of stepping towards white.

## 6. What the fixer decided (Rulings 4762a…)

Built test-first on 8e438bc: one commit for each code ruling of §5, one that corrects the near-grey
sweep's docstring, one that wraps the new tests' long lines, and this section's, which also corrects
§4 (4761c).

- **4762a — the light band's chroma floor, measured (4761a).** `LIGHT_BAND_CHROMA = .06` beside the
  other light-band constants; `dark_header` asks for it instead of GREY_CHROMA. Of round 82's 743
  colours 66 take the light band, not 73: #a0a080, #c0a080, #c0c0a0, #e0c0a0, #e0e0c0, #ffe0c0 and
  #ffffe0 (chroma .040–.058) keep the dark band. Tan #d2b48c (.064) and wheat #f5deb3 (.062) keep the
  light one; cream #fffdd0 and lemon chiffon #fffacd (.058) now take the dark one. The sweep case:
  4,940 colours within 16 levels of a grey in red and blue (chroma up to .056) and 16 off-whites by
  name. All take the dark band, and of the 280,767 pairs closer than ΔE .02 that hold a near-grey
  (chroma below .04) none differ. Before, 15,282 differed, 217 near-greys and 12 of the 16 off-whites
  took the light band. The only pin that moved is test_dark_band's count (73 → 66). `LIGHT_BEFORE`
  and `DARK_REST_BEFORE` blank the band and stay.
- **4762b — the second colour's edge is lifted on glow and paper too (4761b).** «No longer stepped
  towards white in sRGB» reads as 4701 reads for the link. So `_with_glow` and `_with_paper`, which
  check the edge again against the glows' corners and the grain, lift it there too, with `_reach`
  against their own backgrounds. On light pages `_reach` is the step towards black it was. Without a
  second colour the edge stays the club colour's edge: `second_edge == edge` holds, and those
  palettes are byte for byte as before. `_with_paper` takes `second` as `_with_glow` does. Yellow
  with a navy second colour:

  | page | before | now |
  |---|---|---|
  | plain | #5f6a8e (chroma .058, 3.02:1) | #5469a2 (.094 of navy's .095, 3.01) |
  | tinted | #646e92 | #576ba6 |
  | glow | #6d7798 | #5f75b0 |
  | paper | #7b83a2 | #697fba |

  The sweep: round 82's 743 colours as a yellow club's second colour, on a plain, tinted, glow and
  paper page. The edge has 3:1 against what it is checked on. Where lifted, its hue is within 2.34°
  (slate #3d4a5c, chroma .035, on the tinted page: the hex's rounding, so the test allows 2.5°), and
  its chroma at least 99 % of the colour's where the gamut allows. Pins moved, all dark
  `second_edge`: `DARK_REST_BEFORE` (`39202681…` → `354351bf6de48625cfd5706b7efd2a4523d8f270cb37db4bfea1f472ff1cb26d`;
  a field-by-field diff shows only Alpine's red second colour on paper, #dd5146 → #ea4232),
  test_paper's default-colour pin, and the rule test_soft_glow and test_paper restate (`lift_until`
  for a dark second colour). Pages pinned by hash blank the theme's `<style>`: no hash moved. The
  Chromium walk of yellow with navy on a plain dark page, always dark and auto-dark (home at 390 and
  1280, the session page at 390), finds no pair short. The spotlight's date there is #5469a2, in
  navy's hue; round 92's own walk finds it at 3.11 on the card on a tinted page.
- **4762c — where the bar's line goes, and room for it on A4 (4761e).** The line goes only under
  tinted and outlined buttons. Filled and bold buttons are the bar's colours already, so there it
  would repeat their swatch. It goes under the «Buttons» of the section that shows the pages: the
  light swatch, or the dark one when dark mode is always on («On the pages»). There it reads: the
  sentence, a chip and the code of the bar's colour (the palette's accent), then «Text on it» (round
  86's words) and its text's code. New msgid: «On phones the sign-up button at the foot of the screen
  is always filled.» with a `# Translators:` comment. Its German is in tests/test_german_round92.py
  (xfail).
  The German worst case (4144: outlined, dark mode always on) no longer fitted: its shapes ended 18 px
  above the page's foot, and the line took three rows in the dark column (+37 px). So, in print only,
  the line is in the sheet's small print (6.5 pt, as the tiles' names and the grid's key), the dark
  colours' gap and padding go from .4 to .2 mm, and the sections' top margin from 3 to 2.5 mm. With the
  German sentence put into the loaded catalogue (a scratch test, not committed), the German worst case
  ends 11 px above the foot, 12 px with dark mode auto (the line then under the light buttons). It is
  one A4 page, and the three German tests pass. The committed German test of round 86 passes as it is.
- **4762d — the year chart lifts the dark accent (4761f).** `lift_until(theme.dark.accent, …, 7.0)`:
  the colour the code stepped from, already the club's hue (4701). The children's bar steps down from
  it as before. Navy's adults #9aafcc → #8eadda, plum #cd9ec0 → #dc95c8, burgundy #dd9a9d → #f58e91,
  forest #83b7a9 → #6eb9a3; the hue within 1° of the dark accent's, 7:1 on the card and the track, the
  children 2.23:1 from the adults at worst (2.2 asked).
- **4762e — the picture's tint (4761d).** `look_thumb` builds one pair of palettes. The tint reads the
  page, the cards and the club colour, which paper leaves alone, and the grain's pixel through
  `button_tint`'s `paper`. A test compares 23 colours × 3 headers × with and without a second colour ×
  light and dark with the tint of paper's own palette, and finds them the same. Another finds one
  `build_palettes` call.

The full suite on this tree, once, without `-n`: «11640 passed, 1 skipped, 3 xfailed in 1945.84s
(0:32:25)». The three xfails are round 92's German tests, which wait for the catalogue.
