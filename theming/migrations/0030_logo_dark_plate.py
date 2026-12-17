"""Whether the logo sits on a white plate on dark pages (Rulings 3221, 3222): decided for a
logo already saved; a later logo is decided when it is saved. And the dark mode's help, which
says so (Ruling 3225)."""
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
        # Ruling 3225: a dark logo no longer has to read on the dark band.
        migrations.AlterField(
            model_name="appearance",
            name="dark_mode",
            field=models.CharField(
                choices=[
                    ("auto", "Follow the device"),
                    ("off", "Always light"),
                    ("on", "Always dark"),
                ],
                default="auto",
                help_text="Phones and computers set to dark mode get a dark version of the pages. Choose “Always light” if your logo or cover picture does not suit a dark page, or “Always dark” if the club's look is dark. A dark logo gets a white plate on dark pages.",
                max_length=4,
                verbose_name="Dark mode",
            ),
        ),
    ]
