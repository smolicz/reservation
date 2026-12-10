"""Live check of the booking settings on a Docker deployment: the many-salons one's second salon ("nails"),
or with LIVE_MODE=single the one-salon deployment at LIVE_HOST (default termine.localhost).

Each check changes one setting the way the back office stores it, books what it needs as the team,
then reads the free times from the public booking page over HTTPS, as a customer sees them.
Every setting is put back afterwards. One line per check: PASS or FAIL with what was seen.

usage: python settings_check.py <root.crt> <folder with the compose file>   (see README.md)
"""
import json
import os
import re
import subprocess  # nosec B404 - fixed docker compose command only
import sys
from datetime import date, timedelta
from html import unescape
from urllib.parse import parse_qs

import requests

CA, MULTI_DIR = sys.argv[1], sys.argv[2]
SINGLE = os.environ.get("LIVE_MODE") == "single"
B = "https://" + (os.environ.get("LIVE_HOST", "termine.localhost") if SINGLE else "nails.salons.localhost")
COMPOSE = ["-p", "single", "-f", "compose.yaml"] if SINGLE else ["-p", "multi", "-f", "compose.multi.yaml"]
results = []


def check(feature, ok, seen):
    results.append((feature, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'}  {feature}: {seen}", flush=True)


def shell(code):
    out = subprocess.run(["docker", "compose", *COMPOSE, "exec", "-T", "app",  # nosec B603 B607 - fixed command, no shell
                          "python", "manage.py", "shell", "-c", PRELUDE + code],
                         cwd=MULTI_DIR, capture_output=True, text=True)
    lines = [l for l in out.stdout.splitlines() if l.startswith("OUT ")]
    if out.returncode or not lines:
        print("   shell error:", out.stderr.strip().splitlines()[-3:])
    return lines[-1][4:] if lines else ""


PRELUDE = """
from datetime import datetime, time, date
from decimal import Decimal
from django.utils import timezone
from tenants.models import Tenant
from salon.models import Service, Employee, Booking, MemberService
from salon import booking as rules
t = Tenant.objects.get(slug='SALON')
S = {s.name: s for s in Service.objects.filter(tenant=t)}
E = {e.name: e for e in Employee.objects.filter(tenant=t)}
def at(d, h, m=0):
    return timezone.make_aware(datetime.combine(date.fromisoformat(d), time(h, m)), t.zone)
def book(name, d, h, m=0, who='Mia'):
    return rules.create_booking(t, [S[name]], at(d, h, m), employee=E[who], by_staff=True,
                                details=rules.CustomerDetails('Einstellung Test', 'einstellung@example.ch'))
def setting(**kw):
    for k, v in kw.items(): setattr(t, k, v)
    t.save()
def service(name, **kw):
    s = S[name]
    for k, v in kw.items(): setattr(s, k, v)
    s.save()
""".replace("SALON", "default" if SINGLE else "nails")

class Session(requests.Session):
    """Straight to the local Caddy (no proxy), with a time limit on every request."""

    def __init__(self):
        super().__init__()
        self.trust_env = False

    def request(self, *args, **kwargs):
        kwargs.setdefault("timeout", 120)
        return super().request(*args, **kwargs)


c = Session()
c.verify = CA
ids = json.loads(shell("import json; print('OUT ' + json.dumps({'s': {n: s.pk for n, s in S.items()}, 'e': {n: e.pk for n, e in E.items()}}))"))
SID, EID = ids["s"], ids["e"]
# Start clean: remove what an earlier run of this script booked.
shell("Booking.objects.filter(tenant=t, customer__email='einstellung@example.ch').delete(); MemberService.objects.filter(service__tenant=t).delete(); print('OUT ok')")


def times(service, who, d):
    """Free start times (HH:MM) shown for that service, team member ("any" for no preference) and day."""
    page = c.get(f"{B}/book/", params={"s": SID[service], "e": EID.get(who, who), "d": d.isoformat()}).text
    found = []
    for q in re.findall(r'href="\?([^"]*t=[^"]+)"', page):
        start = parse_qs(unescape(q))["t"][0]
        if start[:10] == d.isoformat():  # the page shows another day when this one may not be booked
            found.append(start[11:16])
    return found


def monday_after(days):
    d = date.today() + timedelta(days=days)
    return d + timedelta(days=(7 - d.weekday()) % 7)


D = monday_after(10)  # a Monday about two weeks ahead; each check below uses its own day
open_days = [D + timedelta(days=i) for i in range(30) if (D + timedelta(days=i)).weekday() != 6]  # closed on Sundays
day = dict(zip(["weekday", "buffer", "control", "prep", "workers", "equipment", "standby", "flexible", "gaps", "member"], open_days))
print("days:", {k: v.isoformat() for k, v in day.items()})

# Online booking open / closed.
before = times("Maniküre mit Lack", "any", D)
shell("setting(booking_enabled=False); print('OUT ok')")
closed_page = c.get(f"{B}/book/").text
closed = times("Maniküre mit Lack", "any", D)
shell("setting(booking_enabled=True); print('OUT ok')")
check("Online booking open / closed", before and not closed, f"{len(before)} free times when open, {len(closed)} when closed")

# Show prices.
shell("setting(show_prices=False); print('OUT ok')")
hidden = unescape(re.sub(r"<[^>]+>", " ", c.get(f"{B}/").text))
shell("setting(show_prices=True); print('OUT ok')")
shown = unescape(re.sub(r"<[^>]+>", " ", c.get(f"{B}/").text))
check("Show prices on / off", "CHF 65" in shown and "CHF 65" not in hidden, "manicure CHF 65.– shown, then hidden")

# Bookable up to (days ahead) and minimum notice.
soon = date.today() + timedelta(days=2)
soon += timedelta(days=1) if soon.weekday() == 6 else timedelta(0)
shell("setting(max_advance_days=7); print('OUT ok')")
far, near = times("Maniküre mit Lack", "any", D), times("Maniküre mit Lack", "any", soon)
shell("setting(max_advance_days=90); print('OUT ok')")
check("Bookable up to (days ahead)", near and not far, f"limit 7 days: {len(near)} times on {soon}, {len(far)} on {D}")
shell("setting(min_notice_minutes=60*24*30); print('OUT ok')")
blocked = times("Maniküre mit Lack", "any", D)
shell("setting(min_notice_minutes=60); print('OUT ok')")
check("Minimum notice", before and not blocked, f"notice 30 days: {len(blocked)} times on {D}; 1 hour: {len(before)}")

# Bookable online on certain weekdays (per service).
d = day["weekday"]
shell(f"service('Pediküre', weekdays='{''.join(str(i) for i in range(7) if i != d.weekday())}'); print('OUT ok')")
off, other = times("Pediküre", "Mia", d), times("Pediküre", "Mia", d + timedelta(days=1))
shell("service('Pediküre', weekdays='0123456'); print('OUT ok')")
check("Service bookable online only on some weekdays", not off and other and times("Pediküre", "Mia", d),
      f"{d:%A} switched off: {len(off)} times that day, {len(other)} the next day; back on: times again")

# Break afterwards: kept free after the booking.
shell(f"service('Maniküre mit Lack', buffer_minutes=30); b = book('Maniküre mit Lack', '{day['buffer']}', 10); "
      "service('Maniküre mit Lack', buffer_minutes=0); print('OUT', b.pk)")
shell(f"book('Maniküre mit Lack', '{day['control']}', 10); print('OUT ok')")
with_break, without = times("Wimpern färben", "Mia", day["buffer"]), times("Wimpern färben", "Mia", day["control"])
check("Break afterwards (clean-up time)", "10:45" not in with_break and "11:15" in with_break and "10:45" in without,
      f"manicure 10:00–10:45 with 30 min break: next time {next((x for x in with_break if x > '10:00'), '-')}; without: {next((x for x in without if x > '10:00'), '-')}")

# Preparation beforehand: the team member is taken before the customer's time.
shell(f"service('Gel-Nägel Neumodellage', preparation_minutes=15); book('Gel-Nägel Neumodellage', '{day['prep']}', 14); "
      f"service('Gel-Nägel Neumodellage', preparation_minutes=0); book('Gel-Nägel Neumodellage', '{day['control']}', 14); print('OUT ok')")
with_prep, no_prep = times("Maniküre mit Lack", "Mia", day["prep"]), times("Maniküre mit Lack", "Mia", day["control"])
check("Preparation beforehand", "13:15" not in with_prep and "13:00" in with_prep and "13:15" in no_prep,
      f"gel nails at 14:00 with 15 min preparation: latest manicure before it {max((x for x in with_prep if x < '14:00'), default='-')}; "
      f"without: {max((x for x in no_prep if x < '14:00'), default='-')}")

# Team members needed: a booking takes two team members at once.
d = day["workers"]
shell("service('Wimpern färben', workers_needed=2); print('OUT ok')")
helpers = shell(f"b = book('Wimpern färben', '{d}', 16, who='Lea'); print('OUT', ','.join(h.name for h in b.helpers.all()))")
mia_times = times("Maniküre mit Lack", "Mia", d)
shell("service('Wimpern färben', workers_needed=1); print('OUT ok')")
check("Team members needed (two at once)", helpers == "Mia" and "16:00" not in mia_times and "15:30" not in mia_times and "16:30" in mia_times,
      f"lash tint at 16:00 with Lea took helper '{helpers}'; Mia's manicure times skip 15:30–16:15")

# Shared equipment: one diode laser for all laser services.
d = day["equipment"]
shell(f"book('Laser Beine komplett', '{d}', 11, who='Lea'); print('OUT ok')")
laser, other = times("Laser Achseln", "Mia", d), times("Wimpern färben", "Mia", d)
check("Shared equipment (one laser)", "11:00" not in laser and "11:30" not in laser and "12:00" in laser and "11:00" in other,
      "Lea's laser legs 11:00–12:00: Mia offered laser armpits from 12:00, other services at 11:00")

# Standby time: the team member is free in the middle of a service if the salon allows it.
d = day["standby"]
shell(f"service('Gel-Nägel Neumodellage', standby_minutes=30, standby_after_minutes=30); book('Gel-Nägel Neumodellage', '{d}', 10); "
      "service('Gel-Nägel Neumodellage', standby_minutes=0, standby_after_minutes=0); print('OUT ok')")
shell("setting(consider_standby=True); print('OUT ok')")
used = times("Wimpern färben", "Mia", d)
shell("setting(consider_standby=False); print('OUT ok')")
unused = times("Wimpern färben", "Mia", d)
check("Standby time (book others in standby time)", "10:30" in used and "10:30" not in unused,
      "gel nails 10:00–11:30 with standby 10:30–11:00: lash tint at 10:30 offered only with the setting on")

# Flexible start times.
d = day["flexible"]
shell(f"setting(slot_minutes=30); book('Wimpern färben', '{d}', 10); print('OUT ok')")
grid = times("Maniküre mit Lack", "Mia", d)
shell("setting(flexible_slots=True); print('OUT ok')")
flexible = times("Maniküre mit Lack", "Mia", d)
shell("setting(flexible_slots=False, slot_minutes=15); print('OUT ok')")
check("Flexible start times", "10:20" not in grid and "10:20" in flexible and "09:15" in flexible,
      "lash tint 10:00–10:20, 30-minute grid: 10:20 and 09:15 offered only with flexible start times")

# Free times shown: all, or only those that leave no gap too short for any service.
d = day["gaps"]
shell(f"setting(slot_minutes=5); book('Maniküre mit Lack', '{d}', 10); print('OUT ok')")
everything = times("Wimpern färben", "Mia", d)
shell("setting(gap_filter='no_short_gaps'); print('OUT ok')")
filtered = times("Wimpern färben", "Mia", d)
shell("setting(gap_filter='all', slot_minutes=15); print('OUT ok')")
check("Free times shown: all / no short gaps", "09:35" in everything and "09:35" not in filtered and "09:40" in filtered and "10:50" not in filtered,
      "manicure 10:00–10:45: 09:35 (leaves 5 minutes) hidden with the filter, 09:40 kept")

# Time and price per team member ("dynamic duration").
d = day["member"]
shell("MemberService.objects.create(employee=E['Lea'], service=S['Hydrafacial'], duration_minutes=90, price=Decimal('200')); print('OUT ok')")
team = unescape(re.sub(r"<[^>]+>", " ", c.get(f"{B}/book/", params={"s": SID["Hydrafacial"]}).text))
lea = re.search(r"Lea\s+Kosmetikerin EFZ\s+([^·]+?)\s*·\s*(CHF [\d.–]+)", team)
length = shell(f"b = book('Hydrafacial', '{d}', 10, who='Lea'); print('OUT', int((b.ends_at - b.starts_at).total_seconds() // 60), b.total)")
mia_len = shell(f"b = book('Hydrafacial', '{d}', 10, who='Mia'); print('OUT', int((b.ends_at - b.starts_at).total_seconds() // 60), b.total)")
shell("MemberService.objects.filter(employee=E['Lea'], service=S['Hydrafacial']).delete(); print('OUT ok')")
check("Time and price per team member", lea is not None and "1 Std. 30 Min." in lea.group(1) and "200" in lea.group(2)
      and length == "90 200.00" and mia_len == "75 180.00",
      f"team step shows Lea: {lea.group(1).strip() + ' · ' + lea.group(2) if lea else '-'}; booked: Lea {length}, Mia {mia_len} (minutes, CHF)")

failed = [r for r in results if not r[1]]
print(f"\n{len(results) - len(failed)} of {len(results)} checks passed")
sys.exit(1 if failed else 0)
