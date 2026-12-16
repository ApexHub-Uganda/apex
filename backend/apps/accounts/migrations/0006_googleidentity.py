import django.db.models.deletion
import uuid

from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0005_webauthn_credentials"),
    ]

    operations = [
        migrations.CreateModel(
            name="GoogleIdentity",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("provider", models.CharField(default="google", max_length=30)),
                ("provider_user_id", models.CharField(max_length=255)),
                ("email_at_linking", models.EmailField(max_length=254)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="google_identities",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
        ),
        migrations.AddIndex(
            model_name="googleidentity",
            index=models.Index(fields=["user", "provider"], name="accounts_go_user_id_bb0032_idx"),
        ),
        migrations.AddConstraint(
            model_name="googleidentity",
            constraint=models.UniqueConstraint(
                fields=("provider", "provider_user_id"), name="uniq_external_identity_subject",
            ),
        ),
        migrations.AddConstraint(
            model_name="googleidentity",
            constraint=models.UniqueConstraint(fields=("user", "provider"), name="uniq_user_external_provider"),
        ),
    ]
