# Round 88: headings with character

Date: 2026-12-17. Rulings 4301–4310; builder check 4321–4352 (§3); main session 4360–4366;
built 4370a… (§4); the review's 4371a–4371e and the fixer's 4372a–4372f (§5).

## 1. Why

A club can choose a font for its headings (round 28), but every heading still has the same
size and weight: `h1` at 1.6–2.1rem, weight 750. Large, confident headings are one of the
clearest trends in current web design, and today's theme builders treat the headings' size
and style as a choice of their own, separate from the font (Telerik's ThemeBuilder added
typography settings of this kind in 2025). A football club wants loud capitals. A music school
wants a calm, large title. Today both get the same heading.

## 2. Rulings

- **4301 — the choice.** A new look setting «Headings» («Überschriften») with three values:
  - **Standard** (as today, byte for byte);
  - **Large**: the page title about a third larger, heavier, set a little tighter, with
    the section headings one step larger;
  - **Capitals**: page title and section headings in capitals with open letter-spacing,
    a little smaller so that long German words still fit.
- **4302 — part of the look.** It belongs to the look like the heading font: in `LOOK`,
  look codes (the builder says whether a new slot needs a new prefix, as round 84 did),
  saved styles, earlier looks, plans, «Compare», the style thumbnails (if they can show
  it at 64 px; otherwise not) and «Try a new look» (only if its byte cap allows; otherwise
  it keeps the form's value).
- **4303 — where.** Every member page's `h1` and `h2`, the club's name in the header when
  it is text, the welcome headline of round 71, and the session titles on cards and rows.
  Emails, the poster and the programme follow it where they use the heading font.
  The organisers' pages do not.
- **4304 — no clipping.** At 320 px, the longest German session title in the example data
  and a 60-character club name wrap without overflow in all three values. `hyphens:auto`
  stays.
- **4305 — capitals and screen readers.** Capitals come from `text-transform: uppercase`,
  never from capitalised text. The text stays as typed, so screen readers do not spell it
  out.
- **4306 — Larger text.** With «Larger text» (round 30) the sizes scale as today.
- **4307 — the CSS.** `site.css` is not touched (it is SHA-pinned). The rules live in
  the theme's CSS or in a small sheet loaded only when the value is not Standard.
- **4308 — the editor.** The setting sits next to «Font for headings» in the editor. The
  preview redraws when it changes.
- **4309 — the look sheet.** Round 86's sheet shows the heading style in its fonts section.
- **4310 — tests.** Standard pages are unchanged (hash pins); the CSS for Large and Capitals;
  the look code round trip; a saved style carries it; in Chromium at 320 and 1280 px, no
  overflow; the computed `text-transform`; German.

## 3. Builder check (Rulings 4321–4352) and what the main session decided

The read-only builder check binds over §2 where they differ. In short:

- **Which headings (4321–4326).** Large changes h1, h2 (not «Other dates»' small label),
  the row and confirmation titles, the spotlight title, and the welcome headline's weight
  and tracking. Capitals changes the same plus the club's name in text, and the welcome
  headline only when it is not a long first line. Emails, the poster, the programme, the
  share picture, link cards, icons, the organisers' pages and the 500 page do not follow
  (the draft's 4303 is struck).
- **The sheet (4327–4333).** A new `signups/static/signups/headings.css` (cap 1300 bytes,
  1155 as measured), all inside `@media screen`, keyed on `data-headings` on `<html>`.
  It is linked after buttons.css and only when the style is not Standard, so Standard pages
  are byte for byte. Weights are 800, within every font's range. Headings keep
  `hyphens:manual` (Ruling 3605; the draft's «hyphens:auto stays» is struck). «ß» shows as
  «SS» in capitals. Capitals come from `text-transform`. Screen readers hear words, and the
  tests claim only what they can measure (4333).
- **Larger text (4334, 4335).** Everything scales by 1.125 as today. The heading font
  stays in charge.
- **The look (4336–4347).** `heading_style` is the 16th and last value of `LOOK`; look
  codes become `look4/` (older codes read as Standard, `look5/` is refused); `StoredLook`
  gains the column; migration `0035_heading_style`; ready-made styles keep theirs
  (`_NOT_IN_A_STYLE`). Earlier-look labels: «Standard headings», «Large headings»,
  «Headings in capitals». The editor puts it after «Font for headings».
  `appearance-admin.js` gains the name (17575 of 17600 after round 87). «Try a new look»
  keeps the form's value. The thumbnails and the look check are unchanged. Round 86's
  sheet names the style and gives its sizes.
- **German (4348, 4349), tests (4350–4352).** As written below; Standard's bytes are
  held by the old-lines method of round 84, not by new hash pins.

Main-session rulings:

- **Ruling 4360 — §3 binds.** Every correction in §3.7 is accepted.
- **Ruling 4361 — the source in §1.** It comes from the session's web research (Telerik's
  blog on ThemeBuilder's typography), not from the repository. It stays as one clause.
- **Ruling 4362 — the name in the editor script.** `heading_style`, as 4343 says. If
  round 87 lands with fewer than 25 bytes to spare under 17600, the name is `headings`
  everywhere (field, form, `LOOK`, script) rather than raising the cap again.
- **Ruling 4363 — a link in capitals.** The confirmation pages' `.title` is a link. In
  capitals it keeps its underline and focus ring. No rule changes them.
- **Ruling 4364 — order.** Built after round 87. The migration number is rechecked then.
- **Ruling 4365 — the German is the main session's.** The implementer writes the English
  with `# Translators:` comments and `tests/test_german_round88.py` marked xfail («German
  written by the main session»). It never runs makemessages or compilemessages.
- **Ruling 4366 — screenshots.** Large and Capitals at 320, 390 and 1280 px, light and dark,
  with Nunito and Literata, home and session page, at deviceScaleFactor 2.

The builder check's full text follows.


Read-only check of `r88-spec-draft.md` against `wt/r84-t1` (round 84), `wt/merge84` (round 84 on
round 83, what round 88 will sit on) and `wt/integ` (rounds 79–83 and the specs of 85–87).
Nothing in any worktree was touched. Scratch (all in `bc88/`): `headings.css` (the draft sheet,
1,155 bytes), `m1.js` (word widths per font), `m2.js`/`m2.json` (the 320 px word-break table),
`m3.js` + `s_*.png` (composite pages, three styles, two fonts, 320/390/1280),
`m4.js` (uppercase, ß and the accessibility tree), `m5.js` (long club name in the header).
Chromium measured the four real font files (Nunito, Literata, Figtree, Atkinson) and the
sandbox's `system-ui` (not a real phone font: only the four files are trustworthy).
Line numbers: `wt/merge84` unless said otherwise (round 84 only moved theming files; site.css and
the signups templates are identical to `wt/integ`).

Short answer: the draft is buildable. Four things in it are wrong (4304 «hyphens:auto stays»,
4305's screen-reader sentence, 4303's «emails, poster and programme follow», 4310's «hash pins»),
one is missing (`look4/`), and the byte budget works only if «Try a new look» keeps the form's
value and the preview name is `heading_style`.

### 1. What headings exist today, and which follow (Rulings 4321–4326)

**4321 – The inventory (file:line, current values).** All sizes are rem, so «Larger text»
(`LARGER_TEXT = "html{font-size:112.5%}"`, theming/theme.py:65) scales them.

| Heading | Where | Today |
|---|---|---|
| `h1` | site.css:58 | `clamp(1.6rem,5vw,2.1rem)`, weight 750, ls -.01em, lh 1.2 (:57), margin `.75rem 0 1rem` |
| `h2` | site.css:59 | 1.25rem, 700, lh 1.2, margin `2rem 0 .75rem` (`.card h2{margin-top:0}` :118) |
| font of all | site.css:60 | `h1,h2,.brand span,.session-text strong,.title{font-family:var(--heading-font,var(--font))}` |
| club name | site.css:84-87 `.brand` | 1.125rem, 700, lh 1.25; the `<span>` exists only without «logo alone» (base.html) |
| session row title | site.css:270 `.session-text strong` | 1.125rem, lh 1.3, weight from `strong` |
| `.title` | site.css:308 | 1.125rem, 700, lh 1.3; used on `<p class="title">` in confirm_result.html:13,26, manage.html:12, signup_sent.html:8 (a session link, not a heading) |
| welcome headline | welcome.css:4-5, 9-12 | `p.welcome-lead` (home.html:11, a `<p>`, not a heading): `clamp(1.4rem,1rem+1.8vw,2rem)`, 700, ls -.01em; `.long` (first line over 90 chars, theme.py:258) `clamp(1.15rem,1rem+.6vw,1.35rem)`; beside the cover from 48rem it is sized in `cqi` (:9-10) |
| spotlight title | spotlight.css:17-19 | `a.spotlight-title`, 1.5rem, 700, lh 1.25 (+ `h2` «Not to be missed» uses the h2 rule) |
| month heading on the home list | home.html:21 `h2.month` | the h2 rule |
| month overview caption | month.css:11 | heading font, 700, inherits size |
| «Other dates» | dates.css:5 `h2.dates-label` | `.875rem`, 600, muted, `font-family:inherit`: a label wearing an `h2` |
| error summary, notice | `h3` (session_detail.html:47, site.css:242) | 1rem |
| `h2.vh` (month overview) | _month_overview.html:10 | visually hidden |
| titles' line rules | lines.css:3 | `h1,h2,h3,.session-text strong,.spotlight-title,.title{hyphens:manual;text-wrap:balance}` |
| date tile / weekday | site.css:127 `.date-tile .wd` | already `text-transform:uppercase`, 0.75rem: not a heading |
| poster / programme | poster.html:52-66,103; programme.html:55-91 | own mm/rem sizes, weight 800, `--heading-font`; built from `css_for_mode(text=False)` |
| emails | signups/messages.py:81, email/base.html:18, _facts.html:3, my_signups_body.html:7 | inline `font-size:18px;font-weight:700`, `heading_font_stack` |
| share picture, link card, icon | share_picture.py:672, link_card.py:118,339, icons.py:59 | PIL drawing with `stem_for(theme.heading_font)` |
| look sheet (round 86, not built) | its own `<style>` | «size steps» table, spec 4126 |

site.css is 20,190 bytes, sha256 `11c36723a4a09893b771d7966b5ca8e92143ddca29d98fb892905089ce077633`
(pinned: test_cover_style.py:566, test_month_overview.py:762, test_status_chips.py:60). Never edited.

**4322 – What «Large» changes.** `h1`, `h2` (not `.dates-label`), session titles on rows and
confirmation pages (`.session-text strong`, `.title`), the spotlight title, and only the weight and
tracking of the welcome headline. **What it does not:** the club name in the header (the band's
height and the logo's 40 px are set around 1.125rem), the date tile and every date, the month
grid's caption, `h3`s, the footer, emails, poster, programme, share pictures, link cards, icons.

**4323 – What «Capitals» changes.** The same list as Large, plus the club name (`.brand span`),
and the welcome headline only when it is not `.long` (a sentence of the club's own, over 90
characters, is not a title; capitals on it cost readability). Not: the month caption, dates, the
date tile, `.dates-label`, `h3`s, anything outside the members' pages.

**4324 – The welcome headline stays out of the size change.** Its size is tuned by round 71's
container query (`cqi`, welcome.css:9-10); overriding it would need three more rules for no gain.
Large gives it weight 800 and ls -.02em; Capitals gives it uppercase, weight 800, ls .04em, size
untouched. This is the draft's 4303 narrowed: the draft counted it among the titles that grow.

**4325 – Outputs that do not follow (replaces draft 4303's second sentence).** Emails (inline
18 px styles, clients treat `text-transform` unreliably, and round 84's 3902 left them alone for
the same reason), the poster and the programme (laid out in mm to fit one sheet, already weight
800, built without the look's `text` part), share pictures, link cards and icons (drawn in
Python from font files), the organisers' pages, the 500 page (links only site.css). The README
says so in one line. The draft's «where they use the heading font» does not hold: they all use it.

**4326 – Print is as today.** The sheet is `@media screen`, like buttons.css. Printed pages do not
show Large or Capitals. Forced colours, dark mode and reduced motion change nothing.

### 2. The CSS (Rulings 4327–4333)

**4327 – Where it lives: a new sheet `signups/static/signups/headings.css`, cap 1,300 bytes.**
Not the theme CSS. Reason (measured in the markup): `base.html` writes `<style>{{ theme_css }}</style>`
before the link to site.css, so a rule of equal specificity in the theme CSS (`h1{…}`) loses to
site.css; it would need `!important` or `:root h1`. A sheet linked after the page's `scripts`
block wins by specificity alone, and nothing reaches `css_for_mode(text=False)` (poster,
programme). Standard has no attribute and no link, so Standard pages stay byte for byte.
- `base.html` line 3: `<html …>` gets `data-headings="large|capitals"` only when not standard,
  after `data-buttons` (`data-motion`, `data-buttons`, `data-headings`).
- `base.html` line 23 (the `scripts` line): after round 84's buttons link and before
  `{% block motion %}`:
  `{% if theme.heading_style and theme.heading_style != "standard" %}<link rel="stylesheet" href="{% static 'signups/headings.css' %}">{% endif %}`.
  tint.css stays last of the `scripts` block (Ruling 1804). The editor's previews, 404,
  csrf_failure and look_ended (all extend base.html) get it.

**4328 – The sheet, exact (1,155 bytes as measured; the builder may format it, not change values).**

```css
@media screen{
html[data-headings=large] h1{font-size:clamp(1.75rem,8vw,2.8rem);font-weight:800;letter-spacing:-.02em;line-height:1.1}
html[data-headings=large] h2:not(.dates-label){font-size:1.5rem;font-weight:800;line-height:1.15}
html[data-headings=large] :is(.session-text strong,.title){font-size:1.25rem;font-weight:800}
html[data-headings=large] .spotlight-title{font-size:clamp(1.5rem,6.5vw,1.75rem);font-weight:800}
html[data-headings=large] .welcome-lead{font-weight:800;letter-spacing:-.02em}
html[data-headings=capitals] :is(h1,h2:not(.dates-label),.brand span,.session-text strong,.title,.spotlight-title,.welcome-lead:not(.long)){font-weight:800;letter-spacing:.04em;text-transform:uppercase}
html[data-headings=capitals] h1{font-size:clamp(1.25rem,5vw,1.75rem)}
html[data-headings=capitals] h2:not(.dates-label){font-size:1.0625rem;letter-spacing:.06em}
html[data-headings=capitals] :is(.session-text strong,.title){font-size:1rem;letter-spacing:.03em}
html[data-headings=capitals] .spotlight-title{font-size:clamp(1.125rem,4.5vw,1.5rem);letter-spacing:.03em}
html[data-headings=capitals] .brand span{font-size:1rem;letter-spacing:.06em}
}
```
Computed at 1280 px (Nunito): Large h1 44.8/800/lh 49.3, h2 24, row title 20, spotlight 28;
Capitals h1 28 uppercase ls 1.12, h2 17, row 16, spotlight 24, club name 16. Standard: h1 33.6/750,
h2 20, row 18, spotlight 24. «A third larger» is true from 560 px up (2.8/2.1 = 1.33); on a phone
Large h1 is 28–31 px against 25.6 (+10–22 %), deliberately: see 4329.

**4329 – Why those sizes (measured, 320 px viewport, the four font files, `m2.json`).** The
criterion: a word of up to 15 letters (Kinderflohmarkt, Spielplatztreff) never breaks mid-word at
320 px at normal text size, in any of the five fonts, in any of the three styles; longer words
(Generalversammlung, Nachmittagsbetreuung, Familiengottesdienst) may break, as they already do
in Standard (Literata Standard breaks Nachmittagsbetreuung in the h1 at 25.6 px). Widths of the
words in em at weight 800 (`m1.json`): 15-letter lowercase 7.7–9.2, capitals 9.6–11.3; 18-letter
10.0–11.5 / 12.3–13.6. Main column at 320 is 288 px, a card's text 246–248 px.
- Large h1 cannot be a full third larger at 320 px: 2.1rem (33.6 px) would break 15-letter words
  in Literata (9.2 em × 33.6 = 309 > 288). `clamp(1.75rem,8vw,2.8rem)` keeps them whole.
- Large h2 1.5rem and row title 1.25rem keep 15-letter words whole; the spotlight title stays
  1.5rem on phones (`6.5vw` reaches 1.75rem only at 431 px): a fixed 1.75rem would be 9.2 em × 28 = 258 px
  for Kinderflohmarkt in Literata (computed, not run) against a card text of 246 px.
- Capitals h1 1.25rem at 320: Generalversammlung in capitals at 20 px with ls .04em is 14.3 em =
  285 px, it just fits; 15-letter words 11.9 em = 238 px.
- Result (`m2.js`, rerun after the last value changes; 5 fonts x 3 styles x normal/Larger text =
  30 runs, 5 test words each in h1, card h2, row title, spotlight title): no 15-letter word
  breaks at normal text size in any font or style; `scrollWidth == 320` in all 30 runs. With
  «Larger text» only Literata breaks a 15-letter word: the spotlight's Kinderflohmarkt (Standard
  does too) and, in Large, the h2. Words of 18-20 letters break more often than in Standard, which
  is what a bigger heading costs (counts of the 15 long-word cells that broke, per font, Std text:
  Standard 1-4, Large 3-9, Capitals 1-8; Literata is the worst, Figtree the best). They break
  mid-word without a hyphen, as Ruling 3605 allows; nothing overflows.
- A 100-character club name and a 38-letter single word in the header, Capitals, 320 px, with a
  40 px logo: `scrollWidth` 320, the name wraps (`m5.js`). No extra rule on `.brand span`.

**4330 – Weights.** 800 everywhere. The variable files cover it: Nunito 200–1000, Literata
200–900, Figtree 300–900, Atkinson Hyperlegible Next 200–**800** (theme.py:30-33), so 800 is
Atkinson's maximum; nothing above 800 is used. Standard has no file (`system-ui`): Chromium
synthesises bold only when no face of weight 600 or more exists, and every system face has
Bold (Segoe UI 700; SF has 800; Roboto 800 resolves to its 900 Black, a heavier look, accepted).
No `font-synthesis` rule. Weight 750 of today's h1 becomes 800 in both new styles.

**4331 – Letter-spacing and line-height.** Large: h1 -.02em, lh 1.1 (today -.01em, 1.2); h2 lh
1.15; the rest unchanged. Capitals: h1/club name ≥ .04em, h2 .06em, titles in rows/cards .03em
(the smaller the type, the more the tracking, but never above .06em: wider words break more).
`text-wrap:balance` and `hyphens:manual` from lines.css stay. Trailing tracking shifts a
centred capitals h1 by under 1.5 px: ignored.

**4332 – German in capitals.** `text-transform:uppercase` in Chromium turns «ß» into «SS»
(measured: «Straße» -> «STRASSE», `m4.js`), also inside links; `lang` does not matter for
German. The app writes Swiss «ss» in its own words (no msgid has «ß»), but a club may type «ß»
in a title: it shows as «SS» in capitals, and as typed in Standard and Large. No
`font-variant-caps` (Nunito, Figtree, Literata and Atkinson ship no small-cap features; the
browser would synthesise them). **The draft's 4304 «`hyphens:auto` stays» is wrong:** headings
have been `hyphens:manual` since Ruling 3605 (lines.css:3); `hyphens:auto` is only body text
(site.css:36). Keep manual: an overlong word breaks without a hyphen (`overflow-wrap:break-word`,
site.css:36), as today. Soft hyphens a club types still work.

**4333 – Rewording of draft 4305 (capitals and screen readers).** The text in the page is
untouched (copy, search, `<title>`, alt texts and the document's text stay as typed). But the
draft's reason «so screen readers do not spell it out» is not what happens: Chromium's
accessibility tree carries the transformed text («KINDERFLOHMARKT IN DER SCHULSTRASSE»,
`m4.js`, CDP `getFullAXTree`); screen readers read all-caps words as words, not letter by
letter. Say that and test only what is true: the DOM text is as typed, the computed
`text-transform` is `uppercase`, `innerText` is uppercase.

### 3. «Larger text» and «First line as a headline» (Rulings 4334–4335)

**4334 – Larger text.** All sizes are rem, so everything scales by 1.125 as today (draft 4306
holds). The `vw` terms do not scale, the `rem` ends do. At 320 px with Larger text a 15-letter
word in Large's h2 (24 → 27 px) or Capitals' spotlight title can break in Literata; Standard with
Larger text already breaks the spotlight's Kinderflohmarkt there. Accepted, parity not better.
Test: `html` computed `font-size` 18 px, h1 `fontSize` = 1.125 × the 16 px value at 1280 px in both
styles; no sideways scroll at 320.

**4335 – The heading font and the first line.** The sheet never sets a `font-family`: round 28's
`--heading-font` (site.css:60, welcome.css:4, spotlight.css:18, month.css:11) stays in charge, so
Large/Capitals combine with every heading font (Classic capitals, Rounded large, Standard). The
first line as a headline: 4324.

### 4. The look machinery, following round 84 (Rulings 4336–4347)

**4336 – Name, choices, position.** Field `heading_style`; `Appearance.HeadingStyle`
TextChoices STANDARD="standard", LARGE="large", CAPITALS="capitals" (max_length 10), default
standard. It is the sixteenth and last of `LOOK` (models.py:22-23: after `"buttons"`; update the
comment at :20-21), `Meta.fields` (forms.py:183) after `"buttons"`, before `"month_overview"`.
Stored value is the shown value (no effective-value rule; `theme_from` only maps an unknown value
to "standard", as `card_style`). Name chosen for the JS budget (4343).

**4337 – Theme.** `Theme.heading_style: str = "standard"` (beside theme.py:225-228),
`heading_style=` in the `theme_from` return, known value or "standard" (as :571 for `card_style`).
No CSS in `Theme.css`, `page_css` or `css_for_mode`; no change to `_shape`. `preview_theme` is
generic over `LOOK`.

**4338 – Look code: yes, `look4/`, sixteen values** (as 3926 for look3: a sixteenth value under
`look3/` is not told from a wrong count, and old sites must refuse it rather than drop a
setting). look_code.py: `PREFIX = "look4/"`;
`OLD_PREFIXES = {"look3/": ("standard",), "look2/": ("filled", "standard"), "look1/": ("straight", "filled", "standard")}`;
count message «a look code has sixteen values, or fewer after look1/, look2/ and look3/»;
`look5/` refused; docstring and the «fifteen» comments updated (look_code.py:3,7,16,62-66, models
comment, README:470-480). `look-code.js` (3,825 bytes now, cap 3,900): `/^look([1234])$/`,
`if (v < 4) parts.push("standard"); // Ruling 43xx`, `make` writes `"look4/"`: +≈54 bytes =
**≈3,879, the cap 3,900 stays**; if the builder's comment pushes it over, drop the comment, not
the cap. Preview links in the signed token: an old `look3/`, `look2/`, `look1/` still opens (Standard).

**4339 – Stored looks.** `StoredLook` (models.py:464-469 area, abstract: `EarlierLook`,
`SavedStyle`, `PlannedLook`) gets `heading_style = CharField(max_length=10, default=Appearance.HeadingStyle.STANDARD)`,
comment «Ruling 43xx: those kept before round 88 have standard headings». `normalise_look`,
`StoredLook.save`, plans.py, history.py, admin.py `_look_of/_stored_look/_look_changed` are
generic over `LOOK`. `organiser.py:75` (`look_done`) is generic: choosing Large counts as having
chosen a look, like the cards. Nothing to add.

**4340 – Migration `theming/migrations/0035_heading_style.py`** (rounds 85 and 87 give
0033_header_second and 0034_session_tint; recheck the number when building; 86 has none).
Dependency `("theming","0034_session_tint")`. Four `AddField`: `appearance.heading_style`
(choices, `default="standard"`, help_text, label, max_length=10) and
`earlierlook`/`plannedlook`/`savedstyle.heading_style` (`default="standard", max_length=10`), as
0032.

**4341 – Ready-made styles do not change (answers «do any change? no»).** Pressing a ready-made
style leaves the headings as they are: `_NOT_IN_A_STYLE` (admin.py:135-ish, today
`("card_style","buttons","motion","pattern","edge","layout","text_size","dark_mode")`, pinned
test_text_size.py:402) gets `"heading_style"`; the ready-made buttons carry no `data-heading_style`.
Presets (presets.py) are untouched. Their thumbnails show nothing of it.

**4342 – Editor.** `admin.py`: `_CHOICES["heading_style"] = Appearance.HeadingStyle.values` (what
makes the iframes show it; the previews are `theme_from` + base.html); `_DIFFERENCES` gets
`"heading_style"` **between `"background"` and `"corners"`** (Letters come before Shapes in the
form; the key order is pinned, test_header_edge.py:679), earlier-look labels
(`pgettext_lazy("earlier look", …)`): «Standard headings», «Large headings», «Headings in
capitals» (not «Headings: …», which is the font's family, admin.py:~140). Fieldset: `(_("Letters"), {"fields": ["font", "heading_font", "heading_style", "text_size"]})`
(admin.py:~570; the draft's «next to Font for headings»; pinned test_editor_sections.py:24,161,
test_heading_font.py:679, test_text_size.py:301). `change_form.html` `:145`/`:155` area: the
saved-style and earlier-look buttons get `data-heading_style="{{ style.heading_style }}"` /
`{{ look.heading_style }}` only (the `data-` count 15 → 16: test_look_thumb.py:525,
test_own_styles.py:516). Compare, pick.js (clicking a heading in the preview still opens «Font
for headings»), context.py, views.py, history.py: nothing.

**4343 – appearance-admin.js (the preview's `looks`).** Round 84 leaves 17,544 of 17,550; round
87 adds `"session_tint"` (+16) and raises the cap to 17,600 → 17,560. Round 88 adds
`"heading_style"` after `"heading_font"` (`, "heading_style"` = +16) and changes the comment
at :93 «none of the other eight» → «nine» (−1): **17,575 of 17,600, 25 bytes left; no cap
change.** If round 87 lands on another length, the rule is ≤ 17,600 and the shorter name
`"headings"` (+12) is the fallback (field and column then `headings`). This is the only JS the
preview needs (`previewUrl()` sends every name in `looks`; the change listeners and the saved
-style/earlier-look buttons loop over the same array). Re-pin length and sha256 where they are
pinned (test_card_style.py:793, test_motion.py:644, test_own_styles.py:564,
test_header_edge.py:741, test_button_style.py:884, test_editor_sections.py:214 `SCRIPT_SHA256`)
and the literal `const looks = […]` line asserted in test_appearance_admin.py:520,
test_card_style.py:781, test_cover_style.py:667, test_cover_tint.py:787,
test_dark_mode_editor.py:114, test_header_edge.py:738, test_heading_font.py:746,
test_logo_alone.py:454, test_month_overview.py:199, test_motion.py:635, test_picture_cards.py:179,
test_second_colour.py:653, test_text_size.py:293, test_two_colour_styles.py:241 (grep
`const looks`).

**4344 – «Try a new look» keeps the form's value; look-mix.js is not touched.** `GROUPS` lists
only what the shuffle draws; `heading_style` is in no group, so `names`, `draw` and `put` never
see it and the look keeps Large or Capitals through any shuffle. Reasons: capitals on a club's
own long titles is a decision about its content, not a taste to roll for; the file is at
**8,241 of 8,250** in `wt/merge84` (test_look_mix.py:382; round 85 adds ≈82 and raises its own
cap) so a draw costs ≈75 bytes (`GROUPS.letters` +16, one `half("heading_style","standard")`
line) and a cap raise; and the 1,200-draw digest stays untouched without the frozen-options
trick of 3950i. The draft allowed «if its byte cap allows»: it does not, decide «keeps the value»
and add one test that a shuffle in the group «Letters» leaves `heading_style` as it was.

**4345 – Thumbnails: no.** The 64 × 44 picture's «Aa» card cannot show capitals or size, and
look-thumb.css is at **3,790 of 3,800** (test_look_thumb.py:572; test_button_style.py:1012), 10
bytes spare, not raisable (Ruling 2527/3950f). thumbs.py and look-thumb.css untouched; the
earlier-look button's text label (4342) names the setting.

**4346 – Look check: no tip** (Ruling 321; capitals are taste, and 4329 guarantees no
overflow). plans.py, «Compare», history: generic.

**4347 – Look sheet (round 86, built before this).** Round 86's «size steps the pages use»
(its spec 4126: h1 34 px, h2 20 px, computed from named constants, one test greps site.css for
`clamp(1.6rem, 5vw, 2.1rem)`) is only true for Standard. Round 88 must: add a line «Headings:
Standard / Large / Capitals» («Überschriften: Standard / Gross / Grossbuchstaben») to the fonts
section from the saved look; make the steps table read the constants of the chosen style (Large:
page title 45 px, 28 px on phones, subheading 24 px, weight 800; Capitals: 28 px, 20 px on
phones, in capitals, subheading 17 px, weight 800; each ×1.125 with «Larger text»); add a test
that greps `headings.css` for those clamp values, as round 86 greps site.css. The builder reads
`theming/look_sheet.py` after round 86 lands; nothing here can name its lines.

### 5. German (Rulings 4348–4349)

**4348 – msgids.** Formal Sie where addressed, Swiss «ss», no «ß» (po has none).
- Field label `_("Headings")` -> **«Überschriften»**. Reuse: round 86 adds the same msgid
  «Headings» with the same German for the sheet; same word, one entry. There is no «Überschriften»
  msgid today (grep: «Überschriften» appears only in «Schrift für Überschriften», l.1769-1770,
  «Überschriften: …» l.2670-2690 earlier-look labels, «Erste Zeile als Überschrift» l.3165). The
  field's neighbour is «Schrift für Überschriften» (the font); the pair reads «Schrift für
  Überschriften» / «Überschriften».
- Help `_("How page titles and session names look on the families' pages.")` ->
  **«Wie Seitentitel und Namen der Anlässe auf den Seiten der Familien aussehen.»** (third person
  as the cards, po l.3271; «Anlässe» is the app's word for sessions, l.1802-1803).
- Choices: «Standard» reuse (msgid `Standard`, po l.3117, «Standard»); **«Large» -> «Gross»**,
  **«Capitals» -> «Grossbuchstaben»** (new msgids, each with a `# Translators:` comment: «a style
  for the headings: larger and heavier» / «a style for the headings: capital letters»). «Large» is not
  the existing «Larger» (po l.3235, «Grösser», the text size).
- Earlier-look labels, context `earlier look`: «Standard headings» **«Normale Überschriften»**
  (as «Normale Schriftgrösse», po l.2650), «Large headings» **«Grosse Überschriften»**,
  «Headings in capitals» **«Überschriften in Grossbuchstaben»**.
- Look sheet line (4347): «Headings» **«Überschriften»**, same entry as the label.
- `tests/test_german_round88.py` pins them (as test_german_round84.py), full stop included.

**4349 – README and tour.** README item **Headings** after **Buttons** (what it does, that
emails/poster/programme/pictures keep the usual headings, the look code `look4/`);
`docs/test-tour.md` one step (set Capitals, open a session with a long title on a phone width).

### 6. Tests and pins (Rulings 4350–4352)

**4350 – «Standard pages byte for byte» is not a hash pin.** The draft's «hash pins» are the wrong
tool: the suite proves it by rendering the families' pages, a 404, the previews and the ended
preview with the previous round's `base.html` lines swapped back (`old_base()`,
test_button_style.py:~480-500: `OLD_HTML`, `OLD_HEAD`) and comparing; the two swapped lines are
`<html lang=…>` and `{% block scripts %}` (base.html:3,23). Round 88 changes both lines again,
so test_button_style.py's `OLD_HTML/OLD_HEAD`, `test_the_old_lines_are_still_round_83s…` (:~512)
and every exact `<html lang="en" data-motion="fade" data-buttons=…>` assertion move; the new
`tests/test_heading_style.py` keeps the same method with the buttons round's lines as «old». Real
pins: `site.css` sha256 and size (above), `appearance-admin.js` and `look-code.js`, `headings.css`
size.

**4351 – New `tests/test_heading_style.py`.** Field + three choices + pinned help; migration
default and no missing migration; `theme_from` unknown -> standard; `look4/` written, `look3/`,
`look2/`, `look1/` read as Standard, `look5/` and wrong counts refused; Standard: no
`data-headings`, no `headings.css`, `Theme.css`/`page_css`/`css_for_mode` unchanged for every
look; Large/Capitals: attribute after `data-buttons`, the link once, after buttons.css and
before motion.css, on home, session, privacy, my sign-ups, 404; `headings.css`: size ≤ 1,300,
everything in `@media screen`, no `!important`, no `font-family`, none of the excluded selectors
(`.dates-label` only in `:not`, no `.month-grid`, `.date-tile`, `h3`); `css_for_mode(text=False)`
and the poster/programme/email HTML carry nothing (no `data-headings`, no `text-transform` from
the sheet); ready-made buttons have no `data-heading_style`, saved style and earlier look do;
saved style / earlier look / plan / look-sheet round trips; `_DIFFERENCES` order and labels;
the shuffle keeps the value; German. **Chromium** (`needs_chromium` as test_button_style.py:1088;
the page is served, the real font files load): at 320 and 1280 px, in both new styles, in
Standard/Larger text and the four fonts, `scrollWidth == innerWidth`; computed `textTransform`
`uppercase` on h1, h2, row title, spotlight title and club name (Capitals) and `none` on
`.dates-label`, h3, the date tile's weekday (still `uppercase` by its own rule), month caption;
`innerText` uppercase and `textContent` as typed; «Straße» in a title shows «STRASSE»; the
sizes of 4328 at 1280 (and 320); a 15-letter title does not break at 320 (Std text); a
100-character club name and a 200-character title wrap without scroll; Larger text:
html 18 px and h1 = 1.125 × 16 px value; welcome headline `.long` not uppercase, short one
uppercase; Large welcome headline weight 800; hover/forced colours untouched.

**4352 – Re-pins (grep the repository, these are what `merge84` has).**
- 15-key look dicts that need `"heading_style": "standard"`: test_appearance_admin.py:43,
  test_card_style.py:21, test_earlier_looks.py:23, test_header_edge.py:28, test_heading_font.py:21,
  test_look_code.py:10 and :21 (OTHER: `"heading_style": "capitals"`), test_look_mix.py:26,
  test_look_thumb.py:16, test_motion.py:24, test_own_styles.py:32, test_pattern_band.py:31,
  test_picture_cards.py:53, test_soft_glow.py:914, test_text_size.py:19, test_button_style.py:26
  (its default dict) and the `LOOK3` codes there.
- `Meta.fields` tuples spelled out ending `"edge","buttons"`: test_card_style.py:107,
  test_heading_font.py:164, test_logo_plate.py:335, test_motion.py:119, test_pattern_band.py:96,
  test_picture_cards.py:98, test_second_colour.py:353, test_text_size.py:91.
- `len(LOOK) == 15` -> 16: test_button_style.py:65 (`LOOK[-1] == "buttons"` becomes
  `LOOK[-2]`), test_cover_tint.py:198, test_moment_of_joy.py:65, test_welcome_headline.py:61,
  test_header_edge.py:49 (`LOOK[13] == "edge"` stays).
- `look3/` codes -> `look4/` with a final `/standard`: test_look_code.py (21 places, its
  `fifteen values` and error-message tests, l.159, 271-ish), test_button_style.py (9; its
  «look2 with fifteen» and the message at :271), test_header_edge.py (7), test_look_on_a_phone.py
  (5; cap test `…_3900_bytes` stays, the refused prefix becomes `look5/`), test_cover_style.py,
  test_cover_tint.py, test_month_overview.py, test_soft_glow.py, test_welcome_headline.py
  (2 each), test_paper.py, test_previews_follow_the_form.py (1 each). `look2/` codes pasted in
  tests still read.
- Orders and constants: test_editor_sections.py:24,161 (`LETTERS`), test_heading_font.py:679,
  test_text_size.py:301 (`["font","heading_font","text_size","corners"]` becomes
  `…"heading_font","heading_style","text_size"…`), test_text_size.py:402 (`_NOT_IN_A_STYLE`),
  test_header_edge.py:679 (`list(_DIFFERENCES)`), test_motion.py:598,604 untouched.
- `data-` count 15 -> 16: test_look_thumb.py:525, test_own_styles.py:516.
- Caps: look-code.js stays 3,900 (test_look_code.py:597, test_look_on_a_phone.py:861,
  test_button_style.py:294); appearance-admin.js 4343; look-mix.js and look-thumb.css untouched.
- test_look_for_a_season.py:102 and test_own_styles.py:167 (`round_51`, `round_32` name lists)
  keep working but check they exclude `heading_style` if they build «what the old round knew».

### 7. What is wrong, risky or missing in the draft; order of work

**Wrong (fix before building):**
1. 4304 «`hyphens:auto` stays»: headings are `hyphens:manual` (lines.css:3, Ruling 3605).
2. 4305: the accessibility tree carries the capitals (4333). The DOM text stays as typed; the
   other half of the sentence is not true.
3. 4303 «Emails, the poster and the programme follow it where they use the heading font»: they all
   use it; none of them should (4325).
4. 4310 «hash pins» (4350).
5. 4302 «the builder says whether a new slot needs a new prefix»: yes, `look4/` (4338); and it
   forgot the migration number, the stored-look columns and the `_NOT_IN_A_STYLE` rule: pressing a
   ready-made style leaves the headings alone (4341).
6. 4303 «Every member page's h1 and h2»: not `h2.dates-label`, not the month caption, not `h3`;
   and «the club's name in the header when it is text» is Capitals only (4322, 4323).
7. 1 «Telerik's ThemeBuilder and the site builders»: nothing in the repository or here supports the
   claim; the sentence is rhetoric. Keep it generic or leave it out.

**Risky:**
- The welcome headline is a `<p>` the club writes (up to a whole line, tuned by `cqi`): capitals
  on a `.long` one is unreadable (4323, 4324).
- 4308 «the preview redraws when it changes» costs 16 bytes of a file with 40 left after round 87
  (4343): the name decides it. Do not let the name grow.
- Both new styles need `clamp()` minima that are no larger than today's at 320 px (4329); anyone
  tempted to give Large its «third larger» on a phone breaks 15-letter German words.
- `.title` is a `<p>` link on confirmation pages: its capitals are a link in capitals, focus
  outline and underline are unaffected.
- Round 84's `OLD_HTML/OLD_HEAD` test is a trap: it fails the moment base.html changes (4350).
- A club whose Larger-text members see Capitals: spotlight and 15-letter words can break (4334).

**Missing:** the look sheet's size table (4347); stored-look columns and migration (4339-4340);
README/tour (4349); Standard-weight synthesis statement (4330); print and dark (4326); the
shuffle decision (4344); the 100-character club name test (4329).

**Order of work (as round 84).**
1. Model, `LOOK` (16), form, migration 0035, look code (Python and `look-code.js`), StoredLook
   columns, every test dict and code of 4352 — together, one commit: a 16th value breaks every
   look code at import (3950a).
2. `Theme.heading_style`, `theme_from`, base.html attribute and link, `headings.css`, the
   `OLD_HTML/OLD_HEAD` tests, the Standard byte-for-byte test.
3. Chromium tests at 320/1280/Larger text with the real fonts; fix values only inside 4328's
   bounds, and record what moved.
4. Editor: `_CHOICES`, `_DIFFERENCES`, `_NOT_IN_A_STYLE`, fieldset, change_form data attributes,
   appearance-admin.js (+ the re-pins of 4343).
5. Round 86's look sheet line and table (4347).
6. German, `test_german_round88.py`, README, `docs/test-tour.md`.
7. Full suite; the builder's own list of what moved (Rulings 4350a…).

Untouched on purpose: look-mix.js, look-thumb.css, thumbs.py, look_check.py, plans.py, history.py,
compare.js, pick.js, context.py, views.py, presets.py, site.css, every email, the poster, the
programme, share pictures, link cards, icons.

## 4. What the builder decided (Rulings 4370a–4370l)

- **4370a — the name stays `heading_style`.** `, "heading_style"` is 17 bytes, not 16 as 4343
  counted; with «eight» → «nine» (−1) appearance-admin.js is **17,576 of 17,600**, 24 bytes left.
  Round 87 left 40 bytes, more than 4362's 25, so the fallback `headings` does not apply and the
  cap stays. The file's length and sha256 are re-pinned where pinned (test_button_style,
  test_card_style, test_editor_sections, test_header_edge, test_motion, test_own_styles,
  test_session_picture_colours), and every literal `const looks = […]` line.
- **4370b — order of building.** `Theme.heading_style` and `theme_from`, the Letters fieldset and
  the change form's `data-heading_style` came with task 1: the sixteen-value tests of saved
  styles and earlier looks need them. Task 4 added the rest of the editor.
- **4370c — `:where()` in the shared capitals rule.** In Chromium, 4328's `:is(h1, h2…,
  .welcome-lead:not(.long))` took the weight of its heaviest argument (0,3,1) and beat the rules
  after it, so section headings, session names and the club's name all got .04em. With `:where()`
  the shared rule weighs only `html[data-headings=capitals]`, and each later rule keeps its own
  tracking (h2 and the club's name .06em, titles .03em) as 4328 means. headings.css is **1,269 of
  1,300 bytes** with its one-line comment; the cap is pinned in test_heading_style.py.
- **4370d — the home list's month headings follow `h2`.** site.css's `.month` (1.05rem, muted)
  loses to `html[data-headings=…] h2:not(.dates-label)`, so in Large they are 24 px at 800 and in
  Capitals 17 px in capitals at .06em; their muted colour stays. 4322–4323 except only
  `.dates-label`, so this is their reading. Standard keeps 16.8 px. The Chromium test measures
  them on their own.
- **4370e — what Chromium checks.** Three styles × the four fonts × both text sizes at 320 and
  1280 px, on the home page (a 100-character club name in text, a welcome headline, the spotlight,
  the month overview, a logo), a session page with «Other dates» and «More sessions», and the
  confirmation page of «Fest in der Schulstraße»; a 200-character title is in the list. No page
  scrolls sideways; sizes, weights and tracking are 4328's; capitals only where 4322–4323 say;
  «Kinderflohmarkt» stays on one line wherever it shows (three times or more). Large leaves the
  club's name at its usual 700, as 4322 says.
- **4370f — the earlier looks.** `heading_style` stands first in `_NOT_IN_A_STYLE`, as in
  `_DIFFERENCES` (the tuple is only asked «in or not»; labels follow `_DIFFERENCES`). Each of the
  three labels has a `# Translators:` comment.
- **4370g — the sheet's words.** The size steps start with «Headings: Standard / Large /
  Capitals» (the label's msgid «Headings», the choices' own msgids). Large and Capitals say «extra
  bold» for weight 800, beside round 86's «bold» for 750–700, so there are four new msgids:
  «%(size)s px, extra bold (%(phone)s px on phones)», «%(size)s px, extra bold», and both with «,
  in capitals». test_german_round88.py proposes «extrafett» and «in Grossbuchstaben» for them,
  after round 86's «fett» and «auf Handys»; the spec gave no German for these. The sheet names the
  style; it does not wear it (an organisers' page, 4325).
- **4370h — the A4 worst case has capitals.** Ruling 4144's `WORST` gains
  `heading_style="capitals"`, the longest size steps. In print at A4 width it measures 239 mm in
  English and 259 mm in German (with the new msgids still English) of 267 mm, the same as with
  Standard: the page grows by nothing.
- **4370i — «Try a new look» is left as it was.** test_look_mix.py's `CURRENT` keeps fifteen
  values: adding the 16th changes the 1,200 draws' digests although look-mix.js never reads it.
  The test of 4344 puts the select on the page itself (Large or Capitals), presses five times with
  the letters free and then Back: the fonts change, the headings and their events never do. That
  test and «the editor's previews open with the style» passed before task 4; they guard what
  4344 and `LOOK` already gave.
- **4370j — the poster and the programme.** They write their own `text-transform: uppercase`, so
  the test does not look for the word: it renders them with Standard, Large and Capitals and
  compares the bytes.
- **4370k — round 84's old-lines test.** test_button_style.py's test that base.html's two lines
  are still round 83's but for round 84 now also takes out round 88's attribute and link
  (`ATTRIBUTE`, `LINK` from test_heading_style.py), as round 88's own test takes out round 84's.
- **4370l — the field's place.** In the model and the form's `Meta.fields` it follows `buttons`
  (as it ends `LOOK` and the look code); the editor shows it in Letters after «Font for
  headings», which the fieldset decides.
- **4370m – Merged with round 86's review (main session).** Round 86's review (Ruling 4151a)
  landed first: the body's text is 17 px, and with Larger the larger sizes are the main line and
  the standard sizes the note («With the text size “Standard”: …»). `font_sizes` keeps both: the
  chosen heading style's steps, at the club's own text size, with the standard ones under
  `standard`. tests/test_heading_style.py expects 17 px text and that note.

## 5. Code review (Rulings 4371a–4371e)

The review rendered 3,135 pages (3 styles × 5 fonts × both text sizes × list and cards, light,
dark and always dark, 320/390/1280 px): no sideways scroll, no heading out of its box, Standard
pages byte for byte, look codes, saved looks, plans, the sheet after the merge (4370m), axe and
the German all sound. One claim of §3 is not true on a phone.

- **4371a – Row titles fit a real 320 px phone (Medium).** The suite's Chromium shows 15 px
  scrollbars, so its «320» is a 305 px layout where the row text wraps under the date tile and
  has 231 px; on a phone (no classic scrollbar) the text beside the tile has 166 px (164 with
  bold cards). There «Waldnachmittag» (in the example data) breaks in Capitals with Nunito,
  Literata and the system font and in Large with Literata; «Kinderflohmarkt» breaks in Capitals
  in four fonts. 4329's «no 15-letter word breaks at 320» and 4370e are not true. Fix:
  1. The phone-width checks use a true layout width: viewport widths are set with the
     scrollbars hidden (`::-webkit-scrollbar{display:none}` in the test page or Chromium's
     `--hide-scrollbars`), and 320 means 320.
  2. The test pages gain list rows titled «Waldnachmittag», «Kinderflohmarkt» and
     «Weihnachtsmarkt», also in «More sessions» on a session page.
  3. Below `22.5rem` the list rows' and «More sessions»' titles step down: Large to the largest
     size, not below `1.125rem`, and Capitals to the largest size and letter-spacing, not below
     `.875rem` and `.02em`, at which those three words stay whole in all five fonts with soft
     and bold cards at a true 320 px, Standard and Larger text. If a font cannot meet it at the
     floor, that font and word are named in a Ruling 4372a… and the test lists the exception.
  4. `headings.css` may grow to 1,500 bytes (this ruling's number by the cap's test).
  4329 and 4370e are read with «at a true 320 px layout» from now on.
- **4371b – The README says what the pages do (Low).** In «Headings»: a welcome's first line
  over 90 characters keeps its usual look **in Capitals** (in Large it turns extra bold, 4324);
  the sentence that screen readers read words because the text stays as typed goes (4333 struck
  that reasoning: the accessibility tree reads the capitals); the error page that keeps the usual
  headings is **the server-error page** (the 404 follows the style).
- **4371c – «on phones» is the smallest size (Low, wording).** The sheet's «28 px on phones»
  for Large is the size from 320 to 350 px; the title grows to 34 px at 430 px. Kept: a range
  would need new words in four msgids for a detail a designer reads off the page anyway. Read
  4347's «on phones» as «on the narrowest phones».
- **4371d – The German test reads the catalogue (Low).** `test_no_sharp_s` in
  tests/test_german_round88.py checks the ten new translations as the catalogue has them (through
  `gettext` under `de`), not the test file's own text.
- **4371e – Unchanged.** Standard pages, look codes, saved looks, plans, «Try a new look», the
  sheet's sizes after 4370m, emails, poster, programme, share picture, link cards and the
  server-error page stay as built.

### What the fixer decided (Rulings 4372a–4372f)

- **4372a – The rows stop at the floors, and Literata is the exception.** No size above the
  floors keeps the three words whole in all five fonts, so both styles stop there: below
  22.5rem the rows' titles are **1.125rem** (18 px, still 800) in Large and **.875rem at .02em**
  (14 px) in Capitals. Literata cannot meet it even at the floor; the test lists it
  (`BREAKS` in tests/test_heading_style.py). Measured at a true 320 px, usual text size, the
  word's width on one line against the 166 px beside the date tile (164 with bold cards):

  | font | Large: Waldnachmittag / Kinderflohmarkt / Weihnachtsmarkt | Capitals: the same |
  |---|---|---|
  | Nunito | 141.8 / 141.9 / 151.0 | 143.4 / 145.6 / 152.8 |
  | Literata | 158.5 / **165.6** / **172.3** | 153.1 / 161.7 / **166.2** |
  | Figtree | 138.8 / 138.8 / 149.2 | 137.8 / 142.5 / 148.8 |
  | Atkinson Hyperlegible Next | 141.2 / 142.6 / 151.0 | 137.0 / 143.5 / 147.4 |
  | system font (the suite's: Inter) | 146.3 / 147.8 / 159.4 | 143.8 / 147.3 / 155.6 |

  So in Literata «Weihnachtsmarkt» breaks in both styles with soft and bold cards, and
  «Kinderflohmarkt» in Large with bold cards only (165.6 of 164). Standard itself breaks
  «Weihnachtsmarkt» in Literata with bold cards (166.0 of 164). With «Larger text» the row's
  text no longer fits beside the tile at 320 px and wraps under it (237 px, 235 with bold
  cards): every word is whole, the widest Literata's Large «Weihnachtsmarkt» at 193.9 px.
  Had Literata been left out, the four other fonts would have allowed 1.15625rem in Large
  (Inter's «Weihnachtsmarkt» 163.9 of 164) and .90625rem at .03em in Capitals; 4371a asks
  for all five, so the floors it is.
- **4372b – How 320 means 320.** tests/test_heading_style.py adds
  `::-webkit-scrollbar{display:none}` to the page before it measures at a phone's width (up
  to 430 px, `PHONES`) and checks `clientWidth` is the width asked; at 1280 px the desktop's
  scrollbar stays, as tidy's `VISIT` gives it. `VISIT` and its other users are not touched.
  The test pages gain «Waldnachmittag», «Weihnachtsmarkt» and a second «Kinderflohmarkt» at
  another place (a kind of its own, so «More sessions» of the first one's page shows it): the
  three words are on the home page and in «More sessions». The four-font test checks the
  rows' sizes at 320 (18 / 14 px; the confirmation's title keeps 20 / 16) and the words; a new
  test runs Large and Capitals in the five fonts × soft and bold cards × both text sizes.
- **4372c – The step-down's selector and place.** `@media (max-width:22.49rem)` (as
  cards.css's `36.99rem` and signup-bar.css's `47.99rem`), nested in the sheet's `@media screen` and last, so
  `html[data-headings=…] .session-text strong` wins over the `:is(.session-text strong,.title)`
  rules by order at the same weight. It names `.session-text strong`, as the rest of the sheet
  does, so below 360 px the picture cards' names step down with the rows (their text is
  246 px wide and did not need it): leaving them out costs 38–46 bytes the cap does not have.
  The confirmation pages' `.title` does not step down. headings.css is **1,487 of 1,500
  bytes**; its first-line comment drops the word «Ruling» to make room for «(4371a)».
- **4372d – Left for the main session: «Larger text» from 360 to about 400 px.** At 22.5rem
  and up the rows keep 1.25rem / 1rem, and with «Larger text» (22.5 / 18 px) the row's text
  sits beside the tile again, 185–215 px wide. Measured at a true width: at 360 px Large
  breaks «Weihnachtsmarkt» in every font but Figtree with soft cards (Literata all three
  words), Capitals breaks «Weihnachtsmarkt» in all five (Literata, Inter and Nunito with bold
  cards all three words); at 375 px Literata in both styles and Inter in Capitals; at 390 px
  Literata with bold cards; at 412 px nothing. At 359 px, under the step, Literata breaks
  there too, as Standard does. 4371a asks only for a true 320 px; a rule for «Larger text»
  has no hook in the sheet (the text size is the theme's `html{font-size:112.5%}`, no
  attribute) and no bytes left.
- **4372e – README and German.** The README's «Headings» says capitals only change the look
  (the text stays as typed, «ß» as «SS»), that the rows step down on phones under 360 px,
  that a long welcome line keeps its look in Capitals and turns extra bold in Large, and that
  the server-error page keeps the usual headings while the not-found page follows.
  `test_no_sharp_s` asks `gettext`/`pgettext` under `de` for the ten new msgids: each is
  translated, all differ, none has «ß» (a «Groß» put into the loaded catalogue fails it; the
  old test passed).
- **4372f – The other «320 px» checks.** Four other Chromium tests visit 320 px through tidy's
  `VISIT`, so they lay out at 305 px: test_organisers_pages_tidy's
  `test_a_wide_logo_keeps_its_shape_on_a_phone` (an organisers' page, desktop scrollbars on
  purpose, Ruling 3152a), test_small_things' `test_on_a_phone_the_next_month_fades_…[320]`,
  test_the_session_page's `test_the_other_dates_take_one_row_…[en, de]` (also 360 and 390) and
  `test_the_club_name_stays_put_on_every_families_page`. Rerun with the scrollbars hidden all
  six cases pass, so their claims hold at a true 320 px too. They are left as they are.

### The main session on 4372d (Ruling 4373a)

- **4373a – Larger text steps down too, from the theme's own CSS.** 4372d found that with Larger
  text the rows sit beside the date tile again from 360 to about 430 px, where «Weihnachtsmarkt»
  breaks in Capitals in every font. Those are the most common phone widths, and Larger text is
  chosen for readers who need it, so this is not left. headings.css has no bytes and cannot tell
  Larger text apart, but the theme's CSS can: `Theme._text` (theming/theme.py) appends, only
  when the text size is Larger and the heading style is Large or Capitals, the same row
  step-down as headings.css's (4372a's floor sizes, the same selectors) inside
  `@media (max-width:Nrem)`, with N the smallest width (in steps of .5rem, at most 27rem) at which
  the three words stay whole in every font but 4372a's Literata exceptions at a true layout width
  (4372b) from 320 to 430 px, soft and bold cards. Standard headings and Standard text are byte
  for byte as before (no new CSS); the pinned theme CSS for Larger text with Standard headings
  does not change. The test of 4372a gains Larger text at 360, 375, 390, 414 and 430 px.
- **4373b – Re-measured on round 91's compact rows (replaces 4373a's numbers).** Round 91 made
  a list row on a phone one compact row, its title beside the tile and 196 px wide at a true
  320 px, where 4371a measured 166. 4371a's step-down and its two Chromium tests were measured on
  the old rows, and they fail on the new ones. Re-measure on the merged tree, at true layout
  widths 320, 360, 375, 390, 414 and 430 px, both text sizes, soft and bold cards, the five fonts,
  the three words of 4371a: for each of Large and Capitals and each text size, the largest title
  size from the floor (4371a) up to the full size at which the words stay whole (Literata's
  exceptions listed as 4372a does). Where the full size fits at every width, the step-down goes;
  where it does not, it stays at the measured size and width — in headings.css for Standard text,
  and for Larger text in the theme's CSS as 4373a says. Fewer bytes are better: headings.css may
  shrink. The two tests are rewritten for the compact rows and must pass.

### Built on 4373b (Rulings 4373c–4373f)

- **4373c – What was measured, and how it was read.** On 358c0e0, at a true layout width (4372b),
  home page and «More sessions» alike. The title column beside the tile is the width less 126 px
  (soft) or 128 px (bold) at the usual text size, less 141.5 / 143.5 px with Larger text: 194 / 192
  at 320 px, 178.5 / 176.5 with Larger text. A word stays whole exactly when its width on one line
  is at most the column (no difference against Chromium's line count in 480 visits). The words'
  widths in px (Waldnachmittag / Kinderflohmarkt / Weihnachtsmarkt), the usual text size:

  | font | Large 1.25rem | Capitals 1rem .03em | Capitals 1rem .025em |
  |---|---|---|---|
  | Nunito | 157.6 / 157.6 / 167.8 | 166.1 / 168.8 / 177.0 | 165.0 / 167.6 / 175.8 |
  | Literata | 176.1 / 184.0 / 191.5 | 177.2 / 187.2 / **192.3** | 176.1 / 186.0 / 191.1 |
  | Figtree | 154.2 / 154.3 / 165.8 | 159.8 / 165.3 / 172.4 | 158.7 / 164.1 / 171.2 |
  | Atkinson Hyperlegible Next | 156.9 / 158.4 / 167.8 | 158.8 / 166.5 / 170.9 | 157.7 / 165.2 / 169.7 |
  | system font (Inter) | 162.6 / 164.3 / 177.1 | 166.5 / 170.7 / 180.2 | 165.4 / 169.5 / 179.0 |

  With Larger text:

  | font | Large 1.25rem | Large 1.125rem | Capitals 1rem .03em | Capitals .875rem .025em |
  |---|---|---|---|---|
  | Nunito | 177.3 / 177.3 / 188.8 | 159.6 / 159.6 / 169.9 | 186.9 / 189.9 / 199.2 | 162.4 / 165.0 / 173.1 |
  | Literata | 198.1 / 207.0 / **215.4** | 178.3 / 186.3 / 193.9 | 199.3 / 210.6 / **216.4** | 173.3 / 183.1 / 188.1 |
  | Figtree | 173.4 / 173.5 / 186.5 | 156.1 / 156.2 / 167.8 | 179.8 / 186.0 / 193.9 | 156.2 / 161.5 / 168.5 |
  | Atkinson Hyperlegible Next | 176.5 / 178.2 / 188.7 | 158.8 / 160.4 / 169.8 | 178.6 / 187.3 / 192.3 | 155.2 / 162.7 / 167.0 |
  | system font (Inter) | 182.9 / 184.8 / 199.3 | 164.6 / 166.3 / **179.4** | 187.4 / 192.0 / 202.7 | 162.8 / 166.8 / 176.2 |

  The breakpoint is the smallest .5rem step from which the full size keeps every word of every
  font whole (a word that breaks at the floor at some width but not at the full size beyond it is
  no exception there); the step-down's size the largest, in 1/64rem and then .005em steps, size
  before letter-spacing, that adds no break to the floor's at the measured widths below it.
- **4373d – The sizes.** Usual text: **Large keeps 1.25rem at every width** (Literata's
  «Weihnachtsmarkt» 191.5 of 192) and its step-down goes; **Capitals keeps 1rem but at .025em
  below 20.5rem** (`@media (max-width:20.49rem)`, Literata's 192.3 of 192 at 320 px with bold
  cards; whole from 320.3 px). headings.css is **1,415 bytes** (cap 1,500 unchanged); its first
  line names 4373b. Larger text, in the theme's CSS: **Large 1.125rem and Capitals .875rem at
  .025em below 22.5rem** (Literata's «Weihnachtsmarkt» needs 358.9 and 359.9 px at the full
  size). Nothing larger than the floor's size works at 320 px with Larger text (Literata's
  «Waldnachmittag» with soft cards in Large, Inter's «Weihnachtsmarkt» in Capitals, 176.2 of
  176.5 at .025em).
- **4373e – The exceptions (BREAKS), all with Larger text at 320 px, where they break at the
  floor too:** Large: Literata «Kinderflohmarkt» and «Weihnachtsmarkt» (and «Waldnachmittag» with
  bold cards), the system font's «Weihnachtsmarkt» (179.4 of 178.5); Capitals: Literata
  «Kinderflohmarkt» and «Weihnachtsmarkt». Standard headings break Literata's «Weihnachtsmarkt»
  there (and «Kinderflohmarkt» with bold cards): round 91's rows, untouched, listed. None at the
  usual text size, none from 360 px.
- **4373f – Where and how.** `LARGER_ROWS` in theming/theme.py: `Theme._text` appends, only with
  Larger text and Large or Capitals, `@media screen and (max-width:22.49rem){:root[data-headings=…]
  .session-text strong{…}}` right after `html{font-size:112.5%}` (on screen as headings.css; the
  same elements as its step-down, `:root` for weight: the theme's `<style>` comes before
  headings.css, whose `:is()` rules would win by order). Standard headings, the usual text size
  and the pinned Larger-text CSS are byte for byte; 4337's test allows exactly this string.
  tests/test_heading_style.py: `row_title` gives each row's size and tracking; the four-font test
  checks it at 320 and 1280; `…_on_a_true_320_px_phone` became
  `test_in_chromium_the_rows_keep_their_words_on_a_phone` (40 looks × home and session × 320,
  328, 360, 375, 390, 414, 430 px). The README says Larger text steps down under 360 px and
  Capitals sets the names a little closer under 328 px.
