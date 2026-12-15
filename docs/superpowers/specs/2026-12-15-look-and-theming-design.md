# Look, feel and club theming: design

Date: 2026-12-15
Status: decided by the design author. The owner asked for no questions, so every
decision here is a **(call)** by the author, made from the first design
(`2026-11-11-reservation-design.md`), a test run of the app, and design research
(December 2026).

## Intent

Parents open a session link from WhatsApp, on a phone, often with a child on
their arm. The pages work, but they look generic, and each club wants them to
look like *their* club. The owner asked for current design and for letting the
customer (the club) design its own theme.

So this round does three things:

1. **The club designs its own look** in the organiser area, without a developer:
   colour, logo, letter style, corner style, a welcome text. Whatever it picks,
   the pages stay readable. The system enforces that; the club cannot break it.
2. **A refreshed member experience:** clearer, friendlier pages that are quicker
   to use with a thumb.
3. **Small things that remove friction found when testing:** a proper preview
   when the link is pasted into WhatsApp, an "add to calendar" file, a language
   switch, a privacy page, and a printable list for the door.

## Goals

- An organiser opens **Appearance** in the organiser area, picks a ready-made
  style or their own colour, uploads a logo, sees a live preview, and saves.
  Every public page and the organiser area then use it.
- Any colour an organiser picks yields text and controls that meet WCAG 2.2 AA
  contrast (4.5:1 for text, 3:1 for control borders and focus outlines), in
  light and in dark mode. Where the system had to adjust the colour, the
  organiser is told in plain words.
- Member pages: a date tile and clear facts, a places-left bar, + and − buttons
  for the numbers, clear status on the manage page, a friendlier home page with
  the club's logo and welcome text, and a footer with language switch and
  privacy link.
- A link pasted into WhatsApp shows the session title, date and place, and the
  club's logo when one is set.
- Members can add a session to their calendar with one tap.
- Organisers can print an attendance list for a session.

## Non-goals

- Free-form custom CSS or HTML. **(call)** It cannot be checked for readability
  and needs CSS knowledge. It can be added later as an option for deployers.
- SVG logo uploads. **(call)** An SVG can carry scripts. PNG, JPEG and WebP only.
- Web fonts from Google or any other outside server. **(call)** Every outside
  request leaks visitors' addresses (a known privacy issue in Switzerland and
  the EU) and slows phones. Letter styles use fonts already on the device.
- A theme per session, HTML emails, a dark-mode switch (pages follow the
  device's setting), a JavaScript framework.

## Anti-goals

This round has failed, even if it works, if any of these is true:

- Any combination of appearance settings makes text or buttons hard to read.
- Signing up takes more steps or more typing than before.
- A page needs JavaScript to work. JavaScript may only make things nicer.
- Pages load anything from another server, or get noticeably heavier
  (budget: the stylesheet under 20 KB, the script under 4 KB, uncompressed).
- Changing the look needs a developer, a restart or a deploy.
- An existing flow or test breaks.

## Research that shaped this

- Mobile forms in 2026: big touch targets, thumb reach, fewer fields per view,
  progress and status that are visible at a glance. Steppers beat typed numbers
  for small counts.
- Dark mode is expected to follow the device, in a soft "low light" palette
  rather than pure black.
- Modern CSS can derive colours from one brand colour (`oklch(from …)`), but it
  cannot guarantee contrast, and older phones lack it. Contrast has to be
  computed, not hoped for.
- WCAG 2.2 still uses ratio thresholds (4.5:1 text, 3:1 controls). A brand
  colour is no exemption, except inside a logo. When a chosen colour fails, the
  accepted practice is to offer a compliant variant and say so.
- WhatsApp builds link previews from Open Graph tags, needs absolute URLs, and
  drops images that are too large (reports vary from 300 KB to 600 KB).

## Approaches considered

**Where the theme is set**

1. Environment variables, set when deploying. Rejected: needs server access, so
   organisers cannot change it, and every change needs a restart.
2. **An Appearance page in the organiser area, stored in the database, with a
   server-computed accessible palette and a live preview. Chosen.** No deploy,
   the backup stays one file, and the server can guarantee contrast.
3. A custom stylesheet upload. Rejected for the reasons under Non-goals.

**How colours are derived**

1. In the browser, with CSS relative colours. Rejected as the only mechanism:
   no contrast guarantee, and missing on older phones.
2. **In Python, from one chosen colour, checked with the WCAG 2.2 formula, and
   written out as CSS custom properties. Chosen.** Testable, works in every
   browser, and the organiser preview uses the very same code.

**Where the logo is kept**

1. Uploaded files on disk. Rejected: the README promises that all data is one
   file to back up, and the Docker setup would need a second volume.
2. **In the database, size-limited, served by the app with caching headers.
   Chosen.**

## How it works

### Appearance (organiser)

A new **Appearance** entry in the organiser area (one per installation; it
opens straight into the form, with no list and no delete). Fields:

| Field | Choices | Default |
|---|---|---|
| Colour | any colour (colour picker plus hex text) | `#1f6f5c` |
| Background | plain, or lightly tinted with the colour | plain |
| Letter style | standard, rounded, classic (serif) | standard |
| Corners | square, soft, round | soft |
| Logo | PNG, JPEG or WebP, at most 300 KB; can be removed | none |
| Welcome text | plain text, shown at the top of the home page | empty |
| Club name | text; blank uses the `CLUB_NAME` setting | blank |

Above the fields, a row of **ready-made styles** fills the fields in one click
(colour, background, letters, corners): Forest `#1f6f5c` plain/standard/soft,
Lake `#1d5fa8` plain/standard/soft, Berry `#a23b72` tinted/rounded/round,
Sunshine `#f2b705` tinted/rounded/round, Coral `#e4572e` tinted/rounded/round,
Slate `#3d4a5c` plain/classic/square. Sunshine is on purpose: its bright
yellow needs dark button text and darker links, which shows the readability
guarantee at work.

Beside the form, a **live preview** shows a sample session page in the chosen
style, in light and dark side by side, and updates as fields change (without
saving). The logo in the preview is the saved one.

After saving, if the system had to adjust the colour for readability, the page
says so: "Your colour was made a little darker for links, so that text stays
readable." (and the dark-mode equivalent).

Letter styles are font lists already on devices: standard is the device's own
interface font; rounded uses `ui-rounded` (rounded on Apple devices, standard
elsewhere); classic uses `ui-serif`, then Georgia.

Corners: square 4 px, soft 10 px, round 18 px with pill-shaped buttons.

### The palette (exact rules)

Input: one colour *A*. Contrast is the WCAG 2.2 ratio; mixing is per sRGB
channel, rounded to the nearest integer.

- Light mode: page background is `#f7f5f0` (plain) or A mixed 6 % into white
  (tinted); cards are `#ffffff`; text `#1b2327`; secondary text `#56636a`.
- Dark mode: background `#121719` (plain) or A mixed 8 % into `#121719`
  (tinted); cards `#1b2225`; text `#e7ecea`; secondary text `#a3b0b3`.
- **Button colour** (light): A itself. **Button text**: white or `#0b0f10`,
  whichever contrasts more with A. If neither reaches 4.5:1, A is mixed
  towards black in 2 % steps until white reaches it.
- **Link colour** (light): A, mixed towards black in 2 % steps until it reaches
  4.5:1 against both the light background and the cards.
- **Dark mode** uses the same rules mirrored: link and button colour is A mixed
  towards white in 2 % steps until it reaches 4.5:1 against the dark background
  and cards; button text is chosen as above.
- **Control borders** (inputs, outlined buttons): `#7b878c` light, `#7d8a8e`
  dark, both at least 3:1 against cards and background. (Today's input border
  is about 1.4:1, which fails WCAG 1.4.11.)
- Focus outline: the link colour, 3 px.
- "Adjusted" means the link or button colour differs from A in that mode.

Every pair above is checked by tests across all presets and a grid of
colours spanning the whole colour cube.

### Member pages

- **Header:** logo (at most 40 px high) and club name; a thin bar in the club
  colour along the top.
- **Footer:** club name, link to the privacy page, and a language switch
  (Deutsch, English) that works without JavaScript.
- **Session page:** title; a date tile (weekday, day number, month) next to
  time, place and fee; the description; if there is a maximum, a bar and
  "12 of 20 places taken"; an "Add to calendar" link; the sign-up form on a
  card. Adults and children get − and + buttons (48 px) next to the number
  field; without JavaScript the number fields work as before.
- **Check your email page:** an envelope picture and the two steps in short.
- **Confirmed page:** a check mark, the facts, "Add to calendar", and the
  manage button.
- **Manage page:** a status label in colour with an icon and words (signed up,
  waiting for confirmation, deregistered), the facts, "Add to calendar", and
  the existing actions.
- **Home page:** logo and welcome text, then one card per session with a date
  tile, time, place, and "5 places left" or "Full".
- Icons are small inline SVGs, decorative (hidden from screen readers) next to
  text that says the same.
- Touch targets at least 44 px; text at least 16 px; motion only where it
  helps, and none when the device asks for reduced motion.

### Link previews and browser details

Every page carries Open Graph tags with absolute URLs: site name (club),
title (session title, or club name on the home page), description (date, time
and place for a session; the welcome text or "Upcoming sessions" on the home
page), the page URL, and the logo as image when one is set. Pages also set
`theme-color` (light: the club colour; dark: the dark card colour, which
matches the dark header, because a bright browser bar at night is unpleasant),
and an icon: the logo when set, otherwise a generated SVG with the club's
first letter on the club colour.

### Add to calendar

`/s/<id>/calendar.ics` returns an iCalendar file (RFC 5545): one event with a
stable UID, start and end in UTC, title, place, a description with the fee,
the session's description and its link, and `STATUS:CANCELLED` for a cancelled
session. Text is escaped and long lines folded as the standard requires.

### Privacy page

`/privacy/` says, generated from the settings: what is stored (name, email,
numbers, status and times), why (to organise the sessions), who sees it (the
club's organisers), when it is deleted (`SIGNUP_RETENTION_DAYS` after the
session), that the site sets only technical cookies (language, form security)
and loads nothing from other servers, and whom to contact (`PRIVACY_CONTACT`,
defaulting to `DEFAULT_FROM_EMAIL`).

### Organiser area

- The organiser area shows the club name instead of "Django administration",
  the club's logo, and the club's colours (contrast-checked the same way).
- **Attendance list:** on a session's page, a "Print attendance list" link opens
  a printable page: session facts, headcount, and a table of confirmed sign-ups
  sorted by name with adults, children, and an empty box to tick on arrival,
  plus totals. Printing hides the organiser-area navigation.

## Constraints

- Django 5.2, Python 3.12, no new runtime dependencies.
- Every new text in German and English. German: Swiss spelling ("ss", not "ß"),
  members addressed with "Sie".
- Pages work without JavaScript and load nothing from other servers.
- CSS output is built only from validated values (hex colours and fixed
  choices), never from free text.
- The logo is checked by its first bytes, not its name or the browser's word,
  and served with its real content type and `X-Content-Type-Options: nosniff`.
- The appearance is read once and cached; saving clears the cache.

## Settled after the builder check **(calls)**

1. **Club name** moves into Appearance as an optional field. Blank means the
   `CLUB_NAME` setting is used, so existing installations keep their name. One
   function, `theming.club_name()`, is the only source: pages, emails, the
   organiser area and link previews all use it.
2. **Language switch** uses Django's `set_language` view (a small POST form, a
   language cookie). URLs do not change; links already sent keep working. Link
   previews come out in the installation's default language, because WhatsApp
   sends no cookie.
3. **Live preview** is for logged-in organisers only (inside the organiser
   area's login). It renders one mode per frame (`mode=light` or `mode=dark`),
   writing that mode's colours without a media query, so light and dark can sit
   side by side in two frames. Unknown or invalid values fall back to defaults.
4. **Organiser area colours:** header, branding, links and primary buttons
   only, in light and dark mode, through the admin's own CSS custom properties.
   No other admin pages or widgets are restyled.
5. **Calendar:** UID is `<public_id>@<host of SITE_URL>`. The "Add to
   calendar" link appears only while the session is not cancelled; the file
   itself stays available and says `STATUS:CANCELLED` once it is.
   **Attendance list:** confirmed sign-ups only (manual ones included), sorted
   by name, with a line giving the number still waiting for confirmation. No
   late or no-show marks: it is printed before the session.
6. **Cache:** the appearance is cached for 60 seconds and the cache is cleared
   on save. With the one worker the Docker image runs, changes show at once;
   with several workers, within a minute.
7. **Logo** is served as uploaded (no resizing, no new dependency). The 300 KB
   limit keeps it within WhatsApp's preview limit. The 20 KB budget applies to
   the static stylesheet; the generated colour block is extra and small.
8. **Sunshine** keeps its yellow buttons with dark text and gets darker links.
   That is the intended demonstration: the brand colour stays where it is
   readable, and is adjusted only where it would not be.
9. **Privacy page** says data is deleted `SIGNUP_RETENTION_DAYS` after the
   session *ended*, which is what the purge command does. `PRIVACY_CONTACT`
   is added to `.env.example` and the README settings table.

## Left to the builder

- File layout, names, the exact SVG icons and CSS, as long as the rules above
  hold.
- How the live preview updates (for example an iframe reloaded with the field
  values as query parameters, debounced).
- The exact wording of new texts, within the tone of the existing ones.
