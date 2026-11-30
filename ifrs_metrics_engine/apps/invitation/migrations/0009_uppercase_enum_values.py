from django.db import migrations, models


def uppercase_enum_values(apps, schema_editor):
    schema_editor.execute("UPDATE invitation SET access_scope = UPPER(access_scope) WHERE access_scope IS NOT NULL")
    schema_editor.execute("UPDATE invitation SET status = UPPER(status) WHERE status IS NOT NULL")


class Migration(migrations.Migration):

    dependencies = [
        ("invitation", "0008_alter_invitation_access_scope"),
    ]

    operations = [
        migrations.RunPython(uppercase_enum_values, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="invitation",
            name="access_scope",
            field=models.CharField(
                choices=[
                    ("ADMIN", "Admin"),
                    ("VIEWER", "Viewer"),
                    ("EDITOR", "Editor"),
                    ("READ_WRITE", "Read Write"),
                ],
                max_length=32,
            ),
        ),
        migrations.AlterField(
            model_name="invitation",
            name="status",
            field=models.CharField(
                choices=[
                    ("PENDING", "Pending"),
                    ("ACCEPTED", "Accepted"),
                    ("EXPIRED", "Expired"),
                    ("REVOKED", "Revoked"),
                ],
                default="PENDING",
                max_length=32,
            ),
        ),
    ]
