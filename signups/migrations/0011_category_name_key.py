"""One name, whatever its letters (Ruling 291).

SQLite's LOWER() folds only A-Z, so "Ältere Kinder" and "ältere kinder" could both be
saved. `name_key` is the name NFC-normalised, its spaces collapsed, then casefolded, and
the uniqueness moves from LOWER(name) to it. A later duplicate already saved keeps its
name and gets the key `<key>#<pk>`, so nothing is lost; an organiser can merge by hand."""
import unicodedata

from django.db import migrations, models


def _key(name: str) -> str:
    # signups.models.category_key as this migration was written; a later change there
    # must not change what this step did.
    return " ".join(unicodedata.normalize("NFC", name).split()).casefold()


def fill_name_keys(apps, schema_editor):
    Category = apps.get_model("signups", "Category")
    categories = list(Category.objects.order_by("pk"))
    keys = {category.pk: _key(category.name) for category in categories}
    taken = set(keys.values())  # every name keeps its own key, a duplicate's lookalike too
    seen = set()
    for category in categories:
        key = keys[category.pk]
        if key in seen:
            # The first one keeps the key; this one gets a key of its own.
            unique = f"{key}#{category.pk}"
            while unique in taken:
                unique += "#"
            taken.add(unique)
            key = unique
        seen.add(keys[category.pk])
        category.name_key = key
    Category.objects.bulk_update(categories, ["name_key"])


class Migration(migrations.Migration):

    dependencies = [
        ("signups", "0010_sessionnote_outcome"),
    ]

    operations = [
        migrations.AddField(
            model_name="category",
            name="name_key",
            field=models.CharField(editable=False, max_length=200, null=True),
        ),
        migrations.RunPython(fill_name_keys, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="category",
            name="name_key",
            field=models.CharField(editable=False, max_length=200, unique=True),
        ),
        migrations.RemoveConstraint(
            model_name="category",
            name="category_name_unique_ignoring_case",
        ),
    ]
