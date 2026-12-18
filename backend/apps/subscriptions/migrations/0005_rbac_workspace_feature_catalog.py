"""Add workspace and supporting features used by role-specific modules."""
from django.db import migrations


FEATURES = {
    "library": [
        ("librarian_workspace", "Librarian Workspace", "Role dashboard for catalog, circulation, reservations, and library reporting.", "FiBookOpen"),
        ("book_suppliers", "Book Suppliers", "Maintain library supplier and procurement contact details.", "FiTruck"),
        ("library_reports", "Library Reports", "Read circulation, inventory, and overdue-loan summaries.", "FiBarChart2"),
    ],
    "hostel": [
        ("hostel_manager_workspace", "Hostel Manager Workspace", "Role dashboard for hostel occupancy, allocations, and operations.", "FiHome"),
        ("hostel_maintenance", "Hostel Maintenance", "Record and manage hostel maintenance requests.", "FiTool"),
        ("hostel_visitors", "Hostel Visitors", "Record and review hostel visitor activity.", "FiUsers"),
        ("hostel_discipline", "Hostel Discipline", "Manage learner discipline records associated with boarding.", "FiAlertCircle"),
        ("hostel_inventory", "Hostel Inventory", "Track inventory assigned to hostel operations.", "FiPackage"),
        ("hostel_fees", "Hostel Fees", "Track boarding charges and fee status.", "FiDollarSign"),
        ("hostel_reports", "Hostel Reports", "Read hostel occupancy, allocation, and fee summaries.", "FiBarChart2"),
    ],
    "human_resource": [
        ("hr_manager_workspace", "HR Manager Workspace", "Role dashboard for staff lifecycle, leave, and HR operations.", "FiUsers"),
        ("staff_contracts", "Staff Contracts", "Manage staff contract records and terms.", "FiFileText"),
        ("staff_discipline", "Staff Discipline", "Record and review staff discipline matters.", "FiShield"),
        ("staff_qualifications", "Staff Qualifications", "Maintain staff qualification records.", "FiAward"),
        ("staff_documents", "Staff Documents", "Manage staff employment documents.", "FiFolder"),
        ("work_schedules", "Work Schedules", "Manage staff working schedules.", "FiClock"),
        ("hr_reports", "HR Reports", "Read staff and leave reporting summaries.", "FiBarChart2"),
        ("hr_analytics", "HR Analytics", "Read workforce and human-resource analytics.", "FiActivity"),
    ],
}


def add_workspace_features(apps, schema_editor):
    FeatureCategory = apps.get_model("subscriptions", "FeatureCategory")
    FeatureFlag = apps.get_model("subscriptions", "FeatureFlag")
    for category_slug, features in FEATURES.items():
        category = FeatureCategory.objects.filter(slug=category_slug).first()
        if category is None:
            # The schema-alignment migration seeds the categories first. Keep
            # this migration safe for installations with a partially seeded catalog.
            continue
        for index, (key, label, description, icon) in enumerate(features):
            FeatureFlag.objects.update_or_create(
                feature_key=key,
                defaults={
                    "category": category,
                    "feature_name": label,
                    "description": description,
                    "nav_key": category_slug,
                    "route_path": {
                        "library": "/school-admin/library",
                        "hostel": "/school-admin/hostel",
                        "human_resource": "/school-admin/hr",
                    }[category_slug],
                    "icon": icon,
                    "show_in_nav": False,
                    "show_on_dashboard": False,
                    "sort_order": 100 + index,
                    "is_active": True,
                },
            )


class Migration(migrations.Migration):
    dependencies = [("subscriptions", "0004_payment_method_fields")]

    operations = [
        migrations.RunPython(add_workspace_features, migrations.RunPython.noop),
    ]
