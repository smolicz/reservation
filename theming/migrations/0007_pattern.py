from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("theming", "0006_earlierlook"),
    ]

    operations = [
        migrations.AddField(
            model_name="appearance",
            name="pattern",
            field=models.CharField(
                choices=[
                    ("none", "No pattern"),
                    ("dots", "Dots"),
                    ("waves", "Waves"),
                    ("confetti", "Confetti"),
                ],
                default="none",
                help_text="A quiet pattern in the header band, in a tone of its own colour. It stays clear of the club name.",
                max_length=10,
                verbose_name="Pattern",
            ),
        ),
        migrations.AddField(
            model_name="earlierlook",
            name="pattern",
            field=models.CharField(default="none", max_length=10),
        ),
    ]
