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
