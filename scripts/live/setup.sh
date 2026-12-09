#!/bin/bash
# Fill a freshly started many-salons deployment with three demo salons and the test data the live checks use.
#
# usage: scripts/live/setup.sh <folder with compose.multi.yaml and .env> <output folder>
#
# The stack must run as project "multi", with PLATFORM_DOMAIN=salons.localhost:
#   docker compose -p multi -f compose.multi.yaml up -d
# Writes to the output folder: passwords.txt (user and password per line), seed.json (records per salon)
# and root.crt (the certificate authority Caddy used, for a local test with its own CA; see README.md).
set -e
here=$(cd "$(dirname "$0")" && pwd)
out=$(mkdir -p "$2" && cd "$2" && pwd)
cd "$1"
C="docker compose -p multi -f compose.multi.yaml"
: > "$out/passwords.txt"
for t in "beauty|Beauty Studio|anna|anna@example.ch|" "nails|Nail Bar|ben|ben@example.ch|" "lash|Lash Lounge|cleo|cleo@example.ch|lash-lounge.localhost"; do
  IFS='|' read -r slug name owner email dom <<<"$t"
  pw=$(openssl rand -hex 12); echo "$owner $pw" >> "$out/passwords.txt"
  extra=(); [ -n "$dom" ] && extra=(--domain "$dom")
  echo "$pw" | $C exec -T app python manage.py create_tenant "$slug" "$name" --owner "$owner" --email "$email" "${extra[@]}" | tail -1
  $C exec -T app python manage.py demo_salon --slug "$slug" | tail -1
done
pw=$(openssl rand -hex 12); echo "root $pw" >> "$out/passwords.txt"
$C exec -T -e DJANGO_SUPERUSER_PASSWORD="$pw" app python manage.py createsuperuser --noinput --username root --email root@example.ch | tail -1
# A manager and a staff member at the first salon.
$C exec -T app python manage.py shell -c "
import secrets
from django.contrib.auth import get_user_model
from tenants.models import Membership, Tenant
t = Tenant.objects.get(slug='beauty')
for name, role in (('mara', 'manager'), ('sven', 'staff')):
    pw = secrets.token_hex(12)
    u = get_user_model().objects.create_user(name, f'{name}@example.ch', pw, is_staff=True)
    Membership.objects.create(tenant=t, user=u, role=role)
    print(name, pw)
" | awk 'NF==2' >> "$out/passwords.txt"
$C exec -T app python manage.py shell < "$here/seed_multi.py" | grep '^JSON' | sed 's/^JSON//' > "$out/seed.json"
$C exec -T app python manage.py shell < "$here/setup_beauty.py" | tail -1
# A fully booked Saturday for the waiting list.
$C exec -T app python manage.py shell -c "
from datetime import date, datetime, time
from django.utils import timezone
from salon import booking as rules
from salon.models import Employee, Service
from tenants.models import Tenant
t = Tenant.objects.get(slug='beauty')
noah = Employee.objects.get(tenant=t, name='Noah')
service = Service.objects.get(tenant=t, name='Ganzkörpermassage')
today = timezone.localdate()
saturday = today + __import__('datetime').timedelta(days=(5 - today.weekday()) % 7 or 7)
for h in range(9, 16):
    rules.create_booking(t, [service], timezone.make_aware(datetime.combine(saturday, time(h)), t.zone), employee=noah,
                         by_staff=True, details=rules.CustomerDetails(f'Samstag {h}', f'sa{h}@example.ch'))
print('fully booked:', saturday, 'service', service.pk)
" | tail -1
# Ask once for each address so Caddy issues its certificates, then keep its certificate authority.
for h in beauty.salons.localhost nails.salons.localhost lash-lounge.localhost salons.localhost; do
  curl -s -k --noproxy '*' -o /dev/null -m 30 "https://$h/" || true
done
$C cp caddy:/data/caddy/pki/authorities/local/root.crt "$out/root.crt" > /dev/null 2>&1 || echo "no local CA (public certificates in use)"
echo "users: $(awk '{print $1}' "$out/passwords.txt" | tr '\n' ' ')"
