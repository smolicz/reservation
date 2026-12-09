"""Live check that salons on one installation cannot see or change each other's data.

Runs against the many-salons Docker deployment (through Caddy, HTTPS). For every pair of
salons A and B, signed in as A's owner on A's address:
  1. every back-office page reachable from A's admin is read; none may contain B's markers;
  2. each of B's records (change, history, delete pages) is opened by its id: never shown;
  3. A's session cookie is sent to B's address: not signed in there;
  4. A's password is tried on B's address: refused;
  5. B's booking and gift voucher links are opened on A's address: not found;
  6. A's add forms are posted with B's ids in every choice field: refused, nothing saved.
Prints one line per check group and exits 1 on any leak.

usage: python iso_check.py <root.crt> <passwords.txt> <seed.json> <folder with compose.multi.yaml>   (see README.md)
"""
import json
import re
import subprocess  # nosec B404 - fixed docker compose command only
import sys
from html import unescape
from urllib.parse import urljoin, urlparse

import requests

CA = sys.argv[1]
PW = dict(line.split() for line in open(sys.argv[2], encoding="utf-8"))
SEED = json.load(open(sys.argv[3], encoding="utf-8"))
SALONS = {
    "beauty": ("beauty.salons.localhost", "anna", "Beauty Studio"),
    "nails": ("nails.salons.localhost", "ben", "Nail Bar"),
    "lash": ("lash-lounge.localhost", "cleo", "Lash Lounge"),
}
problems = []
counts = {}


def note(group, ok, what):
    counts.setdefault(group, [0, 0])
    counts[group][0 if ok else 1] += 1
    if not ok:
        problems.append(f"{group}: {what}")


class Session(requests.Session):
    """Straight to the local Caddy (no proxy), with a time limit on every request."""

    def __init__(self):
        super().__init__()
        self.trust_env = False

    def request(self, *args, **kwargs):
        kwargs.setdefault("timeout", 120)
        return super().request(*args, **kwargs)


def session():
    s = Session()
    s.verify = CA
    return s


def reset_limits():
    """Clear the rate limit counters (in the database and the cache), so each sign-in below is judged on its own."""
    subprocess.run(["docker", "compose", "-p", "multi", "-f", "compose.multi.yaml", "exec", "-T", "app", "python",  # nosec B603 B607 - fixed command, no shell
                    "manage.py", "shell", "-c", "from django.core.cache import cache; cache.clear(); from signups.models import RateCounter; RateCounter.objects.all().delete()"],
                   cwd=sys.argv[4], check=True, capture_output=True)


def login(host, user, password):
    reset_limits()
    s = session()
    r = s.get(f"https://{host}/admin/login/")
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', r.text).group(1)
    r = s.post(f"https://{host}/admin/login/?next=/admin/", data={
        "csrfmiddlewaretoken": token, "username": user, "password": password, "next": "/admin/",
    }, headers={"Referer": f"https://{host}/admin/login/"}, allow_redirects=False)
    return s, r


def markers(slug):
    """Text that only appears on a page that shows one of this salon's records."""
    host, owner, name = SALONS[slug]
    tag = SEED[slug]["tag"]
    return [f"{tag} 0", f"{tag} 1", f"{tag} 2", f"{tag} Review", f"{tag} R.", f"{tag} Gutschein", f"Kommentar von {tag}",
            f"{owner}@example.ch", f"{slug}0@example.ch", f"{slug}r@example.ch", SEED[slug]["voucher_code"], host]


# Not followed: actions that change things, downloads, sorting and paging, and filter combinations
# or other days of the calendar and takings (each single filter and each page is still read).
SKIP = re.compile(r"/(logout|password_change|delete|jsi18n)/|/cancel/|\.(csv|ics)$|[?&](_changelist_filters|o=|p=)|\?[^#]*&|[?&](d|day|date|from)=")


def crawl(s, host, limit=4000):
    """Every admin page reachable from the index (GET only, nothing deleted or cancelled)."""
    start = f"https://{host}/admin/"
    seen, queue, pages = set(), [start], {}
    while queue and len(pages) < limit:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        r = s.get(url, allow_redirects=False)
        pages[url] = r
        if r.status_code != 200 or "text/html" not in r.headers.get("content-type", ""):
            continue
        for href in re.findall(r'href="([^"#]+)"', r.text):
            u = urljoin(url, unescape(href))
            p = urlparse(u)
            if p.netloc == host and p.path.startswith("/admin/") and not SKIP.search(u) and u not in seen:
                queue.append(u)
    return pages


OBJ = re.compile(r"^/admin/(\w+)/(\w+)/(\d+)/change/$")

sessions, objects = {}, {}
for slug, (host, owner, _name) in SALONS.items():
    s, r = login(host, owner, PW[owner])
    note("sign-in of each owner on their own salon", r.status_code == 302 and "sessionid" in s.cookies, f"{owner} at {host}: {r.status_code}")
    sessions[slug] = s
    pages = crawl(s, host)
    objects[slug] = sorted({(m.group(1), m.group(2), int(m.group(3)))
                            for u in pages for m in [OBJ.match(urlparse(u).path)] if m})
    for url, r in pages.items():
        note("back-office pages answered without server error", r.status_code < 500, f"{url} -> {r.status_code}")
    others = [m for o in SALONS if o != slug for m in markers(o)]
    for url, r in pages.items():
        leaked = [m for m in others if m and m in r.text]
        note("back-office pages of one salon show nothing of another", not leaked, f"{url} shows {leaked}")
    # Searching for another salon's names finds nothing either.
    for app_model in {(a, m) for a, m, _ in objects[slug]}:
        for o in SALONS:
            if o == slug:
                continue
            r = s.get(f"https://{host}/admin/{app_model[0]}/{app_model[1]}/", params={"q": SEED[o]["tag"]})
            leaked = [m for m in markers(o) if m and m in r.text]
            note("searches in one salon find nothing of another", r.status_code < 500 and not leaked,
                 f"{host} {app_model} q={SEED[o]['tag']} -> {r.status_code} {leaked}")
    print(f"{slug}: {len(pages)} back-office pages read, {len(objects[slug])} records found", flush=True)

for user in ("mara", "sven"):
    host = SALONS["beauty"][0]
    s, r = login(host, user, PW[user])
    note("sign-in of the manager and the staff member", r.status_code == 302, f"{user}: {r.status_code}")
    pages = crawl(s, host)
    for url, r in pages.items():
        note("back-office pages answered without server error", r.status_code < 500, f"{user} {url} -> {r.status_code}")
        leaked = [m for o in SALONS if o != "beauty" for m in markers(o) if m and m in r.text]
        note("back-office pages of one salon show nothing of another", not leaked, f"{user} {url} shows {leaked}")
    print(f"beauty as {user}: {len(pages)} back-office pages read", flush=True)

for a, (host_a, owner_a, _) in SALONS.items():
    s = sessions[a]
    for b, (host_b, owner_b, _) in SALONS.items():
        if a == b:
            continue
        # 2. B's records by id, through A's back office.
        for app, model, pk in objects[b]:
            if (app, model, pk) in objects[a]:
                continue  # shared records, such as the signed-in user's own account
            for suffix in ("change/", "history/", "delete/"):
                url = f"https://{host_a}/admin/{app}/{model}/{pk}/{suffix}"
                r = s.get(url, allow_redirects=False)
                shown = r.status_code == 200 and any(m and m in r.text for m in markers(b))
                note("another salon's records cannot be opened by id", r.status_code in (302, 403, 404) and not shown,
                     f"{url} -> {r.status_code}")
        # 3. A's cookie on B's address.
        r = session().get(f"https://{host_b}/admin/", cookies={"sessionid": s.cookies.get("sessionid")}, allow_redirects=False)
        note("a salon's login cookie does not work at another salon", r.status_code == 302 and "/login/" in r.headers.get("location", ""),
             f"{owner_a}'s cookie at {host_b}: {r.status_code} {r.headers.get('location')}")
        # 4. A's password on B's address.
        s2, r = login(host_b, owner_a, PW[owner_a])
        signed_in = s2.get(f"https://{host_b}/admin/", allow_redirects=False).status_code == 200
        # A real refusal: the login form again (200), not the rate limit (429).
        note("an owner cannot sign in at another salon", r.status_code == 200 and not signed_in,
             f"{owner_a} at {host_b}: {r.status_code}, signed in: {signed_in}")
        # 5. B's public links on A's address.
        for token in SEED[b]["booking_tokens"]:
            r = session().get(f"https://{host_a}/b/{token}/", allow_redirects=False)
            note("another salon's booking links answer 'not found'", r.status_code == 404, f"booking of {b} at {host_a}: {r.status_code}")
        r = session().get(f"https://{host_a}/vouchers/{SEED[b]['voucher_token']}/", allow_redirects=False)
        note("another salon's voucher links answer 'not found'", r.status_code == 404, f"voucher of {b} at {host_a}: {r.status_code}")

# 6. A's add forms with B's ids in every choice field.
FIELD = re.compile(r'<select[^>]*name="([^"]+)"', re.S)
for a, (host_a, owner_a, _) in SALONS.items():
    s = sessions[a]
    b = next(o for o in SALONS if o != a)
    b_ids = {}
    for app, model, pk in objects[b]:
        b_ids.setdefault(model, []).append(pk)
    for app, model in sorted({(x, y) for x, y, _ in objects[a]}):
        url = f"https://{host_a}/admin/{app}/{model}/add/"
        r = s.get(url, allow_redirects=False)
        if r.status_code != 200:
            continue
        token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', r.text).group(1)
        selects = [n for n in FIELD.findall(r.text) if "__prefix__" not in n]
        for name in selects:
            target = name.split("-")[-1].rstrip("s")
            target = target.replace("_", "")
            candidates = [pk for m, pks in b_ids.items() if m == target or m.endswith(target) for pk in pks]
            if not candidates:
                continue
            data = {"csrfmiddlewaretoken": token, name: str(candidates[0])}
            before = s.get(f"https://{host_a}/admin/{app}/{model}/").text.count("/change/")
            r2 = s.post(url, data=data, headers={"Referer": url}, allow_redirects=False)
            after = s.get(f"https://{host_a}/admin/{app}/{model}/").text.count("/change/")
            # The field itself must be refused ("gültige Auswahl" / "valid choice"), not just the form.
            refused = after == before and (r2.status_code in (403, 404) or (
                r2.status_code == 200 and ("gültige Auswahl" in r2.text or "valid choice" in r2.text)))
            note("forms refuse another salon's records as choices", refused,
                 f"{url} {name}={candidates[0]} -> {r2.status_code}, list {before}->{after}")

for group, (ok, bad) in counts.items():
    print(f"{'PASS' if not bad else 'FAIL'}  {group}: {ok} checked" + (f", {bad} failed" if bad else ""))
for p in problems[:40]:
    print("  ", p)
sys.exit(1 if problems else 0)
