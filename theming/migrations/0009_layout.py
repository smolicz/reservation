from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("theming", "0008_alter_appearance_pattern"),
    ]

    operations = [
        migrations.AddField(
            model_name="appearance",
            name="layout",
            field=models.CharField(
                choices=[("list", "List"), ("cards", "Picture cards")],
                default="list",
                help_text="Picture cards show each session's picture large, in up to three columns on wide screens. Best when most sessions have a picture.",
                max_length=10,
                verbose_name="Layout of the home page",
            ),
        ),
        migrations.AddField(
            model_name="earlierlook",
            name="layout",
            field=models.CharField(default="list", max_length=10),
        ),
    ]
