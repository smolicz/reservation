# Security scans

Results of automated security tools run against this code on 9 and 10 December
2026.
They are tool output, not a human review: they find known patterns and
known-vulnerable packages, and probe a running copy from outside. They do not
prove the absence of logic flaws. An independent review by a person before
going live is still recommended.

Each tool, and how to run it again, is below. Severity names are the tool's own.

| Tool | Version | What it looked at | Critical / high / medium left |
|---|---|---|---|
| bandit | 1.9.4 | all Python code (11,862 lines, tests excluded; run again on the final code) | none |
| pip-audit | 2.10.1 | every installed package: the dependencies in `pyproject.toml` at their newest versions (Django 5.2.20, Pillow 13.0.0, gunicorn 27.0.1, psycopg 3.3.10, whitenoise 6.12.0, dj-database-url 3.1.2) and what they pull in | none |
| semgrep | 1.188.0, rules from semgrep-rules at 8eb1ac1 (5 Dec 2026) | Python, templates, Dockerfile; run again on the final code (the same 161 findings, rule by rule) | none (161 findings, each checked in the code; none is a vulnerability) |
| Django `check --deploy` | Django 5.2 | settings, in single and multi mode | none |
| wapiti, public pages | 3.3.6 | every public page and form, every attack module, no time limit | none (only notes about the scan's plain HTTP, see below) |
| wapiti, public forms that save | 3.3.6 | booking, gift voucher order and review, with values that are accepted, so every payload reaches the code that saves | none |
| wapiti, back office | 3.3.6 | every back-office page and form signed in as a superuser, every attack module, no time limit; 43 forms the scanner passed over were attacked on the many-salons deployment (see below) | none (only false positives and notes about the scan's plain HTTP, see below) |
| wapiti through Caddy with TLS | 3.3.6, Caddy 2.11.9 with this repository's `Caddyfile` | the public pages and the back office over `https://`, and plain `http://` | none (low findings only, see below) |
| Stored cross-site scripting sweep | `scripts/xss_sweep.py` | every free-text field of every record, read back on 573 public, customer and back-office pages | none |
| pip-audit, Docker image | 2.10.1 | the Python packages installed in the image built from this repository's `Dockerfile` | none |
| The Docker deployments, run live | `compose.yaml` and `compose.multi.yaml`, Caddy 2.11.9, PostgreSQL 17.12 | both started as shipped; every feature and booking setting used through its pages (80 checks); salon isolation checked signed in as three owners, a manager and a staff member | none (every check passed after the fixes below) |
| wapiti on the many-salons deployment | 3.3.6 | a salon's public pages with the waiting list, the platform's pages, the pages behind a salon's links signed in as a customer, both salons' back offices signed in as their owners and as a staff member, and the platform's back office signed in as its operator, over `https://`, every attack module, no time limit | none (false positives and info only, see below) |
| Test suite | pytest | 353 tests, including tenant isolation and the rules in the README's security section | all pass |

## bandit

```
bandit -r . -x ./tests,./venv,./.venv,./staticfiles
```

No findings. Three lines (four checks) carry a reasoned exception (`# nosec`):

- `modules/stripe.py`, `modules/sms.py`: `urlopen` on a fixed `https://` address
  (B310 warns about `file://` addresses, which cannot occur here).
- `salon/seo.py`: the search-engine data block is marked safe after `<`, `>` and
  `&` are escaped, so it cannot end the `<script>` element (B308, B703).

## pip-audit

```
pip-audit --local
```

"No known vulnerabilities found". The only package skipped is this project
itself, which is not on PyPI.

## semgrep

Rules come from the public semgrep-rules repository (`python/django`,
`python/lang`, `python/requests`, `python/cryptography`, `python/jwt`,
`python/jinja2`, `generic/secrets`, `generic/html-templates`,
`generic/dockerfile`, `generic/nginx`, `html/security`, `dockerfile`), with
tests, migrations and translations left out:

```
semgrep scan --metrics=off --config <rules>/python/django --config <rules>/python/lang ... \
  --exclude tests --exclude migrations --exclude locale .
```

161 findings: 10 ERROR, 58 WARNING, 93 INFO. Each rule's findings were looked
at in the code:

| Rule | Count | Why it is not a vulnerability |
|---|---|---|
| `csv-writer-injection` (ERROR) | 1 | Every cell of `signups/penalties.py` goes through `_safe_cell`, which stops formulas. |
| `conflicting-path-assignment` (ERROR) | 3 | `config/urls.py`: `path("")` for the home page and `include("")` for the other pages share a prefix on purpose; Django tries them in order. |
| `nontext-field-must-set-null-true` (ERROR) | 3 | Optional picture fields (`blank=True`); Django stores an empty name, not NULL, for file fields. |
| `arbitrary-sleep` (ERROR) | 1 | `scripts/live/walkthrough.py` waits half a second between looks at the app's log while an email arrives; a test script, intended. |
| `return-in-init` (ERROR) | 2 | `salon/admin_till.py`: a `lambda` assigned in `__init__` as the field's label function; the rule counts the lambda's value as a `return` in `__init__`. |
| `is-function-without-parentheses` | 35 | The `is_...` names are model fields and properties (`is_active`, `user.is_authenticated`, `user.is_superuser`, `form.is_bot`), not methods. |
| `var-in-href` | 11 | The links are built by the server (`reverse`, the map and WhatsApp addresses, uploaded picture addresses) or are the salon's website and social links, which must start with `https://` (`validate_social_url`). |
| `django-no-csrf-token` | 2 | Both forms contain `{% csrf_token %}`, inside a template tag the rule does not parse. |
| `unvalidated-password` | 2 | `tenants/admin.py`: the form's `clean` calls `validate_password` before `set_password`. |
| `no-csrf-exempt` | 1 | The payment provider's callback; it is checked by signature, time and amount instead. |
| `avoid-mark-safe` | 1 | `salon/seo.py`, escaped as described under bandit. |
| `dynamic-urllib-use-detected` | 2 | Fixed `https://` addresses (Stripe, the SMS gateway). |
| `return-not-in-function` | 2 | The rule misreads a `lambda` (a form field's `coerce`, an admin permission); there is no `return` outside a function. |
| `avoid-apt-get-upgrade`, `remove-package-cache` | 2 | Dockerfile style: the upgrade is deliberate (it takes the base image's security fixes), and the apt cache is already removed in the same step. |
| `dockerfile-source-not-pinned` | 1 | INFO. The base image is named by version, not by digest, so rebuilding picks up its security fixes. Pin a digest if builds must be reproducible. |
| `template-blocktranslate-no-escape`, `template-translate-as-no-escape` | 90 | INFO. The translated sentence itself is not escaped (the variables in it are). The translations are files in this repository, not anything visitors or salons type, so only a change to the code could put markup there. |
| `use-defusedcsv` | 2 | INFO. Covered by `_safe_cell`. |

semgrep could not parse 33 templates fully (custom template tags); bandit,
the tests and the stored cross-site scripting sweep cover those pages.

## Django deploy check

```
TENANCY_MODE=single ... python manage.py check --deploy
TENANCY_MODE=multi  ... python manage.py check --deploy
```

"System check identified no issues" in both modes. Silenced on purpose:
`security.W021` (HSTS preload) always, and `security.W005` (HSTS for
subdomains) in single mode. Both are opt-ins (`HSTS_PRELOAD=1`,
`HSTS_INCLUDE_SUBDOMAINS=1`), because they bind every subdomain of the
domain to HTTPS.

## wapiti (dynamic scan)

### How the app ran

gunicorn on 127.0.0.1, single-salon mode, SQLite, plain HTTP (the TLS run
further down covers `https://`). Every run used every module it was given to
the end: no `--max-attack-time`, `-S paranoid` (the scanner's most thorough
setting). Three things were switched off in a scan-only WSGI entry point that
is not part of the repository, so that the scanner's requests reach the code
they are meant to test:

- the request limits (`signups.ratelimit`); otherwise the scanner is blocked
  after a few attempts. The limits themselves are tested in the test suite;
- for the public pages, the hidden anti-bot field. The scanner fills every
  field, so every booking, order and sign-up it sent was treated as a bot's and
  quietly not saved;
- sending emails (a dummy mail backend).

The scanner was given a fixed CSRF cookie (`-C "csrftoken=..."`, plus the
session cookie in the back office). Without it, the scanner's parallel first
requests each get a different CSRF cookie, keep only the last one, and every
form it then sends is refused with 403, which also produces a false
"CSRF token not properly checked" finding (see below).

The database held one row of each kind: a service with a variant, standby and
preparation time and two team members, a time-based price rule, a team
member's own price, a booking, a customer, a gift voucher (active), a promo
code, a package and a sold package, a gallery picture, a review, a waiting
list entry, an event with a sign-up, an absence, a closure, a payment, a staff
account and a group; on the final code also a product, a till receipt and a
visit today to settle at the till. So every list, add and change page existed,
at its real size.

### Public pages

```
wapiti -u http://127.0.0.1:8768/ --scope folder -S paranoid -C "csrftoken=..." \
  -s <a booking's page> -s <a gift voucher's page> -s <a package's page> -s <a waiting list entry> \
  -s <an event> -s <a sign-up's page> -s http://127.0.0.1:8768/events/ \
  -x "http://127.0.0.1:8768/admin/*" -x "http://127.0.0.1:8768/me/logout/" \
  -m backup,cookieflags,crlf,csp,csrf,exec,file,htaccess,http_headers,information_disclosure,\
inconsistent_redirection,ldap,methods,permanentxss,redirect,shellshock,sql,stacktrace_disclosure,\
timesql,upload,xss,xxe,https_redirect,unsecure_password
```

On the final code: 86 pages and forms, every module to the end. The server
answered 83,982 requests (200, 302, 403 for payloads in the CSRF token, 404
for the backup and `.htaccess` probes, 405, 301) and none with a server error.
73 requests with an address longer than 4,094 bytes were refused by gunicorn
with 400 before the app saw them (see "Public forms that save"). One request
was skipped: the XXE module's out-of-band check (see "What went wrong").

| Finding | Level | Count | What it is |
|---|---|---|---|
| Unencrypted Channels | 1 and 2 | 5 | The scan's plain HTTP; see "Through Caddy with TLS" |
| Secure flag not set (`csrftoken`, `django_language`) | 1 | 2 | The same |
| OPTIONS answered with 405 | 0 (info) | 21 | Expected; only GET and POST are served |

### Public forms that save

The scanner fills a form with its own values: a text field gets `default`,
and of several submit buttons it takes the first. On the gift voucher form that
is the preview button, and on the booking form `default` is not a valid
promo, voucher or package code. So in the run above every booking and voucher
order stopped at the form check, and the code that saves them was never
reached. This run fixed that: the three forms that save what a visitor types
(booking, gift voucher order, review after a visit) were given values that
are accepted (no preview, empty codes, a real phone number, the terms
accepted), and each module then puts its payloads into one field at a time.
After each booking the scan's bookings were cancelled again and after each
review the review was moved to a copy of the visit, so that the time stays
free and the visit can be reviewed again. The booking rules that cap how many
open, upcoming and unfinished bookings one customer and one network may hold
(`salon/booking.py`) were raised as far as they go, for the same reason. All
of this happens in the scan-only entry point, not in the app; the caps
themselves are tested in the test suite.

Modules: xss, permanentxss, sql, timesql, exec, file, crlf, ldap, csrf,
redirect, stacktrace_disclosure.

| Run | Forms | Modules | Saved during the run | Findings |
|---|---|---|---|---|
| pub2 | booking, gift voucher order, review | all eleven above | 1,592 voucher orders; 6 bookings, then the booking caps (not yet raised) refused the rest with a form message; the review form was not attacked (see below) | none |
| pub2c | booking, review | all eleven above | about 2,600 bookings and 300 reviews | none |
| pub2d | booking, gift voucher order, review | sql, csrf | 155 bookings, 118 voucher orders, 22 reviews; nothing skipped | none |

What the first run showed, and what the next two changed:

- **Booking caps.** After six bookings every further one was refused with a
  form message, so the payloads stopped reaching the code that saves. For
  pub2c the caps were raised as described above.
- **The review form was skipped.** The crawl's own post of the review form had
  been saved and redirected back to the same address. The scanner takes such
  an answer for a redirect to a folder and does not attack the form. In
  pub2c's copy of the crawl the stored answer was replaced with the form page.
- **The unchanged form could not be sent.** The form bodies had been rewritten
  with accepted values, but the stored requests kept the `Content-Length` of
  the crawl's own values, so the scanner's HTTP client refused to send the
  form unchanged (the body did not match the declared length). wapiti
  counts that as "skipped due to network issues": two requests in the sql
  module and two in the csrf module, in pub2, in pub2c and in a rerun of
  those two modules after pub2 (pub2b). That unchanged request is the sql
  module's reference for its blind (true or false) comparison, and without
  it the module leaves that comparison out for the form; for the csrf module
  it is the post with the right token. Every
  request with a payload was sent. pub2d ran both modules again with the
  header left out, so that the client works it out. The CSRF check of the
  three forms was also tried by hand: with the right token the post is saved
  (302), with the token `wapiti` it is refused (403).

In pub2 and pub2c three of the xss module's requests had an address longer
than 4,094 bytes, which gunicorn refuses with 400 before the app sees them.
That is gunicorn's default limit, and gunicorn is also the server the app
runs on in deployment (`entrypoint.sh`). wapiti records these as answered,
not skipped.

### Back office, signed in

Signed in as a superuser, the role that sees every back-office page.

**Crawl.** With the passive modules (cookieflags, csp, http_headers,
information_disclosure, inconsistent_redirection, stacktrace_disclosure,
https_redirect, unsecure_password): 2,135 pages and forms. The back office
shows the same form under many addresses (sorting, filters, pop-ups, one page
per row), so one of each was kept: one per address (with row numbers treated
as the same address) and set of field names, each form with all its fields.
That left 367 pages and forms.

**Attacks.** Every attack module ran on those 367 (`--skip-crawl -m <modules>`),
spread over several runs so they could run side by side. 33 of the 367 were
passed over by every module without a request: forms that the crawl had posted
and that answered with a redirect to their own address, which wapiti does not
attack (see "The scanner passed over forms that redirect to themselves"
under "What went wrong"). They were attacked later, on the many-salons
deployment.

| Run | Modules | Skipped requests | Findings |
|---|---|---|---|
| A | crlf, redirect, csrf | none | none |
| A2 | xss, permanentxss (run A's own pass at these skipped 280 requests, all in permanentxss) | none | none |
| B | file | none | none |
| B3 | exec (with the matching fix described below; B2 before it was stopped) | none | none |
| C, then C3a to C3d | timesql: C covered the GET pages and the first 57 forms; C3a to C3d covered the other 28 forms and, again, the 104 GET pages C had covered during the overload | none in C3a to C3d (C was stopped before wapiti counts, see below) | none |
| C2 | xxe, ldap | 1, the XXE module's out-of-band check (see below) | none |
| E | backup, htaccess, methods, shellshock, upload | none | OPTIONS answered with 405 (info) |
| F1 | sql | none | the `_facets` false positive (see below) |

Each of these reports also repeats two notes from the crawl: "Secure flag not
set" (level 1) on the session and CSRF cookies, which is about the scan's
plain HTTP. Run C first also ran sql, xxe and ldap, during the worst of the
overload; those passes were replaced by F1 and C2, which ran in full (see
"Findings and what they were"). The timesql module sends one request at a
time, so C's pass took hours. It was stopped at the 58th form and the rest was
split over four runs side by side, together with the pages C had attacked
while gunicorn's workers were being killed (14:26 to 14:36 UTC), in case a
request was lost there. C3a to C3d attacked all 132 of their targets (each
session's attack log lists every one), skipped nothing and reported nothing,
and the server logged no error while they ran. Up to where it stopped, C had
reported nothing for timesql (its session holds no timesql finding). wapiti
counts skipped requests only at the end of a module, so C's count is not
known; gunicorn logged no worker timeout outside 14:06 to 14:31 UTC, so no
request was dropped by the server after that window.

The pages added last (the till, products, gift voucher designs and the
salon's own voucher amounts, and the team accounts' new role) were scanned
again on the final code, each section with every module from its own crawl.
So were the account pages, which the runs above leave out (see below), in
three runs of their own with sessions kept in signed cookies (see "What went
wrong"):

| Run | Part | Pages and forms | Skipped requests | Findings |
|---|---|---|---|---|
| g1 | the public gift voucher pages, signed out | 10 | 1, the XXE module's out-of-band check | the CSRF false positive (see below); plain-HTTP notes; OPTIONS (info) |
| g2 | the till: sales, receipts, cancelling, the day's takings | 195 | 1, the same | plain-HTTP notes; OPTIONS (info) |
| g3 | products | 100 | 1, the same | plain-HTTP notes |
| g4 | gift vouchers and their designs | 113 | 1, the same | plain-HTTP notes |
| g5 | salon settings, with the voucher amounts | 137 | 1, the same | plain-HTTP notes |
| g6 | team accounts and their roles | 42 | 1, the same | plain-HTTP notes |
| d1 | the account list, the two other accounts and their password pages, the add form | 245 | 1, the same | plain-HTTP notes; the path false positive (see below) |
| d3 | the scanner's own password page | 2 | 1, the same | plain-HTTP notes |
| d2 | the sign-in page, signed out | 2 | 1, the same | plain-HTTP notes |

"Plain-HTTP notes" are "Unencrypted Channels" (levels 1 and 2), "Secure flag
not set" (level 1) and, on the password forms, "Cleartext Submission of
Password" (level 3): all about the scan's plain HTTP, see "Through Caddy with
TLS". In every signed-in run the scanner stayed signed in to the end (its
last requests got the pages, not the sign-in page), and the server answered
no request with a server error.

Not attacked, and why:

- Sign-out: it would end the scan's session.
- The delete pages: Django's own delete view, where a POST deletes the row
  that the other pages are tested with. Who may delete follows the same
  permission checks as changing, which the tests cover
  (`tests/test_admin.py`, `tests/test_tenancy.py`).
- List addresses with three or more filters at once, and the "back to the
  list" filter that change pages carry: the same list page with more values;
  the list with no, one and two filters was attacked.
- The scanner's own account (its password and its rights). The other
  account, the account list, the add form, the scanner's own password page and
  the sign-in page (signed out) were scanned in three separate runs with every
  module, listed above.

**Result.** Over all back-office runs, no finding is a vulnerability. The
reports at level 2 or above are the `_facets` SQL injection false positive,
run C's reports from the overload (each run again on its own: nothing), the
CSRF false positive of g1 (on the public voucher pages), and the plain-HTTP
notes; each is described under "Findings and what they were". The only
server errors were the 24 answered while gunicorn's workers were killed
during the overload and the package list bug fixed in 96b6420 (see "What went
wrong"). Django refused what it cannot accept with 400 (a `_to_field` that
names a field the pop-up may not use) and 403 (a wrong CSRF token); those are
refusals, not errors.

### Through Caddy with TLS

The same app (final code) behind Caddy with this repository's `Caddyfile`,
unchanged except for the address of the app and a local certificate
authority, at `https://localhost`, with `TRUST_PROXY=1`. Passive modules
(cookieflags, csp, http_headers, https_redirect, information_disclosure,
inconsistent_redirection, unsecure_password, stacktrace_disclosure):

| Run | Pages and forms | Findings |
|---|---|---|
| `https://localhost/`, the public pages | 55 | none |
| `https://localhost/admin/`, signed in | 2,504 | none |
| the password change, set-password and sign-in forms over `https://`, each on its own | 3 | none |
| `http://localhost/` | 1 | two, level 1 (low): the redirect has no `X-Frame-Options` and no `X-Content-Type-Options` |

(The add-account form was part of the signed-in run. A separate run on it
alone started after the set-password run, which had saved a new password for
the other account and so, as Django does, replaced the session: it was signed
out, and its two findings, level 1, are about the empty, already expired
`sessionid` cookie Django sends to remove a session that no longer exists.
That cookie has no value to protect.)

Plain `http://` is answered by Caddy with a permanent redirect (308) to
`https://`, before the app is reached; that redirect is the one page of the
last run, and it has no content to frame or to sniff. Every response from the
app carries `Strict-Transport-Security`, both headers above and the content
security policy, and every cookie it sets is `Secure` and `HttpOnly` (apart
from the empty, expired one just described).

This is why the plain-HTTP runs above report "Secure flag not set" (level 1)
and "Unencrypted Channels" (level 2) on cookies, and "Cleartext Submission of
Password" (level 3) on the password forms: they describe the scan's plain
HTTP, not the app as it is run. Over `https://` none of them occurs.

### Findings and what they were

Every finding of every run, and what it was. wapiti's levels are 0 (info),
1 (low), 2 (medium), 3 (high) and 4 (critical); every finding at level 2 or
above turned out to be a false positive or a property of the scan's plain
HTTP, which does not occur over HTTPS.

**SQL injection through `_facets` (level 4, run F1): a false positive.** The
scanner reported the list of services, posted to
`/admin/salon/service/?_facets=" OR 56=56-- `. Django only checks whether
`_facets` is present in the address (`django/contrib/admin/views/main.py`,
`IS_FACETS_VAR in request.GET`); its value never reaches a query. The server's
log shows why the scanner saw a difference: the "false" variants got the form
back (its rows had just been changed by other attacks running at the same
time), and the two "true" variants were sent a few seconds after other attacks
had changed the rows back, so the form was valid and saved. Sent again to an
idle copy, the original request, two "false" and two "true" variants got the
same answer, word for word, and the sql module run alone on that address (one
request at a time, 349 form posts) reported nothing.

**SQL injection (level 4, five) and server errors in the XXE module (level 3,
seven), run C.** Run C ran while the machine was most overloaded (see the next
section): 16,970 of its SQL injection requests were given up by the scanner,
and the seven server errors are seven of the 24 requests during which a
gunicorn worker timed out reading the request from the scanner. Its sql, xxe
and ldap modules were therefore run again in full (F1, C2) with nothing
skipped: C2 found nothing but the plain-HTTP cookie notes, F1 only the
`_facets` false positive above. In addition, each of C's five SQL injection
reports was run again on its own, on an idle server with the final code
(the sql module only, one request at a time). The four pages were the employee add form (the `_to_field` parameter),
the employee change form (the name), the package add form (the price) and the
service list (two `is_active` columns, one run). None was reported again and
nothing was skipped. The service list's form, though, was passed over without
a request, like the forms described under "The scanner passed over forms that
redirect to themselves"; it was attacked later on the many-salons deployment,
with the same columns, signed in as a salon's owner, and the sql module
reported nothing there either. The server answered 2,487 requests without a
server error. 46 were refused with 400, because `_to_field` named a field that does
not exist (Django's `DisallowedModelAdminToField`, logged as a security
warning). The rest got 200, 301, 302 or 403.

**"CSRF token not properly checked" (level 2, run g1): a false positive.** In
the first run on the gift voucher pages the scanner's parallel first requests
each received a different CSRF cookie and it kept the last one, so 6,867 of
its form posts were refused with 403 because the token did not match the
cookie. The CSRF module compares a post with the right token to one with the
token `wapiti`; both were refused, the answers were identical, and it reported
the token as unchecked. Reproduced by hand: with matching cookie and token
Django answers 200, with the token `wapiti` 403; with another cookie both get
the same 403. With a fixed cookie the module reports nothing (all public runs
above).

**"Information Disclosure - Full Path" (level 1, two, run d1): the
scanner's own input.** The file module had posted
`C:\Windows\System32\drivers\etc\services` (and the same with `::$DATA`)
as the groups of an account; Django answered with the form and the message
`„C:\Windows\System32\drivers\etc\services“ ist kein gültiger Wert.` (the
value, escaped, is not a valid choice), and the passive module saw a Windows
path in it. Nothing was saved, and the app runs on Linux. Reproduced by hand.

**"Unencrypted Channels" (level 2), "Cleartext Submission of Password"
(level 3), "Secure flag not set" (level 1).** About plain HTTP, which the scans
used; with TLS none of them occurs (previous section).

**"Resource consumption" (level 2, run A): a request that timed out.** A post
of a short cross-site scripting payload to the service form, during the
overload (run A ended at 14:21 UTC, inside the period described in the next
section). Run again in full (A2: xss and permanentxss on all 367 pages and
forms, nothing skipped), it reported no timeout, and the server answered every
request without a server error.

**OPTIONS answered with 405 (level 0, info).** Expected; only GET and POST are
served.

Django answers some payloads with 400 (for example an unknown field name in
the `_to_field` parameter of a pop-up) or 403 (a wrong CSRF token, a page the
role may not see); these are refusals, not errors.

### What went wrong during the scans, and what was done about it

**The machine was overloaded.** The scans ran on four processor cores,
several runs and servers side by side, at a load of 12 to 16. The scanner gives
up on a request that takes longer than its timeout and counts it as "skipped
due to network issues"; every run that skipped requests was run again in full
(A2 for A's cross-site scripting, F1 and C2 for C's SQL injection, XXE and
LDAP modules, and C3a to C3d for the part of C's timesql pass that ran during
the overload). Between 14:06 and 14:31 UTC, gunicorn's workers (60-second
timeout) were killed 52 times while still reading a request from the slowed
scanner; 24 of those requests were answered with HTTP 500. The tracebacks end
in reading the request (`gunicorn/http/body.py`, `unreader.py`), not in the
app. In the server logs kept for these runs, the only other server error is
one at 12:21 UTC, before 96b6420: the package list bug that commit fixed.

**Writes failed with "database is locked".** Under the back-office scan's load
SQLite gave up after its default five-second wait. Fixed in 18da63f
(write-ahead log, 20-second wait); the runs were repeated afterwards.

**A slow client kept a worker busy.** The same timeouts showed that a client
sending its request slowly holds one of the app's workers as long as it
likes. Fixed in 0f1e927: Caddy reads each request in full before passing it
on and drops clients that send too slowly. The scans went straight to
gunicorn, so they still show the effect; with Caddy in front, as deployed,
they would not.

**The scanner lost its session in the account pages.** When a superuser
sets another account's password, Django gives the session a new key (so a
stolen session cookie stops working); the old key is deleted. The scanner
kept sending the old cookie, so after its first valid password post the rest
of the run was signed out. The three account runs were repeated with sessions
kept in signed cookies (a scan-only setting), where the old cookie stays
valid.

**Default values and the hidden anti-bot field kept forms from saving.**
Described above under "Public forms that save"; fixed with the anti-bot field
off and the separate run with accepted values.

**The exec module spent seconds on every answer of a large page.** Two of
its detection rules are regular expressions made only of lookaheads
(`(?s)(?=.*PATH=...)(?=.*PWD=...)(?=.*HOME=...)`); wapiti searches them at
every position of the answer, which takes 1.5 seconds on the 48 kB service
form and 6 seconds on the 97 kB salon settings form, for each of 14 payloads
and each field. Run B2 slowed to about one request a second and was stopped
after two hours. In the copy of wapiti used here those two rules are matched
at the start of the answer instead, which gives the same result (a pattern
made only of lookaheads matches somewhere if and only if it matches at the
start; checked on 8,000 samples, 151 of them matches) in a fraction of a
millisecond. The exec module was then run again from the beginning (B3), and
the final-code run of the salon settings (g5) was restarted with it.

**The scanner passed over forms that redirect to themselves.** Found after
these runs, in wapiti's source. Before attacking a stored page or form, every
module checks the answer the crawler got for it, and leaves the target out if
that answer was a redirect to the same address (wapiti 3.3.6,
`Attack.must_attack`, which takes it for a redirect to a folder). The crawler
posts every form it finds, with the names of all its submit buttons, so in the
back office a change form is saved as with "Save and continue editing" and
comes back to its own address, and a list's action form does the same. The
target is then still recorded as attacked in the session, and the report does
not mention it. This is the same cause as the public review form under
"Public forms that save", which was found and handled there but not looked for
in the back office. In the back-office runs it hit 33 of the 367 targets: the
action forms of 18 lists and 15 change forms. In the later runs it hit 10 more
(the account list in d1, the till's sale list in g2, the product list and two
product change forms in g3, the gift voucher list and a voucher's change form
in g4, the team membership list and change form in g6, and the service list in
the rerun of run C's SQL injection reports), and in the public run four (a
booking's cancel form, a sign-up's two forms and the waiting list entry's
leave form). Each of them was attacked with every module later, on the
many-salons deployment, where the same code runs (see "Forms the scanner had
passed over" there).

**The XXE module's out-of-band check could not run.** After its attacks the
module asks its own server (`wapiti3.ovh`) whether a payload called it back;
that server cannot be reached from the scan machine, which wapiti counts as
"1 request skipped". The app parses no XML (no `xml`, `lxml`, `minidom` or
`sax` import), so there is nothing such a payload could reach.

## Stored cross-site scripting sweep

The scanner can only look for stored payloads on pages it already knows, so a
booking or a gift voucher made in a scan is never shown to it, and the back
office is not part of the public scan. `scripts/xss_sweep.py` checks the
other way round: it writes `"'><xz f=N>` (N names the field) into every
free-text field of every record in a copy of the database, then follows the
links of the public pages, the customer pages (signed in as a customer) and
the whole back office (signed in as a superuser), and looks for the probe
unescaped.

```
cp db.sqlite3 /tmp/sweep.sqlite3
DATABASE_URL=sqlite:////tmp/sweep.sqlite3 python scripts/xss_sweep.py --overwrite-this-database
```

On a copy of the scan database (final code): 83 text fields probed, 573 pages
fetched (33 public, 26 customer, 514 back office), no server error, and no
probe unescaped. 79 of the 83 fields were shown, escaped, on at
least one page. The four that were not shown on any page are internal: the
fingerprints a booking and a waiting list entry keep for the request limits,
and the list of service numbers a waiting list entry is for. Emails are sent as
plain text only, so they cannot carry markup either.

## The Docker deployments, run live

Both compose files were started as shipped, from images built from this
repository, and used through Caddy over `https://`:

- `compose.yaml`, one salon: the app (gunicorn), the jobs container, Caddy,
  SQLite in a volume;
- `compose.multi.yaml`, many salons: the app, the jobs container, Caddy with
  certificates on demand, PostgreSQL 17.12.

Two things differed in the test environment, both outside the repository:

- The test machine could not reach Debian's package mirrors, so the image was
  built from the same Dockerfile without its `apt-get` step. The Python
  packages in the image (Django 5.2.20, gunicorn 27.0.1, Pillow 13.0.0,
  psycopg 3.3.10, whitenoise 6.12.0, dj-database-url 3.1.2, asgiref 3.13.0,
  sqlparse 0.6.1): pip-audit, "No known vulnerabilities found". The operating
  system packages of the base image were not scanned; the shipped Dockerfile
  upgrades them on every build, so rebuild the image regularly.
- No public certificate authority issues certificates for `.localhost`
  names, so Caddy used its own (`issuer internal` added to the `on_demand`
  block of a copy of the Caddyfile). The rest of both Caddyfiles was as
  shipped.

What was seen:

- **One salon.** The certificate is valid for the configured name; plain
  `http://` is redirected to `https://` (308); every page sends
  `Strict-Transport-Security`, the content security policy,
  `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`,
  `Referrer-Policy` and `Cross-Origin-Opener-Policy`; the main pages answer
  200; the jobs container runs.
- **Many salons.** The database is created on PostgreSQL at start; three
  salons, one under its own domain, each address serving its own salon.
  Before Caddy requests a certificate it asks the app
  (`/_internal/tls-check`): yes for the salons, their own domain and the
  platform, no for any other name under the platform's domain, so no
  certificate is issued and the connection fails for a name that belongs to
  no salon.
- **Every feature**, used through its pages as a customer, an owner and a
  staff member, and every booking setting: see "Checked on a running
  deployment" in `docs/feature-checklist.md` (67 and 13 checks, all passed).

### Salon isolation, checked live

`scripts/live/iso_check.py` on the many-salons deployment, signed in as each
salon's owner, as a manager and as a staff member:

| Check | Count | Result |
|---|---|---|
| Back-office pages read (every link reachable from the back office, 3 owners, a manager, a staff member) | 1,595 | none shows another salon's customers, bookings, team, vouchers or names; none answers with a server error |
| Searches in the back office for another salon's records | 92 | nothing found |
| Another salon's records opened by their number (change, history and delete pages) | 1,122 | all refused (302, 403 or 404) |
| A salon's login cookie sent to another salon's address | 6 | not signed in |
| An owner's password at another salon's address | 6 | refused like a wrong password |
| Another salon's booking and gift voucher links at a salon's address | 24 | 404 |
| Add forms posted with another salon's records as choices | 7 | refused, nothing saved |

**Built again after the scans.** On 10 December, after the last scan run, the
many-salons deployment was built again from the repository as committed
(6fd7210: the app's code is that of every run above; the deployment's only
change since is the keep-alive fix, 8a5fcc0), with the shipped entry point,
gunicorn settings (`--keep-alive 75`) and Caddyfile (`keepalive 60s` to the
app; only `issuer internal` added), and started on an empty database.
`scripts/live/setup.sh` filled it, and the three live checks were run again:
the feature walkthrough (67 checks), the booking settings (13) and the
isolation check above (the same counts), all passed. Form posts sent through
Caddy after idle pauses of 2, 2.01, 59.99, 60.01, 74.99 and 75.01 seconds,
four rounds, got 24 answers from the app (403, no CSRF token sent) and no 502;
Caddy logged no error.

It was built once more from the final code (33b3ff1: the jobs container's
wait for the migrations, the review rules page, the count of chosen
services, and the live scripts' one-salon mode), again on an empty
database, and filled and checked with that commit's own scripts: the
walkthrough (67), the booking settings (13) and the isolation check (the
same counts: 1,595 back-office pages, 92 searches, 1,122 records by id, 6
cookies, 6 sign-ins, 18 booking links, 6 voucher links, 7 forms) all passed.
The app answered no request with a server error, Caddy logged no error, and
the jobs container's first round ran without error.

**One salon, built again on the final code.** On 10 December the one-salon
deployment (`compose.yaml`, project `single`, `SITE_DOMAIN=termine.localhost`,
the Caddyfile as shipped) was built from the repository as committed
(7376dd4) and started on an empty database: one salon (made by the
migrations), no accounts, no bookings. `scripts/live/setup_single.sh` filled
it, and the walkthrough (67 checks) and the booking settings check (13) were
run with `LIVE_MODE=single`: all passed. The first such run found that the
jobs container started its first round before the tables existed (fixed, see
"Bugs found"); since then its first round runs without error. Plain
`http://` is redirected to `https://` (308); TLS 1.3 and 1.2 are accepted and
1.1 refused; the certificate is valid for the name; a connection for another
name gets no certificate, and a request with another `Host` header gets
Caddy's empty answer without reaching the app; the salon page and the review
rules page carry the security headers listed above. Form posts sent through
Caddy after idle pauses of 2, 2.01, 59.99, 60.01, 74.99 and 75.01 seconds,
four rounds, with no other traffic: 24 answers from the app (403, no CSRF
token sent), no 502.

The two pages changed after the scans (the new review rules page, and the
salon page, which now shows how many services are chosen) were scanned on
that deployment over `https://` with the module list of the public run:
574 requests, answered with 200, 400 (a NUL character in the address, see
"Bugs found"), 403 (posts without a CSRF token), 404 (backup file probes) and
405 (OPTIONS); no server error. Findings: OPTIONS answered with 405 (info).
One request per page was skipped: the XXE module's out-of-band check, as in
the public run.

### wapiti on the many-salons deployment

The same deployment (image, PostgreSQL, Caddy with its TLS and headers),
with the app started through a scan-only entry point mounted into the
container, as in the scans above: request limits and the hidden anti-bot
field off, no emails sent. Every module, `-S paranoid`, no time limit,
over `https://` through Caddy:

```
wapiti -u https://beauty.salons.localhost/ --scope folder -S paranoid -C "csrftoken=..." \
  -s "https://beauty.salons.localhost/waitlist/?s=13&e=any&d=2026-12-12" -s <booking, vouchers, packages, reviews, sign-in> \
  -x "https://beauty.salons.localhost/admin/*" -x "https://beauty.salons.localhost/me/logout/*" \
  -m backup,cookieflags,crlf,csp,csrf,exec,file,htaccess,http_headers,information_disclosure,\
inconsistent_redirection,ldap,methods,permanentxss,redirect,shellshock,sql,stacktrace_disclosure,\
timesql,upload,xss,xxe,https_redirect,unsecure_password
```

The back offices were crawled signed in (depth 5, without the log-out, the
own password change, list filters carried along and addresses with three or
more parameters), then cut to one target per page and form as described
under "Back office, signed in", and attacked with `--skip-crawl`. The pages
behind the links a salon sends (a booking, a gift voucher, a sold package, a
waiting list entry, an event sign-up) were crawled from those links, signed
in as a customer, and attacked the same way.

| Run | Signed in as | Pages and forms | Findings |
|---|---|---|---|
| A salon's public pages, among them the waiting list for a fully booked day, the booking, gift voucher, package and review pages and the sign-in by email | nobody | 64 pages and forms | none; OPTIONS answered with 405 (info) |
| The platform's pages (the salon directory with its search) | nobody | 6 | none; OPTIONS 405 (info) |
| The waiting list form with accepted values (see below) | nobody | 1 form | none; nothing skipped |
| The pages behind a salon's links: a booking with its move, review and calendar pages, a gift voucher, a sold package, a waiting list entry, an event's sign-up page with its confirmation and change pages; and the customer area | a customer | 81 (50 pages, 31 forms) | "SQL injection" (level 4, seven) and "LDAP injection" (level 4, two): false positives, see below; OPTIONS answered (info) |
| The event pages again, after the event had been made again (see "The crawler deleted records and changed accounts") | a customer | 11 (5 pages, 6 forms) | "Internal Server Error" (level 3, one): Caddy's 502, see below |
| The second salon's back office | its owner (not a superuser) | crawled 1,678, attacked 332 (254 pages, 78 forms) | "Information Disclosure - Full Path" (level 1, two): false positive, see below; "Internal Server Error" (level 3, 13): Caddy's 502, see below; OPTIONS answered (info) |
| The forms of that back office the scanner had passed over (see below) | its owner | 20 forms | the same "Full Path" false positive |
| The first salon's back office | a staff member | crawled 1,330, attacked 198 (171 pages, 27 forms) | none; OPTIONS answered (info) |
| The forms of that back office the scanner had passed over | the staff member | 7 forms | none |
| The first salon's opening hours, closures, absences, reviews, events and sign-ups (records the second salon does not have) | its owner | 16 forms | none |
| The platform's back office: accounts, groups, team memberships and salons | the platform's operator (a superuser) | crawled 3,737, attacked 103 (83 pages, 20 forms), and the change forms of an account, a team membership, a salon and a group made for the scan | none |

**The waiting list form, with values that are saved.** In the public run the
scanner filled the form with its own values (`default` as the phone number),
so the form refused every post and nothing reached the code that saves. For
this run the stored request was given a name, an address and a real phone
number, and the scan-only entry point moved the scanner's earlier entry to
another address before each new one (the list keeps one entry per address and
day). Every module that puts its payloads into the form's fields was run (xss,
permanentxss, sql, timesql, exec, file, crlf, ldap, csrf, redirect; xxe
replaces the whole body and upload needs a file field, and both had run on
this form in the public run). 1,585 entries were saved during the run, 315 of
them with a payload in the name; the phone and email fields refused every
payload with a form message. wapiti's cross-site scripting modules only send
their markup where they see their marker again, and a waiting list name is
shown in the back office only, so every payload of wapiti's own list
(`xssPayloads.ini`, 65 payloads, each also behind `"></a>` and `'>`) was then
posted into the name field by hand: 191 saved, 4 refused as longer than the
field's 200 characters. Signed in as the salon's owner, the waiting list and
the page of each of the 1,779 entries were then opened (all 200): every one of
the 362 names with `<`, `>`, `"`, `'` or `&` is shown escaped, none as it was
typed.

The first run of the platform's pages found the bug with NUL characters
described below (a server error for `?q=/etc/passwd%00`); every run in the
table ran on the fixed image. A second run, before the check was moved after
the CSRF check, reported "LDAP injection" (level 4) in the language form's
CSRF token: the payload with a NUL character got 400 and the others 403, and
the scanner took that difference for a sign of injection. There is no LDAP in
this app; since the move every one of them gets the same 403.

**Forms the scanner had passed over.** wapiti leaves out every stored form
whose crawl answer was a redirect to its own address (see "The scanner passed
over forms that redirect to themselves" under "What went wrong"). On this
deployment that hit 20 forms of the second salon's back office, 7 of the
staff member's and 8 of the link pages. Each of these sessions was copied,
the stored crawl answer of those forms replaced with the page as it is now
(fetched with GET), every other target marked as done, and every module run
again on the copy, so only those forms were attacked. The same was done for
the forms of the single-salon back office that had been passed over there and
whose kind the runs above did not cover:

- the first salon's opening hours, closures, absences, reviews, events and
  sign-ups (list actions, change and add forms), signed in as its owner,
  because the second salon has no such records; each change form on a record
  made again after the crawl (see "The crawler deleted records and changed
  accounts");
- the platform's lists of accounts, groups, team memberships and salons, and
  the change forms of an account, a team membership, a salon and a group,
  signed in as the platform's operator; the change forms on records made for
  the scan and used by nothing else.

Every form passed over in the single-salon scans (43 in the back office, 4 on
the public pages) is now covered, by kind: the change and list action forms
of bookings, customers, team members, packages, products, resources, sales,
services, service categories, gift vouchers and team memberships by the
second salon's owner; opening hours, closures, absences, reviews, events and
sign-ups by the first salon's owner; accounts, groups and team memberships by
the operator; a booking's cancel form, an event sign-up's two forms and a
waiting list entry's leave form in the link pages. The lists of promotion
codes, sold packages, gallery pictures and the waiting list, and a gift
voucher's change form, did not redirect to themselves here and were attacked
in the owner's run.

Some forms are large, and the timesql module sends its 217 payloads one
after the other into each field, waiting up to 61 seconds for an answer that
comes late. To finish in hours, the targets still open after the first runs
were split into copies of one form each, with at most ten fields attacked
per copy (the others left out with `--skip`), run side by side. The service
add form also opens as a pop-up (`?_to_field=id&_popup=1`), the same form
with two more fields; that copy was attacked on those two fields. A
booking's move form sends its time field once for each free time on the page
(35 times); the stored copies kept three of them (the first, the middle one,
and the last one, which the app reads).

The test machine restarted at 09:19 UTC, during the last runs. wapiti saves a
module's progress only when the module ends, so the runs then in progress were
started again from their saved sessions. The first attempt ran before the test
host names were set up again on the machine: the runs could reach nothing, and
three xss runs marked their six targets as attacked. They were stopped within
four minutes, the six marks were removed, and every run was started again with
the names in place. At the end, every stored target of every run had been
attacked by every module meant for it, counted per target across all copies of
each session.

The owner's and the staff member's sessions were still signed in at the end of
their runs. The XXE module's out-of-band check (one request per run) could not
reach its outside server and was skipped, as in the scans above. The staff
member's xss module was run a second time, recording what it skipped: one
request (a search of the sold packages list) lost its connection. Sent again
by hand it got 200 in 40 ms, with the payload escaped everywhere on the page.
The owner's xss module skipped 15 requests in its first 25 minutes, while the
app was busiest, and 13 of its posts got Caddy's 502 (see below). It was run
again on every target it had attacked by then and on the two forms with those
502s (the salon's settings and the till; the service add form, with the other
502s, was attacked to the end only in a later run, which skipped nothing),
recording what it skipped: one request (the services list sorted by a payload
in `o`) lost its connection. Sent again by hand it got 200 in 0.4 s; the
payload is on the page 11 times, each URL-encoded in a link, never as markup.
The operator's xss module skipped 2 requests and was run again the same way on
its targets (all but the three add forms of a salon, which a later run had
attacked without skipping anything): it recorded 5 requests that lost their
connection, four lists (the accounts list searched, sorted or paged by a
payload, the salons list sorted by one) and a team membership's change form
with a 3,804-character payload in `_changelist_filters`. The app's log shows a
200 answer to the salons list request; neither Caddy nor the app logged an
error. Sent again by hand, each got 200 in under 0.1 s, with the payload
escaped in the search box or URL-encoded in the page's links, never as markup.
200 requests to the same two lists from eight clients at once, with pauses of
up to 5.2 seconds on kept-alive connections, all got 200.

These are all of them, not a sample. wapiti does not say which requests it
skipped, so each run that skipped any was run again on all its targets with a
wrapper that records every request it fails to send; the seven requests those
second runs recorded (one, one and five) are the ones above, and each was sent
again by hand. The XXE module's out-of-band check is the only request left
unsent, because it needs an outside server.

**"Information Disclosure - Full Path" (level 1, owner's back office): the
scanner's own input**, as in the single-salon scan above: the file module
posted `C:\Windows\System32\drivers\etc\services` (and the same with
`::$DATA`) as the services of a new team member; Django answered with the
form and `„C:\Windows\System32\drivers\etc\services“ ist kein gültiger
Wert.` (the value, escaped, is not a valid choice). Nothing was saved.
Reproduced by hand.

**SQL injection in the booking move form (level 4, seven, link pages run):
a false positive.** The scanner reported the time (`t`) and the day (`d`) of
`/b/<link>/move/`, where a customer moves their booking. The app reads both
with Python's `datetime.fromisoformat` and `date.fromisoformat`
(`_parse_start` and `_parse_day` in `salon/views.py`): a value that is not a
date gets 400 (the time) or the page for today (the day), and only the parsed
date reaches the database, through Django's ORM; the app has no raw SQL.
While the scanner compared its "true" and "false" variants, six runs were
moving the same two bookings at once, and the scan-only entry point put each
booking back after every post, so the same request got different answers
from one moment to the next. On a booking no run touched, with a time at
which the salon is closed (so nothing moved), the original request, a "true"
and a "false" variant were each sent three times: with the payload in the
first copy of `t`, all nine answers were identical, word for word; with it in
the last copy (the one the app reads), all six got 400. For `d`, the "true"
and "false" answers differ only in the language form's hidden `next` field,
which repeats the page's address, escaped. The sql module, run alone on that
booking's two move forms (with and without `d`) one request at a time, sent
229 requests (137 answered 200, 46 with 400 for a payload in the time, 46
with 403 for a payload in the CSRF token), skipped none and reported nothing.

**LDAP injection (level 4, two, link pages run): a false positive.** The
app has no LDAP. The scanner reported the day (`d`) of a booking's move form
and the `action` of an event sign-up's change form. Its ldap module first
sends a harmless value (`nosuchvalue`) twice and goes on only if both answers
are the same; then a payload counts as a hit when its answer differs from the
harmless one. In the context "string equals" both payloads are "true" ones
(`*` and `*)` with a NUL character), so two answers that differ from the
harmless one are enough. A form page is never the same twice (Django masks
its CSRF token differently on every page), so the module only got that far
when the answer had no page: a redirect after the booking was moved, or after
the sign-up form was sent. The next answers then differed because the record
had changed in between: other runs were moving the same two bookings (as with
the SQL injection report above), and the event and its sign-ups were deleted
at 03:31 UTC, while this run was sending the payloads to the sign-up's form
(see "The crawler deleted records and changed accounts"). A payload with a NUL
character always gets 400 (see the bug with NUL characters below). Run alone,
one request at a time, on a sign-up made for the check (120 requests: 28
answered 200 or 302, 52 with 400 for a NUL character, 40 with 403 for a
payload in the CSRF token), the ldap module skipped nothing and reported
nothing. The same check on the two move forms (with and without `d`) of a
booking no other run touched sent 227 requests (53 answered 200, 134 with
400 for a NUL character or a time that is not a time, 40 with 403 for a
payload in the CSRF token), skipped none and reported nothing.

**"Internal Server Error" (level 3): Caddy's 502, see below.**

**"HTTP Methods" (info).** OPTIONS is answered: 405 on the salon's pages,
200 with `Allow: GET, HEAD, OPTIONS` on the back office's translation script
(`/admin/jsi18n/`). Nothing to fix.

The app's log has no answer with a status of 500 or above during these
runs. Django logged tracebacks for refused requests only: a changed
`_to_field` parameter in the back office (400) and pages a staff member may
not open (403).

**Caddy answered 14 posts with 502.** Between 01:56 and 05:37 UTC, Caddy
answered 14 form posts with "502 Bad Gateway" (the service add form, the till,
the salon's settings and a sign-up's page), and wapiti reported them as
"Internal Server Error" (level 3). The app never saw them: Caddy kept idle
connections to the app open for two minutes, gunicorn closed them after two
seconds, and when Caddy sent a post on a connection gunicorn had closed a
moment before, the connection was reset; Caddy does not send a post a second
time, so it answered 502. Reproduced outside the scan with the shipped
settings: 2 of 25 posts sent 2.01 seconds apart failed. Fixed in 8a5fcc0:
Caddy closes idle connections to the app after 60 seconds and gunicorn after
75, so Caddy always closes first. With these values, 24 posts sent 2, 2.01,
59.99, 60.01, 74.99 and 75.01 seconds apart all succeeded, and
`tests/test_deploy_config.py` checks that the two values stay in that order.
The scan's app ran with its own command line and kept gunicorn's two seconds,
so from 05:42 UTC on its Caddy closed idle connections after one second; from
then to the end of the last run (13:21 UTC), Caddy's log has no 502 and no
other error.

**The crawler deleted records and changed accounts.** The crawls on this
deployment first ran without the delete pages excluded, as the single-salon
crawls had them. The crawler posts every form it finds, Django's delete
confirmations included. As the second salon's owner, five delete
confirmations were stored and then attacked, and the first post of each
deleted its record (a service category, a resource, a customer, a service and
a product of that salon). The first salon's owner's crawl deleted that
salon's opening hours, its closure, its absence, 27 reviews and its event
with the sign-ups (03:31:50 to 03:32:08 UTC). Signed in as the platform's
superuser, the crawler posted four accounts' change forms with every box
ticked, which made those four accounts superusers from 03:33:15 to about
03:36 UTC, and it deactivated a fifth account and created a group. Each of
these is something the signed-in role may do (a salon's owner may delete the
salon's records, the platform's superuser may change any account), not a way
past a check. The crawls were stopped, the accounts were put back as they
were and the group deleted, and the deleted records were made again: the
event with the same link and its sign-ups, the opening hours, a closure and an
absence (not the 27 reviews; 83 others remained). Every run that used those
records or accounts in that time was run again. From then on the delete pages
were excluded, and the change forms of accounts, team memberships, salons and
groups were attacked only on records made for that and used by nothing else.
The three change forms whose records had been deleted were attacked again on
other records of the same salon.

One more such case came to light later. The crawler ticks every box of a
form, and an event's change form lists the event's sign-ups, each with a
"delete" box. The stored form therefore deleted the event's sign-ups whenever
a post of it was saved: at 06:02 UTC, in the first salon's owner's run, two
sign-ups whose pages the customer's runs were attacking. Those pages answered
404 until the sign-ups were put back as they were, at 06:51 UTC. The boxes
were taken out of the stored form (with the row of a sign-up the scanner had
made and that no longer existed), and what had run on those pages and on that
form in that time was run again: the timesql module on the event pages, the
xss module on the form. No other stored form of either deployment has a
ticked "delete" box (checked in every scan session).

**Every page read again as each role, after the attacks.** wapiti's cross-site
scripting modules look for their markers only on the pages they know, and a
payload saved by one role may be shown to another (a customer's name in a
salon's back office, a salon's text on its public pages). So after the last
run, every page stored by the crawls was read again signed in as each role,
and searched for what only a payload shown unescaped can leave in a page:
event handler attributes, `javascript:` addresses, `alert`, `prompt` or
`confirm` in an attribute, scripts other than the app's own data blocks, and
elements the app never uses:

| Signed in as | Pages read | Answers | Payloads shown unescaped | Server errors |
|---|---|---|---|---|
| The platform's operator | 3,221 | 3,221 × 200 | none | none |
| The second salon's owner | 248 | 240 × 200, 8 × 302 | none | none |
| The first salon's owner | 2,307 | 914 × 200, 1,393 × 302 | none | none |
| A staff member of the first salon | 171 | 166 × 200, 2 × 302, 2 × 403, 1 × 404 | none | none |
| A customer | 97 | 96 × 200, 1 × 302 | none | none |
| Nobody (signed out) | 56 | 52 × 200, 3 × 302, 1 × 404 | none | none |

Delete, sign-out and password pages were left out. Most redirects are pages
of records the crawls deleted (see above: the first salon's 27 reviews,
opening hours, closure and absence, and five records of the second salon),
which the back office answers with a redirect to its start page; the others
are by design: the language switch, a signed-out customer's account page
(to the sign-in), and the back office's add pages for bookings and sales
(to the app's own booking page and the till). The 403 are two pages a staff
member may not open (another team member's settings and a service), the 404
the reports page, which only owners and managers see, and the waiting list
opened without a service and a day.

## Bugs found and fixed by these scans

| Bug | Found by | Fixed in |
|---|---|---|
| The package form failed with a server error (HTTP 500) instead of showing a form error when the chosen service did not exist | back-office scan | f7dc9ce |
| The package list failed with a server error when a row's check named a column the list does not edit | back-office scan | 96b6420 |
| Adding a custom domain failed with a server error; the card guarantee's fee check sat in the wrong model | back-office scan | 96b6420 |
| Under load, writes failed with "database is locked" after SQLite's five-second wait | back-office scan | 18da63f |
| A client sending its request slowly kept one of the app's workers busy for as long as it liked | back-office scan | 0f1e927 |
| Language cookie without `HttpOnly`; static files without `X-Frame-Options` | public scan | 21cdd79 |
| gunicorn 27 failed to open its control socket (`/app` is read-only for the app user) | starting the deployment | 66cbfb1 |
| An owner opening their own team access got a server error (Django was given no field list for the read-only page) | isolation check | 66cbfb1 |
| A staff member opening a sold package got a server error (the read-only form has no package field) | isolation check | 66cbfb1 |
| A team member could sign in at another salon's address; they had no access there, but a session was opened | isolation check | 66cbfb1 |
| With PostgreSQL, a NUL character in a booking, voucher or package link, the salon directory's search or a form field ended in a server error (PostgreSQL refuses such text). Such requests are now answered with 400, after the CSRF check | scan of the platform pages | 66cbfb1, 3640d0d |
| Form posts sometimes failed with 502: Caddy kept idle connections to the app for two minutes, gunicorn closed them after two seconds, and a post sent on a connection gunicorn had just closed failed (Caddy does not send a post again) | scan of the many-salons deployment | 8a5fcc0 |
| On a new installation the jobs container ran its first round before the app container had created the tables; that round failed, and reminders started only ten minutes later. It now waits until the migrations are applied | starting the one-salon deployment again on an empty database | 40e3d3a |

## What these scans do not cover

- Business logic (who may see or change what) is covered by the test suite,
  not by these tools; see `tests/test_tenancy.py` and the other tests.
- Stripe and the SMS gateway were not called; their code was tested against
  recorded answers.
- The scans ran with the request limits turned off (so the scanner was not
  blocked); the limits themselves are tested in the test suite.
- The operating system packages of the Docker image were not scanned: the test
  machine could not reach Debian's mirrors, so the image was built without its
  `apt-get upgrade` step (see "The Docker deployments, run live"). Rebuild the
  image regularly so that step picks up the base image's security updates.
- Certificates from Let's Encrypt were not requested: the live test used
  `.localhost` names and Caddy's own certificate authority. Which names get a
  certificate was checked (`/_internal/tls-check`); the issuing itself is
  Caddy's.
