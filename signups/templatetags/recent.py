"""«Zuletzt bearbeitet» on the start page, one line per thing (Ruling 895)."""
from django import template
from django.contrib.admin.models import LogEntry

register = template.Library()

# How many of the newest log lines are read to find the things: a busy afternoon of
# saving the same few things still fills the list, at the cost of one query.
SCAN = 100


@register.simple_tag
def recent_objects(user, limit=10):
    """The user's newest log line of each thing, newest first, at most `limit`.

    Django's own list shows the last ten lines as they are, so saving the appearance six
    times filled six of its ten lines with the same name. A thing deleted last shows as
    deleted, without a link, as in Django's list."""
    found, seen = [], set()
    for entry in LogEntry.objects.filter(user__pk=user.pk).select_related("content_type")[:SCAN]:
        key = (entry.content_type_id, entry.object_id)
        if key not in seen:
            seen.add(key)
            found.append(entry)
            if len(found) == limit:
                break
    return found
