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

# The club's quotes (Ruling 894): every contrib.admin msgid whose German in Django 5.2's
# compiled catalogue has „…“. Their German is Django's with «…»; «hinzufügt» is mended,
# and «Brotkrümel», a label read aloud with its quotes, says what it is.
gettext_noop("%(name)s with ID “%(key)s” doesn’t exist. Perhaps it was deleted?")
gettext_noop("Added {name} “{object}”.")
gettext_noop("Added “%(object)s”.")
gettext_noop(
    'Are you sure you want to delete the %(object_name)s "%(escaped_object)s"? All of the '
    "following related items will be deleted:"
)
gettext_noop("Breadcrumbs")
gettext_noop("Changed {fields} for {name} “{object}”.")
gettext_noop("Changed “%(object)s” — %(changes)s")
gettext_noop("Deleted {name} “{object}”.")
gettext_noop("Deleted “%(object)s.”")
gettext_noop(
    "Deleting %(class_name)s %(instance)s would require deleting the following protected "
    "related objects: %(related_objects)s"
)
gettext_noop(
    "Deleting the %(object_name)s '%(escaped_object)s' would require deleting the following "
    "protected related objects:"
)
gettext_noop(
    "Deleting the %(object_name)s '%(escaped_object)s' would result in deleting related "
    "objects, but your account doesn't have permission to delete the following types of "
    "objects:"
)
gettext_noop("The %(name)s “%(obj)s” was deleted successfully.")
gettext_noop("The {name} “{obj}” was added successfully.")
gettext_noop("The {name} “{obj}” was added successfully. You may add another {name} below.")
gettext_noop("The {name} “{obj}” was changed successfully.")
gettext_noop("The {name} “{obj}” was changed successfully. You may add another {name} below.")
gettext_noop("The {name} “{obj}” was changed successfully. You may edit it again below.")
