from typing import ClassVar

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies: ClassVar = [
        ('pbf', '0066_add_manual_placeholder_spirit'),
    ]

    operations: ClassVar = [
        migrations.AddField(
            model_name='gamelog',
            name='color',
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name='gamelog',
            name='spirit',
            field=models.ForeignKey(blank=True, null=True, on_delete=models.deletion.SET_NULL, to='pbf.spirit'),
        ),
    ]
