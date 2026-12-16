# Round 42: motion when scrolling

Status: spec. Rulings 583–596. No questions were asked; every open point is decided
below as a ruling. Built after round 41 (the card style), because both add a field to
the look, to the editor script and to the same tests.

## 1. Why

Website builders let the owner choose how a site moves. Squarespace's site styles have a
site-wide animation choice with None, Fade, Scale, Slide and others; designers who build
on it recommend Fade or Slide at a medium speed
([by Crawford](https://bycrawford.squarespace.com/blog/use-animations-to-make-your-squarespace-site-pop)).
Until now this meant scripts on every page.

In 2025–2026 it became plain CSS. Scroll-driven animations (`animation-timeline:
view()`) run in Chrome and Edge since version 115 and in Safari 26
([WebKit: a guide to scroll-driven animations](https://webkit.org/blog/17101/a-guide-to-scroll-driven-animations-with-just-css/)).
Firefox 159 turned them on by default in December 2026
([InfoQ](https://infoq.com/news/2026/12/firefox-159-scroll-animations)), although
Firefox for Android is still listed without them
([caniuse](https://caniuse.com/mdn-css_properties_animation-timeline_view)). A browser
without them shows the page still, as today, so the choice can never hide anything.

Motion must respect the visitor. Reduced-motion settings should reduce motion, not strip
every transition
([Smashing Magazine](https://www.smashingmagazine.com/2021/10/respecting-users-motion-preferences/)).
Here the motion is decoration only, so with reduced motion it is removed entirely, as
the page transitions already are.

## 2. What changes

- A new choice in the editor's **Shapes and header** section, after **Cards**:
  **Motion when scrolling**.
  - **None**: today, and the default.
  - **Fade in**: each session fades in as it scrolls into view.
  - **Rise**: each session fades in and rises a little.
- No script is added. A browser without scroll-driven animations, a visitor who asked
  for reduced motion, and print all see the page still.

## 3. Rulings

- **Ruling 583 — the field.** Add `Appearance.Motion(models.TextChoices)`:
  - `NONE = "none", _("None")`
  - `FADE = "fade", _("Fade in")`
  - `RISE = "rise", _("Rise")`

  The field is `motion = CharField(_("Motion when scrolling"), max_length=10,
  choices=Motion, default=NONE, help_text=…)`. The help text is «How the sessions
  appear as families scroll. Phones and computers set to reduce motion never move.» It
  is a select, like Corners and Cards (Ruling 566). It comes right after `card_style`
  in the model, the form's `Meta.fields` and the Shapes fieldset.
- **Ruling 584 — in the look.** `motion` joins `LOOK` after `card_style`.
  - `StoredLook` gets the field with default "none", with no choices, so old earlier
    looks and saved styles read as none.
  - The ready-made styles leave it alone (as Ruling 554 does for the card style), and
    `_NOT_IN_A_STYLE` gains it.
  - `_DIFFERENCES` gets three labels with the "earlier look" context: «no motion»,
    «fade in» and «rise».
  - The saved-style and earlier-look buttons carry `data-motion`; the ready-made
    buttons do not.
  - The editor script's `looks` gains `"motion"`. Its caps and pins move exactly as in
    Ruling 575: the numbers and literals only, in the same test files plus any round 41
    added.
- **Ruling 585 — a sheet of its own, loaded only when chosen.**
  - The rules live in `signups/static/signups/motion.css`. `base.html` links it after
    `site.css` (and after `cards.css` and `spotlight.css` when those load) only when
    `theme.motion != "none"`.
  - `<html>` gets `data-motion="fade"` or `data-motion="rise"` only then. A page with
    None renders byte for byte as today.
  - `site.css` does not change.
  - The editor's previews follow the parameter like the other look fields.
  - Emails, the printable programme, the poster, the share picture, the organiser area
    and `500.html` never load the sheet.
- **Ruling 586 — what moves.** Only the elements that come one after another down the
  page:
  - each `li` of a `.session-list`: the home list, the picture cards and the
    more-sessions rows;
  - the spotlight;
  - the calendar box (`.subscribe`).

  These never move: the header, the notice band, the cover, the welcome, headings, the
  filter row, the session page's own content (picture, facts, sign-up form) and anything
  on the sent, confirm, manage, cancelled and over pages apart from their
  more-sessions rows. A family who came to sign up never waits for the form.
- **Ruling 587 — how they move.** Everything sits inside one block:
  `@media screen and (prefers-reduced-motion: no-preference) { @supports
  (animation-timeline: view()) { … } }`.
  - Each moving element gets `animation: <name> linear both; animation-timeline: view();
    animation-range: entry 0% entry 60%;` (the builder may tune the range; see
    Ruling 592).
  - Fade goes from `opacity: .15` to `1`.
  - Rise goes from `opacity: .15; translate: 0 1.25rem` to `opacity: 1; translate: 0 0`.
  - Use the individual `translate` property, so no `transform` already on an element is
    replaced. The builder checks that none of the moving elements has a transform.
  - No `will-change`. Nothing larger than 1.25rem moves, and nothing moves sideways, so
    nothing can cause sideways scroll.
- **Ruling 588 — never hidden.**
  - The starting opacity is .15, not 0. An element caught at the very start of its range
    is faint, never gone, and whoever scrolls back up sees it.
  - An element that is already fully in view when the page loads is at the end of its
    range and shows fully.
  - Because the animation fills both ways, an element far above the viewport is in its
    end state. Scrolling up never fades it.
- **Ruling 589 — reduced motion, print and forced colours.**
  - With reduced motion nothing moves (the media query).
  - Print is not `screen`, so nothing moves and nothing is faint.
  - Forced colours: opacity and position still animate. With .15 at the start, text is
    never invisible, so no rule is needed. The builder looks at it once.
- **Ruling 590 — page transitions.** The view transitions (Ruling 500's tile and
  picture names) still run. A named tile inside a row that is mid-animation is captured
  where it is. The builder checks the home → session → home flight with Rise on and
  accepts it if the tile lands in place.
- **Ruling 591 — the editor's note.** Under the select, a note says «Your own device is
  set to reduce motion, so the previews do not move.» It is shown by the existing
  script only when `matchMedia("(prefers-reduced-motion: reduce)")` matches. If that
  needs more than about 200 bytes of script, drop the note and record why.
- **Ruling 592 — tuning, measured.** The builder measures at 390×844 and 1280×900 with
  a real scroll (`mouse.wheel` steps):
  - no row is fainter than .5 once its top edge is more than a fifth of the viewport
    above the bottom;
  - nothing jumps;
  - a full-page screenshot taken without scrolling would show rows below the fold faint.

  So the browser check takes its screenshots with reduced motion emulated, and checks
  the motion itself with scroll-step screenshots.
- **Ruling 593 — tests.**
  - The field, defaults and look, as in round 41.
  - None is byte for byte today's page.
  - Fade and Rise add exactly the link and the attribute.
  - The sheet's structure: everything inside the media and supports blocks, only the
    listed selectors, no `transform`, no `opacity: 0`, and a size cap of 1200 bytes.
  - Emails, programme, poster and the 500 page never link it.
  - The preview parameter.
  - An axe run with reduced motion emulated on every page, and one run with motion on
    after scrolling to the bottom.
- **Ruling 594 — German.**

  | English | German |
  |---|---|
  | Motion when scrolling | «Bewegung beim Scrollen» |
  | None | «Keine» |
  | Fade in | «Einblenden» |
  | Rise | «Hochgleiten» |
  | The help text | «Wie die Anlässe erscheinen, wenn Familien scrollen. Auf Handys und Computern mit «Bewegung reduzieren» bewegt sich nichts.» |
  | The editor note | «Ihr Gerät ist auf «Bewegung reduzieren» eingestellt, darum bewegen sich die Vorschauen nicht.» |
  | Earlier-look labels | «ohne Bewegung», «einblenden», «hochgleiten» |

  The main session adds the German after landing, proven red first.
- **Ruling 595 — the tour.** One line in the design section: choose Rise, open the home
  page on a phone and scroll. Expect each session to fade in and rise a little, and
  nothing to move with the phone's reduce-motion setting on.
- **Ruling 596 — not in this round.**
  - Speeds: the motion follows the scroll, so there is no speed to choose.
  - Scale and clip effects: they shift layout perception and suit galleries more than
    lists.
  - Animating headings or the form.
  - A script fallback for browsers without support.

## 4. The builder check (Rulings 641–656)

A read-only builder check ran against HEAD after round 41 landed (migration 0018,
editor script 15367 bytes). Its findings, decided:

- **Ruling 641 — the theme carries it.** `Theme` gets `motion: str = "none"`, and
  `theme_from` sets it from the appearance, falling back to "none" for any value not in
  `Appearance.Motion.values`. `base.html` reads `theme.motion`; without this nothing
  shows.
- **Ruling 642 — where the sheet is linked (replaces the second bullet of Ruling 585).**
  - `base.html` gets an empty `{% block motion %}{% endblock %}` right after
    `{% block scripts %}{% endblock %}`, so the sheet comes after `cards.css` and
    `spotlight.css`, which `home.html` links in its scripts block.
  - Only `home.html` and `session_detail.html` fill it, with
    `{% if theme.motion != "none" and not preview_mode %}<link rel="stylesheet" href="{% static 'signups/motion.css' %}">{% endif %}`.
    Those are the only pages with something to move. The privacy, 404, CSRF, sent,
    confirm and manage pages never link it.
  - The attribute is simpler: `base.html` puts `data-motion` on `<html>` on every page
    that extends it, whenever `theme.motion != "none"`. On a page without the sheet it
    does nothing, just as `data-mode` does nothing on a page without dark rules.
- **Ruling 643 — attribute order.** `<html lang="…" data-mode="…" data-motion="…">`:
  motion last, so the existing exact `<html …>` pins hold while motion is "none".
- **Ruling 644 — the labels (replaces Ruling 583's first choice and Ruling 594's table
  rows for None and the earlier looks).**
  - The first choice is `NONE = "none", _("No motion")`, not "None". Django admin's own
    catalogue translates "None" as "-", and a project msgid "None" would override that
    across the whole admin. "No motion" also matches "No pattern".
  - The earlier-look labels are capitalised, like every other one, and joined with
    " · ": `pgettext_lazy("earlier look", "No motion")`, `"Fade in"` and `"Rise"`.
  - `_DIFFERENCES["motion"]` comes right after `card_style`.
  - German: the choice «Keine Bewegung»; the earlier looks «Ohne Bewegung»,
    «Einblenden» and «Hochgleiten». `# Translators:` comments sit on Fade in and Rise,
    as round 41 did.
- **Ruling 645 — no editor note (drops Ruling 591).** A note needs markup, CSS and a
  `matchMedia` listener. That is about 200 bytes, which takes the script over its
  15400 cap and moves seven cap tests. The previews are inert, so they cannot be
  scrolled and would not show the motion anyway (Ruling 646). The help text already
  says what reduce motion does.
- **Ruling 646 — the previews do not link the sheet.** A preview is an inert iframe
  that never scrolls. With the sheet, every row below its fold would sit at .15
  forever and look broken. So the previews keep the attribute (the parameter still
  round-trips, and a test checks it) but never link the sheet. The help text tells the
  organiser what to expect; the tour says to try it on the real home page.
- **Ruling 647 — Ruling 586, corrected.** The more-sessions rows appear only on the
  session page (`views.session_detail`): open, full, cancelled and over. The sent,
  confirm and manage pages have no list and no sheet.
- **Ruling 648 — Ruling 588, worded precisely.** An element at least 60 % in view when
  the page loads is past its range and shows fully. A row straddling the fold is
  partly faded until scrolled, by design.
- **Ruling 649 — the scroller guard.** `view()` binds to the nearest scrolling
  ancestor. If `html` or `body` ever got `overflow` or `overflow-x`, every row would
  stay faint. A test pins that `site.css` sets neither on `html` or `body`.
- **Ruling 650 — automated checks without scrolling.** Lighthouse or axe run without
  scrolling see rows below the fold at .15 and may report contrast. Accepted: the
  motion is decoration, and reduced motion removes it. The browser check runs axe with
  reduced motion emulated, plus once with motion on after scrolling to the bottom
  (Ruling 593).
- **Ruling 651 — forced colours, worded honestly.** At the very start of its range a
  row is nearly invisible in any colour mode. It completes within the first fifth of
  the viewport (Ruling 592), so no rule is needed.
- **Ruling 652 — the sheet's shape, pinned.**
  - Selectors are prefixed `[data-motion="fade"]` or `[data-motion="rise"]`.
  - `animation-timeline` comes after the `animation` shorthand, which resets it.
  - The shorthand names no duration (`auto`, right for a view timeline).
  - A test checks that none of `.session-list > li`, `.spotlight` and `.subscribe` has
    a `transform` in any sheet. The only transforms today are `.date-tile` in
    `cards.css` and `button:active`.
- **Ruling 653 — caps and pins.** `"motion", ` takes the script to about 15377 bytes,
  under its 15400 cap, so no cap moves.
  - What moves: the size and SHA pins (test_card_style, test_editor_sections,
    test_own_styles); the `looks` literal in nine places; the comment "carry none of
    the other five", which becomes "six"; and the LOOK tuples in six files.
  - Also: the `_NOT_IN_A_STYLE` literal in test_text_size, and the editor field order
    in test_editor_sections.
  - `tests/test_own_styles.py`'s `round_32` list must also leave out "motion", since
    migration 0015's saved style has no such column.
- **Ruling 654 — migration 0019_motion.** Three AddFields:
  - `appearance`, with the same choices, verbose name and help text as the model;
  - `earlierlook` and `savedstyle`, plain, with default "none".

  It is modelled on 0018.

## 5. Built (Rulings 654a–654g)

What the build decided where the rulings above left it open or did not hold. Where one of
them contradicts a ruling above, this section wins.

- **Ruling 654a — the select and the buttons come with the field (moves part of plan task
  3 to task 1).** (Builder.) As in round 41 (its Ruling 576a): once `motion` is in `LOOK`,
  test_editor_sections wants every look field in a section, and test_own_styles and
  test_earlier_looks want a style's or an earlier look's button to carry the whole look.
  So the select in **Shapes and header** and the `data-motion` attributes land with the
  field in task 1, and the suite passes at every commit. The attribute sits between
  `data-card_style` and `data-header`, the look's order. Task 3 keeps the previews, the
  earlier-look labels, `_NOT_IN_A_STYLE` and the script.
- **Ruling 654b — pins Ruling 653 does not list.** (Builder.) Each changed only in its
  literal:
  - the look dictionaries the tests post and compare gain `"motion": "none"`: `form_data`
    in test_appearance_admin, `BASE` in test_earlier_looks, test_heading_font,
    test_own_styles, test_text_size and test_card_style, and `OLD` in test_pattern_band
    and test_picture_cards;
  - test_own_styles counts a style button's data attributes: 12 becomes 13;
  - test_card_style's Shapes order, the three field names from `corners` on, and its two
    button-attribute strings include the motion.
- **Ruling 654c — the range is `entry 0% entry 50%` (tunes Ruling 587, as Ruling 592
  allows).** (Builder.) Measured in Chromium with real wheel steps, the opacity follows
  `.15 + .85 × entered / (range × height)` to within 0.0005, so the tallest element
  decides. That is the spotlight with its picture: 640 px in the list layout at 1280×900,
  720 px with **Larger** text. At 60 % the lowest opacity once a top edge is a fifth of
  the viewport above the bottom was .548, and .504 with Larger text; a spotlight with a
  160-character description and Larger text would fall to about .48, under the .5 of
  Ruling 592. At 50 % the lowest is .628 (.575 with Larger text) across both sizes. An
  element fully in view on load is still past its range and shows fully (Ruling 648
  holds), and a short row still takes a visible scroll to fade in.
- **Ruling 654d — the script is 15376 bytes.** (Builder.) Ruling 653 estimated about
  15377: `"motion", ` adds ten bytes and «five» → «six» takes one away. The cap stays 15400.
- **Ruling 654e — notes for translators on both pairs.** (Builder.) Besides the model's
  Fade in and Rise (Ruling 644), the earlier-look labels Fade in and Rise carry a
  `# Translators:` note too: with the "earlier look" context they are separate msgids,
  and a bare «Rise» says little.
- **Ruling 654f — the flight, seen.** (Builder.) Home → session → home with Rise, clicked
  on the date tile of a row still faint and lowered (opacity .60–.91), list and picture
  cards, at 390 and 1280 pixels: both ways run as view transitions, and on the way back
  the tile lands exactly where it left, in its still half-risen row (same scroll, same
  position to the pixel). A named element's snapshot leaves out its row's opacity, so the
  tile flies at full strength and takes on the row's faintness as it lands, within the
  .25 s flight. Accepted, as Ruling 590 allows.
- **Ruling 654g — what moves with its section, and automated checks.** (Builder.) The
  spotlight's «Not to be missed» and the calendar box's «Always up to date» are inside
  the two sections and move with them; the page title, the month headings and «More
  sessions» never move. As Ruling 650 expects, axe run without scrolling (or partway down)
  reports colour contrast for the rows below the fold at .15, in forced colours too; at
  the bottom of the page, and with reduced motion on every page, it reports none.
