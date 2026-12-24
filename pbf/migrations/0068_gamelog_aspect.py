from typing import ClassVar

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies: ClassVar = [
        ('pbf', '0067_gamelog_color_gamelog_spirit'),
    ]

    operations: ClassVar = [
        migrations.AddField(
            model_name='gamelog',
            name='aspect',
            field=models.CharField(blank=True, max_length=255),
        ),
    ]
