from django.db import migrations, models

import billing.models


class Migration(migrations.Migration):

    dependencies = [
        ("billing", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="invoice",
            name="checkout_id",
            field=models.CharField(
                default=billing.models.default_checkout_id,
                max_length=64,
                unique=True,
            ),
        ),
        migrations.AddField(
            model_name="invoice",
            name="item_count",
            field=models.IntegerField(default=1),
        ),
        migrations.AddConstraint(
            model_name="plan",
            constraint=models.UniqueConstraint(fields=("name", "type"), name="unique_plan_name_type"),
        ),
    ]
