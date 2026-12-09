import django.core.validators
from django.db import migrations, models


def fill_busy_from(apps, schema_editor):
    """Bookings made so far had no preparation: the team member was taken from the start."""
    Booking = apps.get_model("salon", "Booking")
    Booking.objects.update(busy_from=models.F("starts_at"))


class Migration(migrations.Migration):

    dependencies = [
        ("salon", "0011_dynamic_pricing"),
    ]

    operations = [
        migrations.AddField(
            model_name="service",
            name="preparation_minutes",
            field=models.PositiveSmallIntegerField(
                default=0,
                help_text="The team member gets ready before the customer's time; customers do not see it.",
                validators=[django.core.validators.MaxValueValidator(240)],
                verbose_name="preparation beforehand (minutes)",
            ),
        ),
        migrations.AddField(
            model_name="service",
            name="standby_minutes",
            field=models.PositiveSmallIntegerField(
                default=0,
                help_text="Time within the service when the team member is free, for example while colour takes. "
                "Other customers can be booked then if the salon allows it.",
                validators=[django.core.validators.MaxValueValidator(600)],
                verbose_name="standby time (minutes)",
            ),
        ),
        migrations.AddField(
            model_name="service",
            name="standby_after_minutes",
            field=models.PositiveSmallIntegerField(
                default=0,
                validators=[django.core.validators.MaxValueValidator(720)],
                verbose_name="standby time starts after (minutes)",
            ),
        ),
        migrations.AddField(
            model_name="service",
            name="workers_needed",
            field=models.PositiveSmallIntegerField(
                default=1,
                help_text="For example 2 for a massage with four hands. They are all taken for the whole booking.",
                validators=[
                    django.core.validators.MinValueValidator(1),
                    django.core.validators.MaxValueValidator(5),
                ],
                verbose_name="team members needed",
            ),
        ),
        migrations.AddField(
            model_name="serviceoption",
            name="standby_minutes",
            field=models.PositiveSmallIntegerField(
                blank=True,
                help_text="Leave empty to use the service's.",
                null=True,
                validators=[django.core.validators.MaxValueValidator(600)],
                verbose_name="standby time (minutes)",
            ),
        ),
        migrations.AddField(
            model_name="booking",
            name="prep_minutes",
            field=models.PositiveSmallIntegerField(default=0, editable=False),
        ),
        migrations.AddField(
            model_name="booking",
            name="standby",
            field=models.JSONField(blank=True, default=list, editable=False),
        ),
        migrations.AddField(
            model_name="booking",
            name="helpers",
            field=models.ManyToManyField(
                blank=True, editable=False, related_name="helping", to="salon.employee", verbose_name="also with",
            ),
        ),
        migrations.AddField(
            model_name="booking",
            name="busy_from",
            field=models.DateTimeField(editable=False, null=True),
        ),
        migrations.RunPython(fill_busy_from, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="booking",
            name="busy_from",
            field=models.DateTimeField(db_index=True, editable=False),
        ),
    ]
