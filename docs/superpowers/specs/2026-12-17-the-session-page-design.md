# Round 79: the session page, the way families read it

A design critique (on f7e4979, screenshots in the scratchpad's crit79/) found that the
session page works but reads in an odd order and repeats itself near the form: on a phone
the sticky «Anmelden · Noch 3 Plätze frei» bar parks right above the form, whose own heading
says «Anmelden» and «Noch 3 Plätze frei» again; eleven «Weitere Termine» chips (three rows)
sit between the facts and the description; on a computer the page is one narrow column and
the club's name in the header jumps from x=128 on the home page to x=368 on a session page.
Event sites families know (Luma, Eventbrite) put the details on the left and a sign-up card
that stays in view on the right.

## 1. Two columns on a computer (Ruling 3401)

From a width the builder check proposes (about 60rem), the session page has two columns:
the picture, title, facts, description, other dates and «More sessions» on the left; the
sign-up card (its heading, places left, the form, or the waiting-list form, or the state
of a called-off, full or past session) on the right, staying in view while the left
column scrolls (`position:sticky`), never taller than the window (it scrolls inside if it
must). The manage, confirm and sent pages are not changed. Print, «larger text», every
background and card style, light and dark, and the «Bewegung reduzieren» setting work as
before. Below that width the page is one column as today.

## 2. One call to sign up on a phone (Ruling 3402)

The sign-up bar shows while the form is out of view and hides while any part of the form
is on screen (an IntersectionObserver; without script the bar is as today). It never sits
above the form. With two columns there is no bar.

## 3. Other dates take one row (Ruling 3403)

«Other dates» show the next few dates in one row (as many as fit, at most four) and an
«All N dates» chip that shows the rest in place (a disclosure; no new page). They move
below the description, above the form, on a phone; on a computer they stay in the left
column under the description.

## 4. A header that stays put (Ruling 3404)

The header's inner box (club name or logo, the pattern, the edge) has one width on every
families' page, the home page's, so the club's name does not move when a family opens a
session. Pages keep their own content width below it.

## 5. Not in this round

The status chips (round 80), the manage page's layout, the email.

## 6. Builder check (Rulings 3421–3425)

A read-only builder check walked the code and rendered a skeleton in Chromium. Its
corrections stand: only the open and the full session have a sign-up card (`#signup`);
called-off, closed and past sessions keep their one column. The bar is already hidden from
48rem, so with two columns (60rem) there is none. The bar parks above the form by design
(it is sticky inside `.before-signup`, Rulings 627/630/721); this round changes that. The
twelve other dates are Ruling 1950f's limit, not a bug. `--col` is 34rem except on a
picture-cards home page (64rem), so the header jumps only for clubs with picture cards
today — but with two columns the session page is 64rem for every club.

- **3421 — two columns, pure CSS.** New `signups/static/signups/session-columns.css`
  (cap 900), linked on the session page for open and full only, after site.css:
  `@media screen and (min-width:60rem)`: `body:has(main > #signup){--col:64rem}`,
  `main:has(> #signup)` a grid `minmax(0,1fr) 22rem`, `grid-template-rows:repeat(9,auto) 1fr`,
  `column-gap:2rem`; every child in column 1; `#signup` in column 2, `grid-row:1/-1`,
  `align-self:start`, `position:sticky;top:1rem;scroll-margin-top:1rem`,
  `max-block-size:calc(100dvh - 2rem)` (with a `100vh` fallback), `overflow-y:auto`. No
  wrapper markup (the pinned adjacency of `.before-signup` and `#signup`, and `main` ending
  with `</section>`, stay). Print is one column (screen only). The picture's `sizes` stays.
  «Larger text» at 960 px still fits (left column 496 px).
- **3422 — the bar hides while the form is on screen.** New
  `signups/static/signups/signup-bar.js` (cap 450, deferred, only with the bar): an
  IntersectionObserver on `#signup` with `rootMargin:"0px 0px 16px"` sets the bar's
  `visibility` to hidden while any part of the form is in view (its space stays, so nothing
  jumps). Without script the bar is as today. Rulings 627/630/721 («settles just above the
  form») are amended.
- **3423 — four other dates.** `PAGE_DATES = 4` (signups/dates.py): the following dates
  first, then the nearest before (1950f's order); «All N dates» (the existing `<details>`)
  from five others on. The «Other dates» block moves below the description, above the
  capacity line (the two template lines move unchanged). In a container narrower than 30rem
  with «All N dates» present, the fourth chip hides behind it
  (`#other-dates{container-type:inline-size}` and an `@container (max-width:30rem)` rule in
  dates.css; cap 1800 → 2000). Rulings 1950f/1950g/1963 are amended (four, after the
  description).
- **3424 — one header width.** The header, the notice band and the footer carry
  `style="--col:64rem"` in base.html on every families' page, in both layouts: the club's
  name, the notice and the footer start at the same place on every page, and the two-column
  session page lines up with them. A list home page keeps its 34rem column under the wider
  header (a narrow reading column under a site-wide band). Picture-cards Ruling 8.3 («header,
  main and footer share one inner width») is reversed for the header, band and footer.
  (The check offered «the home page's width»; for a list club that would put a 34rem header
  over the 64rem two-column session page.)
- **3425 — what stays.** The manage, confirm, sent, privacy and my sign-ups pages keep their
  width; «More sessions» stays after the form in the markup (Ruling 501) and sits in the
  left column on a computer.
