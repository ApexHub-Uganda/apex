from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tenants", "0006_campus_model"),
    ]

    operations = [
        migrations.AddField(
            model_name="tenant",
            name="currency",
            field=models.CharField(
                choices=[
                    ("UGX", "Ugandan Shilling"),
                    ("USD", "US Dollar"),
                    ("KES", "Kenyan Shilling"),
                    ("RWF", "Rwandan Franc"),
                    ("TZS", "Tanzanian Shilling"),
                ],
                default="UGX",
                max_length=3,
            ),
        ),
    ]