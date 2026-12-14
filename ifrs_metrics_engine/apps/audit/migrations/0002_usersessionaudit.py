# Generated manually for UserSessionAudit

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("audit", "0001_initial"),
        ("users", "0002_users_user_type_alter_users_clerk_user_id_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="UserSessionAudit",
            fields=[
                ("id", models.AutoField(primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("active", models.BooleanField(default=True)),
                ("clerk_auth_id", models.CharField(db_index=True, max_length=64)),
                ("logged_in_at", models.DateTimeField()),
                ("end_time", models.DateTimeField(blank=True, null=True)),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        to="users.users",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="session_audits",
                        to="users.users",
                    ),
                ),
            ],
            options={
                "db_table": "user_session_audit",
                "ordering": ["-logged_in_at", "-id"],
            },
        ),
    ]
