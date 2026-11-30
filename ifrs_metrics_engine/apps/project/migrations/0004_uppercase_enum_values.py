from django.db import migrations, models


def uppercase_enum_values(apps, schema_editor):
    schema_editor.execute("UPDATE project SET ifrs_standard = UPPER(ifrs_standard) WHERE ifrs_standard IS NOT NULL")
    schema_editor.execute("UPDATE project_member SET access_scope = UPPER(access_scope) WHERE access_scope IS NOT NULL")


class Migration(migrations.Migration):

    dependencies = [
        ("project", "0003_alter_project_name_alter_project_project_id_and_more"),
    ]

    operations = [
        migrations.RunPython(uppercase_enum_values, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="project",
            name="ifrs_standard",
            field=models.CharField(
                choices=[
                    ("IFRS_9", "IFRS 9"),
                    ("IFRS_15", "IFRS 15"),
                    ("IFRS_16", "IFRS 16"),
                    ("IFRS_17", "IFRS 17"),
                ],
                max_length=32,
            ),
        ),
        migrations.AlterField(
            model_name="projectmember",
            name="access_scope",
            field=models.CharField(
                choices=[
                    ("ADMIN", "Admin"),
                    ("VIEWER", "Viewer"),
                    ("EDITOR", "Editor"),
                    ("READ_WRITE", "Read Write"),
                ],
                default="ADMIN",
                max_length=32,
            ),
        ),
    ]
