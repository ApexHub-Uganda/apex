from rest_framework import serializers

from apps.staff.models import Teacher
from apps.academics.models import (
    AcademicYear,
    AssessmentScheme,
    Assignment,
    Class,
    ClassNotice,
    ClassPrefect,
    Classroom,
    Department,
    DisciplineRemark,
    Homework,
    HomeworkSubmission,
    Period,
    Stream,
    StudentSubjectRegistration,
    Subject,
    SubjectCombination,
    SubjectPaper,
    TeachingAssignment,
    Term,
    Timetable,
    TimetableSchedule,
)

READ_ONLY = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]


class AcademicYearSerializer(serializers.ModelSerializer):
    is_previous = serializers.SerializerMethodField()

    class Meta:
        model = AcademicYear
        fields = "__all__"
        read_only_fields = READ_ONLY

    def get_is_previous(self, obj) -> bool:
        from apps.academics.singleton import period_is_previous

        return period_is_previous("academic_year", obj)

    def validate(self, attrs: dict) -> dict:
        from apps.academics.singleton import validate_academic_year_payload

        request = self.context.get("request")
        tenant = getattr(request.user, "tenant", None) if request else None
        validate_academic_year_payload(tenant=tenant, attrs=attrs, instance=self.instance)
        return attrs


class TermSerializer(serializers.ModelSerializer):
    academic_year_name = serializers.CharField(source="academic_year.name", read_only=True)
    is_previous = serializers.SerializerMethodField()

    class Meta:
        model = Term
        fields = "__all__"
        read_only_fields = READ_ONLY

    def get_is_previous(self, obj) -> bool:
        from apps.academics.singleton import period_is_previous

        return period_is_previous("term", obj)

    def validate(self, attrs: dict) -> dict:
        from apps.academics.singleton import validate_term_payload

        request = self.context.get("request")
        tenant = getattr(request.user, "tenant", None) if request else None
        validate_term_payload(tenant=tenant, attrs=attrs, instance=self.instance)
        return attrs


class DepartmentSerializer(serializers.ModelSerializer):
    head_name = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = "__all__"
        read_only_fields = READ_ONLY

    def get_head_name(self, obj) -> str | None:
        return obj.head.full_name if obj.head_id else None

    def validate(self, attrs: dict) -> dict:
        if attrs.get("head") == "":
            attrs["head"] = None
        return attrs


class ClassSerializer(serializers.ModelSerializer):
    academic_year_name = serializers.CharField(source="academic_year.name", read_only=True)
    class_teacher_name = serializers.SerializerMethodField()
    student_count = serializers.SerializerMethodField()
    class_teacher = serializers.PrimaryKeyRelatedField(
        queryset=Teacher.objects.none(),
        required=False,
        allow_null=True,
    )
    streams = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        write_only=True,
    )

    class Meta:
        model = Class
        fields = "__all__"
        read_only_fields = READ_ONLY

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        tenant = getattr(request.user, "tenant", None) if request and getattr(request.user, "is_authenticated", False) else None
        if tenant is not None:
            self.fields["class_teacher"].queryset = Teacher.objects.filter(
                tenant=tenant,
                is_deleted=False,
                staff__is_deleted=False,
                staff__status="active",
            )

    def get_class_teacher_name(self, obj) -> str | None:
        if obj.class_teacher and obj.class_teacher.staff:
            return obj.class_teacher.staff.full_name
        return None

    def get_student_count(self, obj) -> int:
        return obj.students.filter(status="active").count()

    def to_representation(self, instance):
        data = super().to_representation(instance)
        active_streams = instance.streams.filter(is_deleted=False).select_related(
            "class_teacher", "class_teacher__staff",
        ).order_by("name")
        data["streams"] = [
            {
                "id": str(s.id),
                "name": s.name,
                "capacity": s.capacity,
                "class_teacher": str(s.class_teacher_id) if s.class_teacher_id else None,
                "class_teacher_name": (
                    s.class_teacher.staff.full_name
                    if s.class_teacher_id and s.class_teacher and s.class_teacher.staff_id
                    else None
                ),
            }
            for s in active_streams
        ]
        return data

    def _validate_streams_payload(self, raw_streams, *, tenant):
        if raw_streams is None:
            return None
        cleaned = []
        seen_names: set[str] = set()
        teacher_ids = {
            str(item.get("class_teacher"))
            for item in raw_streams
            if item.get("class_teacher")
        }
        teachers_by_id = {}
        if teacher_ids and tenant is not None:
            teachers_by_id = {
                str(t.id): t
                for t in Teacher.objects.filter(
                    tenant=tenant,
                    id__in=teacher_ids,
                    is_deleted=False,
                    staff__is_deleted=False,
                    staff__status="active",
                )
            }

        for item in raw_streams:
            name = str(item.get("name") or "").strip()
            if not name:
                continue
            key = name.lower()
            if key in seen_names:
                raise serializers.ValidationError({"streams": f"Duplicate stream name '{name}'."})
            seen_names.add(key)

            raw_cap = item.get("capacity")
            try:
                capacity = int(raw_cap) if raw_cap not in (None, "") else 40
            except (TypeError, ValueError):
                raise serializers.ValidationError({"streams": f"Invalid capacity for stream '{name}'."})
            if capacity < 1:
                raise serializers.ValidationError({"streams": f"Capacity for stream '{name}' must be at least 1."})

            teacher_id = item.get("class_teacher") or None
            teacher = None
            if teacher_id:
                teacher = teachers_by_id.get(str(teacher_id))
                if teacher is None:
                    raise serializers.ValidationError({"streams": f"Invalid stream teacher for '{name}'."})

            cleaned.append({
                "id": str(item["id"]) if item.get("id") else None,
                "name": name,
                "capacity": capacity,
                "class_teacher": teacher,
            })
        return cleaned

    def _sync_streams(self, instance, cleaned_streams, *, actor):
        if cleaned_streams is None:
            return
        from apps.academics.services.class_teachers import _after_assignment_change

        existing = {
            str(s.id): s
            for s in Stream.objects.filter(tenant=instance.tenant, school_class=instance, is_deleted=False)
        }
        keep_ids = {item["id"] for item in cleaned_streams if item.get("id") and item["id"] in existing}

        for stream_id, stream in existing.items():
            if stream_id in keep_ids:
                continue
            active_students = stream.students.filter(is_deleted=False, status="active").count()
            if active_students:
                raise serializers.ValidationError({
                    "streams": (
                        f"Cannot remove stream '{stream.name}' while "
                        f"{active_students} active student(s) remain assigned."
                    ),
                })
            previous_teacher = stream.class_teacher
            stream.soft_delete(user=actor)
            ClassPrefect.objects.filter(
                tenant=instance.tenant,
                stream=stream,
                is_deleted=False,
            ).update(is_deleted=True, updated_by=actor)
            if previous_teacher:
                _after_assignment_change(
                    tenant=instance.tenant,
                    teacher=None,
                    previous=previous_teacher,
                    actor=actor,
                )

        for item in cleaned_streams:
            stream_id = item.get("id")
            if stream_id and stream_id in existing:
                stream = existing[stream_id]
                previous_teacher = stream.class_teacher
                stream.name = item["name"]
                stream.capacity = item["capacity"]
                stream.class_teacher = item["class_teacher"]
                stream.updated_by = actor
                stream.save(update_fields=["name", "capacity", "class_teacher", "updated_by", "updated_at"])
                if previous_teacher != stream.class_teacher:
                    _after_assignment_change(
                        tenant=instance.tenant,
                        teacher=stream.class_teacher,
                        previous=previous_teacher,
                        actor=actor,
                    )
            else:
                stream = Stream.objects.create(
                    tenant=instance.tenant,
                    school_class=instance,
                    name=item["name"],
                    capacity=item["capacity"],
                    class_teacher=item["class_teacher"],
                    created_by=actor,
                    updated_by=actor,
                )
                if stream.class_teacher:
                    _after_assignment_change(
                        tenant=instance.tenant,
                        teacher=stream.class_teacher,
                        previous=None,
                        actor=actor,
                    )

    def validate(self, attrs: dict) -> dict:
        if attrs.get("class_teacher") == "":
            attrs["class_teacher"] = None
        name = attrs.get("name") or getattr(self.instance, "name", None)
        code = attrs.get("code") or getattr(self.instance, "code", None)
        academic_year = attrs.get("academic_year") or getattr(self.instance, "academic_year", None)
        if not name or not str(name).strip():
            raise serializers.ValidationError({"name": "Class name is required."})
        if not code or not str(code).strip():
            raise serializers.ValidationError({"code": "Class code is required."})
        if academic_year is None and self.instance is None:
            raise serializers.ValidationError({"academic_year": "Academic year is required."})
        if "streams" in attrs:
            request = self.context.get("request")
            tenant = (
                getattr(self.instance, "tenant", None)
                or (getattr(request.user, "tenant", None) if request and getattr(request.user, "is_authenticated", False) else None)
            )
            attrs["streams"] = self._validate_streams_payload(attrs["streams"], tenant=tenant)
        return attrs

    def create(self, validated_data):
        from django.db import transaction

        streams_data = validated_data.pop("streams", None)
        request = self.context.get("request")
        actor = getattr(request, "user", None) if request else None
        with transaction.atomic():
            instance = super().create(validated_data)
            if instance.class_teacher_id:
                from apps.academics.services.class_teachers import apply_class_teacher_from_class_update

                apply_class_teacher_from_class_update(
                    tenant=instance.tenant,
                    school_class=instance,
                    previous_teacher_id=None,
                    actor=actor,
                )
            if streams_data:
                self._sync_streams(instance, streams_data, actor=actor)
        return instance

    def update(self, instance, validated_data):
        from django.db import transaction

        streams_data = validated_data.pop("streams", None)
        previous_teacher_id = instance.class_teacher_id
        request = self.context.get("request")
        actor = getattr(request, "user", None) if request else None
        with transaction.atomic():
            instance = super().update(instance, validated_data)
            if "class_teacher" in validated_data or previous_teacher_id != instance.class_teacher_id:
                from apps.academics.services.class_teachers import apply_class_teacher_from_class_update

                apply_class_teacher_from_class_update(
                    tenant=instance.tenant,
                    school_class=instance,
                    previous_teacher_id=previous_teacher_id,
                    actor=actor,
                )
            if streams_data is not None:
                self._sync_streams(instance, streams_data, actor=actor)
        return instance


class ClassPrefectSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    admission_number = serializers.CharField(source="student.admission_number", read_only=True)
    stream_name = serializers.CharField(source="stream.name", read_only=True, allow_null=True)
    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = ClassPrefect
        fields = [
            "id", "student", "student_name", "admission_number",
            "school_class", "stream", "stream_name", "role", "role_display",
            "appointed_by", "tenant", "created_at", "updated_at",
        ]
        read_only_fields = READ_ONLY + ["appointed_by"]

    def validate(self, attrs: dict) -> dict:
        if attrs.get("stream") == "":
            attrs["stream"] = None

        student = attrs.get("student") or getattr(self.instance, "student", None)
        school_class = attrs.get("school_class") or getattr(self.instance, "school_class", None)
        stream = attrs.get("stream") if "stream" in attrs else getattr(self.instance, "stream", None)

        request = self.context.get("request")
        tenant = getattr(request.user, "tenant", None) if request else getattr(student, "tenant", None)

        if student and school_class and student.school_class_id != school_class.id:
            raise serializers.ValidationError({
                "student": "Student must belong to the selected class.",
            })
        if stream and school_class and stream.school_class_id != school_class.id:
            raise serializers.ValidationError({
                "stream": "Stream must belong to the selected class.",
            })
        if student and stream and student.stream_id and student.stream_id != stream.id:
            raise serializers.ValidationError({
                "student": "Student must belong to the selected stream.",
            })

        if tenant and student and school_class:
            duplicate = ClassPrefect.objects.filter(
                tenant=tenant,
                school_class=school_class,
                student=student,
                stream=stream,
                is_deleted=False,
            )
            if self.instance is not None:
                duplicate = duplicate.exclude(pk=self.instance.pk)
            if duplicate.exists():
                raise serializers.ValidationError({
                    "student": "This student is already appointed as a class prefect for this scope.",
                })
        return attrs


class StreamSerializer(serializers.ModelSerializer):
    school_class_name = serializers.CharField(source="school_class.name", read_only=True)
    school_class_code = serializers.CharField(source="school_class.code", read_only=True)
    class_teacher_name = serializers.SerializerMethodField()
    student_count = serializers.SerializerMethodField()
    class_teacher = serializers.PrimaryKeyRelatedField(
        queryset=Teacher.objects.none(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Stream
        fields = "__all__"
        read_only_fields = READ_ONLY

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        tenant = getattr(request.user, "tenant", None) if request and getattr(request.user, "is_authenticated", False) else None
        if tenant is not None:
            self.fields["class_teacher"].queryset = Teacher.objects.filter(
                tenant=tenant,
                is_deleted=False,
                staff__is_deleted=False,
                staff__status="active",
            )

    def get_class_teacher_name(self, obj) -> str | None:
        if obj.class_teacher_id and obj.class_teacher and obj.class_teacher.staff_id:
            return obj.class_teacher.staff.full_name
        return None

    def get_student_count(self, obj) -> int:
        return obj.students.filter(status="active").count()

    def validate(self, attrs: dict) -> dict:
        if attrs.get("class_teacher") == "":
            attrs["class_teacher"] = None
        name = attrs.get("name") or getattr(self.instance, "name", None)
        school_class = attrs.get("school_class") or getattr(self.instance, "school_class", None)
        if not name or not str(name).strip():
            raise serializers.ValidationError({"name": "Stream name is required."})
        if school_class is None and self.instance is None:
            raise serializers.ValidationError({"school_class": "Class is required."})
        return attrs

    def update(self, instance, validated_data):
        previous_teacher = instance.class_teacher
        instance = super().update(instance, validated_data)
        if "class_teacher" in validated_data:
            from apps.academics.services.class_teachers import _after_assignment_change

            request = self.context.get("request")
            _after_assignment_change(
                tenant=instance.tenant,
                teacher=instance.class_teacher,
                previous=previous_teacher,
                actor=getattr(request, "user", None) if request else None,
            )
        return instance


class SubjectPaperSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubjectPaper
        fields = ["id", "subject", "code", "name", "sort_order", "created_at", "updated_at"]
        read_only_fields = READ_ONLY


class SubjectSerializer(serializers.ModelSerializer):
    papers = SubjectPaperSerializer(many=True, read_only=True)
    paper_codes = serializers.CharField(required=False, allow_blank=True, write_only=True)
    paper_codes_display = serializers.SerializerMethodField()

    class Meta:
        model = Subject
        fields = [
            "id", "name", "code", "department", "description", "is_compulsory",
            "papers", "paper_codes", "paper_codes_display",
            "created_at", "updated_at",
        ]
        read_only_fields = READ_ONLY

    def get_paper_codes_display(self, obj) -> str:
        return ", ".join(p.code for p in obj.papers.all())

    def _sync_paper_codes(self, subject: Subject, raw: str | None) -> None:
        if raw is None:
            return
        SubjectPaper.objects.filter(subject=subject).delete()
        codes = [part.strip() for part in raw.split(",") if part.strip()]
        for index, code in enumerate(codes, start=1):
            SubjectPaper.objects.create(
                tenant=subject.tenant,
                subject=subject,
                code=code,
                sort_order=index,
            )

    def create(self, validated_data):
        paper_codes = validated_data.pop("paper_codes", "")
        subject = super().create(validated_data)
        self._sync_paper_codes(subject, paper_codes)
        return subject

    def update(self, instance, validated_data):
        paper_codes = validated_data.pop("paper_codes", None)
        subject = super().update(instance, validated_data)
        if paper_codes is not None:
            self._sync_paper_codes(subject, paper_codes)
        return subject


class TimetableSerializer(serializers.ModelSerializer):
    school_class_name = serializers.CharField(source="school_class.name", read_only=True)
    subject_name = serializers.SerializerMethodField()
    subject_code = serializers.SerializerMethodField()
    teacher_name = serializers.SerializerMethodField()
    period_name = serializers.CharField(source="period.name", read_only=True)
    stream_name = serializers.CharField(source="stream.name", read_only=True)
    day_label = serializers.SerializerMethodField()
    is_schedule_locked = serializers.SerializerMethodField()

    class Meta:
        model = Timetable
        fields = "__all__"
        read_only_fields = READ_ONLY

    def get_subject_name(self, obj) -> str:
        if obj.subject_id:
            return obj.subject.name
        return obj.slot_label or ("Break" if obj.is_break_slot else "")

    def get_subject_code(self, obj) -> str:
        return obj.subject.code if obj.subject_id else ""

    def get_teacher_name(self, obj) -> str:
        if not obj.teacher_id:
            return ""
        staff = getattr(obj.teacher, "staff", None)
        return staff.full_name if staff else ""

    def get_day_label(self, obj) -> str:
        labels = {
            0: "Monday", 1: "Tuesday", 2: "Wednesday", 3: "Thursday",
            4: "Friday", 5: "Saturday", 6: "Sunday",
        }
        return labels.get(obj.day_of_week, "") if obj.day_of_week is not None else ""

    def get_is_schedule_locked(self, obj) -> bool:
        if not obj.schedule_id:
            return False
        return bool(obj.schedule.is_locked or obj.schedule.status == "active")


class TimetableScheduleSerializer(serializers.ModelSerializer):
    term_name = serializers.CharField(source="term.name", read_only=True)
    examination_session_name = serializers.CharField(
        source="examination_session.name", read_only=True,
    )

    class Meta:
        model = TimetableSchedule
        fields = "__all__"
        read_only_fields = READ_ONLY


class TeachingAssignmentSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source="teacher.staff.full_name", read_only=True)
    school_class_name = serializers.CharField(source="school_class.name", read_only=True)
    school_class_code = serializers.CharField(source="school_class.code", read_only=True)
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    subject_code = serializers.CharField(source="subject.code", read_only=True)
    academic_year_name = serializers.CharField(source="academic_year.name", read_only=True)

    class Meta:
        model = TeachingAssignment
        fields = [
            "id", "tenant", "teacher", "teacher_name",
            "school_class", "school_class_name", "school_class_code",
            "subject", "subject_name", "subject_code",
            "academic_year", "academic_year_name",
            "is_active", "notes",
            "created_at", "updated_at",
        ]
        read_only_fields = READ_ONLY + ["academic_year"]

    def validate(self, attrs: dict) -> dict:
        school_class = attrs.get("school_class") or getattr(self.instance, "school_class", None)
        teacher = attrs.get("teacher") or getattr(self.instance, "teacher", None)
        subject = attrs.get("subject") or getattr(self.instance, "subject", None)
        if school_class is None or teacher is None or subject is None:
            return attrs
        if school_class.tenant_id != teacher.tenant_id or school_class.tenant_id != subject.tenant_id:
            raise serializers.ValidationError("Teacher, class, and subject must belong to the same school.")
        attrs["academic_year"] = school_class.academic_year
        return attrs


class TeachingAssignmentBulkSerializer(serializers.Serializer):
    teacher = serializers.UUIDField()
    school_class = serializers.UUIDField()
    subject_ids = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=False,
        min_length=1,
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class TeachingAssignmentEntrySerializer(serializers.Serializer):
    school_class = serializers.UUIDField()
    subject = serializers.UUIDField()


class TeachingAssignmentTeacherSyncSerializer(serializers.Serializer):
    teacher = serializers.UUIDField()
    assignments = serializers.ListField(
        child=TeachingAssignmentEntrySerializer(),
        allow_empty=False,
        min_length=1,
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_assignments(self, value: list[dict]) -> list[dict]:
        seen: set[tuple[str, str]] = set()
        for entry in value:
            key = (str(entry["school_class"]), str(entry["subject"]))
            if key in seen:
                raise serializers.ValidationError(
                    "Each class and subject combination can only appear once per teacher.",
                )
            seen.add(key)
        return value


class AssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Assignment
        fields = "__all__"
        read_only_fields = READ_ONLY


class HomeworkSerializer(serializers.ModelSerializer):
    class Meta:
        model = Homework
        fields = "__all__"
        read_only_fields = READ_ONLY


class HomeworkSubmissionSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    homework_title = serializers.CharField(source="homework.title", read_only=True)

    class Meta:
        model = HomeworkSubmission
        fields = "__all__"
        read_only_fields = READ_ONLY


class AssessmentSchemeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssessmentScheme
        fields = "__all__"
        read_only_fields = READ_ONLY

    def create(self, validated_data):
        if validated_data.get("is_default"):
            tenant = self.context["request"].user.tenant
            AssessmentScheme.objects.filter(tenant=tenant, is_default=True, is_deleted=False).update(is_default=False)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if validated_data.get("is_default"):
            AssessmentScheme.objects.filter(
                tenant=instance.tenant, is_default=True, is_deleted=False,
            ).exclude(pk=instance.pk).update(is_default=False)
        return super().update(instance, validated_data)


class SubjectCombinationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubjectCombination
        fields = "__all__"
        read_only_fields = READ_ONLY


class StudentSubjectRegistrationSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    subject_code = serializers.CharField(source="subject.code", read_only=True)

    class Meta:
        model = StudentSubjectRegistration
        fields = "__all__"
        read_only_fields = READ_ONLY


class PeriodSerializer(serializers.ModelSerializer):
    class Meta:
        model = Period
        fields = "__all__"
        read_only_fields = READ_ONLY


class ClassroomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Classroom
        fields = "__all__"
        read_only_fields = READ_ONLY


class ClassNoticeSerializer(serializers.ModelSerializer):
    school_class_name = serializers.CharField(source="school_class.name", read_only=True)
    author_name = serializers.SerializerMethodField()

    class Meta:
        model = ClassNotice
        fields = "__all__"
        read_only_fields = READ_ONLY

    def get_author_name(self, obj) -> str | None:
        if obj.author and obj.author.staff:
            return obj.author.staff.full_name
        return None


class DisciplineRemarkSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    school_class_name = serializers.CharField(source="school_class.name", read_only=True)
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    recorded_by_name = serializers.SerializerMethodField()

    class Meta:
        model = DisciplineRemark
        fields = "__all__"
        read_only_fields = READ_ONLY

    def get_recorded_by_name(self, obj) -> str | None:
        if obj.recorded_by and obj.recorded_by.staff:
            return obj.recorded_by.staff.full_name
        return None