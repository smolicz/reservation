# Round 81: the small things the critique saw

The design critique of round 79 found a handful of small flaws, each visible to every family
in some look. This round fixes them together; none changes a feature. The builder check
(findings 3621–3629) measured each flaw and chose between the draft's alternatives; its
choices are the rulings below.

## 1. Picture cards keep a tidy row (Ruling 3601)

At 1280 a series card with its «Other dates» chips set the height of its row: the card is
row 1 (`1fr`) of its list item and the chips row 2, so every card in the row stretched to
card plus chips, ending in 125–216px of empty card.

- Each list item spans two rows of the list's grid with `grid-template-rows: subgrid`: the
  cards of a row are as tall as the tallest card (at most about 90px of space inside the
  shortest), and a series card's chips hang below its card, on the page, not inside a card.
- Chips inside the card are not possible: the card is a link and the chips are links.
- The list's row gap becomes 0 and each item carries the 1.25rem below it (a negative margin
  on the list cancels the last one), so a card without chips gets one gap, not two.
- All of it in `@media screen` and `@supports (grid-template-rows: subgrid)`; without subgrid
  the items get `align-content:start` and each card ends at its own bottom. Print is
  unchanged.
- dates.css loses its `.session-cards > li{grid-template-rows:1fr auto}` (it loaded after
  cards.css and would undo the subgrid). cards.css may grow to 3700 bytes.

## 2. The month overview on a phone (Ruling 3602)

- **Fade.** In the narrow row (the `@container month (width < 35rem)` rule for
  `.months:has(> :nth-child(2))`) the next month fades out over 2rem at the edge instead of
  being cut mid-letter: a `mask-image` gradient whose ends are `--fl`/`--fr`. The right end
  fades only while «Next» is not `aria-disabled`, the left only once «Previous» is not; with
  no script (the arrows `hidden`) nothing fades. At 320 there is no peek, so nothing changes
  there. month.js's header comment says its `aria-disabled` is also a styling hook.
- **Arrows on the month's row.** The arrows sit at the end of the caption row (`.month-box`
  becomes a one-cell grid holding the arrows over the months); the caption gets `padding-block
  .75rem` and `padding-inline-end 6.5rem` while the arrows show, so a long caption wraps
  before them. About 26px less height, and the arrows belong to the month they move.
- **Today.** Today's day is marked by a bar along the top of its cell
  (`box-shadow: inset 0 3px 0 var(--accent-edge)`), no longer by a ring like the keyboard's
  focus ring. In forced colours it keeps its own rule.
- month.css may grow to 3200 bytes.

## 3. The email on a phone (Ruling 3603)

- Each fact in the confirmation's card (and the «My sign-ups» email's rows) is two table
  rows: the label above (14px, muted), the value below (16px). At every width: a mail may
  not carry a style sheet (no `<style>`), so there is no media query, and the stacked layout
  is the safe one in every mail client.
- The counts read as on the site («2 Erwachsene · 1 Kind», from `signups/_people.html`), in
  the HTML part and in the plain-text part alike, so both say the same.

## 4. An error goes when it is fixed (Ruling 3604)

- A new small script, errors.js, on the session page (open or full), the manage page and «My
  sign-ups»: when a field with an error is changed (any `input` event, the steppers' buttons
  included), its message goes, its `aria-invalid` goes, and the message's id leaves its
  `aria-describedby`. The people numbers' shared message goes when either number changes.
  The error summary at the top stays until the next submit.
- An email address that is not valid gets a Sie sentence in German, like every other
  message: «Bitte geben Sie eine gültige E-Mail-Adresse ein.» (Django's own catalogue says
  «Bitte gültige E-Mail-Adresse eingeben.»).

## 5. Lines that break well (Ruling 3605)

- A template filter `nobreak` puts a no-break space before a dash between words («Sommerlager
  – Anmeldung», also a typed « - ») and between a word and a short number after it («Saal 2»,
  «Raum 12»; not «Fest 2026»). It is applied where a title or place is shown on a page or in
  the HTML email; never in `<title>`, the calendar, the plain-text email or shared text.
- A new small sheet lines.css, linked on every themed page right after site.css: headings,
  card and row titles, the spotlight's title and the confirmation's title are balanced and do
  not hyphenate (`hyphens:manual; text-wrap:balance`). Body text keeps its hyphenation; an
  overlong word still breaks (site.css's `overflow-wrap`), only without a hyphen.

## 6. The 500 page (Ruling 3606)

Its link colour is the page's ink (`--link:#1b2327`, its own `--text`), not the default green:
the page has no club, so no club colour.

## 7. Home-screen icons from a wide logo (Ruling 3607)

A logo wider than 2:1 (or taller than 1:2) gives the initial-letter icon (`MAX_LOGO_ASPECT`
3 → 2): a 3:1 logo filled 16% of the tile, a word 12px high on a 180px icon. The icons'
revision goes up so phones fetch the new ones. Upload and the dark plate are unchanged.

## 8. A plain welcome beside the picture (Ruling 3608)

The text beside the picture is already centred; the empty look was the picture's 4:3 floor
for one short line. With a plain welcome (its `<p>` a direct child) the picture's floor is
16:9 (`.28` instead of `.375`): at 1280 the card is about 95px lower. A longer text still
grows the card; the headline welcome keeps Ruling 2070's 4:3. cover.css may grow to 1700
bytes.

## Not in this round

Nothing is dropped. Rulings 3603 and 3605 both edit the email's fact rows and are done in one
pass.

## What the builder decided (Rulings 3650a–3650r)

- **3650a — the left fade only at the end.** The right end fades while «Next» is on; the
  left end only once «Next» is `aria-disabled` and «Previous» is not (the row scrolled to
  its end). In between, a month snaps to the row's start, so nothing of the month before
  peeks in: a left fade there dimmed the month in view (the builder's screenshot dimmed the
  «J» of «Januar»).
- **3650b — the fade is as long as what peeks in.** `--fade: clamp(0px, min(14cqi, 100cqi -
  17rem) - .625rem, 2rem)`: 2rem at 390, 0 at 320, where nothing peeks in, so the month in
  view never loses its Sunday column. No `-webkit-mask-image` (month.css's cap; without a
  mask the month is cut as before).
- **3650c — the arrows level with the caption.** The arrows get `margin-top: .375rem`: their
  top and the caption's are both 28px into the box at 390 and 320. The box at 390 is 449px
  tall, 32px less than before (481).
- **3650d — month.js stays within its pin.** Its header gets one line naming
  `aria-disabled` as month.css's hook (3602); two comments are shorter, so it stays within
  its 2100 bytes (2096).
- **3650e — pins of 3601.** test_picture_cards counts two `@supports` in cards.css (the
  masks once, the subgrid once); test_dates_on_one_card pins that dates.css has no `1fr
  auto` any more (1791 → 1679 bytes). cards.css is 3622 bytes.
- **3650f — what nobreak does.** It escapes first and then writes the character U+00A0, not
  the entity (as 2950g), so it is safe in text and HTML alike: before a dash (– — -) with a
  space after it, and between a letter and a number of one to three digits that ends there
  («Raum 1», «Evening 12»; not «Fest 2026», not «3D»). English titles get it too («Day 3»,
  «Evening 0», «Hall 2» in pinned pages and tests).
- **3650g — where nobreak goes.** Titles and places on the home rows and cards
  (`_session_row.html`), the spotlight, the session page's heading and facts, the «sent»
  and confirmation pages, the manage page's title and both deregister questions, the HTML
  email's facts and «My sign-ups» rows, the note email's sentence and the email footer's
  line. Not in `<title>`, meta and link previews, `data-*`, an email's subject and hidden
  preheader, the plain-text parts or the calendar.
- **3650h — the plain-text emails say the numbers as the site.** Confirmation, moved up and
  reminder say «Your sign-up: 2 adults · 1 child» (existing msgids «Your sign-up» and
  `_people.html`'s), the line `my_signups_body.txt` already had. `_people.html` keeps round
  74's no-break character after the dot, so text emails carry that one, not nobreak's. The
  msgid «Adults: %(adults)s · Children: %(children)s» is used nowhere now (the attendance
  list has its own with «Total») and goes obsolete at the next makemessages.
- **3650i — the stacked rows.** The label row `padding:6px 0 0`, 14px, muted; the value row
  `padding:0 0 6px`, 16px, `text-wrap:pretty`; no `nowrap` on the label. At 390 the value is
  278px wide (was 157) and «Wann» two lines (54px, was three, 80px); at 320 the mail was
  384px wide in a 320 window and now fits. The facts card is 52px taller at 390.
- **3650j — errors.js.** On the session page only with its form (open or full, beside
  steppers.js), on the manage page only while it is `editable`, on «My sign-ups» always. A
  changed field loses its own `<ul id="…_error">`, `aria-invalid` and that id in
  `aria-describedby` (the attribute goes when nothing is left in it); `#people-error` leaves
  both numbers. The summary, the session page's `role=alert` notices and the manage page's
  non-field notice stay until the next submit. 993 bytes, no words of its own.
- **3650k — the invalid address.** Both email fields (sign-up and «My sign-ups») say
  `_("Enter a valid email address.")` as their `invalid` message: Django's msgid, so the
  English stays and the German comes from our catalogue (tests/test_german_round81.py,
  xfail until the main session writes it).
- **3650l — lines.css.** `h1, h2, h3, .session-text strong, .spotlight-title, .title` get
  `-webkit-hyphens: manual; hyphens: manual; text-wrap: balance` (Safari still needs the
  prefix). 296 bytes. Linked in base.html right after site.css, so every themed page has it
  first among the extra sheets; the 500 page still links only site.css (Ruling 1703).
- **3650m — byte-for-byte pins.** `before_round_81` in tests/test_card_style.py takes out
  the one lines.css link, at most one errors.js script and each expected no-break space
  once; the one in tests/test_heading_font.py puts stacked rows back side by side and
  «1 adult · 2 children» back to «Adults: 1 · Children: 2». test_card_style, test_motion,
  test_dates_on_one_card, test_heading_font and test_reach_the_club compare through them,
  so their old hashes still say nothing else changed.
- **3650n — the sheet order pins.** Every test that lists the home page's sheets in order
  now has `lines` right after `site` (test_header_edge, test_cover_style, test_cover_tint,
  test_month_overview, test_welcome_headline, test_point_at_the_preview).
- **3650o — the 500 page.** The test pins `--link` = `--text` = `#1b2327` and `--accent`
  still `#1f6f5c` (its button colour); the link is rgb(27, 35, 39) in Chromium.
- **3650p — the shapes in the icon tests.** test_home_screen's «any logo shape fits» used
  70×200 and 200×70 (2.86:1) and the upright logo 100×40 (2.5:1); they now use 100×200,
  200×100 and 100×50, the widest shapes that still draw the logo. A 2.5:1 wordmark now gives
  the letter.
- **3650q — the welcome measured with picture cards.** The browser test uses the cards
  layout (the page 64rem wide, as in the critique): the picture 501×376 → 500×280 (16:9),
  the card 378 → 284px, 94px lower; a headline welcome stays 4:3. cover.css is 1672 bytes.
- **3650r — the plain welcome with a logo.** `.welcome-beside > p ~ .cover` also matches a
  plain welcome under the logo; the logo makes that card taller anyway. A logo alone (no
  text) keeps 4:3.

## Merged onto rounds 74–83 (Rulings 3653a–3653e)

Round 81 was built on a tree without round 74's review fixes (2952a–2952j), round 80 (a
status that speaks), rounds 82 and 83 and round 78's review. Merged onto them:

- **3653a — the sheets' order.** base.html links site.css, then round 80's status.css (3521,
  3550e), then lines.css, each on a line of its own, then the preview's pick.css part. lines.css
  is so the second sheet after site.css, not the first as 3650l says; it still comes before
  every page's own sheets. The order tests of both rounds expect it: test_cover_style,
  test_cover_tint, test_header_edge, test_month_overview and test_welcome_headline list
  `site, status, lines, …`; test_point_at_the_preview expects status.css right after site.css,
  lines.css right after status.css and pick.css right after lines.css (3550e's «pick.css follows
  status.css» becomes «follows lines.css»); test_small_things expects status.css and lines.css
  right after site.css on every themed page and the 404 page.
- **3653b — the email's party line.** Round 81's stacked rows (3603) replace the «Adults: … ·
  Children: …» line, and round 74's `dot_keeps_with_next` (2952h) goes with it: `_facts.html`
  was its only use, so `signups/templatetags/separators.py` is removed. The dot still keeps with
  what follows: `_people.html` writes U+00A0 after it (2930, 2950g), in the HTML and text parts
  alike (3650h). test_email_html's test of the party line's dot (2952f) now pins «1 adult · 2
  children» and «1 Erwachsener · 2 Kinder», with U+00A0 after the dot (the character, not the
  entity), in the value row of the confirmation, moved-up and reminder emails, and the same line
  in their text part. The 21 pinned emails (test_heading_font, test_reach_the_club) go through
  round 81's `before_round_81` alone: it puts back «Adults: 1 · Children: 2», the line as it was
  before round 74 too, so round 74's `email_before_round_74` had nothing left to undo and is
  removed. It finds four stacked facts and the party line once in the confirmation, moved-up and
  reminder emails, three facts and no party line in the other four. No hash changed.
- **3653c — the pinned pages.** The home pages, previews and session pages pinned by hash
  (test_card_style, test_motion, test_dates_on_one_card) go through the helpers in the order
  the rounds made their changes: `before_round_74` (home, preview) or
  `session_page_before_round_74` (session page), then `before_round_80`, then
  `before_round_81`. Each finds what it expects on the merged page: one welcome.css link, one
  print sheet and one spotlight dot on each of the 12 home pages and previews; one sign-up bar
  dot on each of the 6 session pages; one status.css and one lines.css link on all 18; errors.js
  once on the 6 session pages and nowhere else; «Raum 1» once wherever it is kept (15 pages;
  round 63's pages keep none). nobreak's no-break spaces touch none of what the older helpers
  look for. No hash changed.
- **3653d — the rest holds as both rounds wrote it.** Round 81's nobreak, errors.js, stacked
  «My sign-ups» rows, 500 page, wide-logo letter and 16:9 welcome sit beside round 74's 24:00
  and sign-up bar dot, round 80's chips and rounds 82 and 83's colours without a contradiction.
  Round 81's xfails for the German «Enter a valid email address.» (test_german_round81) stay
  until the main session writes it; test_previews_follow_the_form keeps this tree's Ruling
  2951a.
- **3653e — the cut-short EXIF logo is 2:1.** Round 78's review (3352a, 3352h) tests a logo
  whose EXIF block ends inside its TIFF header with a 120×40 picture. Since 3607 a logo wider
  than 2:1 gives the icons' letter before its EXIF is read: the JPEG was no longer drawn, and
  the PNG and WebP cases no longer reached their EXIF. The picture is now 80×40, the widest
  shape still drawn (as 3650p did for the icon tests); its height, and every stored height in
  those tests, stays 40.

## The code review (Rulings 3654a–3654g)

A read-only code review of b350896..5c003e3 found no high-severity bug. The escaping of
`nobreak`, the error ids of `errors.js`, the subgrid cards, the month row's fade, the
stacked email facts and the icon revision all held, and axe found nothing on four pages. Its
findings, ruled:

- **3654a — taking the address hint clears the error (medium).** After a failed POST, the
  hint «Did you mean …?» shows at once (Ruling 616), and taking it set the field's value in
  code, which fires no `input` event. So the error message, `aria-invalid` and the
  error's id in `aria-describedby` stayed beside a corrected address: exactly the case 3604
  is for. The hint's click handler now sends a bubbling `input` event after it sets the
  value. A Chromium test posts `anna@gmail..com`, takes the hint, and finds the message
  gone and the field valid, on a session page and on «My sign-ups».
- **3654b — the chosen card's outline hugs the card (low).** With the subgrid of 3602 a
  picture card's `<li>` spans both rows, so the month overview's `:target` outline (and a
  tap on a day) drew a box with up to 290 px of empty page under the card. On picture cards
  the outline goes on the card itself (same colour, width and offset); the list's rows
  keep theirs. `cards.css` may grow to 3800 bytes for it. The editor preview's pick
  outline on the cards follows only if `pick.css` can do it in a few bytes; otherwise it
  stays as it is (the preview's outline marks «the cards» as a whole).
- **3654c — the test helper counts exactly.** `before_round_81` requires `errors.js` once
  on each of the six session pages and nowhere else, instead of «at most once».
- **3654d — the people message on the manage page (accepted).** It is a non-field notice
  and stays until the next save, as 3650j decided.
- **3654e — one more Sie sentence.** «Bitte eine Zahl von 0 bis %(max)s eingeben.» becomes
  «Bitte geben Sie eine Zahl von 0 bis %(max)s ein.», like the other messages (the German is
  the main session's).
- **3654f — Django's own email message (accepted).** The catalogue's German for «Enter a
  valid email address.» now reaches every email field, the admin's too. That is better.
  The form's explicit message stays: it documents the choice.
- **3654g — `nobreak` edge cases (accepted).** «Nr. 3», a dash after a non-letter and the
  figure dash or minus sign are not bound. Each is rare and harmless.

What the fixes decided (Rulings 3654h–3654k):

- **3654h — the hint's event.** The click handler sends the `input` event right after it sets
  the value, before the focus and `clear()`. address.js's own `input` listener then clears the
  hint line (the taken address has no hint of its own), which `clear()` does again: harmless.
  address.js is 8563 bytes (8416); test_mail_hint and test_failed_signup pin it below 9000 and
  nothing pins its bytes or hash, so no pin changed. The Chromium test takes the hint at 390 px.
- **3654i — the outline on the card.** cards.css gets
  `ul.session-cards > li:target { outline: 0; }` (the `ul` outweighs month.css's equal
  selector, which loads after cards.css) and `.session-cards > :target > a` with month.css's
  `3px solid var(--accent-edge)` and offset 3px; the card's own radius rounds it. month.css
  is unchanged (3192 of its 3200). cards.css is 3798 bytes, its cap 3800 in test_small_things
  (now `test_cards_css_may_grow_to_3800_bytes`) and test_picture_cards; to fit, the print
  comment loses «laid out». At 1280 beside a series card the outlined item was 611 px tall
  round a 380 px card; the outline is now the card's. On a chosen card the target outline
  outweighs the focus ring, as on the date chips (dates.css).
- **3654j — pick.css stays.** The pick box is a fixed element that pick.js sizes from the
  `[data-pick]` item's rectangle; pick.css only draws it, so no rule there can move it onto
  the card. It stays round the item: «the cards» as a whole.
- **3654k — the exact count.** `before_round_81` takes `session_page` from its three callers
  (test_card_style one session page, test_motion four, test_dates_on_one_card one), requires
  errors.js once on those six and none on the twelve home pages and previews, and no
  `errors.js` left after it. No hash changed.
