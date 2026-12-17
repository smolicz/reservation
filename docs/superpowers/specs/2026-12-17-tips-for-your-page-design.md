# Round 78: tips for your page (a look check)

The club designs its own page: colours, fonts, a cover, a logo, pictures, a welcome. The
editor already keeps every colour readable, but it says nothing when a choice looks less
good than it could: a cover picture too small for a laptop, a logo that blurs, picture cards
without pictures. Website builders publish such advice in their help pages (picture sizes
at twice the shown size, SVG logos that stay sharp); here the editor says it where the
organiser is, about their own page. Nothing blocks saving; a tip disappears when its cause
does.

## 1. Where the tips are (Ruling 3301)

At the top of the Appearance editor, under the title and above the sections, a box
«Tips for your page» lists the tips that apply to the saved look and the coming sessions,
each one sentence long with a link to the place to change it (the editor section, or the
sessions list). No box when there is no tip. Server-rendered, no script; computed by a new
`theming/look_check.py` (`look_check(appearance, today) -> list[Tip]`). The box speaks of
the saved look; a line under its heading says so («About the saved look.»). Light and dark,
phone and laptop; it does not push the preview out of view on a laptop (round 70).

## 2. The tips (Rulings 3302–3308), in this order

- **3302 — no way to write to the club.** No contact address: «Families cannot write to
  the club: there is no contact address. With one, every email says “Questions? Just reply
  to this email.”» → «Contact address».
- **3303 — a soft cover.** The cover picture is narrower than 1200 pixels (a picture is kept
  at up to 1600): «The cover picture is %(width)s pixels wide, so it looks soft on a
  laptop. One at least 1600 pixels wide stays sharp.» → «Cover picture».
- **3304 — a soft logo.** A logo that is not an SVG and is less than 80 pixels high (it
  shows 40 pixels high in the headers; sharp screens use twice as many pixels): «The logo
  is %(height)s pixels high, so it looks soft on sharp screens. Use one at least 80 pixels
  high, or an SVG.» → «Logo».
- **3305 — cards without pictures.** Picture cards, and some coming sessions on the page
  have no picture: «%(count)s of the %(total)s coming sessions have no picture, so their
  cards show a coloured panel. Add pictures, or choose the list.» (plural forms) →
  «Sessions» (the sessions list) and «Layout».
- **3306 — a second colour that hides.** A second colour so close to the club colour that
  it hardly shows: «The second colour is close to the club colour, so it hardly shows. Pick
  one that stands apart, or leave it empty.» → «Second colour». The builder check proposes
  the measure (the palette module's own tools) and calibrates it on the ready-made
  two-colour styles: none of them may trigger it.
- **3307 — a long welcome.** A welcome text longer than 400 characters: «The welcome text
  is %(count)s characters long; on a phone the sessions start further down. Two or three
  sentences read best.» → «Welcome text».
- **3308 — a notice that ended.** A notice whose last day has passed: «The notice ended on
  %(date)s and is no longer shown.» → «Notice».

## 3. What it does not do (Ruling 3309)

No score, no badge in the menu, nothing to dismiss, no tips about taste (fonts, colours that
pass the contrast rules, patterns). The tips are about the saved state, not the fields being
edited (the previews show those). Example sessions count as sessions only until they are
removed, like every list.

## 4. Builder check (Rulings 3321–3333)

A read-only builder check walked the code. Its corrections stand: the logo upload takes
PNG, JPEG and WebP only (no SVG, so 3304 drops «or an SVG»); the logo shows 40 px high
beside the name and 56 px with the logo alone; the link labels are the editor's own field
labels; 3308 already has a note under «Show until» (its msgid is reused); a portrait cover
can never be 1600 wide and the «beside» cover is small, so 3303 skips both; there is no
«published» flag (on the page = not over and not called off; example sessions count); the
check takes `now`; the two-column editor depends on the form's width, and the box in the
fields column cannot push the previews; only three ready-made styles have a second colour.

- **3321 — the box.** In theming/templates/admin/theming/appearance/change_form.html,
  block `field_sets`, inside `.appearance-fields`, right after the plan notice and before
  `#appearance-presets`: `<section class="appearance-tips" id="appearance-tips"
  aria-labelledby="appearance-tips-heading">` with `<h2 id="appearance-tips-heading">Tips
  for your page</h2>`, `<p>About the saved look.</p>` and a `<ul>` of tips, each the
  sentence then its links (`<a href="#id_…">label</a>`). Editors only (`look_tips = []`
  without change permission). Links go to field ids (sections never collapse and have no
  stable ids; the browser's own jump is enough; no script).
- **3322 — CSS.** In the editor's first `<style>`, before `#appearance_form{container:…}`
  (nothing inside the container block, which is pinned):
  `.appearance-tips{margin:0 0 1.5rem;padding:.5rem .75rem;border-inline-start:3px solid var(--primary);background:var(--darkened-bg);color:var(--body-fg)}.appearance-tips h2{margin:0 0 .25rem;font-size:1rem}.appearance-tips p{margin:0 0 .25rem;font-size:.8125rem;color:var(--body-quiet-color)}.appearance-tips ul{margin:0;padding-inline-start:1.25rem}.appearance-tips a{text-decoration:underline}`.
  appearance-admin.js is not touched.
- **3323 — the module.** New `theming/look_check.py`: `Tip(key, text, links)` (frozen
  dataclass; `text` a str in the active language; `links` a tuple of (label, href)) and
  `look_check(appearance, now) -> list[Tip]` in the order 3302…3308. admin.py's
  `render_change_form` sets `context["look_tips"]` from a fresh row read without its
  pictures (`Appearance.objects.defer(<blob fields>).get(pk=1)`), not the form's object,
  so after a failed save the tips still speak of the saved look. One query, two with
  picture cards. No picture or logo bytes are read on the editor page (test_cover_admin's
  `selected_blobs` stays empty).
- **3324 — labels.** From the fields' own verbose names (translated already): «Email for
  questions» #id_contact_email, «Cover picture» #id_cover_upload, «Logo» #id_logo_upload,
  «Layout of the home page» #id_layout, «Second colour (optional)» #id_second_colour,
  «Welcome text» #id_welcome_text, «Show until» #id_notice_until; the sessions list's
  label is the Session model's verbose_name_plural, capitalised, shown only to a user who
  may view sessions.
- **3325 (3302).** `not (appearance.contact_email or "").strip()`. Text: «Families cannot
  write to the club: there is no contact address. With one, every email says “Questions?
  Just reply to this email.”» (the quoted words are the existing msgid's).
- **3326 (3303).** `cover_width and cover_style_of(appearance) != "beside" and
  cover_width < 1200 and cover_width >= cover_height`. Text: «The cover picture is
  %(width)s pixels wide, so it looks soft on a laptop. A landscape picture at least 1600
  pixels wide stays sharp.»
- **3327 (3304).** A stored `Appearance.logo_height` (PositiveIntegerField, default 0, not
  editable), set when a logo is saved and 0 when removed, backfilled by a RunPython in a
  migration numbered after round 77's `0030_logo_dark_plate`; `theming/logo.py`
  `logo_size(data) -> (w, h) | None` reads the header only (EXIF orientation 5–8 swaps),
  shared with the upload's validation. Tip when the type is PNG/JPEG/WebP and `0 <
  logo_height < need`, need 112 with the logo alone, else 80: «The logo is %(height)s
  pixels high, so it looks soft on sharp screens. Use one at least %(need)s pixels high.»
- **3328 (3305).** Picture cards only; one aggregate over
  `Session.objects.filter(ends_at__gte=now, cancelled_at__isnull=True)`:
  `total=Count("pk"), bare=Count("pk", filter=Q(picture__isnull=True))`. Tip when `bare
  >= 1 and bare * 2 >= total` (at least half; the layout's help says «best when most
  sessions have a picture»). ngettext: «%(count)s coming session has no picture, so its
  card shows a coloured panel. Add a picture, or choose the list.» / «%(count)s of the
  %(total)s coming sessions have no picture, so their cards show a coloured panel. Add
  pictures, or choose the list.» Links: the sessions list and «Layout of the home page».
- **3329 (3306).** `theming/palette.py` gains `colour_distance(a, b)`: Euclidean distance
  in OKLab (the editor's script works in the same space). Measured on the raw saved values
  (`second_colour_of`; blank or invalid second colour: no tip). Tip when `< 0.03`. The
  three ready-made two-colour styles measure 0.300–0.329; #2a6f4e/#2e7553 measures 0.019;
  #1f6f5c/#287a66 measures 0.036 (no tip). Text: «The second colour is close to the club
  colour, so it hardly shows. Pick one that stands apart, or leave it empty.»
- **3330 (3307).** `len(text.replace("\r\n", "\n").strip()) > 400`. Text: «The welcome
  text is %(count)s characters long; on a phone the sessions start further down. Two or
  three sentences read best.»
- **3331 (3308).** Collapsed notice text non-empty, `until < timezone.localdate(now)`
  (the last day is inclusive, as `notice_of`); the text is the existing msgid «This notice
  ended on %(day)s and is no longer shown.» with `date_format(until)`; the field's own note
  stays. Link: «Show until».
- **3332 (3309).** No conflict: Ruling 321 (no judging of taste) holds; the tips repeat no
  help text (Ruling 449); first steps cover other things. A fresh install shows one tip
  (3302).
- **3333 — German** (main session): «Tipps für Ihre Seite», «Zum gespeicherten
  Erscheinungsbild.», and each tip.

## 5. What was built (Rulings 3350a–3350p)

**Files.** `theming/look_check.py` (new: `Tip`, `look_check`), `theming/palette.py`
(`colour_distance`), `theming/logo.py` (`logo_size`), `theming/models.py` (`logo_height`),
`theming/migrations/0031_logo_height.py`, `theming/forms.py` (the upload's check reads
`logo_size`; the height set and cleared beside `logo_type` and `logo_dark_plate`),
`theming/admin.py` (`look_tips`; the previews' copy carries the height),
`theming/templates/admin/theming/appearance/change_form.html` (the box and its CSS),
`README.md` (one bullet), `docs/test-tour.md` (step 2.22). Tests:
`tests/test_tips_for_your_page.py` (new, 145), `tests/test_german_round78.py` (new, 12, of
which 10 wait for the German), and one line in each of twelve editor tests (3350m). site.css,
every script and the locale are unchanged. Eight new msgids (3350p).

- **3350a — the contact tip quotes the email's own line.** The msgid is «Families cannot
  write to the club: there is no contact address. With one, every email says “%(line)s”»,
  `line` being `gettext("Questions? Just reply to this email.")`: the tip and the email can
  never say different things, in either language. The line's own full stop ends the sentence.
- **3350b — the sessions link is the caller's to allow.** `look_check(appearance, now, *,
  sessions_link=True)`; the editor passes view or change permission on sessions («change
  includes view», as the organiser area does). Without it the cards' tip links the layout alone.
- **3350c — one source for the labels.** `AppearanceForm.base_fields[name].label` for every
  field (the model fields' capitalised verbose names and the two upload fields' own labels),
  read in the active language; the sessions list's label is
  `capfirst(Session._meta.verbose_name_plural)`. The href is `#id_<name>`, the admin's id.
- **3350d — the links after the sentence.** Each item is the sentence, « → », then its links,
  two apart by « · »; both marks are `aria-hidden`, so a screen reader hears the sentence and
  then each link by its name. No class of its own: the spec's five rules style the box.
- **3350e — a jump shows the label.** On a phone the label sits 30–32 px above its field and
  the row starts 45–47 px above it, so the browser's jump to `#id_…` hid the label.
  `.appearance-fields .form-row [id^="id_"]{scroll-margin-top:3rem}`, one line before the
  tips' rules (still before the pinned container): every link now lands with the field 48 px
  from the top and its label in view, at 1440, 1024 and 390. Still CSS only; pick.js scrolls
  rows, not fields, and is unaffected.
- **3350f — the header's EXIF.** `logo_size` reads `info["exif"]` as Pillow finds it while
  opening (a JPEG's APP1, a WebP's EXIF chunk, a PNG's eXIf before its pixels); a PNG's eXIf
  after its pixels is not read. An EXIF block that cannot be read leaves the size as stored; a
  header Pillow cannot read (or a decompression bomb) gives None. The upload's 4096 check uses
  it, so it opens only PNG, JPEG and WebP (the bytes were sniffed as one of them already) and
  refuses what it refused before; a header it cannot read is still not its to judge. Its
  swap changes nothing there: the check is the same both ways.
- **3350g — the height at save.** `form.save` reads the header a second time rather than
  change `clean_logo_upload`'s (bytes, type), which other code unpacks. A logo whose header
  cannot be read (the old tests' ten-byte «PNG») is kept with height 0: no tip.
- **3350h — the previews' copy carries it**, beside `logo_dark_plate` (as the round's brief
  asks: wherever the plate is set, so is the height). Nothing there reads it yet.
- **3350i — OKLab in Python.** The editor script's matrices; `_luminance` and `_oklab` share
  one `_linear`. Both colours are normalised (any spelling); anything else is a ValueError,
  which the check avoids: a stored club colour that is not one gives no tip, and the second
  colour is read through `second_colour_of`. Measured: Harbour 0.3005, Meadow 0.3074, Alpine
  0.3288; #2a6f4e/#2e7553 0.0194 (tip); #1f6f5c/#287a66 0.0358 (none); black/white 1.000. The
  same colour twice is a tip (distance 0).
- **3350j — the cover's rule reads the page's own.** `cover_style_of`: an unknown style is
  the band, and «beside» without a welcome card is the band too, so it gets the tip. A square
  cover counts as landscape (`width >= height`).
- **3350k — the welcome is counted after trimming and folding CRLF**, as a browser counts the
  box (401 typed with a line break is 400: no tip). Numbers are plain digits, as in «4096 ×
  4096».
- **3350l — the notice** is read as `notice_of` reads it (its words collapsed; the last day
  inclusive in the club's time zone, `timezone.localdate(now)`: 00:30 in Zurich on the 17th
  ends a notice of the 16th). The note under «Show until» stays, so an ended notice is said in
  both places, as the spec has it.
- **3350m — other rounds' tests.** Twelve editor tests read the ready-made styles «up to the
  first `</section>`»; the box is a section before them, so they now search from the styles'
  own start (`test_appearance_admin`, `test_earlier_looks` (two), `test_header_edge`,
  `test_heading_font`, `test_logo_alone`, `test_look_thumb`, `test_own_styles`,
  `test_picture_cards`, `test_second_colour`, `test_text_size`, `test_two_colour_styles`, and
  the order in `test_look_mix`). Nothing they check changed.
- **3350n — cost.** The editor page reads one more row (`defer(*BLOB_FIELDS)`, no picture or
  logo bytes: `selected_blobs` stays empty with a logo and a cover), and with picture cards one
  aggregate over the sessions on the page (a LEFT JOIN that counts pictures, never reads them).
  `look_check` itself: no query with the list.
- **3350o — what the browser showed** (Chromium, the r15 database migrated, light and dark
  admin, once with its one tip and once with all seven). 1440 with the menu open: the editor is
  the grid; the box tops the fields column (x 339, 572 wide) and the previews' column starts at
  the same height (y 262) beside it, as without a box. 1024 with the menu open: the form is
  narrower than 54rem, so one column, the previews below as before; the box first. 390: one
  column, the box 360 wide, no sideways scrolling. Every link lands on its field with its label
  in view; «Sessions» opens the sessions list. axe: no violation on the page or in the box in
  any of the twelve runs. Saving a contact address and a second colour that stands apart took
  their two tips away; a failed save kept all seven. With the demo on a fresh install: one tip
  (the demo cover is 1600 × 600, its sessions have pictures, the layout is the list).
- **3350p — the German** (main session): «Tipps für Ihre Seite», «Zum gespeicherten
  Erscheinungsbild.», and the six tips proposed in the round's report and pinned by
  `tests/test_german_round78.py` (xfail until written). The cards' pair was checked with
  `msgfmt --check-format` in a scratch file: the singular may leave out `%(total)s`. The links
  and the ended notice reuse translated msgids («E-Mail für Fragen», «Titelbild», «Logo»,
  «Anlässe», «Darstellung der Startseite», «Zweite Farbe (optional)», «Begrüssungstext»,
  «Anzeigen bis»); those tests pass now.

## Merged with rounds 75 and 77 (Ruling 3351a)

- **3351a.** The previews' «chosen logo» and «Remove logo» set the logo's height to 0 beside
  its type and plate: the chosen file's height is not known until it is saved, and a removed
  logo has none. The editor form no longer imports Pillow itself: round 78's `logo_size()`
  reads the header where round 77's check did.

## After the code review (Rulings 3352a–3352g)

- **3352a — a broken orientation never stops an upload.** A JPEG whose EXIF block ends inside
  its TIFF header made `logo_size()` raise `struct.error`: the upload answered with a server
  error (it was accepted before this round) and migration 0031 stopped. `struct.error` joins
  the errors a logo's reading absorbs; the size stays as stored. The same fixes the older
  crash of a PNG or WebP with a cut-short `eXIf` chunk when the pictures are drawn.
- **3352b — the cards tip counts cards.** Three or more dates of a kind share one card on the
  home page (Rulings 1901–1914), so counting sessions told a weekly group of ten bare dates as
  ten coloured panels and missed three bare one-offs beside a pictured series. The tip counts
  the cards as the home page draws them (the same gathering of rows, not a copy of it), and
  says cards: «%(count)s card on the home page has no picture, so it shows a coloured panel.»
  / «%(count)s of the %(total)s cards on the home page have no picture, so they show a
  coloured panel.», each followed by the same advice. At least half of the cards, as before.
- **3352c — the logo's largest place decides.** The welcome card shows the logo up to 72px
  high, the email 48px, the header 40px (56px alone). On a sharp screen (two pixels per point)
  the logo needs 144 pixels when the welcome card shows it (Ruling 2905's `welcome_logo` with
  the card shown), else 112 with the logo alone in the header, else 96 (the emails). The tip's
  sentence is unchanged; its number follows.
- **3352d — the midnight test with the server's clock.** The ended-notice test passes UTC
  times (23:30 UTC on the last day gives the tip; 22:30 does not), so a check by the server's
  date instead of the club's would fail it.
- **3352e — picked fields land a little lower.** The scroll margin also reaches the fields the
  preview's pointing (Ruling 2500-series `pick.js`) scrolls to the centre: they land 24px below
  it, with more of their label in view. Kept; 3350e's sentence that pick.js is unaffected was
  wrong.
- **3352f — the tips' links, measured.** The test that a tip's link lands with the field's label
  in view measures it in the browser instead of reading the CSS.
- **3352g — left as they are.** «1 pixels» (a one-pixel logo is no real case) and «3 of the 3
  cards» (it reads plainly). The unused import goes.
- **3352h — a broken EXIF block when the logo is drawn.** `open_logo` absorbs the
  `struct.error` as it did the KeyError and TypeError of a broken EXIF block: a PNG or WebP
  whose EXIF ends inside its TIFF header is not drawn, so the icons show the letter and the
  plate is not needed, as for any logo that cannot be drawn. A JPEG's EXIF is read by Pillow
  itself while opening, which sets the error aside, so that logo is drawn as stored. Its
  upload and both migrations (0030's plate, 0031's height) pass it, the height as stored.
  `logo.py` now imports `struct`; round 77's test that the module needs no app code allows it.
- **3352i — the cards as the home page draws them.** `signups.views.home_cards(rows, now)` is
  the home page's own step from its list to its cards: the spotlight takes its row (the list's
  first only, Ruling 457), then the dates of a kind are gathered (Rulings 1902, 1904). The
  home page and the tip both call it on `upcoming_sessions(now)` (the tip without a category
  chosen), so they cannot count differently. A card is bare when its own session, the first
  date of a kind, has no picture (`pic_at`, which the card's template reads): a kind whose
  first date is bare is a coloured panel whatever its later dates have. The spotlight is not
  counted: it is not one of the list's cards and its panel shows with the list too, so the
  tip's advice would not take it away. Cost: the editor with picture cards reads the home
  page's list, two queries (its sessions, their categories) where the aggregate was one,
  whatever the number of sessions (pinned against the list layout: two more). The singular
  says «%(count)s card on the home page has no picture, so it shows a coloured panel. Add a
  picture, or choose the list.»; the plural «%(count)s of the %(total)s cards on the home
  page have no picture, so they show a coloured panel. Add pictures, or choose the list.».
  The old pair goes; the German tests of the new pair wait for the main session.
- **3352j — the welcome card as the page decides it.** `look_check` builds the theme of the
  saved look with `theme_from` (the page's own builder, without today's plan, as the box speaks
  of the saved look) and reads `show_welcome_card` and `welcome_logo` from it: 144 when both,
  else 112 with `logo_alone`, else 96. No query; only with a logo of a type the upload takes. A
  test renders the home page for each case and finds the logo in its welcome card exactly
  where the tip asks for 144. The constants are `LOGO_WELCOME_NEED`, `LOGO_ALONE_NEED` and
  `LOGO_NEED` (144, 112, 96).
- **3352k — how the links are measured.** With every cause saved (seven tips), Chromium opens
  the editor at 1440, 1024 and 390 px wide (900 high, the desktop's scrollbars shown: round
  76's `site` and `in_chromium`, no server), and follows each of the box's seven links to a
  field from the top of the page with a click, waiting until the page stops scrolling. Each
  time the field's own label (`label[for=…]`, whose text starts with the link's) is wholly in
  the viewport and nothing covers it. Without the scroll margin the test fails already at
  1440 (the cover's label 1.7 px above the top). Skipped where node's Playwright or its
  Chromium is missing; nothing reads the CSS for it any more.
