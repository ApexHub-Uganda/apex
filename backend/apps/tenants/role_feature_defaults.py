"""Default per-feature permissions for academic portal roles.

School admins can override any value in Permission Settings. When no granular
feature overrides exist for a module, these defaults apply instead of granting
full module read/write to every child feature.
"""
from __future__ import annotations

from typing import Any

from apps.core.constants import UserRole, normalize_role

_PERM = dict[str, bool]


def _rw() -> _PERM:
    return {"can_read": True, "can_write": True}


def _r() -> _PERM:
    return {"can_read": True, "can_write": False}


def _deny() -> _PERM:
    return {"can_read": False, "can_write": False}


_TEACHER_ACADEMICS: dict[str, _PERM] = {
    "teacher_workspace": _rw(),
    "academic_years": _deny(),
    "terms": _r(),
    "classes": _r(),
    "streams": _r(),
    "departments": _deny(),
    "subjects": _r(),
    "subject_assignment": _deny(),
    "grading": _deny(),
    "student_promotion": _deny(),
    "homework": _rw(),
    "assignments": _rw(),
    "timetables": _r(),
    "periods": _r(),
    "classrooms": _r(),
    "class_teacher_tools": _deny(),
    "hod_workspace": _deny(),
    "dos_workspace": _deny(),
    "teacher_assignments": _deny(),
    "class_notices": _deny(),
    "discipline_remarks": _deny(),
}

_TEACHER_EXAMINATIONS: dict[str, _PERM] = {
    "examination_management": _r(),
    "assessment_management": _rw(),
    "marks_entry": _rw(),  # subject-scoped write enforced in API
    "result_processing": _r(),  # view own subject results only
    "report_cards": _deny(),  # subject teachers do not print report cards
    "grade_calculation": _rw(),  # apply scheme to own subject marks
    "marks_approval": _deny(),
    "examination_sessions": _deny(),
    "class_report_cards": _deny(),
}

_TEACHER_ATTENDANCE: dict[str, _PERM] = {
    "student_attendance": _rw(),
    "lesson_attendance": _rw(),
    "staff_attendance": _deny(),
    "attendance_sessions": _deny(),
}

_CLASS_TEACHER_EXTRA: dict[str, _PERM] = {
    "class_teacher_tools": _rw(),
    "class_notices": _rw(),
    "discipline_remarks": _rw(),
    "class_report_cards": _rw(),
}

_HOD_ACADEMICS: dict[str, _PERM] = {
    "hod_workspace": _rw(),
    "teacher_workspace": _deny(),
    "academic_years": _r(),
    "terms": _r(),
    "classes": _r(),
    "streams": _r(),
    "departments": _r(),
    "subjects": _rw(),
    "subject_assignment": _r(),
    "grading": _r(),
    "student_promotion": _deny(),
    "homework": _r(),
    "assignments": _r(),
    "timetables": _r(),
    "periods": _r(),
    "classrooms": _r(),
    "class_teacher_tools": _deny(),
    "dos_workspace": _deny(),
    "teacher_assignments": _r(),
    "class_notices": _r(),
    "discipline_remarks": _rw(),
}

_HOD_EXAMINATIONS: dict[str, _PERM] = {
    "examination_management": _r(),
    "assessment_management": _r(),
    "marks_entry": _r(),
    "result_processing": _r(),
    "report_cards": _r(),
    "grade_calculation": _r(),
    "marks_approval": _rw(),
    "examination_sessions": _r(),
    "class_report_cards": _r(),
}

_HOD_ATTENDANCE: dict[str, _PERM] = {
    "student_attendance": _r(),
    "lesson_attendance": _r(),
    "staff_attendance": _deny(),
    "attendance_sessions": _r(),
}

_DOS_ACADEMICS: dict[str, _PERM] = {
    "dos_workspace": _rw(),
    "teacher_workspace": _deny(),
    "hod_workspace": _deny(),
    "academic_years": _rw(),
    "terms": _rw(),
    "classes": _rw(),
    "streams": _rw(),
    "departments": _rw(),
    "subjects": _rw(),
    "subject_assignment": _rw(),
    "grading": _rw(),
    "student_promotion": _rw(),
    "homework": _rw(),
    "assignments": _rw(),
    "timetables": _rw(),
    "periods": _rw(),
    "classrooms": _rw(),
    "teacher_assignments": _rw(),
    "class_notices": _rw(),
    "discipline_remarks": _rw(),
    "class_teacher_tools": _r(),
}

_DOS_EXAMINATIONS: dict[str, _PERM] = {
    "examination_management": _rw(),
    # DoS may manage assessment lifecycle (including publishing), but cannot edit marks.
    "assessment_management": _rw(),
    # DoS reads all marks/results and prints report cards — never enters/edits scores.
    "marks_entry": _r(),
    "result_processing": _r(),
    "report_cards": _rw(),  # generate/print only; mark edits blocked in API
    "grade_calculation": _r(),
    "marks_approval": _rw(),
    "examination_sessions": _rw(),
    "class_report_cards": _rw(),
}

_DOS_ATTENDANCE: dict[str, _PERM] = {
    "student_attendance": _rw(),
    "lesson_attendance": _rw(),
    "staff_attendance": _r(),
    "attendance_sessions": _rw(),
}

_DOS_ANALYTICS: dict[str, _PERM] = {
    "dashboard_analytics": _rw(),
    "academic_analytics": _rw(),
}

_CLASS_TEACHER_ROLE_ACADEMICS: dict[str, _PERM] = {
    **_TEACHER_ACADEMICS,
    **_CLASS_TEACHER_EXTRA,
    "teacher_workspace": _r(),
    "hod_workspace": _deny(),
    "dos_workspace": _deny(),
}

_CLASS_TEACHER_EXAMINATIONS: dict[str, _PERM] = {
    "examination_management": _r(),
    "assessment_management": _r(),
    # Marks write only for subjects they teach (as subject teacher); not for whole class
    "marks_entry": _rw(),
    "result_processing": _r(),
    "report_cards": _rw(),  # generate/print headed classes + class-teacher remarks (API enforces)
    "grade_calculation": _rw(),  # only for taught subjects
    "marks_approval": _deny(),
    "examination_sessions": _r(),
    "class_report_cards": _rw(),
}

_ASSISTANT_BURSAR_FINANCE: dict[str, _PERM] = {
    "assistant_bursar_workspace": _rw(),
    "bursar_workspace": _deny(),
    "fee_structures": _r(),
    "fee_categories": _r(),
    "discounts": _rw(),
    "student_billing": _rw(),
    "invoice_generation": _rw(),
    "payment_recording": _rw(),
    "misc_income": _rw(),
    "expenses": _rw(),
    "refunds": _rw(),
    "debtor_management": _rw(),
    "finance_notes": _rw(),
    "financial_reports": _r(),
    "finance_analytics": _r(),
    "transaction_approval": _deny(),
    "budget_management": _deny(),
    "financial_accounts": _deny(),
    "accounting_periods": _deny(),
    "salary_structures": _deny(),
    "payroll_runs": _deny(),
    "payslips": _deny(),
}

_BURSAR_FINANCE: dict[str, _PERM] = {
    "bursar_workspace": _rw(),
    "assistant_bursar_workspace": _r(),
    "fee_structures": _rw(),
    "fee_categories": _rw(),
    "discounts": _rw(),
    "student_billing": _rw(),
    "invoice_generation": _rw(),
    "payment_recording": _rw(),
    "misc_income": _rw(),
    "expenses": _rw(),
    "refunds": _rw(),
    "debtor_management": _rw(),
    "finance_notes": _rw(),
    "financial_reports": _rw(),
    "finance_analytics": _rw(),
    "transaction_approval": _rw(),
    "budget_management": _rw(),
    "financial_accounts": _rw(),
    "accounting_periods": _rw(),
    "salary_structures": _rw(),
    "payroll_runs": _r(),
    "payslips": _r(),
}

_HOSTEL_MANAGER_PERMISSIONS: dict[str, _PERM] = {
    "hostel_manager_workspace": _rw(),
    "hostel_management": _rw(),
    "rooms": _rw(),
    "room_allocation": _rw(),
    "hostel_maintenance": _rw(),
    "hostel_visitors": _rw(),
    "hostel_discipline": _rw(),
    "hostel_inventory": _rw(),
    "hostel_fees": _rw(),
    "hostel_reports": _r(),
    "dashboard_analytics": _r(),
}

_HR_MANAGER_PERMISSIONS: dict[str, _PERM] = {
    "hr_manager_workspace": _rw(),
    "staff_management": _rw(),
    "hr_departments": _rw(),
    "positions": _rw(),
    "leave_types": _rw(),
    "leave_requests": _rw(),
    "performance_reviews": _rw(),
    "staff_contracts": _rw(),
    "staff_discipline": _rw(),
    "staff_qualifications": _rw(),
    "staff_documents": _rw(),
    "work_schedules": _rw(),
    "hr_reports": _r(),
    "hr_analytics": _r(),
    "staff_attendance": _r(),
    # Payroll is separately permissioned; HR managers may view assigned structures.
    "salary_structures": _r(),
    "dashboard_analytics": _r(),
}

_LIBRARIAN_PERMISSIONS: dict[str, _PERM] = {
    "librarian_workspace": _rw(),
    "library_management": _rw(),
    "book_categories": _rw(),
    "borrowing": _rw(),
    "returns": _rw(),
    "reservations": _rw(),
    "library_fines": _rw(),
    "book_suppliers": _rw(),
    "library_reports": _r(),
    "dashboard_analytics": _r(),
}

DEFAULT_ROLE_FEATURE_PERMISSIONS: dict[str, dict[str, _PERM]] = {
    UserRole.TEACHER: {
        **_TEACHER_ACADEMICS,
        **_TEACHER_EXAMINATIONS,
        **_TEACHER_ATTENDANCE,
    },
    UserRole.CLASS_TEACHER: {
        **_CLASS_TEACHER_ROLE_ACADEMICS,
        **_CLASS_TEACHER_EXAMINATIONS,
        **_TEACHER_ATTENDANCE,
    },
    UserRole.HEAD_OF_DEPARTMENT: {
        **_HOD_ACADEMICS,
        **_HOD_EXAMINATIONS,
        **_HOD_ATTENDANCE,
    },
    UserRole.DIRECTOR_OF_STUDIES: {
        **_DOS_ACADEMICS,
        **_DOS_EXAMINATIONS,
        **_DOS_ATTENDANCE,
        **_DOS_ANALYTICS,
    },
    UserRole.DEPUTY_HEAD_TEACHER: {
        **_HOD_ACADEMICS,
        **_HOD_EXAMINATIONS,
        **_HOD_ATTENDANCE,
        "dashboard_analytics": _r(),
    },
    UserRole.HEAD_TEACHER: {
        **_DOS_ACADEMICS,
        **_DOS_EXAMINATIONS,
        **_DOS_ATTENDANCE,
        "dashboard_analytics": _r(),
    },
    UserRole.ASSISTANT_BURSAR: {
        **_ASSISTANT_BURSAR_FINANCE,
        "dashboard_analytics": _r(),
    },
    UserRole.BURSAR: {
        **_BURSAR_FINANCE,
        "dashboard_analytics": _rw(),
    },
    UserRole.PARENT: {
        # Finance — statements only (child-scoped on the API)
        "parent_fee_statements": _r(),
        "student_billing": _r(),
        "fee_structures": _r(),
        "payment_recording": _deny(),
        "finance_analytics": _deny(),
        "financial_reports": _deny(),
        "bursar_workspace": _deny(),
        "assistant_bursar_workspace": _deny(),
        "transaction_approval": _deny(),
        "invoice_generation": _deny(),
        "discounts": _deny(),
        "refunds": _deny(),
        # Academics — read-only child-scoped views
        "terms": _r(),
        "classes": _r(),
        "timetables": _r(),
        "homework": _r(),
        "teacher_workspace": _deny(),
        "hod_workspace": _deny(),
        "dos_workspace": _deny(),
        "subject_assignment": _deny(),
        # Examinations / progress — fee-gated at API layer
        "report_cards": _r(),
        "examination_management": _r(),
        "marks_entry": _deny(),
        "marks_approval": _deny(),
        "grade_calculation": _deny(),
        "assessment_management": _deny(),
        # Attendance
        "student_attendance": _r(),
        "lesson_attendance": _deny(),
        "staff_attendance": _deny(),
    },
    UserRole.HOSTEL_MANAGER: _HOSTEL_MANAGER_PERMISSIONS,
    UserRole.HR_MANAGER: _HR_MANAGER_PERMISSIONS,
    UserRole.LIBRARIAN: _LIBRARIAN_PERMISSIONS,
}


def get_default_feature_permission(role: str, feature_key: str) -> dict[str, bool] | None:
    """Return default read/write for a role/feature, or None to inherit module level."""
    canonical = normalize_role(role)
    # Retired plan SKUs — never surface in role matrices as assignable modules.
    if feature_key in {"delete_user", "roles_permissions", "school_settings"}:
        return None
    perms = DEFAULT_ROLE_FEATURE_PERMISSIONS.get(canonical, {}).get(feature_key)
    if perms is None:
        return None
    return perms.copy()


def merge_class_teacher_feature_permissions(
    base: dict[str, dict[str, bool]],
    *,
    is_class_teacher: bool,
) -> dict[str, dict[str, bool]]:
    """Elevate class-teacher feature flags when the user is assigned to a class."""
    if not is_class_teacher:
        return base
    merged = {key: value.copy() for key, value in base.items()}
    for feature_key, perms in _CLASS_TEACHER_EXTRA.items():
        existing = merged.get(feature_key, {"can_read": False, "can_write": False})
        merged[feature_key] = {
            "can_read": existing.get("can_read") or perms["can_read"],
            "can_write": existing.get("can_write") or perms["can_write"],
        }
    return merged
