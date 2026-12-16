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

## 4. The builder check (Rulings 717–732)

A read-only builder check ran against HEAD after round 43 landed. Its findings, decided.
Where they differ from §2 and §3, these win.

- **Ruling 717 — room in site.css, without raising the cap.**
  - site.css is 20102 bytes against its 20200 cap. This round's rules need about
    160 bytes: the chip's `hyphens` with its `-webkit-` twin, the separator, and the
    way-on target.
  - The cap does not move. Round 41's own test says no cap rises again.
  - Make room by shortening comments in site.css, starting with the 765-byte header
    comment. Keep every comment that a test pins (grep the tests for any comment text
    before trimming). Keep what a reader needs: the file's purpose, and the pointers
    to rulings that explain non-obvious rules.
  - Report the bytes freed and the final size.
- **Ruling 718 — the way-on target, everywhere (refines Ruling 635).** The rule is
  `.way-on { margin-top: 1rem; }` plus `.way-on a { display: inline-block; padding-block:
  .6rem; }`, with no `.more-sessions` prefix. It also enlarges «Alle Anlässe ansehen» on
  the cancelled and over pages, which had the same small target. These rules stay in
  site.css, because the more-sessions section and the way-on link show on pages that do
  not load the bar's sheet.
- **Ruling 719 — the separator, exactly (refines Ruling 634).**
  `.category-label:not(:last-child)::after { content: "·"; content: "·" / "";
  padding: 0 .15em 0 .4em; }`. The padding is mirrored, because the space now follows
  the dot. The pins in test_category_wrap and test_categories_home change together.
- **Ruling 720 — chips.** `.chip { hyphens: manual; -webkit-hyphens: manual; }`. The
  body sets `-webkit-hyphens: auto` for older Safari.
- **Ruling 721 — the wrapper's extent (refines Ruling 627).**
  - `<div class="before-signup">` opens right after the h1 and its notices, and closes
    just above `<section class="card" id="signup">`.
  - It holds the facts, the calendar and share line, the description, the capacity,
    the "This session is full…" notice and, last, the bar. The bar settles next to the
    form, not above the full-session notice.
  - The wrapper is rendered in every state, so there is one markup path. The bar shows
    only when open or full and not in a preview.
  - The view computes one context flag, `show_signup_bar`, because template `{% if %}`
    has no parentheses.
  - The wrapper's gap to the form is `padding-bottom: 1rem` on the wrapper, never a
    margin on the bar. A bar margin would make it float above the viewport's bottom
    while stuck.
- **Ruling 722 — the bar is a button link.**
  - It is `<a class="button signup-bar" href="#signup">`, reusing `.button`'s look.
  - signup-bar.css adds only:
    - `position: sticky; bottom: 0; z-index: 1`;
    - the top-corner radius and the shadow;
    - `display: none` from 48rem;
    - the print rule;
    - the focus ring;
    - the scroll padding (Ruling 724).
  - The sheet is linked in session_detail.html's scripts block, after site.css, only
    when `show_signup_bar`. Round 42's motion sheet comes later in base.html, so the
    order holds.
  - `min-height`, never `height`, because a German label wraps to two lines at 320 px.
- **Ruling 723 — the bar's focus ring.** `outline: 3px solid var(--on-accent);
  outline-offset: -.35rem`, as the coloured header's brand link does. The site's
  `--link` ring can fall under 3:1 on the accent.
- **Ruling 724 — nothing focused hides under the bar (WCAG 2.4.11).** Inside the bar's
  media query, `html { scroll-padding-bottom: 5rem; }`. Tabbing to a link near the
  bottom then scrolls it clear of the bar. Anchor jumps align to the top and are
  unaffected.
- **Ruling 725 — the breakpoint, checked.** At the default font size 48rem is 768 px.
  The browser check expects the bar at 767 px and none at 768 px (this replaces
  Ruling 638's "768").
- **Ruling 726 — after a failed sign-up.** The page lands at `#signup`, below the
  wrapper's end, so the bar is not on screen. It is not hidden by a template branch.
  A 429 and a send error behave the same.
- **Ruling 727 — no safe-area change.** The viewport meta has no `viewport-fit=cover`,
  so `env(safe-area-inset-bottom)` is 0 and the bar sits at the bottom edge. No meta
  change for this round.
- **Ruling 728 — the fee line, placed and named (refines Ruling 631).**
  - In rows it sits between the place line and the categories line.
  - It is rendered only when `fee_text` is set, so rows without a fee keep their bytes.
  - It reads `<span class="vh">Eintritt: </span>` (the existing "Admission fee" msgid)
    before the text, so a screen reader knows what the amount is. The ticket icon stays
    `aria-hidden`.
  - In the spotlight the fee span also takes the class `spotlight-place`, so it wraps
    the same way. No new spotlight CSS, and the exact-selector pin holds.
- **Ruling 729 — the time-range filter, exactly (refines Ruling 633).**
  - It is `start|time_range:end`, in `daywords.py`, registered with
    `expects_localtime=True` so both times arrive in Zurich time.
  - It joins `H:i`, a word joiner, the en dash, a word joiner and `H:i`. The output
    holds no HTML characters.
  - It is used in the row, the session facts (which also show on the confirm and
    manage pages), and the spotlight's date line.
  - `_session_row.html` gains the `{% load %}` it needs.
  - The `<title>`, the meta description, the share line, emails, the calendar file and
    the programme keep the plain `H:i–H:i`.
- **Ruling 730 — pins that change, literals only.**
  - The time-range literals in test_day_words, test_german_round13, test_german_round37
    and test_spotlight's `date_line()` gain the joiners.
  - test_more_sessions' `OLD_ROW` uses the filter.
  - test_saved_titles_links' `</h1>\s*<div class="facts">` allows the wrapper.
  - The separator pins (Ruling 719).
  - Nothing else is weakened.
- **Ruling 731 — the spotlight's German, inside the round.**
  - The spotlight's date line gets the new msgid
    `"%(weekday)s, %(day)s · %(times)s"`, with the Translators comment moved with it.
  - Without its German the German page would show English, which turns
    test_german_round37 red. So, as an exception, the builder updates the `.po` for
    this one entry and recompiles the `.mo`. The old msgid is removed, and the msgstr
    is `%(weekday)s, %(day)s · %(times)s`.
  - The bar's labels reuse existing msgids: "Sign up", "Join the waiting list"
    («Auf die Warteliste setzen», which corrects §3's «Auf die Warteliste») and the
    places-left plural.
  - The " · " joiner stays in the template.
- **Ruling 732 — round 42, merged later.** Round 42 is being built in parallel. Both
  rounds edit the head of session_detail.html, and round 42's "None renders as today"
  goldens may need re-taking after this round lands. That merge belongs to the main
  session, not the builder.

## 5. Built (Rulings 732a–)

What the build decided where §2 and §4 left room or did not fit as written.

- **Ruling 732a — round 41's page hashes are re-taken.** test_card_style pins the
  served home pages and session page by their sha256. They are not in Ruling 730's
  list, but the joiners change the home pages and the wrapper, the bar and its sheet
  change the session page. Each was re-taken after a diff of the page before and after
  showed only those changes. Nothing else in the test moves.
- **Ruling 732b — the bar's top corners, capped at the card's radius.** The bar takes
  `--r: min(var(--radius-button), var(--radius))` for its top corners. Square and soft
  are as Ruling 628 says (4px, 10px). With round corners the button radius is 999px:
  a 320px bar would become a dome whose edges cut under its label (seen in the browser
  check), so it takes the card's 18px there.
- **Ruling 732c — the safe area adds to the button's padding.** Ruling 628's
  `padding-bottom: env(safe-area-inset-bottom)` would replace `.button`'s own .625rem
  and set the label low. The bar has `calc(.625rem + env(safe-area-inset-bottom))`,
  which is .625rem while the viewport stays as it is (Ruling 727).
- **Ruling 732d — the sheet's media queries.** The sticking rules, the wrapper's
  padding and the scroll padding sit in `@media (max-width: 47.99rem)`, as cards.css
  writes its one-column query, so wide screens keep their gap to the form. One rule,
  `@media (min-width: 48rem), print`, hides the bar on wide screens and on paper. The
  sheet also has the forced-colours rule of Ruling 628, which Ruling 722's list leaves
  out. It is 858 bytes against its 900 cap.
- **Ruling 732e — the end time is converted by the filter.** Django's
  `expects_localtime` converts only the filter's value, not its argument, so
  `time_range` converts the end time with `template_localtime` itself. Both times are
  in Zurich time, as Ruling 729 asks.
- **Ruling 732f — the header comment keeps its list of variables.** test_pattern_band
  pins `--pattern` in site.css's first comment, so the list stays and the prose around
  it is shorter, with the long-words comment in the body rule. That frees 172 bytes;
  the round's rules and the way-on's ruling pointer take 184, so site.css goes from
  20102 to 20114 bytes, under its 20200 cap.
- **Ruling 732g — what the browser check found.** Nothing to fix. At 320, 390 and
  767px, light and dark, German and English, the bar is at the bottom on load, settles
  1rem above the form, leaves the wrapper's last line above it, and a tap lands the form
  at the top; it is gone at 768 and 1280px, on paper, and after a failed sign-up it is
  above the screen. Where the form already starts on the first screen (767px, and the
  unlimited session at 390px in English), the bar shows in its place above the form.
  In forced colours it has its 2px edge. Chromium centres a focused element when it
  scrolls to it, so focus never reached the bar there; with nearest-edge scrolling, as
  other browsers do, the 5rem scroll padding keeps a link 28px clear of it, where
  without it the link would end under the bar. At 320px with 150% text, the chips
  wrap only at spaces, no time range splits, and a category's dot ends its line.
  axe-core found no violations on any of the 62 loads.
