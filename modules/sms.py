"""Short text messages to customers' mobile phones, in addition to email.

Off by default. To use Twilio, set SMS_BACKEND=modules.sms.TwilioSms and
TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN and TWILIO_FROM. Any other provider:
subclass SmsSender and name the subclass in SMS_BACKEND.
"""
import base64
import json
import logging
import re
import urllib.parse
import urllib.request

from django.conf import settings

log = logging.getLogger(__name__)


def normalise_phone(phone: str, default_country: str = "41") -> str | None:
    """+41791234567 from '079 123 45 67'; None when it does not look like a mobile number."""
    digits = re.sub(r"[^\d+]", "", phone or "")
    if digits.startswith("00"):
        digits = "+" + digits[2:]
    elif digits.startswith("0"):
        digits = f"+{default_country}" + digits[1:]
    elif not digits.startswith("+"):
        return None
    return digits if re.fullmatch(r"\+\d{8,15}", digits) else None


def allowed(phone: str) -> bool:
    """Only numbers in the countries the operator allows (SMS_COUNTRY_CODES).

    Customers type their own number, so without this anyone could make the
    salon pay for texts to expensive foreign or premium-rate numbers.
    """
    codes = [c.strip().lstrip("+") for c in getattr(settings, "SMS_COUNTRY_CODES", []) if c.strip()]
    return any(phone.startswith("+" + code) for code in codes)


class SmsSender:
    def send(self, phone: str, text: str) -> None:
        raise NotImplementedError


class NoSms(SmsSender):
    def send(self, phone: str, text: str) -> None:
        return None


class TwilioSms(SmsSender):
    def send(self, phone: str, text: str) -> None:
        sid = settings.TWILIO_ACCOUNT_SID
        if not re.fullmatch(r"AC[0-9a-fA-F]{32}", sid or ""):
            log.warning("TWILIO_ACCOUNT_SID is not set correctly; SMS not sent")
            return
        url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
        data = urllib.parse.urlencode({"To": phone, "From": settings.TWILIO_FROM, "Body": text[:600]}).encode()
        auth = base64.b64encode(f"{sid}:{settings.TWILIO_AUTH_TOKEN}".encode()).decode()
        request = urllib.request.Request(url, data=data, headers={"Authorization": f"Basic {auth}"}, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=15) as response:  # noqa: S310  # nosec B310 - fixed https URL
                json.load(response)
        except (OSError, ValueError):
            log.warning("SMS could not be sent")
