# A moment of joy (round 72)

## 1. Why

A family signs up, opens the email and presses the link. The page they land on, «You are
signed up», is the end of the whole journey, and today it is quiet: a green circle with a
tick, the session, two buttons. It is right that it is calm; it could also be glad. A family
club is the kind of place where a small celebration fits.

Writing on micro-interactions agrees on how to do it well: keep confetti for a moment that
matters (a purchase, an account, here a confirmed place), never make people wait for it, never
cover what they need next, and give people who ask their device for less motion the plain
success page instead (web.dev, UX Planet, Smashing Magazine). Done every time, it tires; done
once, it lands.

This round makes the confirmation glad: the circle settles in with a small bounce, the tick
draws itself, and a few pieces of confetti in the club's colours fly out from behind the circle
and fade, once, in about a second. The organiser can turn it off.

## 2. Rulings

- **2801 — what moves.** On the confirmation page's success state only: the green circle
  (`.hero-ok`) scales from .6 to 1 with a slight overshoot (350 ms); the tick's stroke draws
  from start to end (450 ms, starting at 150 ms); ten small pieces (dots, short bars, one
  triangle, 6–9 px) start behind the circle and travel 36–72 px outward at even angles with a
  little spin, fading out by 1,000 ms. Transforms and opacity only, and the tick's `stroke-dashoffset` (2826). Nothing repeats.
- **2802 — only the moment itself.** The celebration shows when this visit confirmed the place
  (`ConfirmOutcome.CONFIRMED`), or when it was confirmed less than ten minutes ago (a mail
  scanner may have opened the link first, and the family's visit then reads «already
  confirmed»). A visit to the same link later, the waiting-list page, the full and closed
  pages and the manage page stay as today. A place paid online goes through the manage page,
  which does not celebrate (out of scope).
- **2803 — never for less motion.** Everything moves inside `@media screen and
  (prefers-reduced-motion: no-preference)`; outside it the pieces are not drawn and the tick and
  circle are as today. In forced colours and in print the pieces are not drawn.
- **2804 — nothing hides or waits.** The pieces sit behind the circle's layer, inside a box
  no larger than 12rem around it, `pointer-events: none`, `aria-hidden="true"`; the heading,
  the card and the buttons are where they are now and usable at once. No layout shift: the
  pieces are absolutely placed inside the hero.
- **2805 — the colours.** The pieces take the club colour (`--accent`), the second colour
  (`--second`, else the club colour's edge colour) and the success green (`--ok`), in turn. They
  are decoration; no contrast minimum applies, and a club colour close to the page background
  is fine because the green and the edges still show.
- **2806 — the choice.** A new field `Appearance.celebrate`, boolean, default **on**, label «A
  small celebration when a sign-up is confirmed», help «When a family confirms their sign-up,
  the tick draws itself and a few pieces of confetti in the club's colours fly out, once.
  Never for visitors whose device asks for less motion.» Not part of the look (like the month
  overview, Ruling 900): the shuffle, the look code, own styles and earlier looks do not carry
  it. In the «Shapes and header» section after «Motion when scrolling». Migration: see 2831.
- **2807 — the files.** A stylesheet `signups/static/signups/joy.css` (cap 1,600 bytes, a test)
  linked only on the success state when the celebration shows; the pieces are ten empty
  `<i>` in one `<span class="joy" aria-hidden="true">` inside the hero, placed by
  `:nth-child` rules (angles and distances in the stylesheet, not inline). The shared
  `check.svg` does not change: the draw uses `stroke-dasharray`/`stroke-dashoffset` on the
  hero's path from the stylesheet, with keyframes whose `from` hides the stroke and fill mode
  `both`, so a browser without animations shows the tick as today.
- **2808 — the editor.** No preview of the confirmation page exists; the help text says what it
  does. The test tour step for signing up mentions it.
- **2809 — German.** The main session writes it («Eine kleine Feier, wenn eine Anmeldung
  bestätigt ist» or close, formal, Swiss «ss»).

## 2b. Builder check (Rulings 2821–2831, folded in; they win over §2 where they differ)

- **2821 — the flag, in the view.** `confirm()` (`signups/views.py:373-403`) adds
  `"celebrate"`: the setting on, and the outcome `ConfirmOutcome.CONFIRMED`, or
  `ALREADY_CONFIRMED` with `signup.confirmed_at` less than ten minutes before
  `timezone.now()` (aware datetimes; `confirmed_at` is set by `_give_place`,
  `services.py:139-141`). `CLOSED` and the waiting outcomes never celebrate. The setting comes
  from the theme (`current_theme()`), so the template needs only `{% if celebrate %}`.
- **2822 — the theme.** `Theme.celebrate: bool = True`, filled from the appearance beside
  `month_overview` (`theming/theme.py:224, 484`).
- **2823 — the template.** `confirm_result.html` gains `{% load static %}` and, on one line,
  `{% block motion %}{% if celebrate %}<link rel="stylesheet" href="{% static
  'signups/joy.css' %}">{% endif %}{% endblock %}` (`base.html:23` puts the motion block after
  site.css and edge.css). The hero line becomes `<div class="hero hero-ok">{% include
  "signups/icons/check.svg" %}{% if celebrate %}<span class="joy" aria-hidden="true">` + ten
  `<i></i>` + `</span>{% endif %}</div>`, still one line, so the page without the flag is byte
  for byte today's (a test renders it with the flag off and compares with the template output
  before the change). The `data-outcome` wrapper stays.
- **2824 — the hero.** `site.css` is pinned; `joy.css` sets `.hero-ok{position:relative;
  isolation:isolate}` (a stacking context, so `.joy{z-index:-1}` goes behind the circle's
  background but not behind the page). The check's path `M20 6 9 17l-5-5` is 16√2 ≈ 22.63
  long: `stroke-dasharray: 23`, keyframes `from { stroke-dashoffset: 23 }` to `0`, fill mode
  `both`, selector `.hero-ok .icon path`. Scaling the hero does not touch the view transitions
  (no `view-transition-name` on it). Pieces reach about 5rem from the centre, inside the 12rem
  box.
- **2825 — colours.** `var(--accent)`, `var(--second, var(--accent-edge))` (no `--second` is
  written without a second colour) and `var(--ok)`, in turn.
- **2826 — the stylesheet's tests** follow `tests/test_motion.py:393-475`: exactly one `@media
  screen and (prefers-reduced-motion: no-preference)` block holding every animation; the pieces
  `display:none` outside it; `@media (forced-colors: active), print { .joy { display: none } }`;
  the animated properties only `transform`, `opacity` and `stroke-dashoffset`; no URLs. Per
  piece custom properties (`--a` angle, `--d` distance) and one shared `@keyframes`, so the
  file stays under its cap, **2,000 bytes**.
- **2827 — model, form, editor.** `celebrate = BooleanField(…, default=True, help_text=…)`
  after `month_overview` on the model, with a comment that it is a page setting, not part of
  the look; in `AppearanceForm.Meta.fields` after `month_overview`; in `get_fieldsets`'s
  «Shapes and header» after `motion`: `["corners", "card_style", "motion", "celebrate",
  "header", "pattern", "edge"]`. `tests/test_editor_sections.py` (`SHAPES`, the flat order)
  and the position tests in the style of `test_month_overview.py:45-107` move. Rounds 70 and
  71 also edit `get_fieldsets` and `test_editor_sections.py`: the main session merges.
- **2828 — no script changes.** `appearance-admin.js` needs nothing (the confirmation page has
  no preview; the form does not require every field to be listed there).
- **2829 — not a look.** `celebrate` is not in `LOOK` (14 names, `test_cover_tint.py:198`), so
  the look code, styles, earlier looks, plans and the shuffle do not carry it; tests as for the
  month overview.
- **2830 — German** (main session): «Bewegung beim Scrollen» and «Sie sind angemeldet» exist;
  the label and help follow them (formal, «ss», «Verein»).
- **2831 — the migration.** Round 71's `0028_welcome_style` is not in this round's base: name
  this round's migration `0028_celebrate` (after 0027), and do not import it by name in a test;
  the main session renumbers it to 0029 after round 71 when it merges.

## 3. Out of scope

Sound, vibration, a celebration on other pages, JavaScript, a choice of shapes or amount.

## 4. Testing

- Model, default on, migration, not in LOOK, the section.
- View: the flag in the context for CONFIRMED, for ALREADY_CONFIRMED within ten minutes, not
  after; not for waiting, full, closed; not with the field off.
- Template: the span and ten `<i>` only with the flag; the link only with the flag; the rest of
  the page byte for byte without it.
- CSS: every animation inside the reduced-motion `no-preference` block; the pieces drawn only
  there; forced colours and print hide them; transforms and opacity only (no `top`, `left`,
  `width` animated); the cap.
- Browser at 390 and 1,280, light and dark: frames at 0, 200, 500 and 1,100 ms; the pieces
  inside 12rem around the circle; nothing over the heading or the buttons after 1,000 ms;
  reduced motion: identical to today's page (pixel compare); no layout shift (CLS 0); axe.

## 5. Sources

- [web.dev: prefers-reduced-motion](https://web.dev/prefers-reduced-motion) — the media feature and what to do with it.
- [UX Planet: why confetti celebrations backfire](https://uxplanet.org/why-confetti-celebrations-backfire-and-how-to-make-them-work-be838a6e7b8b) — keep them for moments that matter.
- [Smashing Magazine: creating accessible UI animations](https://smashingmagazine.com/2023/11/creating-accessible-ui-animations) — motion that never blocks or harms.
- [canvas-confetti](https://www.Github.com/catdad/canvas-confetti) — a widely used library that turns itself off for reduced motion.

## 6. What was built (Rulings 2850a–2850l)

**Files.** `theming/models.py` (`Appearance.celebrate`, after `month_overview`, with a note for
translators); `theming/migrations/0028_celebrate.py` (new, one `AddField`, after
`0027_background_paper`; the main session renumbers it, Ruling 2831); `theming/forms.py`
(`Meta.fields`, after `month_overview`); `theming/admin.py` («Shapes and header»: corners, cards,
motion, **celebrate**, header, pattern, edge); `theming/theme.py` (`Theme.celebrate = True`,
filled in `theme_from`); `signups/views.py` (`CELEBRATE_WITHIN`, the flag in `confirm()`);
`signups/templates/signups/confirm_result.html` (`{% load i18n static %}`, a one-line comment, the
one-line motion block, the one-line hero); `signups/static/signups/joy.css` (new, 1,996 of its
2,000 bytes); `tests/test_moment_of_joy.py` (new, 47 tests); `README.md` (an item after
**Motion when scrolling**); `docs/test-tour.md` (step 5 of signing up). Re-pinned for the new
field's place: `tests/test_editor_sections.py` (`SHAPES`, the page's field order),
`tests/test_card_style.py` and `tests/test_motion.py` (the section), `tests/test_logo_alone.py`
and `tests/test_reach_the_club.py` (the form's fields after the look), and
`tests/test_look_code.py` (2850h). site.css, `check.svg`, `appearance-admin.js` and every other
script, the emails, the previews and `locale/` are unchanged.

**Tests** (`tests/test_moment_of_joy.py`). The field: a tick, on, its label and help; its place
in the model, the form, the section and the page; the migration found by what it does, never
by name; `makemigrations --check`; not in `LOOK` nor in earlier looks, styles or plans; the
theme carries it after `month_overview`, and a plan keeps the club's own choice; the editor
saves it off and on without an earlier look; a saved style, a pasted code and the look code
leave it. The flag: the visit that confirms; the same link 1, 9 and 9.99 minutes later, not at
10, 11 or 1,440; not for a confirmed row without a time; not waiting (twice), full or closed,
nor a place confirmed a minute ago in a session that has since started; never with the
setting off. The page: the old template's text kept in the test and pinned by its git blob id
(`6812de9…`), served ahead of the app's for the same request; with the setting off every
outcome, the visit that confirms and the next, is byte for byte the old template's output; with
it on the waiting, full and closed pages and a visit eleven minutes later are too; the page that
celebrates is the old page plus exactly the link and the span; the link last in the head, after
site.css; the span right after the tick inside the hero, `aria-hidden`, ten bare `<i>`. The
sheet (with test_motion's `tree` and test_card_style's `rules`): found, the cap, no URL; three
parts: `.joy{display:none}`, the one reduced-motion block, forced colours and print hiding the
pieces; every animation and all three `@keyframes` in the block, the three `animation` values
pinned, no `infinite`, `transition` or `will-change`; only `transform`, `opacity` and
`stroke-dashoffset` in keyframes, each pinned; the dash longer than the path (16√2 ≈ 22.63 < 23)
and `check.svg` pinned; the stacking of 2850a, site.css's own `.hero-ok` rule and its hash; ten
pieces 36° apart, 2.5–5rem, symmetric, the two nearest straight down at 2.5rem; the colours in
turn; dots, bars and one triangle.

**English msgids** (both in `theming/models.py`, without context):
«A small celebration when a sign-up is confirmed» (note for translators: a tick box in the
appearance editor; the celebration is a short animation on the page a family sees when it
confirms its sign-up) and «When a family confirms their sign-up, the tick draws itself and a few
pieces of confetti in the club's colours fly out, once. Never for visitors whose device asks for
less motion.» (the help text, no note). German is the main session's (2809, 2830).

**In the browser** (own server on port 8674 with its own database; Chromium through Playwright;
the animations paused with the Web Animations API at each time; 390 and 1,280 px, light and
dark). 12 animations on the page that celebrates (the circle, the tick, ten pieces). At every
25 ms from 0 to 1,100 ms: the farthest corner of any piece 84.6 px = 5.29rem from the circle's
centre (inside 6rem, the 12rem box); no visible piece touches the heading's box or its text, the
card or a button, or rises above `main` into the header band, at any step; no piece visible at
1,000, 1,025, 1,050, 1,075 or 1,100 ms. CLS 0 at all four. With reduced motion the whole page with
the setting on and with it saved off through the editor is pixel-identical (390×862 and
1,280×800, light and dark). With `animation: none` forced, the hero is pixel-identical to the
hero with reduced motion, which is today's (all four): a browser without animations shows
today's tick and circle, the pieces hidden behind it. Forced colours and print: `.joy` is `display: none`. axe
(390, motion): no violation with the setting on, none with it off. The same link within ten
minutes: the span, the link and 12 animations; with `confirmed_at` moved back eleven minutes:
none of them. The editor saved the tick off and on («… was changed successfully.»). With the
builder check's stacking injected (the circle's colour on the hero, the pieces at -1), the
pieces are drawn on the circle from the first frames (2850a).

- **2850a — the circle's colour on a layer of its own.** With only `isolation: isolate` and the
  pieces at `z-index: -1` (2824), CSS paints a stacking context's own background first and its
  negative children above it: the pieces showed on the light circle from the first frame, not
  from behind it. Inside the motion block the hero's background is `none` and a `::before` at
  `-1` draws the same circle in `var(--ok-bg)`, with the pieces at `-2` behind it, all inside
  the hero's stacking context, so never behind the page. It scales with the hero. Outside the
  block nothing of this applies (the pixel compares above).
- **2850b — the burst is wide, short downwards.** The heading is 12 px (.75rem) below the
  circle and `main` starts 4rem above its centre, so the distances are an ellipse rather than a
  ring: 5rem to the sides, 4.75rem at 36° above, 3.75rem at 72° above, 4rem at 36° below and
  2.5rem for the two at 72° and 108° below (18° either side of straight down). Angles run from
  -72° in steps of 36°, so none flies straight up or down. Measured: nothing touches the
  heading, the card or the buttons at any time, and nothing leaves `main`.
- **2850c — sizes and timing as 2801, judged in the frames.** Dots 7 px, bars 4×9 px, one
  triangle 9×8 px; the circle from .6 in 350 ms on `cubic-bezier(.3,1.5,.6,1)` (about 1.04 at
  its fullest); the tick from 150 to 600 ms, `ease-out`; the pieces travel 1 s on
  `cubic-bezier(.2,.6,.3,1)`, turn 200°, stay whole to 55 % and are gone at 1,000 ms. Looked at
  frame by frame at 2×: glad and calm, not busy, and not too faint; with the default look the
  three colours are greens, with a second colour they take turns visibly. Nothing was changed
  after the first look but 2850b and 2850d.
- **2850d — the tick draws as a hand writes it.** `check.svg`'s path starts at the top of the
  long arm; animating `stroke-dashoffset` from 23 drew it backwards. The keyframes run from
  -23 to 0, so the short arm comes first. The static `stroke-dasharray: 23` is longer than the
  path, so without animations the tick is whole; `check.svg` is unchanged.
- **2850e — the ten minutes are strict.** `CELEBRATE_WITHIN = timedelta(minutes=10)` in
  `signups/views.py`; the flag is `confirmed_at > now - 10 minutes`, so exactly ten minutes
  later is quiet; a confirmed row without `confirmed_at` never celebrates on a later visit. The
  theme is read only when the moment qualifies (`just_now and current_theme().celebrate`).
- **2850f — before and after in one request.** The test keeps the old template as a string,
  pins it by its git blob id and serves it through Django's locmem loader ahead of the app
  templates (`override_settings(TEMPLATES=…)`); only the CSRF token, which differs per response,
  is blanked.
- **2850g — the migration by what it does.** The tests find it with `MigrationLoader` as the
  one theming migration whose operation names `celebrate`, and check only that it depends on
  one theming migration, so the main session's renumbering needs no test change.
- **2850h — the tests that post the editor.** `form_data()` is unchanged, so a post without
  the tick turns it off, as a browser does. `test_look_code.py`'s «nothing outside the look
  changes» posts `celebrate=on`, as the page sends it with the tick on by default; the other
  re-pins are the field's new place only.
- **2850i — the sheet's shape.** One rule per line without spaces, so it stays under 2,000
  bytes: `.joy{display:none}`, the block, then `@media (forced-colors: active), print`. The
  pieces' angle and distance are custom properties (`--a`, `--d`) per `:nth-child`, read by one
  shared `@keyframes joy-fly`.
- **2850j — the label wraps.** In the admin the tick's label sits in the 160 px label column and
  wraps over two lines, as any longer tick label does there; the editor's CSS is not changed for
  it.
- **2850k — no preview.** `preview_appearance()` leaves the field at its default; the editor's
  previews never show the confirmation page (2808), so the script sends nothing for it.
- **2850l — the full suite** in the worktree (`DEBUG=1 pytest tests/ -q`): «8637 passed in
  879.78s (0:14:39)».

## 7. Merged and German (Rulings 2860, 2861)

- **2860 — the migration's number.** Round 71 landed first with `0028_welcome_style`, so this
  round's migration is `0029_celebrate`, depending on it (as Ruling 2831 planned); its tests find
  it by what it does (2850g), so none changed. `makemigrations --check` finds nothing missing.
- **2861 — German** (test first, `tests/test_german_round72.py`, seen failing): «Eine kleine
  Feier, wenn eine Anmeldung bestätigt ist» and «Wenn eine Familie ihre Anmeldung bestätigt,
  zeichnet sich das Häkchen von selbst, und einige Konfettistücke in den Vereinsfarben fliegen
  einmal auf. Nie auf Handys und Computern mit «Bewegung reduzieren».», the last words as the
  motion's help says them. The catalogue has 862 messages, none fuzzy.

## 8. The review (Rulings 2862–2865)

- **2862 — the words about high contrast.** In forced colours only the pieces are hidden (2803);
  the circle still settles and the tick still draws. The README now says so («high-contrast
  colours show no confetti»), and joy.css's comment too (1,994 bytes). `prefers-contrast: more`
  keeps the confetti: it asks for contrast, not for less motion.
- **2863 — the pasted code, both ways.** `test_a_pasted_code_leaves_the_tick_alone` now runs with
  the tick off and on (posting `celebrate=on` as the page does); before, it could not have seen
  a code clearing the tick.
- **2864 — accepted: an editor opened before the update.** A page loaded before migration 0029
  sends no `celebrate`, so saving it turns the celebration off (and says so in the admin's
  history). One save, once, by whoever kept the editor open over an update; the box is in plain
  sight afterwards.
- **2865 — German, closer to the moment.** «Eine kleine Feier, wenn eine Anmeldung bestätigt
  wird» (the moment, not the state) and «… einige Konfettischnipsel in den Vereinsfarben fliegen
  einmal heraus» (they fly out, not up; «auffliegen» also means being found out). Supersedes the
  wording of 2861; the test was changed first and seen failing.

Nothing else was found: every confirm outcome, the ten-minute window, no caching, reduced motion
pixel-identical, the stacking on paper and «always dark», and the look's paths that never touch
the tick.
