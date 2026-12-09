"""Stored-XSS sweep: proves that text people type is shown escaped on every page.

It writes an HTML break-out probe ("'><xz f=N>, N naming the field) into every free-text field of every record,
then follows the links of the public pages, the signed-in customer pages and the whole back office (as a
superuser), and reports any page that contains the probe unescaped. It also lists which fields were seen
(escaped) on at least one page, so a field that is never shown is visible as such.

THIS OVERWRITES EVERY TEXT FIELD IN THE DATABASE. Run it only on a throw-away copy, never on a live salon:

    cp db.sqlite3 /tmp/sweep.sqlite3
    DATABASE_URL=sqlite:////tmp/sweep.sqlite3 python scripts/xss_sweep.py --overwrite-this-database

Exit status 1 if a probe came back unescaped or a page failed with a server error.
"""
import os
import re
import sys
from collections import Counter, deque
from pathlib import Path
from urllib.parse import urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

LONG = "\"'><xz f={}>"  # leaves an attribute, then opens an element
SHORT = "\"'<xz{}>"  # for short fields
RAW = re.compile(r"<xz[ >0-9]")
ESCAPED = re.compile(r"&lt;xz(?: f=)?(\d+)")
# Not free text: values the app parses (time zone, language, colour, host names), keys and tokens used in links.
SKIP = {"slug", "token", "public_id", "password", "timezone", "time_zone", "language", "currency", "country",
        "domain", "host", "brand_color", "color", "colour", "username", "session_key", "key"}
SKIP_MODELS = {"auth.Permission", "contenttypes.ContentType", "sessions.Session", "admin.LogEntry"}


def probe_fields(apps, models, transaction, IntegrityError):
    names, done = [], Counter()
    for app in ("salon", "signups", "tenants", "auth"):
        for model in apps.get_app_config(app).get_models():
            if model._meta.label in SKIP_MODELS:
                continue
            fields = [
                f for f in model._meta.concrete_fields
                if isinstance(f, (models.CharField, models.TextField)) and not f.choices and not f.primary_key
                and f.name not in SKIP and not f.name.endswith("_url")
            ]
            names += [f"{model._meta.label}.{f.name}" for f in fields]
            for obj in model.objects.all():
                for f in fields:
                    n = names.index(f"{model._meta.label}.{f.name}")
                    limit = f.max_length or 10_000
                    if limit >= len(LONG) + 9:
                        value = LONG.format(n)
                    elif limit >= len(SHORT) + 6:
                        value = SHORT.format(n)
                    else:
                        continue
                    value = f"{value}{obj.pk}"[:limit]  # unique fields stay unique
                    try:
                        with transaction.atomic():
                            model.objects.filter(pk=obj.pk).update(**{f.name: value})
                        done[f"{model._meta.label}.{f.name}"] += 1
                    except (IntegrityError, ValueError) as exc:
                        print("could not set", model._meta.label, f.name, type(exc).__name__)
    return names, done


class Crawler:
    def __init__(self, host):
        self.host, self.seen_fields, self.status, self.raw, self.errors = host, Counter(), Counter(), [], []

    def links(self, html, base):
        for href in re.findall(r'(?:href|action|src)="([^"#]+)', html):
            parts = urlsplit(urljoin(base, href.replace("&amp;", "&")))
            if not parts.netloc or parts.netloc in (self.host, "testserver"):
                yield parts.path + (f"?{parts.query}" if parts.query else "")

    def crawl(self, client, starts, allow, limit=2500):
        seen, queue, fetched, variants = set(), deque(starts), 0, Counter()
        while queue and fetched < limit:
            url = queue.popleft()
            if url in seen or not allow(url):
                continue
            seen.add(url)
            if "?" in url:
                variants[url.split("?")[0]] += 1
                if variants[url.split("?")[0]] > 4:
                    continue
            response = client.get(url, HTTP_HOST=self.host)
            fetched += 1
            self.status[response.status_code] += 1
            if response.status_code >= 500:
                self.errors.append((url, response.status_code))
                continue
            if response.status_code in (301, 302) and response.get("Location"):
                queue.append(urljoin(url, response["Location"]).split(self.host, 1)[-1])
                continue
            if not response.get("Content-Type", "").startswith("text/html"):
                continue
            html = response.content.decode("utf-8", "replace")
            self.seen_fields.update(set(ESCAPED.findall(html)))
            for m in RAW.finditer(html):
                self.raw.append((url, html[max(0, m.start() - 120):m.end() + 40].replace("\n", " ")))
            queue.extend(link for link in self.links(html, url) if link not in seen)
        return fetched


def main():
    if "--overwrite-this-database" not in sys.argv:
        sys.exit(__doc__)
    import django

    django.setup()
    from django.apps import apps
    from django.conf import settings
    from django.contrib.auth import get_user_model
    from django.db import IntegrityError, models, transaction
    from django.test import Client

    from salon.models import Booking, Customer, PackagePass, Voucher, WaitlistEntry
    from signups import ratelimit
    from signups.models import Session, Signup
    from tenants.models import Tenant

    ratelimit._hit = lambda key, limit, window: True  # the sweep asks for many pages quickly
    ratelimit.used_up = lambda key, limit: False
    names, done = probe_fields(apps, models, transaction, IntegrityError)
    print(f"probe written into {len(done)} fields")
    crawler = Crawler(urlsplit(settings.SITE_URL).netloc)

    def public_ok(url):
        return not url.startswith(("/admin/", "/me/logout", "/static/", "/media/", "/i18n/"))

    def admin_ok(url):
        return url.startswith("/admin/") and not any(p in url for p in ("/logout", "/delete/", "/password"))

    public = ["/", "/events/"]
    public += [f"/b/{t}/" for t in Booking.objects.values_list("token", flat=True)[:50]]
    public += [f"/vouchers/{t}/" for t in Voucher.objects.values_list("token", flat=True)[:50]]
    public += [f"/packages/p/{t}/" for t in PackagePass.objects.values_list("token", flat=True)[:50]]
    public += [f"/waitlist/{t}/" for t in WaitlistEntry.objects.values_list("token", flat=True)[:50]]
    public += [f"/s/{t}/" for t in Session.objects.values_list("public_id", flat=True)[:50]]
    public += [f"/m/{t}/" for t in Signup.objects.values_list("token", flat=True)[:50]]
    counts = {"public pages": crawler.crawl(Client(), public, public_ok)}
    for tenant in Tenant.objects.all()[:1]:
        customer = Customer.objects.filter(tenant=tenant).exclude(email="").first()
        if customer:
            client = Client()
            session = client.session
            session[f"customer:{tenant.pk}"] = customer.pk
            session.save()
            counts["customer pages"] = crawler.crawl(client, ["/me/"], public_ok, limit=600)
    admin = get_user_model().objects.filter(is_superuser=True, is_active=True).first()
    if admin:
        client = Client()
        client.force_login(admin)
        counts["back-office pages"] = crawler.crawl(client, ["/admin/"], admin_ok)
    print(", ".join(f"{n} {k}" for k, n in counts.items()), "| status codes:", dict(crawler.status))
    print(f"fields seen escaped on at least one page: {len(crawler.seen_fields)} of {len(done)} probed")
    print("probed but never shown:", sorted(names[int(i)] for i in range(len(names))
                                            if str(i) not in crawler.seen_fields and names[i] in done))
    for url, snippet in crawler.raw[:50]:
        print("UNESCAPED", url, "|", snippet)
    for url, status in crawler.errors[:50]:
        print("SERVER ERROR", status, url)
    print("result:", "FAIL" if crawler.raw or crawler.errors else "ok, nothing unescaped")
    sys.exit(1 if crawler.raw or crawler.errors else 0)


if __name__ == "__main__":
    main()
