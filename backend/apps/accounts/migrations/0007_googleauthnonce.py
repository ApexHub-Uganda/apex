import uuid

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0006_googleidentity"),
    ]

    operations = [
        migrations.CreateModel(
            name="GoogleAuthNonce",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("nonce_hash", models.CharField(max_length=64, unique=True)),
                ("intent", models.CharField(choices=[("signin", "Sign in"), ("link", "Link")], max_length=10)),
                ("expires_at", models.DateTimeField(db_index=True)),
                ("consumed_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.AddIndex(
            model_name="googleauthnonce",
            index=models.Index(fields=["intent", "expires_at"], name="accounts_go_intent_b8f6d9_idx"),
        ),
    ]
