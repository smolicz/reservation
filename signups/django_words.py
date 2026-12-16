"""Django's own words that the club says differently (Rulings 797, 798, 823, 824).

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
