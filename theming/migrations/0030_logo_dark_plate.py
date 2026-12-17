"""Whether the logo sits on a white plate on dark pages (Rulings 3221, 3222): decided for a
logo already saved; a later logo is decided when it is saved."""
from django.db import migrations, models


def fill_logo_dark_plate(apps, schema_editor):
    # Imported here: Pillow and the palette only, the rule as it is when the step runs.
    from theming.logo import logo_needs_plate_on_dark

    Appearance = apps.get_model("theming", "Appearance")
    for pk, logo in Appearance.objects.exclude(logo=None).exclude(logo_type="").values_list("pk", "logo"):
        # update(): the row's updated_at, and with it the version, stays as it was.
        Appearance.objects.filter(pk=pk).update(logo_dark_plate=logo_needs_plate_on_dark(bytes(logo)))


class Migration(migrations.Migration):

    dependencies = [
        ("theming", "0029_celebrate"),
    ]

    operations = [
        migrations.AddField(
            model_name="appearance",
            name="logo_dark_plate",
            field=models.BooleanField(editable=False, null=True),
        ),
        migrations.RunPython(fill_logo_dark_plate, migrations.RunPython.noop),
    ]
