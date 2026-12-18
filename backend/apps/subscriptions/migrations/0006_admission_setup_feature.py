"""Add dedicated admission_setup feature flag and attach to plans with admissions."""
from django.db import migrations


def add_admission_setup_feature(apps, schema_editor):
    FeatureCategory = apps.get_model("subscriptions", "FeatureCategory")
    FeatureFlag = apps.get_model("subscriptions", "FeatureFlag")
    Plan = apps.get_model("subscriptions", "Plan")
    PlanFeature = apps.get_model("subscriptions", "PlanFeature")

    category = FeatureCategory.objects.filter(slug="admissions").first()
    if category is None:
        return

    feature, _ = FeatureFlag.objects.update_or_create(
        feature_key="admission_setup",
        defaults={
            "category": category,
            "feature_name": "Admission Setup",
            "description": "Configure public directory visibility, admission periods, opportunities, and application forms.",
            "nav_key": "admissions",
            "route_path": "/school-admin/admissions/configuration",
            "icon": "FiSettings",
            "show_in_nav": True,
            "show_on_dashboard": False,
            "widget_key": "",
            "dashboard_label": "",
            "sort_order": 1,
            "is_active": True,
        },
    )

    admissions_feature = FeatureFlag.objects.filter(feature_key="admissions").order_by("id").first()
    if admissions_feature is None:
        return

    for plan in Plan.objects.all().order_by("id"):
        has_admissions = PlanFeature.objects.filter(plan=plan, feature=admissions_feature).exists()
        if has_admissions or (plan.feature_flags or {}).get("admissions"):
            PlanFeature.objects.get_or_create(plan=plan, feature=feature)
            flags = dict(plan.feature_flags or {})
            flags["admission_setup"] = True
            plan.feature_flags = flags
            plan.save(update_fields=["feature_flags", "updated_at"])


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("subscriptions", "0005_rbac_workspace_feature_catalog"),
    ]

    operations = [
        migrations.RunPython(add_admission_setup_feature, noop_reverse),
    ]
