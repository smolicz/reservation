"""The logo's height as shown (Ruling 3327), for the editor's tips: measured for a logo already
saved; a later logo is measured when it is saved."""
from django.db import migrations, models


def fill_logo_height(apps, schema_editor):
    # Imported here: Pillow only, the header read as it is when the step runs.
    from theming.logo import logo_size

    Appearance = apps.get_model("theming", "Appearance")
    for pk, logo in Appearance.objects.exclude(logo=None).exclude(logo_type="").values_list("pk", "logo"):
        size = logo_size(bytes(logo))
        # update(): the row's updated_at, and with it the version, stays as it was.
        Appearance.objects.filter(pk=pk).update(logo_height=size[1] if size else 0)


class Migration(migrations.Migration):

    dependencies = [
        ("theming", "0030_logo_dark_plate"),
    ]

    operations = [
        migrations.AddField(
            model_name="appearance",
            name="logo_height",
            field=models.PositiveIntegerField(default=0, editable=False),
        ),
        migrations.RunPython(fill_logo_height, migrations.RunPython.noop),
    ]
