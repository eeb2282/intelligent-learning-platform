# Per-academy provisional curriculum starting grade (adaptive placement, level-up, parent "move up early").

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_arabic_levels_1_6"),
    ]

    operations = [
        migrations.AddField(
            model_name="learnerprofile",
            name="start_grades",
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
