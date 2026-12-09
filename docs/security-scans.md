# Security scans

Results of automated security tools run against this code on 9 December 2026.
They are tool output, not a human review: they find known patterns and
known-vulnerable packages, and probe a running copy from outside. They do not
prove the absence of logic flaws. An independent review by a person before
going live is still recommended.

Each tool, and how to run it again, is below. Severity names are the tool's own.

| Tool | Version | What it looked at | Critical / high / medium left |
|---|---|---|---|
| bandit | 1.9.4 | all Python code (9,744 lines, tests excluded) | none |
| pip-audit | 2.10.1 | every installed package: the dependencies in `pyproject.toml` at their newest versions (Django 5.2.20, Pillow 13.0.0, gunicorn 27.0.1, psycopg 3.3.10, whitenoise 6.12.0, dj-database-url 3.1.2) and what they pull in | none |
| semgrep | 1.188.0, rules from semgrep-rules at 8eb1ac1 (5 Dec 2026) | Python, templates, Dockerfile, nginx config | none (151 findings, each checked in the code; none is a vulnerability) |
| Django `check --deploy` | Django 5.2 | settings, in single and multi mode | none |
| wapiti | 3.3.6 | the running site, from outside (public pages) | scan in progress; see below |
| Test suite | pytest | 278 tests, including tenant isolation and the rules in the README's security section | all pass |

## bandit

```
bandit -r . -x ./tests,./venv,./.venv
```

No findings. Three lines carry a reasoned exception (`# nosec`):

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

151 findings: 7 ERROR, 54 WARNING, 90 INFO. Each rule's findings were looked at
in the code:

| Rule | Count | Why it is not a vulnerability |
|---|---|---|
| `csv-writer-injection` (ERROR) | 1 | Every cell of `signups/penalties.py` goes through `_safe_cell`, which stops formulas. |
| `conflicting-path-assignment` (ERROR) | 3 | `config/urls.py`: `path("")` for the home page and `include("")` for the other pages share a prefix on purpose; Django tries them in order. |
| `nontext-field-must-set-null-true` (ERROR) | 3 | Optional picture fields (`blank=True`); Django stores an empty name, not NULL, for file fields. |
| `is-function-without-parentheses` | 31 | The `is_...` names are model fields and properties, not methods. |
| `var-in-href` | 11 | The links are built by the server (`reverse`, the map and WhatsApp addresses, uploaded picture addresses) or are the salon's website and social links, which must start with `https://` (`validate_social_url`). |
| `django-no-csrf-token` | 2 | Both forms contain `{% csrf_token %}`, inside a template tag the rule does not parse. |
| `unvalidated-password` | 2 | `tenants/admin.py`: the form's `clean` calls `validate_password` before `set_password`. |
| `no-csrf-exempt` | 1 | The payment provider's callback; it is checked by signature, time and amount instead. |
| `avoid-mark-safe` | 1 | `salon/seo.py`, escaped as described under bandit. |
| `dynamic-urllib-use-detected` | 2 | Fixed `https://` addresses (Stripe, the SMS gateway). |
| `return-not-in-function` | 2 | The rule misreads a `lambda` (a form field's `coerce`, an admin permission); there is no `return` outside a function. |
| `avoid-apt-get-upgrade`, `remove-package-cache` | 2 | Dockerfile style: the upgrade is deliberate (it takes the base image's security fixes), and the apt cache is already removed in the same step. |
| `dockerfile-source-not-pinned` | 1 | INFO. The base image is named by version, not by digest, so rebuilding picks up its security fixes. Pin a digest if builds must be reproducible. |
| `template-blocktranslate-no-escape`, `template-translate-as-no-escape` | 87 | INFO. The translated sentence itself is not escaped (the variables in it are). The translations are files in this repository, not anything visitors or salons type, so only a change to the code could put markup there. |
| `use-defusedcsv` | 2 | INFO. Covered by `_safe_cell`. |

semgrep could not parse 29 templates fully (custom template tags); bandit and the
tests cover the Python side of those pages.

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

The scan of the public pages was still running when this file was written; its
results will be added here. So far the server answered more than 150,000 attack
requests (SQL injection, cross-site scripting, command execution, file paths,
header injection, open redirects, XXE, backups, methods, cookies and headers)
without a single server error (HTTP 500) or error trace in its log.

## What these scans do not cover

- Business logic (who may see or change what) is covered by the test suite,
  not by these tools; see `tests/test_tenancy.py` and the other tests.
- Stripe and the SMS gateway were not called; their code was tested against
  recorded answers.
- The scan ran against a local copy with the request limits turned off (so the
  scanner was not blocked); the limits themselves are tested in the test suite.
