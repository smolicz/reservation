"""Structured data (schema.org JSON-LD) for search engines, built only from the salon's own details."""
import json

from django.conf import settings
from django.urls import reverse
from django.utils.http import urlencode
from django.utils.safestring import mark_safe

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
KINDS = [
    (("hair", "coiff", "friseur", "frisör", "barber", "parrucch"), "HairSalon"),
    (("nail", "nagel", "ongle", "unghie"), "NailSalon"),
    (("spa", "massage", "wellness"), "DaySpa"),
]


def business_type(tenant) -> str:
    text = f"{tenant.category} {tenant.name}".lower()
    for words, kind in KINDS:
        if any(word in text for word in words):
            return kind
    return "BeautySalon"


def _absolute(tenant, url: str) -> str:
    return url if url.startswith(("https://", "http://")) else tenant.absolute(url)


def to_script(data) -> str:
    """A <script type="application/ld+json"> block; < > & are escaped so the text cannot end the element."""
    text = json.dumps(data, ensure_ascii=False, default=str)
    text = text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    # The JSON is escaped above, so it is safe to put in the page as it is.
    return mark_safe(f'<script type="application/ld+json">{text}</script>')  # nosec B308 B703


def salon_data(tenant, opening, rating) -> list[dict]:
    home = tenant.absolute(reverse("salon:home"))
    business = {
        "@context": "https://schema.org",
        "@type": business_type(tenant),
        "@id": home + "#business",
        "name": tenant.name,
        "url": home,
    }
    if tenant.description or tenant.tagline:
        business["description"] = (tenant.tagline or tenant.description)[:300]
    if tenant.phone:
        business["telephone"] = tenant.phone
    if tenant.email:
        business["email"] = tenant.email
    images = [_absolute(tenant, f.url) for f in (tenant.cover, tenant.logo) if f]
    if images:
        business["image"] = images
    if tenant.address_line:
        business["address"] = {
            "@type": "PostalAddress", "streetAddress": tenant.street, "postalCode": tenant.postal_code,
            "addressLocality": tenant.city, "addressCountry": tenant.country,
        }
    if tenant.latitude is not None and tenant.longitude is not None:
        business["geo"] = {"@type": "GeoCoordinates", "latitude": float(tenant.latitude), "longitude": float(tenant.longitude)}
    hours = [
        {"@type": "OpeningHoursSpecification", "dayOfWeek": f"https://schema.org/{DAY_NAMES[number]}",
         "opens": h.opens.strftime("%H:%M"), "closes": h.closes.strftime("%H:%M")}
        for number, _label, day_hours in opening for h in day_hours
    ]
    if hours:
        business["openingHoursSpecification"] = hours
    if rating.get("count"):
        business["aggregateRating"] = {
            "@type": "AggregateRating", "ratingValue": rating["avg"], "reviewCount": rating["count"],
            "bestRating": 5, "worstRating": 1,
        }
    same_as = [u for u in (tenant.website, tenant.instagram, tenant.facebook, tenant.tiktok) if u]
    if same_as:
        business["sameAs"] = same_as
    crumbs = []
    if settings.TENANCY_MODE == "multi":
        # The platform's directory, then the salons of the same place, then the salon.
        directory = f"{settings.PLATFORM_SCHEME}://{settings.PLATFORM_DOMAIN}/"
        crumbs.append({"name": settings.PLATFORM_NAME, "item": directory})
        if tenant.city:
            crumbs.append({"name": tenant.city, "item": directory + "?" + urlencode({"city": tenant.city})})
    crumbs.append({"name": tenant.name, "item": home})
    crumbs = [{"@type": "ListItem", "position": n, **crumb} for n, crumb in enumerate(crumbs, 1)]
    breadcrumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": crumbs}
    return [business, breadcrumbs]
