import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("billing", "0002_alter_invoice_and_plan"),
        ("users", "0002_alter_users_display_name_alter_users_email"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="plan",
            name="price",
        ),
        migrations.RemoveField(
            model_name="plan",
            name="currency",
        ),
        migrations.RemoveField(
            model_name="subscription",
            name="started_at",
        ),
        migrations.RemoveField(
            model_name="invoice",
            name="subscription",
        ),
        migrations.RemoveField(
            model_name="invoice",
            name="checkout_id",
        ),
        migrations.RemoveField(
            model_name="invoice",
            name="item_count",
        ),
        migrations.AddField(
            model_name="invoice",
            name="tax",
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
        migrations.AddField(
            model_name="invoiceline",
            name="tax_id",
            field=models.CharField(blank=True, max_length=64, null=True),
        ),
        migrations.AddField(
            model_name="invoiceline",
            name="subscription",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="invoice_lines",
                to="billing.subscription",
            ),
        ),
    ]
