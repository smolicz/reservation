# Round 54: the look on a phone

The organiser's side, with a small part on the families' side. Most families open the site
on a phone. The organiser chooses a look on a laptop, in the Appearance editor, where the
previews are small pictures of the page that can't be used. Whether a colour works in
sunlight, whether a font reads well at arm's length, and how the cards feel under a thumb
only show on a real phone, and today the only way to find out is to save and look.

This round adds a link in the editor, **See it on a phone**. It opens a page with a QR
code. Scanning the code opens the real site on the phone in the look that is in the editor,
**saved or not**. That look is shown only in that phone's browser, for two days at most,
under a slim band that says it is a preview. Everyone else keeps seeing the saved look.

## 1. Why

- **Online shops have done this for years.** Shopify's theme editor has **Share preview**:
  a link that shows an unpublished theme to whoever opens it, and expires. Help pages give
  the lifetime as about 14 days
  ([Avada](https://avada.io/shopify/docs/how-share-theme-preview-others-shopify.html),
  [Groupthought](https://groupthought.helpscoutdocs.com/article/678-how-to-send-a-preview-share-link))
  or two days ([Digismoothie](https://www.digismoothie.com/blog/shopify-theme-preview),
  [a developer's notes](https://heo-geo.github.io/blog/sharing-preview-links-during-theme-development)).
  Shop owners use it the way a club would: to check the look on their own phone, and to
  show the board before it goes live.
- **The pieces are already here.**
  - Every look has a code (round 52), and the editor's script already keeps that code in
    step with the fields, saved or not.
  - The site already draws QR codes (round 14's poster, round 18's programme).
  - The editor's previews already build a page in a look that isn't saved (round 3).
- **It costs the families nothing.** Nothing changes for anyone who hasn't opened a preview
  link, and nothing is stored.

## 2. Rulings

- **Ruling 1001 — what the preview carries: the look and only the look.**
  - The thirteen `LOOK` values, as a look code (round 52).
  - The club's name, welcome text, notice, logo, cover, contact and links stay the saved
    ones. The phone page says so in one sentence.
  - The look code holds nothing personal, so the link is safe to send to the board.
- **Ruling 1002 — the link: signed, and valid for two days.**
  - The site signs the code with `django.core.signing.dumps(code, salt="theming.look-preview")`
    (the site's secret key and a timestamp). Only someone who can open the Appearance editor
    can make a link.
  - It is valid for **48 hours** (`LOOK_PREVIEW_HOURS = 48`, one constant). That is long
    enough to show the board at tomorrow evening's meeting and short enough that a
    forgotten link doesn't linger. Shopify's own links have been given as two days and as
    14; a club needs less.
  - The link's address is `/look/<token>/`, the same in every language, as `/s/…/` is.
  - Nothing is stored in the database: not the link, not who made it.
- **Ruling 1003 — opening the link.**
  - **A valid link:**
    - sets a cookie `look_preview` holding the token;
    - the cookie is `HttpOnly`, `SameSite=Lax`, `Secure` when the request is, path `/`;
    - it lasts as long as the link has left (`max_age` = the seconds until the 48 hours
      end), so cookie and link end together;
    - the reply is a redirect (303) to the home page. It never goes anywhere else, so the
      link can't be used to send someone to another site.
  - **A link whose 48 hours are over:**
    - answers 410 with a short page in the club's saved look: «This preview has ended.»;
    - the page has a link to the home page;
    - it sets no cookie and removes an old one.
  - **A link that isn't one** (a wrong or changed token): 404, like any wrong address.
- **Ruling 1004 — while a preview is on, the families' pages wear its look in that browser.**
  - Every page that wears the families' look (Ruling 833's `current_theme`) wears the
    preview's instead:
    - the home page;
    - a session page;
    - the sent page, privacy, the manage and confirm pages;
    - the error pages that use the site's look.
  - The look is the saved appearance with the code's thirteen values put on a **copy**.
    `Appearance.load()` is cached, and the cached object must never change. A test pins
    this.
  - A planned look (round 51) is set aside in that browser while the preview is on: the
    preview is what the organiser asked to see.
  - **Not changed by a preview:**
    - The organiser area keeps the club's own look (Ruling 833). The editor's previews are
      under `/admin/`, so they never wear a phone preview.
    - Emails keep the saved look, because an email goes to a family, not to this browser.
    - The pictures keep their look: icons, favicon, manifest, share pictures, the poster,
      the programme and the link card. They are cached by version, and a preview must
      never put its colours into a family's cache. The page's `icons_version` stays the
      club's.
- **Ruling 1005 — a preview page is never kept by a cache.** Every response that was
  given in a preview's look has:
  - `Cache-Control: private, no-store`;
  - `Cookie` added to `Vary`.

  A shared cache in front of the site must never give a preview's page to a family.
- **Ruling 1006 — a cookie that is no longer good is removed.** When the cookie's token
  doesn't check out (it was changed, it's from another site, or its 48 hours are over), the
  page is given in the normal look, and the response deletes the cookie.
- **Ruling 1007 — the band.**
  - While a preview is on, every page that wears it starts with a slim band, before the
    header: «Preview of a look that is not saved. Only in this browser, until
    %(when)s.» and a link «End preview».
  - `%(when)s` is the day and time the preview ends, in the site's words for dates (Ruling
    958's style: «Mi., 18. Dez., 14.30»).
  - The band is the same in every look: dark grey `#1b1b1b` with white text in light and
    dark mode. A preview can be any colour, so the band must not take its colours from
    the look it shows.
  - It is a `<div class="look-preview-band">` with a `<p>`. It is not a landmark, and it
    is not announced; it is there when the page loads.
  - Its styles are in a `<style>` that the band brings with it, so `site.css` (at its cap)
    doesn't grow and pages without a preview don't carry them.
  - It is at least 44 px tall, the link is a 44 px target, and on a 390 px phone it wraps
    to two lines at most.
  - It isn't sticky: on a phone, every pixel of screen is the look being judged.
  - It prints, so a printout from a preview says it is one.
- **Ruling 1008 — ending a preview.**
  - «End preview» goes to `/look/end/`, which deletes the cookie and redirects (303) to the
    home page.
  - It is a GET: it only takes away this browser's own preview and changes nothing on the
    site, so it needs no form or token.
  - A preview also ends by itself after its 48 hours (Ruling 1006).
- **Ruling 1009 — a sign-up during a preview is real.** The pages are the real ones. A
  family's sign-up from a preview phone counts like any other. A preview is the
  organiser's own phone or a board member's, not a test copy, so there is nothing to keep
  apart; the band doesn't need to say it.
- **Ruling 1010 — the phone page in the organiser area.**
  - **Address:** `/admin/theming/appearance/phone/?code=<look code>`, for anyone who may
    view or change the Appearance (as the previews are, `_require_view_or_change`).
  - **It reads the code** with `read_look_code` (round 52, forgiving with its wrapping and
    strict with its content), writes it again with `look_code`, and signs that.
  - **A code it can't read**, or no code at all, answers 400 with the admin's page and
    one sentence: «The site cannot read this code. Please paste the whole code.», the
    same words as round 52's.
  - **It shows**, in the admin's look, under the heading «See it on a phone»:
    1. the QR code of the whole link, black on white, with its quiet zone (`qr_svg`), at
       least 240 px wide;
    2. «Scan the code with your phone's camera. The site opens in this look, in that
       browser only, until %(when)s. Everyone else keeps seeing the saved look.»;
    3. the link itself, as a link, so it can be opened on this computer or copied into a
       message to the board;
    4. «The name, the welcome text, the notice, the logo and the cover picture are the
       saved ones.»;
    5. a link back to the Appearance editor.
  - **Breadcrumbs:** Start › Erscheinungsbild › «See it on a phone», as on the editor's
    other pages.
  - The page has `Cache-Control: private, no-store`, because a link is in it.
- **Ruling 1011 — the link in the editor.**
  - Under the look code (round 52's row), a link «See it on a phone».
  - It opens in a new tab (`target="_blank" rel="noopener"`), so the edits in the
    editor are kept. Its visible text adds nothing, but it has
    `aria-describedby` pointing to a hidden «(opens in a new tab)».
  - Its address carries the code. The server writes the saved code, so without the script
    the link shows the saved look.
  - `look-code.js`, which already follows the fields, keeps the link's `?code=` in step
    with the code it shows. A code it can't write (Ruling 872) leaves the link at the
    last good one.
  - A viewer sees the link too, with the saved code: they may look, and nothing is
    saved.
  - The link is not shown in the plan rows of round 51, which carry no code. That can
    come later.
- **Ruling 1012 — the script's size.** `look-code.js` may grow from its cap of 3500 bytes to
  3700 for this, and no further. The test that pins the cap changes in the same commit,
  with this ruling named.
- **Ruling 1013 — tests.** Each of these is pinned:
  - **Signing:** dumps and loads; a changed token gives 404; the 48 hours (patch the
    signer's clock: `django.core.signing.time.time`) give 410 at 48 h + 1 s and a page at
    47 h 59 min.
  - **The cookie:** its flags, its `max_age` being what is left, and its removal (410,
    `/look/end/`, a bad cookie).
  - **The look on the pages:** the home page's `<style>` carries the preview's accent; a
    session page does too; `/admin/` doesn't; the cached appearance is unchanged after
    the request; a planned look is set aside.
  - **Not changed by a preview:** an email sent during a preview has the saved accent;
    `icons_version` is the club's.
  - **The headers:** `Cache-Control` and `Vary` on a preview's page, and nothing of that
    on a normal page.
  - **The band:** its words, its date, its link, before the header, absent without a
    preview, and its colours in its own `<style>`.
  - **The phone page:** permission (anonymous to login, viewer allowed); 400 for a bad
    code; the QR's `<svg class="qr"`; the link; the date; `no-store`.
  - **The editor's link:** its markup; `?code=` for the saved code; and, if round 52's
    tests run `look-code.js` in node, the script keeping the link in step.

## 3. Words

| English msgid | German |
|---|---|
| See it on a phone | Auf dem Handy ansehen |
| (opens in a new tab) | (öffnet in einem neuen Tab) |
| Scan the code with your phone's camera. The site opens in this look, in that browser only, until %(when)s. Everyone else keeps seeing the saved look. | Scannen Sie den Code mit der Kamera Ihres Handys. Die Website öffnet sich in diesem Erscheinungsbild, nur in diesem Browser und bis %(when)s. Alle anderen sehen weiterhin das gespeicherte. |
| The name, the welcome text, the notice, the logo and the cover picture are the saved ones. | Name, Begrüssungstext, Mitteilung, Logo und Titelbild sind die gespeicherten. |
| Back to the appearance | Zurück zum Erscheinungsbild |
| Preview of a look that is not saved. Only in this browser, until %(when)s. | Vorschau eines Erscheinungsbilds, das noch nicht gespeichert ist. Nur in diesem Browser, bis %(when)s. |
| End preview | Vorschau beenden |
| This preview has ended. | Diese Vorschau ist abgelaufen. |
| A preview link lasts two days. Ask the club for a new one, or see the site as it is. | Ein Vorschau-Link gilt zwei Tage. Bitten Sie den Verein um einen neuen – oder sehen Sie die Website, wie sie ist. |
| To the home page | Zur Startseite |

The «Erscheinungsbild» and «Startseite» words are the catalogue's; the builder check names
any msgid the catalogue already has under other words.

## 4. The builder check (Rulings 1021–1030)

A read-only check against the code. Where this section and §2 disagree, this section wins.

- **Ruling 1021 — the preview is worn in the context processor only.**
  - `theming/context.py` is the one place a page gets `theme`, `theme_css` and
    `icons_version`, and it already gives `/admin/` the club's own look.
  - `current_theme()` is not changed. Its other callers are emails, the programme, the
    poster, notes, the share picture, the favicon, the manifest, the icons and the link card.
    They all stay with the saved look, which is what Ruling 1004 asks.
  - The 404 page and the CSRF failure page extend `signups/base.html`, so they wear a
    preview.
  - The 500 page is standalone with fixed colours, so it never does. It is taken off
    Ruling 1004's list.
  - The name `preview_mode` is not reused: `base.html` uses it to make a page `inert`. The
    context's name is `look_preview`.
- **Ruling 1022 — the look worn is a copy of today's look with the code's values on it.**
  - `worn = copy.copy(planned(Appearance.load()))`, then each name in `LOOK` is set from
    `read_look_code(code)`, as `planned` itself does. A shallow copy is safe:
    `theme_from` reads only strings and numbers.
  - The planned object's `updated_at` and `plan_stamp` are kept, so `theme.version` and
    `icons_version` stay exactly what the families get. The icon views draw the planned
    look; a different `?v=` would put a preview's version into the icon caches.
  - All thirteen values are replaced, so a plan's look is still set aside (Ruling 1004).
  - The code is read again on every request: a code this version no longer reads is a bad
    cookie (Ruling 1006). `read_look_code` allows only hex colours and the model's
    choices, so nothing can be put into the CSS.
- **Ruling 1023 — a small middleware reads the cookie and finishes the response.**
  - `signups.middleware.LookPreview` (beside `DropVaryWhenAsked`) sits after
    `CommonMiddleware` and before `CsrfViewMiddleware`.
  - **On the way in:** it checks the cookie (the signature and the end time, then
    `read_look_code`). It sets `request.look_preview` to the preview (its code and its
    end) or `None`, and notes a bad cookie.
  - **The context processor** wears the preview only off `/admin/`, and only then notes
    that it was worn.
  - **On the way out:**
    - A response that wore a preview gets `patch_cache_control(private=True,
      no_store=True)` and `patch_vary_headers(("Cookie",))`.
    - A bad cookie is deleted, with the path and `SameSite` it was set with.
    - Pictures, icons and feeds never wear a preview, so they never get these headers.
  - A normal page stays byte for byte and header for header what it is today.
- **Ruling 1024 — the token holds its own end; time is patched the house way.** This
  replaces Ruling 1002's use of the signer's timestamp.
  - **The token:** `signing.dumps({"c": code, "u": until}, salt="theming.look-preview",
    compact=True)`. `until` is the end as whole seconds since 1970: `timezone.now()` plus
    `LOOK_PREVIEW_HOURS`.
  - **Reading it:**
    - `signing.loads` with no `max_age`. A bad signature, a payload of the wrong shape,
      or an unreadable code is "not a link" (404 for the link, a bad cookie for the cookie).
    - A good signature whose `until` has passed by `timezone.now()` has ended (410).
  - **The cookie's `max_age`** is `until` minus now.
  - **The tests** patch `timezone.now` with `monkeypatch`, as the repository does
    everywhere (no freezegun).
  - **URLs:** in `theming/urls.py`, `look/end/` (`look_end`) first, then
    `look/<str:token>/` (`look_preview`).
  - **The link's address:** `settings.SITE_URL` plus `reverse(...)`, as
    `signups/links.py` builds the families' links. It never uses the admin request's
    host.
- **Ruling 1025 — the phone page.**
  - **Route:** `path("phone/", self.admin_site.admin_view(self.phone),
    name="theming_appearance_phone")`, before `super().get_urls()`, checked with
    `_require_view_or_change`.
  - **Template:** `theming/templates/admin/theming/appearance/phone.html` extends
    `admin/base_site.html`. Its context is `admin.site.each_context(request)` with `title`
    and `opts=Appearance._meta`, as the year page does.
  - **Breadcrumbs:** like the year page's: «Start» › app › «Erscheinungsbild» ›
    the title.
  - **The QR:** `qr_svg(url)` in a `.qr-box` with `role="img"` and an `aria-label` that
    names it, at least 240 px wide.
  - **Headers:** `no-store` through `patch_cache_control`.
  - **A code it can't read:** the same page with status 400 and round 52's sentence.
- **Ruling 1026 — the link in the editor's look-code row.**
  - **Where:** after the row's `</div>` and before the help `<p>`, so the patterns
    `tests/test_look_code.py` pins still match. No link when there is no code (the
    dash).
  - **Its markup:** `<a class="look-phone" href="…/phone/?code=…"
    data-base="…/phone/?code=" target="_blank" rel="noopener"
    aria-describedby="look-phone-new-tab">`. The hidden «(opens in a new tab)» is in a
    `<span id="look-phone-new-tab" class="visually-hidden">`.
  - **The script** may not hold words of its own (round 52's test), so the base address
    is in `data-base`. In `update()`, after the code is shown:
    `now && link && (link.href = link.dataset.base + encodeURIComponent(now))`.
  - **Its cap:** 3700 bytes (Ruling 1012). The test at `tests/test_look_code.py:576`
    changes in the same commit.
  - **Node test:** a small fake-DOM test in node checks that the link follows a change,
    using the round 52 `in_node` helpers.
- **Ruling 1027 — the band adds nothing to a page without a preview.**
  - It is written on the same line as `<body>`: `<body>{% if look_preview %}…{% endif %}`.
    Pages are pinned by hash, so even a new line break would count.
  - Its CSS goes into the page's existing `<style>`: the context processor appends it to
    `theme_css` when a preview is worn. There is no `<style>` in `<body>`, and `site.css`
    is not changed (10 bytes left).
  - It has a 1 px border (`#5c5c5c`), so the dark grey band still has an edge on a dark
    page.
  - The print block in `site.css` doesn't hide it, so it prints (Ruling 1007).
- **Ruling 1028 — the date: the house pattern.**
  - There is no «Mi., 18. Dez., 14.30» helper. §2's example was wrong, and so was its
    weekday: 18 Dec 2026 is a Friday.
  - `%(when)s` is `date_format(local, "D")`, `date_format(local, "DATE_FORMAT")` and
    `date_format(local, "H:i")`, joined with ", ". It is computed in theming.
  - German: «Fr, 18. Dezember 2026, 14:30». English: «Fri, Dec. 18, 2026, 14:30».
- **Ruling 1029 — the words.**
  - **Reused from the catalogue:**
    - «To the home page» → «Zur Startseite».
    - Round 52's «The site cannot read this code. Please paste the whole code.».
    - «Home» → «Start».
  - **"The notice" is «Hinweis»** in the catalogue; «Mitteilung» is a note to the
    families. The German in §3 changes to «Name, Begrüssungstext, Hinweis, Logo und
    Titelbild sind die gespeicherten.».
  - «(opens in a new tab)» → «(öffnet in einem neuen Tab)», as the catalogue already
    says it inside a longer msgid.
- **Ruling 1030 — gaps closed.**
  - **The 410 page** carries `no-store` too, since it deletes a cookie.
  - **Opening a link** needs no login and no rate limit: nothing is written.
  - **Tabs:** a preview is per browser, so every tab of that browser wears it, including
    the organiser's own tabs of the site. That is why the band and «End preview» are on
    every page.
  - **Revoking:** a link can't be taken back before its 48 hours, except by changing the
    `SECRET_KEY`. That is acceptable because the code holds nothing personal.
  - **Accessibility:** «End preview» is a 44 px target. The band is not a landmark and
    makes nothing `inert`. `theme-color`, `data-mode` and `data-motion` follow the
    preview, as they should.

## 5. Built (Rulings 1040a–)

Where the build differs from or adds to §2 and §4, these record what was done.

- **Ruling 1040a — the token is `signing.dumps({"c": code, "u": until}, salt=SALT)`.**
  Django 5.2's `signing.dumps` has no `compact` argument (Ruling 1024 names one); its JSON
  serializer already writes without spaces. A token is about 200 characters.
- **Ruling 1040b — an ended link has ended, whatever its code.** `read_token` checks the
  signature and the payload's shape, then the end, then the code. A link whose 48 hours are
  over answers 410 even when a later version can no longer read its code, so it says what
  happened rather than «not found».
- **Ruling 1040c — which responses no cache keeps.** Besides a page that wore a preview
  (Ruling 1005), every response that sets or deletes the cookie gets `Cache-Control:
  private, no-store` and `Vary: Cookie`: the link's 303, «End preview»'s 303, the 410 page
  (Ruling 1030), and a page in the saved look whose bad cookie the middleware deletes. A
  shared cache must not hand one browser's cookie change to another. The headers for wearing
  go only on an HTML response: `favicon.svg` is drawn from a template with the request, so
  the context processor runs for it, but it draws the saved look and keeps its own headers.
  A response that sets a new cookie keeps it, even when the old cookie was bad.
- **Ruling 1040d — the band's own look.** Besides Ruling 1007's colours: the system font
  stack at .875rem with a line of 1.5em (rem, so a look's larger text and the reader's own
  setting still apply), aligned with the header's column. The words and «End preview» are one
  paragraph, the link right after the words, so on a phone the band takes as few lines as it
  can. The link is an `inline-block` whose padding makes it a 44 px target and whose negative
  margins keep its line as tall as the others; the band's own padding is the same, so the
  target stays inside the band and the lines are evenly spaced. One line is 44 px, two are
  66 px. Its focus ring is white, and it is the page's first Tab stop. On paper it is black
  on white with a black 1 px edge, because browsers leave backgrounds off paper, and
  «End preview» is left out there.
- **Ruling 1040e — the 410 page and the cookie's seconds.** The 410 page is
  `theming/templates/theming/look_ended.html`, built like the 404 page: no share tags, the
  heading as the page title with the club's name («This preview has ended. – Sonnenberg»), a
  clock in the neutral hero circle, the sentence, and «To the home page» as a button. It
  deletes the cookie only when the browser sends one, so a phone that never had a preview gets
  no `Set-Cookie`. The cookie's `max_age` is what the link has left, rounded up to a whole
  second, so a link opened in its last second still sets a cookie that ends with it.
- **Ruling 1040f — the phone page and the editor's link, in detail.**
  - The QR's name is a new msgid, «QR code: link to the preview», built like round 14's
    «QR code: link to the home page».
  - The code is 280 px wide (at most the column's width), black on white with its quiet zone.
    The link below it is a plain link in the admin's monospace font that wraps anywhere; it
    opens in the same tab, since this page was already opened in a new one.
  - «Back to the appearance» leads to the editor's own page, not the list that redirects there.
  - A code it can't read shows round 52's sentence as the admin's `errornote`, under the same
    heading, with the link back; no QR and no link.
  - In the editor the link and its hidden «(opens in a new tab)» are one paragraph,
    `<p class="look-phone-row">`, between the code's row and its help. look-code.js finds it
    with `document.querySelector("a.look-phone")`, once, beside the other nodes it keeps.
- **Ruling 1040g — two lines on a phone, in English.** At 390 px the English band takes two
  lines (66 px), at 1440 px too, since it keeps to the header's column. §3's German,
  «Vorschau eines Erscheinungsbilds, das noch nicht gespeichert ist. Nur in diesem Browser,
  bis %(when)s.» with «Vorschau beenden», is about 140 characters with the date and takes
  three lines (87 px) at 390 px; no readable size fits it in two. Measured in Chromium, a
  shorter German does fit in two, for example «Vorschau, nicht gespeichert. Nur in diesem
  Browser, bis %(when)s.» or «Nicht gespeicherte Vorschau, nur in diesem Browser, bis
  %(when)s.». The German is the main session's to choose (§3); the band works either way.
- **Ruling 1040h — axe's one finding is the landmark rule, by design.** With the band, axe
  reports one thing more than without it, on the home page and on a session page, in light
  and dark: the best-practice rule `region` (moderate), «content should be contained by
  landmarks», for `.look-preview-band`. That is Rulings 1007 and 1030 choosing that the band
  is not a landmark: it is the first thing in `<body>`, read first, and a landmark would add
  it to every landmark list for a page that is only being tried. No WCAG rule and no contrast
  rule finds anything on the band (white on #1b1b1b), and axe on the band alone finds
  nothing.
- **Ruling 1040i — the privacy page is unchanged.** It says the site uses only technical
  cookies, one for the language and one for the forms. The preview's cookie is technical
  too: it holds a look code and its end, nothing about a person, and only a browser that
  opened an organiser's link gets it. The page is not changed this round, since it is
  pinned and its German is not this round's to write; a sentence naming the preview's
  cookie can come with the German if the club wants one.

## 6. After the build (Rulings 1041–1043)

- **1041 – The German band.** §3's German took three lines on a 390 px phone (Ruling
  1040g). The band says «Vorschau, nicht gespeichert. Nur in diesem Browser, bis
  %(when)s.», which fits in two.
- **1042 – axe's `region` note on the band.** Accepted. It is a best-practice rule, not a
  WCAG one; making the band a landmark would go against Rulings 1007 and 1030, which keep
  it out of the landmarks so it is not one more region to skip.
- **1043 – The privacy page.** A paragraph after the one on the tab's storage names the
  third, technical cookie: «Nur wenn Sie einen Vorschau-Link des Vereins öffnen, zeigt
  Ihnen ein drittes Cookie ein noch nicht gespeichertes Erscheinungsbild: nur in diesem
  Browser und höchstens zwei Tage lang.» (Ruling 1040i left it to this step.)

## 7. The browser check and the review (Rulings 1044–1049)

- **1044 – The focus on «End preview».** The browser check in German showed the link's
  focus ring, drawn round its 44 px target, covering part of the band's first line. Focused,
  the words now turn dark on white inside their own line (`background-clip: content-box`),
  with a transparent outline that forced-colours mode still draws.
- **1045 – Secure, like the session's cookie.** The cookie is Secure when the request is
  or when the site's address is https (`SESSION_COOKIE_SECURE`), so a proxy that does not
  pass the scheme on still gets a Secure cookie.
- **1046 – A forwarded link works for whoever opens it.** Accepted by design (Ruling
  1030): a scan and a tap in a group chat look the same to the server. The README says to
  send it only to the people meant to see the look. Nothing can be injected: the values
  are hex colours and the model's choices, and the redirect only ever goes home.
- **1047 – The slash redirect.** When Django's APPEND_SLASH turns a 404 into a 301, the
  deletion of a bad cookie is lost for that one response; the next request deletes it, and
  the 301 has no body. No change.
- **1048 – An old link ends a running preview.** Kept, as Rulings 1003 and 1040e say: who
  opens an ended link is told so and sees the saved look.
- **1049 – A live link with a code this version cannot read** answers the generic 404, as
  Ruling 1024 asks. No change.
