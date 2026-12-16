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
