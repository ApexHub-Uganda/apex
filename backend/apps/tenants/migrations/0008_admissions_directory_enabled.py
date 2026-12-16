from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tenants", "0007_tenant_currency"),
    ]

    operations = [
        migrations.AddField(
            model_name="tenant",
            name="admissions_directory_enabled",
            field=models.BooleanField(
                default=False,
                help_text="Allow this verified school to appear in the public learner admissions directory.",
            ),
        ),
    ]
