"""The club's own font for the headings (Ruling 5022): «Your own font» as the last choice of «Font
for headings», and the file, its type and its name beside the logo. The stored looks have no
choices, so they need nothing."""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("theming", "0035_heading_style"),
    ]

    operations = [
        migrations.AlterField(
            model_name="appearance",
            name="heading_font",
            field=models.CharField(
                choices=[
                    ("same", "Same as the text"),
                    ("standard", "Standard"),
                    ("rounded", "Rounded"),
                    ("classic", "Classic"),
                    ("modern", "Modern"),
                    ("legible", "Easy to read"),
                    ("own", "Your own font"),
                ],
                default="same",
                help_text="For the club name, page titles and session names. A clear contrast works best, for example Classic headings with Modern text.",
                max_length=10,
                verbose_name="Font for headings",
            ),
        ),
        migrations.AddField(
            model_name="appearance",
            name="heading_font_file",
            field=models.BinaryField(null=True),
        ),
        migrations.AddField(
            model_name="appearance",
            name="heading_font_type",
            field=models.CharField(blank=True, editable=False, max_length=20),
        ),
        migrations.AddField(
            model_name="appearance",
            name="heading_font_name",
            field=models.CharField(blank=True, editable=False, max_length=100),
        ),
    ]
