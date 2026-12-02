from django.db import migrations, models

import billing.models


class Migration(migrations.Migration):

    dependencies = [
        ("billing", "0003_update_billing_schema"),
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
    ]
