"""A calendar file (iCalendar) for one booking."""
from django.utils import timezone


def _escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r", "").replace("\n", "\\n")
    )


def _fold(line: str) -> str:
    out, data = [], line.encode()
    while len(data) > 73:
        cut = 73
        while cut and (data[cut] & 0xC0) == 0x80:  # do not split a UTF-8 character
            cut -= 1
        out.append(data[:cut].decode())
        data = data[cut:]
    out.append(data.decode())
    return "\r\n ".join(out)


def booking_calendar(booking) -> str:
    from datetime import UTC

    tenant = booking.tenant
    fmt = lambda v: v.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")  # noqa: E731
    status = "CANCELLED" if booking.status == booking.Status.CANCELLED else "CONFIRMED"
    summary = f"{tenant.name}: {booking.service_names()}"
    description = f"{booking.employee.name}\n{tenant.phone}".strip()
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//reservation//booking//EN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:{booking.token[:32]}@{tenant.host}",
        f"DTSTAMP:{fmt(timezone.now())}",
        f"DTSTART:{fmt(booking.starts_at)}",
        f"DTEND:{fmt(booking.ends_at)}",
        f"SUMMARY:{_escape(summary)}",
        f"LOCATION:{_escape(tenant.address_line)}",
        f"DESCRIPTION:{_escape(description)}",
        f"STATUS:{status}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(_fold(line) for line in lines) + "\r\n"
