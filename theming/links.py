"""The club's links: which addresses are kept, and the names the footer gives them
(Rulings 361, 362 and 376, §7.8 and §7.9). Nothing is ever fetched from an address."""
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator

MAX_LINKS = 3
MAX_LENGTH = 200  # characters in one address

# Each site's name and domains. A domain matches itself and its subdomains, never a plain
# suffix: notinstagram.com is not Instagram. The names are names: not translated.
SITES = (
    ("Instagram", ("instagram.com",)),
    ("Facebook", ("facebook.com", "fb.com")),
    ("YouTube", ("youtube.com", "youtu.be")),
    ("TikTok", ("tiktok.com",)),
    ("LinkedIn", ("linkedin.com",)),
    ("WhatsApp", ("whatsapp.com", "wa.me")),  # chat.whatsapp.com is a subdomain
)

_validate_url = URLValidator(schemes=["http", "https"])


def is_web_address(address: str) -> bool:
    """An http or https address that Django accepts, with no user name or password before the
    host (Ruling 376: https://instagram.com@evil.example leads to evil.example)."""
    try:
        _validate_url(address)
    except ValidationError:
        return False
    return "@" not in urlsplit(address).netloc


def host_of(address: str) -> str:
    """The address's host, lower case, without a port; a punycode host decoded."""
    host = (urlsplit(address).hostname or "").rstrip(".")
    try:
        return host.encode("ascii").decode("idna")
    except UnicodeError:  # already decoded, or not valid punycode: shown as it is
        return host


def link_name(address: str) -> str:
    """What the footer calls the link: the site's name, else its host without "www."."""
    host = host_of(address)
    for name, domains in SITES:
        if any(host == domain or host.endswith("." + domain) for domain in domains):
            return name
    return host.removeprefix("www.")


def links_of(text: str | None) -> tuple[tuple[str, str], ...]:
    """The saved links as (name, address) pairs, in order. Only lines a save would keep, at
    most three: a row written outside the form is not trusted."""
    lines = (line.strip() for line in (text or "").splitlines())
    kept = [line for line in lines if line and len(line) <= MAX_LENGTH and is_web_address(line)]
    return tuple((link_name(address), address) for address in kept[:MAX_LINKS])
