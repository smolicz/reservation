#!/bin/bash
# Fill a freshly started one-salon deployment with the demo salon and the test data the live checks use.
#
# usage: scripts/live/setup_single.sh <folder with compose.yaml and .env> <output folder> [host]
#
# The stack must run as project "single", with SITE_DOMAIN set to the host (default termine.localhost):
#   docker compose -p single -f compose.yaml up -d
# Writes to the output folder: passwords.txt (user and password per line), seed.json and root.crt
# (the certificate authority Caddy used, for a local test with its own CA; see README.md).
set -e
here=$(cd "$(dirname "$0")" && pwd)
out=$(mkdir -p "$2" && cd "$2" && pwd)
host=${3:-termine.localhost}
cd "$1"
C="docker compose -p single -f compose.yaml"
$C exec -T app python manage.py demo_salon | tail -1
: > "$out/passwords.txt"
pw=$(openssl rand -hex 12); echo "root $pw" >> "$out/passwords.txt"
$C exec -T -e DJANGO_SUPERUSER_PASSWORD="$pw" app python manage.py createsuperuser --noinput --username root --email root@example.ch | tail -1
# The owner, a manager and a staff member of the one salon.
$C exec -T app python manage.py shell -c "
import secrets
from django.contrib.auth import get_user_model
from tenants.models import Membership
from tenants.resolve import default_tenant
t = default_tenant()
for name, role in (('anna', 'owner'), ('mara', 'manager'), ('sven', 'staff')):
    pw = secrets.token_hex(12)
    u = get_user_model().objects.create_user(name, f'{name}@example.ch', pw, is_staff=True)
    Membership.objects.create(tenant=t, user=u, role=role)
    print(name, pw)
" | awk 'NF==2' >> "$out/passwords.txt"
$C exec -T -e LIVE_SLUG=default app python manage.py shell < "$here/setup_beauty.py" | tail -1
$C exec -T -e LIVE_SLUG=default app python manage.py shell < "$here/seed_multi.py" | grep '^JSON' | sed 's/^JSON//' > "$out/seed.json"
# A fully booked Saturday for the waiting list.
$C exec -T app python manage.py shell -c "
from datetime import datetime, time, timedelta
from django.utils import timezone
from salon import booking as rules
from salon.models import Employee, Service
from tenants.resolve import default_tenant
t = default_tenant()
noah = Employee.objects.get(tenant=t, name='Noah')
service = Service.objects.get(tenant=t, name='Ganzkörpermassage')
today = timezone.localdate()
saturday = today + timedelta(days=(5 - today.weekday()) % 7 or 7)
for h in range(9, 16):
    rules.create_booking(t, [service], timezone.make_aware(datetime.combine(saturday, time(h)), t.zone), employee=noah,
                         by_staff=True, details=rules.CustomerDetails(f'Samstag {h}', f'sa{h}@example.ch'))
print('fully booked:', saturday, 'service', service.pk)
" | tail -1
# Ask once so Caddy issues its certificate, then keep its certificate authority.
curl -s -k --noproxy '*' -o /dev/null -m 30 "https://$host/" || true
$C cp caddy:/data/caddy/pki/authorities/local/root.crt "$out/root.crt" > /dev/null 2>&1 || echo "no local CA (public certificate in use)"
echo "users: $(awk '{print $1}' "$out/passwords.txt" | tr '\n' ' ')"
