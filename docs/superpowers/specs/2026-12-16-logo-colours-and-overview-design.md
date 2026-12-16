# Colours from the logo, email preview, smooth pages and an organiser overview

Round 3. Rounds 1 and 2 gave the club its own look (Appearance page) and the tools to share sessions. This round makes the look easier to get right and the organiser's start page more useful.

## Why

- Organisers pick a club colour by hand today. Most clubs already have a logo, and its colour is the one they want. Matching the logo's colour by eye is fiddly.
- Emails now carry the club's colours (round 2), but organisers cannot see an email before a member receives one.
- Moving between the session list and a session page is an abrupt page swap. Current browsers can animate it without any script.
- After logging in, organisers land on Django's plain list of models. What they need first is what is coming up and how full it is.

## Non-goals

- No new runtime dependency. Colour extraction runs in the organiser's browser. No image library is used on the server.
- No change to the palette engine. Every accent is already made safe for contrast by `theming/palette.py`.
- No animation library and no script for page transitions.
- No editing of emails' wording.

## 1. Colours from the logo (Appearance page)

- **(call)** When the club has a saved logo, or the organiser chooses a new logo file in the upload field, the page shows up to five colour swatches taken from that logo. They sit right under the club-colour field, after the colour picker, with the label "From your logo:".
- Clicking a swatch sets the club colour, as a ready-made style does: the text field, the colour picker and the live previews update. Nothing is saved until the organiser saves the form.
- **(call)** Each swatch is a `<button type="button">` showing the colour. Its accessible name is "Use colour #rrggbb" (translated; the hex is the swatch's value). Focus is visible (3:1).
- **Extraction** runs in `theming/static/theming/appearance-admin.js` with a canvas:
  - Draw the image scaled to at most 64×64.
  - Skip pixels with alpha below 200, greys (HSL saturation below 0.25), near-black (lightness below 0.12) and near-white (lightness above 0.92).
  - Bucket the rest by hue (24 steps of 15°) and three lightness bands. A bucket's colour is the average RGB of its pixels.
  - Rank buckets by pixel count. Drop a candidate whose hue is within 20° and lightness band equals a higher-ranked one's. Keep at most five.
  - Output lower-case `#rrggbb`.
- **(call)** If the image cannot be read, or no pixel survives the filters (an all-grey or black logo), the row is not shown. There is no error message. The form, the presets and the picker work as before.
- The saved logo is read from the club's own `/brand/logo?v=…` URL (same origin). A newly chosen file is read through `URL.createObjectURL` and revoked afterwards. Nothing is uploaded until the form is saved.
- Without JavaScript nothing changes: the swatch row is created only by the script.
- Size: `appearance-admin.js` stays under 6 KB (Ruling 12: raised from 5 KB so the colour maths keeps its comments).

## 2. Email preview (Appearance page)

- **(call)** The preview section gets a third preview, "Email", after the light and dark site previews. It shows the confirmation email for the same sample session as the site previews, in the look currently chosen in the form, unsaved changes included. It reloads together with the other previews.
- A new organiser-area URL, `admin:theming_appearance_email_preview`, has the same permission rule as the existing site preview (view or change permission on Appearance). It may be shown in a same-origin frame.
- It renders the real confirmation email's HTML template, with the same code path that builds the email, through a function both use. It uses:
  - a sample sign-up: name "Anna", 2 adults, 1 child;
  - the light palette and email font of the previewed look;
  - the club's saved logo by its relative URL, so the preview works whatever `SITE_URL` is;
  - links that go nowhere (`#`), because the sample has no real sign-up.
- **(call)** The real emails' output does not change. The golden plain-text tests and all existing HTML tests keep passing unchanged.
- The preview frame is `sandbox`ed with no permissions: emails have no script, and links in it must not navigate the organiser area.
- The preview frame's height fits a confirmation email at 600 px without an inner scrollbar on a desktop screen.

## 3. Smooth page changes (member pages)

- **(call)** Member pages opt into cross-document view transitions, only when the visitor has not asked for reduced motion:

  ```css
  @media (prefers-reduced-motion: no-preference) {
    @view-transition { navigation: auto; }
  }
  ```

  Browsers without support (currently Firefox) simply change pages as before.
- **(call)** The date tile of a session carries `view-transition-name: date-<public_id>`, on the session list and on every page that shows that session's facts. Opening a session from the list makes its date tile move into place on the session page; going back reverses it.
  - The name is set with an inline style attribute on the tile. Member pages have no Content-Security-Policy that would forbid this.
  - Names are unique per page, one per session.
- Timing: the page crossfade and the tile movement take about 0.25 s. No other element animates.
- The organiser area is not affected: the rules live in the member stylesheet only.

## 4. Organiser overview (organiser start page)

- **(call)** The organiser area's start page shows a "Coming up" panel above Django's list of sections. It is shown to users who may view sessions.
  - It lists the next five sessions that are not cancelled and have not ended, soonest first.
  - Each row shows: weekday, date and time; the title, linking to the session's change page; the number of confirmed people, as "13 of 20 places taken", or "13 signed up" without a limit; "2 not yet confirmed" when there are pending sign-ups; a small capacity bar, which is decorative because the text carries the numbers; and links "Share", "Poster" and "Attendance list".
  - Example sessions show the existing "Example" chip or label.
  - "Share" goes to the session's change page and lands on the share panel, through the fragment `#share-heading`.
- With no upcoming session the panel says "No sessions coming up." Users who may add sessions also get an "Add session" link.
- **(call)** The panel costs a fixed number of database queries, whatever the number of sessions: one annotated query.
- It uses Django admin's own CSS variables and module styles, so it follows the organiser's light or dark admin theme.
  - Its contrast meets the constraints in both modes.
  - It fits at 320 px width.
- It uses the existing headcount definition, the same one as the session list's headcount column and `Session.places_left()`: confirmed adults plus children.

## Testing

- **Logo colours:**
  - the template provides the saved logo URL and the translated label to the script;
  - without a logo, no logo URL is given;
  - the script stays under its size budget;
  - extraction is checked in a browser with three logos: one-colour, multi-colour and grey-only.
- **Email preview:**
  - permissions: anonymous users are redirected; staff without permission get 403;
  - the preview uses the colour from the query string and the relative logo URL;
  - its links are `#`;
  - the real confirmation email is byte-identical;
  - the frame has `sandbox`.
- **Transitions:**
  - the CSS rule sits inside the reduced-motion media query;
  - the home tiles and the detail tile carry matching names;
  - names are unique on the home page.
- **Overview:**
  - rows, order, cancelled and past sessions left out, the limit of five, pending count, no-limit wording;
  - empty state with and without add permission;
  - hidden from staff without view permission;
  - a fixed number of queries for 1 and 10 sessions;
  - escaping of titles.
- German for every new string. Swiss spelling, "Sie".
