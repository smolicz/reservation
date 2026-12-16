"""Django's own words that the club says differently (Rulings 797-799, 823-825).

Read only by ``makemessages``: nothing imports this module. Each ``gettext_noop`` keeps
one of Django's msgids in locale/de/LC_MESSAGES/django.po, and that catalogue, first in
LOCALE_PATHS, wins over Django's. The English stays Django's.
"""
from django.utils.translation import gettext_noop

# One word for one thing (Rulings 798, 824): «Speichern», «Verlauf», «… auswählen».
gettext_noop("Save and add another")
gettext_noop("Save and continue editing")
gettext_noop("Save as new")
gettext_noop("Save and view")
gettext_noop("History")
gettext_noop("Change history: %s")
gettext_noop("Select %s to change")
gettext_noop("Select %s to view")
gettext_noop("Recent actions")
gettext_noop("My actions")
gettext_noop(
    "This object doesn’t have a change history. It probably wasn’t added via this admin site."
)

# No «ß» (Rulings 799, 825): every msgid whose German in Django's conf, admin or auth
# catalogue has «ß», generated from Django 5.2's compiled .mo files so each is exact.
# Their German is Django's with «ss». Django's admin JavaScript German has none.
# conf
gettext_noop("Belarusian")
gettext_noop("Big (8 byte) integer")
gettext_noop("Date out of range")
gettext_noop("Ensure this value is greater than or equal to %(limit_value)s.")
gettext_noop("Positive big integer")
gettext_noop("“%(value)s” value must be a float.")
# contrib.admin
gettext_noop("Close")
gettext_noop("Please enter the correct %(username)s and password for a staff account. Note that both fields may be case-sensitive.")
# contrib.auth
gettext_noop("Enter a valid username. This value may contain only unaccented lowercase a-z and uppercase A-Z letters, numbers, and @/./+/-/_ characters.")
gettext_noop("Please enter a correct %(username)s and password. Note that both fields may be case-sensitive.")
gettext_noop("block size")
