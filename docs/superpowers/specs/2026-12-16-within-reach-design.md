# Round 44: within reach

Status: spec. Rulings 627–638. No questions were asked; every open point is decided
below as a ruling. Built after round 43, which changes the same session page.

## 1. Why

The fresh design critique (see round 43) also found that what a family needs is often
just out of reach.

- **The form is below the first screen.** On a phone the sign-up form starts at about
  940px, under the picture, the facts, the calendar and share links, the description
  and the capacity bar. It is still below the first screen at 1280×900.
- **The fee is missing from the list.** The home list and the spotlight show when,
  where and how many places, but not what it costs. Parents have to open each session
  to compare.
- **Short things break.**
  - The amber chip hyphenates into «Warte-/liste».
  - The spotlight's time breaks as «14:00–/16:30».
  - A category separator can start a line («· Ganze Familie»).
- **«All sessions» is a small target.** Under the more-sessions rows it is a 20px-high
  link, 3px below the last card.

A bottom bar that stays in reach while the page scrolls is a common mobile pattern for
the one main action. In CSS it needs no script: `position: sticky; bottom: 0` keeps an
element at the bottom of the viewport while its parent is on screen, then lets it
settle at its own place ([MDN: position](https://developer.mozilla.org/en-US/docs/Web/CSS/position)).

## 2. Rulings

- **Ruling 627 — the sign-up bar.**
  - **Where it shows.** On the open and full session pages only, below 48rem wide.
  - **The wrapper.** Everything between the `h1` and the sign-up section goes inside
    a `<div class="before-signup">`: the notices, facts, calendar and share links,
    description and capacity.
  - **The bar.** Its last child is `<a class="signup-bar" href="#signup">`. It reads
    «Sign up · {n} places left» on an open page (or just «Sign up» when there is no
    limit), and «Join the waiting list» on a full one. Both labels reuse the existing
    msgids, joined by « · ».
  - **How it moves.** It sticks to the bottom of the viewport while the wrapper is on
    screen. When the form comes up, it settles in its own place just above the form
    and scrolls away with the page.
  - **Wide screens.** From 48rem it is `display: none`. There the form is near the
    first screen, and a bottom bar on a laptop is unusual.
- **Ruling 628 — how the bar looks.**
  - It has the button's colours (`--accent` and its text colour) and the button
    radius on the top corners only.
  - It is the full width of the content column, with a min-height of 3.25rem, plus
    `padding-bottom: env(safe-area-inset-bottom)` for phones with a home indicator.
  - It has a soft shadow above it, `0 -2px 12px rgb(0 0 0 / .12)`.
  - Its text is bold and centred.
  - On hover and focus it behaves like a button. The focus ring is the site's own,
    with an inset offset, so the edge of the screen does not clip it.
  - In dark mode it uses the dark palette's accent, like the buttons.
  - Forced colours: ButtonText on ButtonFace, with a border.
  - Print: hidden.
- **Ruling 629 — its own small sheet.** The bar's rules go in
  `signups/static/signups/signup-bar.css`, linked only on the open and full session
  pages. site.css does not grow for it. The sheet is capped at 900 bytes in a test.
- **Ruling 630 — when the bar stays away.**
  - **No form:** it is not rendered on closed, cancelled or over pages, nor in the
    editor's preview, where `main` is inert and the preview shows the page as at the
    top.
  - **An error:** after a failed POST the page lands at the form (round 43). The bar is
    then at its own place above the form, out of the way.
- **Ruling 631 — the fee in the list.**
  - When a session has `fee_text`, its row gets one more meta line after the place:
    the ticket icon and the text, as on the session page. The home list, the picture
    cards and the spotlight show it. The more-sessions rows follow the shared row and
    show it too, as plain information.
  - No fee means no line. «Free» is never invented.
  - The text is shown whole. The help text already asks for a short line, so no
    clamp.
- **Ruling 632 — chips never hyphenate.** `.chip { hyphens: manual; }`. A chip still
  wraps at its spaces, so «Ausgebucht, Warteliste offen» breaks after the comma and
  never inside a word.
- **Ruling 633 — a time range never splits.**
  - A `time_range` template filter returns «14:00⁠–⁠16:30», with U+2060 WORD JOINER
    either side of the en dash, so the browser cannot break there.
  - It is used where a range is shown on the families' pages: the row's time meta, the
    spotlight's date line (a new msgid with `{{ times }}` in place of `{{ start }}–{{
    end }}`) and the session facts.
  - Emails, the calendar feed and the programme keep their own formatting.
- **Ruling 634 — separators end a line, never start one.**
  - The «·» between category labels moves from `::before` on the next label to
    `::after` on the previous one, on all but the last label. The space that allows the
    break stays between labels.
  - It keeps `content: "·" / ""`, so screen readers skip it.
  - The «+N more» label is last, so it gets no separator.
- **Ruling 635 — «All sessions» is a real target.** `.more-sessions .way-on` gets
  `margin-top: 1rem`, and its link `display: inline-block; padding-block: .6rem`. That
  gives a target of at least 44px high (WCAG 2.5.8 asks for 24).
- **Ruling 636 — what stays.**
  - The calendar and share links stay above the form, because a family may add the
    date before deciding.
  - The facts, the order of the page and the capacity line stay.
  - The picture-cards layout's month rows keep their gaps (critique item 18: a month
    with two sessions leaves its third column empty. That is how month grouping works,
    and stretching two cards would break the grid's rhythm).
- **Ruling 637 — tests.**
  - The bar:
    - its presence and labels on open, full and unlimited pages;
    - its absence on closed, cancelled, over and preview pages;
    - the wrapper's contents;
    - the sheet's structure, the 48rem media query, print and forced colours, and its
      size cap;
    - the link only on open and full pages.
  - The fee line in row, spotlight and more-sessions rows, and its absence without a
    fee.
  - `.chip` hyphens.
  - The filter, with the word joiners in its output, and the new spotlight msgid.
  - The separator rule.
  - The way-on rule.
  - The home page stays byte for byte the same when no session has a fee, apart from
    the time ranges (Ruling 633), so the byte-identical test of round 39 gets its
    expected text updated for the joiners only.
- **Ruling 638 — the browser check.**
  - The bar, at 320, 390 and 768px in light and dark:
    - sticky at the bottom on load;
    - settling above the form;
    - hidden at 1280;
    - tapping it lands at the form;
    - nothing hidden behind it at the end of the wrapper.
  - The chip and time wrapping at 320px with larger text.
  - The fee lines.
  - axe-core on every load.

## 3. German (added by the main session after landing, proven red first)

- The spotlight's new date-line msgid: «{{ weekday }}, {{ day }} · {{ times }}»,
  unchanged in form.
- The bar's labels reuse «Anmelden», «Noch %(n)s Plätze frei» and «Auf die Warteliste»
  (existing).
