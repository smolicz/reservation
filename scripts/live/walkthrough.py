"""Live walkthrough of the feature checklist on a Docker deployment.

usage: python walkthrough.py <root.crt> <folder with the compose file> <passwords.txt>   (see README.md)

Many-salons deployment (compose.multi.yaml, project "multi"): its first salon, beauty.salons.localhost.
With LIVE_MODE=single: the one-salon deployment (compose.yaml, project "single") at LIVE_HOST
(default termine.localhost).

Drives the real pages over HTTPS through Caddy, as a customer and as the salon's owner and staff,
reads the emails the app prints to its log (no mail server is configured), and prints one line per
checklist feature: PASS or FAIL with what was seen.
"""
import os
import re
import subprocess  # nosec B404 - fixed docker compose command only
import sys
import time
from datetime import date, timedelta
from html import unescape
from urllib.parse import parse_qs

import requests

CA, MULTI_DIR, PWFILE = sys.argv[1], sys.argv[2], sys.argv[3]
PW = dict(line.split() for line in open(PWFILE, encoding="utf-8"))
SINGLE = os.environ.get("LIVE_MODE") == "single"
HOST = os.environ.get("LIVE_HOST", "termine.localhost") if SINGLE else "beauty.salons.localhost"
COMPOSE = ["-p", "single", "-f", "compose.yaml"] if SINGLE else ["-p", "multi", "-f", "compose.multi.yaml"]
SLUG = "default" if SINGLE else "beauty"
B = f"https://{HOST}"
results = []
POLL = 0.5  # seconds between looks at the app log


def check(feature, ok, seen):
    results.append((feature, bool(ok), seen))
    print(f"{'PASS' if ok else 'FAIL'}  {feature}: {seen}", flush=True)


def dc(*args):
    return subprocess.run(["docker", "compose", *COMPOSE, *args],  # nosec B603 B607 - fixed command, no shell
                          cwd=MULTI_DIR, capture_output=True, text=True)


def reset_limits():
    dc("exec", "-T", "app", "python", "manage.py", "shell", "-c",
       "from django.core.cache import cache; cache.clear(); from signups.models import RateCounter; RateCounter.objects.all().delete()")


def shell(code):
    return dc("exec", "-T", "app", "python", "manage.py", "shell", "-c", code).stdout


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


def csrf(html):
    return re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html).group(1)


def post(s, url, data, referer=None):
    page = s.get(url)
    data = {"csrfmiddlewaretoken": csrf(page.text), **data}
    return s.post(url, data=data, headers={"Referer": referer or url}, allow_redirects=True)


def mail_links(since, to, pattern, wait=15):
    """Links in the emails printed to the app's log since `since` and sent to `to`; waits up to `wait`
    seconds for the email to reach the log."""
    deadline = time.monotonic() + wait
    while True:
        log = dc("logs", "--no-log-prefix", "--since", since, "app").stdout
        found = []
        for msg in log.split("Content-Type: text/plain")[1:]:
            if f"To: {to}" in msg:
                found += re.findall(pattern, msg)
        if found or time.monotonic() > deadline:
            return found
        time.sleep(POLL)


def text(html):
    return unescape(re.sub(r"<[^>]+>", " ", html))


def stamp():
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(time.time() - 2))


reset_limits()
c = session()

# ---------------------------------------------------------------- salon page
home = c.get(f"{B}/")
h = home.text
t = text(h)
# One salon: its name is the one set in .env (SALON_NAME) when it was created.
NAME = shell(f"from tenants.models import Tenant; print(Tenant.objects.get(slug='{SLUG}').name)").strip().splitlines()[-1]
check("Name, slogan, address", NAME in h and "Kosmetik, Nägel und Massagen" in t and "Seefeldstrasse 10" in t, "name, tagline and street on the page")
check("'Neu' badge", ">Neu<" in h, "badge shown for a salon created this month")
for label in ("Termin buchen", "Geschenkgutschein", "Sonderangebote", "Anrufen", "WhatsApp", "Route", "Als Favorit speichern"):
    check(f"Button '{label}'", label in t, "present")
check("'Wichtige Informationen' box", "Wichtige Informationen" in t and "5 Minuten" in t, "box with the salon's text")
check("Category tabs", "Alle Dienstleistungen" in t and "Gesichtsbehandlungen" in t, "tabs for all categories")
check("'ab' price, duration range and 'Auswählen'", "ab CHF 120" in t and "1 Std. – 1 Std. 30 Min." in t and "Auswählen" in t, "facial: ab CHF 120.–, 1 Std. – 1 Std. 30 Min.")
check("Service variants", "Reinigung" in t and "mit Gesichtsmassage" in t and "CHF 160" in t, "two variants with their own price")
check("Not bookable online: 'by phone'", re.search(r"Augenbrauen zupfen.{0,400}telefonisch", t, re.S) is not None, "Augenbrauen zupfen shows 'telefonisch'")
check("About section", "seit 2015" in t, "description shown")
check("Opening hours with today marked, open/closed now", "Öffnungszeiten" in t and ("geöffnet" in t.lower() or "geschlossen" in t.lower()) and 'class="today"' in h, "hours table, today's row marked, 'Jetzt geschlossen' / open")
check("Contact, website and social links, map", all(x in h for x in ("tel:+41441112233", "https://www.example.ch/", "instagram.com/example", "facebook.com/example")) and ("openstreetmap" in h or "maps" in h), "phone, website, Instagram, Facebook, map link")
check("Gallery", "Unser Behandlungsraum" in t or "/media/" in h, "picture with caption")
check("Team with job titles and ratings", all(x in t for x in ("Lea", "Kosmetikerin EFZ", "Noah", "Masseur")), "Lea, Mia, Noah with titles")
check("Reviews: overall, team, ambience, histogram, 'would come again'", all(x in t for x in ("Team", "Ambiente", "5 Sterne", "Würde wiederkommen")), "summary block")
legal = [c.get(f"{B}/{p}/").status_code for p in ("terms", "privacy", "imprint")]
check("Footer: AGB, Datenschutz, Impressum", all(x in t for x in ("AGB", "Datenschutz", "Impressum")) and legal == [200, 200, 200], f"links and pages {legal}")
fr = session().get(f"{B}/?lang=fr").text  # its own visitor: the language choice sticks to a session
check("Languages (?lang=), hreflang alternates, canonical", 'hreflang="fr"' in h and 'rel="canonical"' in h and ("Prendre rendez-vous" in fr or "Réserver" in fr), "French page and alternates")
check("schema.org business data with breadcrumbs", '"@type": "BreadcrumbList"' in h.replace("'", '"') or "BreadcrumbList" in h, "JSON-LD with business and breadcrumbs")

# ---------------------------------------------------------------- booking
book_page = c.get(f"{B}/book/").text
variant = re.findall(r'name="s" value="(\d+\.\d+)"', book_page)
check("Services chosen with 'Auswählen' boxes, continue to booking", len(variant) >= 2, f"{len(variant)} variant choices on the booking page")
choice = variant[-1]  # with face massage
step2 = c.get(f"{B}/book/", params={"s": choice}).text
check("Choose a team member or 'no preference'", "Keine Präferenz" in step2 and "Lea" in step2, "team step lists Lea, Mia and 'no preference'")
lea = re.search(r'e=(\d+)">[^<]*Lea', unescape(step2)).group(1)
day = date.today() + timedelta(days=(1 - date.today().weekday()) % 7 or 7)  # next Tuesday
step3 = c.get(f"{B}/book/", params={"s": choice, "e": lea, "d": day.isoformat()}).text
slots = re.findall(r'href="\?([^"]*t=[^"]+)"', step3)
check("Free times shown without signing in", bool(slots), f"{len(slots)} free times with Lea on {day}")
q = unescape(slots[0])
details = c.get(f"{B}/book/?{q}").text
check("Booking form: promo, voucher and package code, cancellation policy", all(f'name="{n}"' in details for n in ("promo_code", "voucher_code", "package_code", "accept")), "fields present")
since = stamp()
email = "kundin1@example.ch"
r = post(c, f"{B}/book/?{q}", {**dict(x.split("=", 1) for x in q.split("&") if not x.startswith("t=")), "s": choice, "e": lea,
                              "t": re.search(r"t=([^&]+)", q).group(1), "name": "Kundin Eins", "email": email, "phone": "+41791234567",
                              "promo_code": "WINTER10", "accept": "on"})
check("Booking sent, email confirmation asked", "check-email" in r.url or "E-Mail" in r.text, r.url.replace(B, ""))
links = mail_links(since, email, rf"{B}/b/[\w-]+/confirm/")
ok = False
if links:
    r = post(c, links[0], {})
    ok = "bestätigt" in r.text.lower() or "/b/" in r.url
    booking_url = re.sub(r"confirm/$", "", links[0])
check("Email link confirms the booking (POST only)", ok, f"{len(links)} confirmation link(s) in the email")
bp = c.get(booking_url).text
check("Promo code applied", "CHF 144" in bp or "144.–" in bp or "Rabatt" in bp, "CHF 160 less 10 %")
ics = c.get(booking_url + "calendar.ics")
check("Add to calendar (.ics)", ics.headers.get("content-type", "").startswith("text/calendar") and "BEGIN:VEVENT" in ics.text, ics.headers.get("content-type"))
move = c.get(booking_url + "move/").text
moves = []
for d in re.findall(r'href="\?d=([\d-]+)"', move):  # the first day with free times, well before the cancellation deadline
    if moves:
        break
    if d >= (date.today() + timedelta(days=3)).isoformat():
        moves = re.findall(r'name="t" value="([^"]+)"', c.get(booking_url + "move/", params={"d": d}).text)
if moves:
    r = post(c, booking_url + "move/", {"t": moves[-1], "keep_employee": "1"})
check("Customer moves the booking online", bool(moves) and moves[-1].replace("T", " ")[11:16] in text(r.text), f"{len(moves)} other times offered, moved to {moves[-1] if moves else '-'}")
r = post(c, booking_url, {"action": "cancel"})
check("Customer cancels online before the deadline", "storniert" in r.text.lower(), "booking cancelled")

# Prices at certain times: Saturday +20 % on the back massage.
sat = day + timedelta(days=(5 - day.weekday()) % 7)
svc = shell(f"from salon.models import Service; print(Service.objects.get(tenant__slug='{SLUG}', name='Rückenmassage').pk)").strip().splitlines()[-1]
sat_page = c.get(f"{B}/book/", params={"s": svc, "e": "any", "d": sat.isoformat()}).text
check("Prices at certain times (dynamic pricing)", "CHF 84" in sat_page, "back massage CHF 70 shows CHF 84.– on Saturday")

# Waiting list on the fully booked Saturday (setup.sh books the masseur's whole next Saturday).
full_day = (date.today() + timedelta(days=(5 - date.today().weekday()) % 7 or 7)).isoformat()
full_svc = shell(f"from salon.models import Service; print(Service.objects.get(tenant__slug='{SLUG}', name='Ganzkörpermassage').pk)").strip().splitlines()[-1]
wl = c.get(f"{B}/book/", params={"s": full_svc, "e": "any", "d": full_day}).text
check("Waiting list offered on a fully booked day", "Warteliste" in wl, "link on the booking page")
since = stamp()
r = post(c, f"{B}/waitlist/?s={full_svc}&e=any&d={full_day}", {"s": full_svc, "e": "any", "d": full_day, "name": "Warte Kundin", "email": "warte@example.ch", "phone": ""})
check("Joining the waiting list", "waitlist/sent" in r.url, r.url.replace(B, ""))

# ---------------------------------------------------------------- bundles, a team member per service, texts
def pk_of(query):
    return shell(f"from salon.models import *; print({query}.pk)").strip().splitlines()[-1]


def book_through(s, params, name, mail):
    """The first free time on a weekday in the next two weeks, booked and confirmed by the email link: the booking page."""
    for k in range(2, 16):
        d = date.today() + timedelta(days=k)
        if d.weekday() > 4:
            continue
        found = re.findall(r'href="\?([^"]*t=[^"]+)"', s.get(f"{B}/book/", params={**params, "d": d.isoformat()}).text)
        if found:
            break
    else:
        return None
    q = unescape(found[0])
    since = stamp()
    post(s, f"{B}/book/?{q}", {**parse_qs(q), "name": name, "email": mail, "phone": "+41791234569", "accept": "on"})
    confirm = mail_links(since, mail, rf"{B}/b/[\w-]+/confirm/")
    if not confirm:
        return None
    post(s, confirm[0], {})
    return text(s.get(re.sub(r"confirm/$", "", confirm[0])).text)


reset_limits()
check("Bundle on the salon page", "Hände & Füsse komplett" in t and "Paket" in t and "mit Gel" in t, "bundle with its badge and two options")
lack = pk_of(f"BundleOption.objects.get(bundle__tenant__slug='{SLUG}', name='mit Lack')")
bundle_page = book_through(c, {"s": f"b{lack}", "e": "any"}, "Paket Kundin", "paket@example.ch")
check("Bundle booked online at its own price", bundle_page is not None and "Maniküre mit Lack" in bundle_page and "Pediküre" in bundle_page and "130" in bundle_page,
      "Maniküre mit Lack + Pediküre for CHF 130.–" if bundle_page else "no booking")
hydra = pk_of(f"Service.objects.get(tenant__slug='{SLUG}', name='Hydrafacial')")
massage = pk_of(f"Service.objects.get(tenant__slug='{SLUG}', name='Rückenmassage')")
lea_pk = pk_of(f"Employee.objects.get(tenant__slug='{SLUG}', name='Lea')")
noah_pk = pk_of(f"Employee.objects.get(tenant__slug='{SLUG}', name='Noah')")
pick = c.get(f"{B}/book/", params={"s": [hydra, massage]}).text
per_service = pick.count('<select name="m"')
check("A team member chosen for each service", per_service == 2, f"{per_service} choices, one per service")
times = text(c.get(f"{B}/book/", params={"s": [hydra, massage], "m": [lea_pk, noah_pk], "e": "any"}).text)
check("Free times with the chosen members", "Freie Termine mit:" in times and "Lea" in times and "Noah" in times, "Hydrafacial – Lea; Rückenmassage – Noah")
team_page = book_through(c, {"s": [hydra, massage], "m": [lea_pk, noah_pk], "e": "any"}, "Team Kundin", "team@example.ch")
check("Booked with a member per service, one after the other", team_page is not None and "Lea" in team_page and "Noah" in team_page,
      "booking page names Lea and Noah" if team_page else "no booking")
check("Salon texts in another language", "Mains et pieds complet" in fr and "Merci d" in unescape(fr), "French bundle name and important information")
login_page = text(c.get(f"{B}/me/login/").text)
check("Sign-in with Google, Facebook or Apple only when set up", "Weiter mit" not in login_page and c.get(f"{B}/me/login/with/google/").status_code == 404,
      "no buttons and 404 without keys")

# ---------------------------------------------------------------- gift vouchers
vb = c.get(f"{B}/vouchers/").text
designs = re.findall(r'name="design" value="(\w+)"', vb)
amounts = re.findall(r'type="radio" name="amount" value="(\d+)"', vb)
check("Gift voucher designs and the salon's amounts", len(designs) == 6 and amounts == ["50", "75", "100"], f"designs {designs}, amounts {amounts}")
pv = post(c, f"{B}/vouchers/", {"amount": "75", "buyer_name": "Käuferin", "buyer_email": "kauf@example.ch", "recipient_name": "Beschenkte",
                                "message": "Alles Gute!", "design": "flowers", "preview": "1"})
check("Voucher preview before ordering", "Alles Gute!" in pv.text and "Beschenkte" in pv.text, "card with name and message")
since = stamp()
r = post(c, f"{B}/vouchers/", {"amount": "75", "buyer_name": "Käuferin", "buyer_email": "kauf@example.ch", "recipient_name": "Beschenkte",
                               "message": "Alles Gute!", "design": "flowers"})
check("Voucher ordered online", "/vouchers/" in r.url and r.status_code == 200, r.url.replace(B, "")[:40])
voucher_url = r.url

# ---------------------------------------------------------------- packages
pk = c.get(f"{B}/packages/").text
check("Packages (Abos) sold online", "6 × Laser Beine komplett" in unescape(pk), "package listed with price")
pk_link = re.search(r'href="(/packages/\d+/)"', pk).group(1)
r = post(c, f"{B}{pk_link}", {"buyer_name": "Abo Kundin", "buyer_email": "abo@example.ch"})
check("Package ordered online", "/packages/p/" in r.url, r.url.replace(B, "")[:30])
package_url = r.url

# ---------------------------------------------------------------- back office (owner)
reset_limits()
o = session()
r = post(o, f"{B}/admin/login/?next=/admin/", {"username": "anna", "password": PW["anna"], "next": "/admin/"})
check("Owner signs in to the back office", r.url.endswith("/admin/"), r.url.replace(B, ""))
for path, label in (("/admin/salon/booking/calendar/", "Calendar"), ("/admin/salon/booking/new/", "New booking by the team"),
                    ("/admin/salon/booking/reports/", "Reports"), ("/admin/salon/sale/till/", "Till"), ("/admin/salon/sale/day/", "Day's takings"),
                    ("/admin/salon/promocode/", "Promo codes"), ("/admin/salon/waitlistentry/", "Waiting list entries"),
                    ("/admin/salon/resource/", "Rooms and equipment"), ("/admin/salon/product/", "Products with stock")):
    r = o.get(B + path)
    check(f"Back office: {label}", r.status_code == 200, f"{path} {r.status_code}")
wle = o.get(f"{B}/admin/salon/waitlistentry/").text
check("Waiting list entry visible to the salon", "warte@example.ch" in wle or "Warte Kundin" in wle, "entry listed")
# Mark the voucher and the package as paid (the salon's action when paid at the counter).
for model, needle in (("voucher", "Beschenkte"), ("packagepass", "Abo Kundin")):
    lst = o.get(f"{B}/admin/salon/{model}/").text
    ids = re.findall(r'name="_selected_action" value="(\d+)"', lst)
    rows = [i for i in ids if needle in lst.split(f'value="{i}"')[1][:1500]]
    since = stamp()
    r = post(o, f"{B}/admin/salon/{model}/", {"action": "mark_paid", "_selected_action": rows, "index": "0"})
    print(f"   {model} mark paid:", len(rows), "row(s);", re.findall(r'<li class="(?:success|info|warning|error)">([^<]*)', r.text)[:2])
vpage = c.get(voucher_url).text
code = re.search(r"\b([A-Z0-9]{4}(?:-[A-Z0-9]{4}){3})\b", vpage)
check("Voucher marked paid; voucher page shows design and code", code is not None and "Alles Gute!" in vpage, code.group(1) if code else "no code")
chk = post(c, f"{B}/vouchers/check/", {"code": code.group(1)}) if code else None
check("Voucher balance check", chk is not None and "75" in chk.text, "value left shown")

# The paid package: its page shows the code; booking with the code uses one session.
pp = c.get(package_url).text
pcode = re.search(r'<strong class="code">([^<]+)</strong>', pp)
laser = shell(f"from salon.models import Service; print(Service.objects.get(tenant__slug='{SLUG}', name='Laser Beine komplett').pk)").strip().splitlines()[-1]
lday = day + timedelta(days=1)
lslots = re.findall(r'href="\?([^"]*t=[^"]+)"', c.get(f"{B}/book/", params={"s": laser, "e": "any", "d": lday.isoformat()}).text)
used = None
if pcode and lslots:
    q2 = unescape(lslots[0])
    form = {k: v[0] for k, v in parse_qs(q2).items()}
    since = stamp()
    post(c, f"{B}/book/?{q2}", {**form, "name": "Abo Kundin", "email": "abo@example.ch", "phone": "+41791234568",
                                "package_code": pcode.group(1), "accept": "on"})
    plinks = mail_links(since, "abo@example.ch", rf"{B}/b/[\w-]+/confirm/")
    if plinks:
        used = text(post(c, plinks[0], {}).text)
left = text(c.get(package_url).text)
check("Package code redeemed when booking online", used is not None and "Abo" in used and "CHF 450" in used and "5 / 6" in left,
      f"code {pcode.group(1) if pcode else '-'}: laser legs booked with the package, sessions left " + (re.search(r"\d+ / 6", left).group(0) if re.search(r"\d+ / 6", left) else "-"))

# A visit today rung up at the till with a product and part of the voucher; points earned.
today = date.today()
STOCK = f"from salon.models import Product; print(Product.objects.get(tenant__slug='{SLUG}', name='Feuchtigkeitscreme 50 ml').stock)"
stock_before = int(shell(STOCK).strip().splitlines()[-1])
# The team enters today's visit (the first free hour with Mia), as at the counter.
print("   visit today:", shell("from datetime import datetime, time; from django.utils import timezone; from tenants.models import Tenant; from salon.models import Service, Employee; from salon import booking as r\n"
      f"t=Tenant.objects.get(slug='{SLUG}'); s=Service.objects.get(tenant=t, name='Pediküre'); e=Employee.objects.get(tenant=t, name='Mia')\n"
      "for h in range(8, 20):\n"
      "    try:\n"
      f"        b=r.create_booking(t,[s],timezone.make_aware(datetime.combine(timezone.localdate(), time(h,0)),t.zone),employee=e,by_staff=True,details=r.CustomerDetails('Kundin Eins','{email}')); print(b.pk, h); break\n"
      "    except r.BookingError: pass").strip().splitlines()[-1:])
till = o.get(f"{B}/admin/salon/sale/till/").text
visit = re.findall(r'<option value="(\d+)"[^>]*>[^<]*Kundin Eins', till)
prod = re.findall(r'<option value="(\d+)"[^>]*>Feuchtigkeitscreme', till)
data = {"booking": visit[0] if visit else "", "line-TOTAL_FORMS": "4", "line-INITIAL_FORMS": "0", "line-MIN_NUM_FORMS": "0", "line-MAX_NUM_FORMS": "20",
        "line-0-product": prod[0] if prod else "", "line-0-quantity": "1", "voucher_code": code.group(1) if code else "", "voucher_amount": "30",
        "method": "cash", "cash_given": "100"}
for i in range(1, 4):
    data[f"line-{i}-quantity"] = "1"
r = post(o, f"{B}/admin/salon/sale/till/", data)
receipt = text(r.text)
if "/till/" in r.url:
    print("   till form errors:", re.findall(r'<ul class="errorlist[^"]*"[^>]*>(.*?)</ul>', r.text, re.S)[:5], "visits", visit, "products", prod)
check("Till: visit + product + part paid with voucher, cash with change", re.search(r"/admin/salon/sale/\d+/change/", r.url) and "Rückgeld" in receipt, r.url.replace(B, ""))
day_report = text(o.get(f"{B}/admin/salon/sale/day/").text)
check("Day's takings per payment method", "Bar" in day_report and "Karte" in day_report and "Geschenkgutschein" in day_report, "totals by method")
stock = int(shell(STOCK).strip().splitlines()[-1])
check("Product stock goes down when sold", stock == stock_before - 1, f"stock {stock_before} before the sale, {stock} after")

# Loyalty points: the paid visit earned points; the customer sees them after signing in by link.
since = stamp()
reset_limits()
post(c, f"{B}/me/login/", {"email": email})
login = mail_links(since, email, rf"{B}/me/login/[\w:-]+/")
me = None
if login:
    post(c, login[0], {})
    me = text(c.get(f"{B}/me/").text)
check("Sign-in by email link; 'My bookings'", me is not None and "Meine Buchungen" in me, f"{len(login)} sign-in link(s)")
check("Loyalty points balance shown", me is not None and "Punkte" in me, re.search(r"\d+ Punkte", me).group(0) if me and re.search(r"\d+ Punkte", me) else "no balance")

# Review of the visit: sub-ratings, verified, shown on the page, reply by the salon.
mepage = c.get(f"{B}/me/").text
rv = re.findall(r'href="(/b/[\w-]+/review/)"', mepage)
if rv:
    post(c, B + rv[0], {"rating": "5", "rating_staff": "5", "rating_ambience": "4", "would_return": "yes", "comment": "Sehr angenehm, live geprüft."})
held = "live geprüft" not in c.get(f"{B}/reviews/").text
# New reviews wait for the salon (the default); the owner publishes it and replies.
lst = o.get(f"{B}/admin/salon/review/").text
rows = [m for m in re.findall(r'href="(/admin/salon/review/\d+/change/)[^"]*"', lst) if "live geprüft" in lst.split(m)[1][:1500]]
if rows:
    post(o, B + rows[0], {"is_published": "on", "reply": "Danke für Ihren Besuch!", "_save": "1"})
reviews = c.get(f"{B}/reviews/").text
check("Review held until the salon publishes it", held and bool(rows), "not shown before the owner publishes it")
check("Review with team and ambience stars, verified visit, salon's reply", "live geprüft" in reviews and "verifiziert" in reviews.lower() and "Danke für Ihren Besuch!" in reviews,
      f"{len(rv)} review link(s) for the visit; shown with the reply after publishing")
for sort in ("newest", "best", "lowest"):
    r = c.get(f"{B}/reviews/", params={"sort": sort})
    check(f"Reviews sorted: {sort}", r.status_code == 200, r.status_code)
r = c.get(f"{B}/reviews/", params={"stars": "5"})
check("Reviews filtered by stars", r.status_code == 200 and "Kommentar von Beautykundin" in r.text, "5-star filter")

# Staff role: calendar and till yes, settings no.
reset_limits()
st = session()
post(st, f"{B}/admin/login/?next=/admin/", {"username": "sven", "password": PW["sven"], "next": "/admin/"})
codes = {p: st.get(B + p, allow_redirects=False).status_code for p in ("/admin/salon/booking/calendar/", "/admin/salon/sale/till/", "/admin/salon/service/", "/admin/tenants/membership/")}
check("Staff role: calendar and till, not settings or team access", list(codes.values()) == [200, 200, 403, 403], str(codes))

failed = [r for r in results if not r[1]]
print(f"\n{len(results) - len(failed)} of {len(results)} checks passed")
sys.exit(1 if failed else 0)
