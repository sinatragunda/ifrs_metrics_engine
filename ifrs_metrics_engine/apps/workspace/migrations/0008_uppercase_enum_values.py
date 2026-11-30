from django.db import migrations, models


def uppercase_enum_values(apps, schema_editor):
    schema_editor.execute(
        "UPDATE workspace_member SET access_scope = UPPER(access_scope) WHERE access_scope IS NOT NULL"
    )


class Migration(migrations.Migration):

    dependencies = [
        ("workspace", "0007_alter_workspace_workspace_id"),
    ]

    operations = [
        migrations.RunPython(uppercase_enum_values, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="workspacemember",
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
    ]
