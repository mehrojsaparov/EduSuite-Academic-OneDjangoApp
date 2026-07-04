import re

from rest_framework import serializers

from .models import (
    Attendance,
    Branch,
    Course,
    Enrollment,
    Group,
    Room,
    Student,
    Teacher,
    WaitingList,
)


class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = ["id", "name", "address", "phone", "created_at", "updated_at"]


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = [
            "id",
            "name",
            "level",
            "description",
            "duration_months",
            "price",
            "currency",
            "created_at",
            "updated_at",
        ]


class RoomSerializer(serializers.ModelSerializer):
    branch_name = serializers.CharField(source="branch.name", read_only=True)

    class Meta:
        model = Room
        fields = [
            "id",
            "name",
            "branch",
            "branch_name",
            "capacity",
            "created_at",
            "updated_at",
        ]


class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = [
            "id",
            "first_name",
            "last_name",
            "phone",
            "email",
            "specialization",
            "created_at",
            "updated_at",
        ]


class StudentSerializer(serializers.ModelSerializer):
    branch_name = serializers.CharField(source="branch.name", read_only=True)

    class Meta:
        model = Student
        fields = [
            "id",
            "first_name",
            "last_name",
            "phone",
            "birth_date",
            "parent_phone",
            "branch",
            "branch_name",
            "created_at",
            "updated_at",
        ]


class GroupSerializer(serializers.ModelSerializer):
    course_name = serializers.CharField(source="course.name", read_only=True)
    teacher_name = serializers.SerializerMethodField()
    branch_name = serializers.CharField(source="branch.name", read_only=True)
    enrolled_count = serializers.SerializerMethodField()

    class Meta:
        model = Group
        fields = [
            "id",
            "name",
            "course",
            "course_name",
            "teacher",
            "teacher_name",
            "branch",
            "branch_name",
            "start_date",
            "status",
            "capacity",
            "schedule",
            "enrolled_count",
            "created_at",
            "updated_at",
        ]

    def get_teacher_name(self, obj):
        return str(obj.teacher) if obj.teacher_id else None

    def get_enrolled_count(self, obj):
        return obj.enrollments.filter(status=Enrollment.Status.ACTIVE).count()

    def validate_schedule(self, value):
        """schedule quyidagi ko'rinishda bo'lishi kerak:
        {"days": ["mon", "wed", "fri"], "start_time": "09:00", "end_time": "10:30"}
        """
        if not isinstance(value, dict):
            raise serializers.ValidationError(
                "schedule obyekt bo'lishi kerak, masalan "
                "{'days': ['mon','wed'], 'start_time': '09:00', 'end_time': '10:30'}"
            )

        days = value.get("days")
        if not days:
            raise serializers.ValidationError("schedule.days majburiy va bo'sh bo'lmasligi kerak.")
        valid_days = {"mon", "tue", "wed", "thu", "fri", "sat", "sun"}
        invalid = set(days) - valid_days
        if invalid:
            raise serializers.ValidationError(f"Noto'g'ri kunlar: {sorted(invalid)}")

        time_pattern = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
        start_time = value.get("start_time")
        end_time = value.get("end_time")
        if not start_time or not time_pattern.match(start_time):
            raise serializers.ValidationError("schedule.start_time 'HH:MM' formatida bo'lishi kerak.")
        if not end_time or not time_pattern.match(end_time):
            raise serializers.ValidationError("schedule.end_time 'HH:MM' formatida bo'lishi kerak.")
        if start_time >= end_time:
            raise serializers.ValidationError("schedule.start_time schedule.end_time dan oldin bo'lishi kerak.")

        return value


class GroupEnrollSerializer(serializers.Serializer):
    """POST /groups/{id}/enroll/ uchun. Group group ni URL'dan olinadi."""

    student = serializers.PrimaryKeyRelatedField(queryset=Student.objects.all())
    start_date = serializers.DateField()

    def create(self, validated_data):
        group = self.context["group"]
        enrollment, _ = Enrollment.objects.get_or_create(
            student=validated_data["student"],
            group=group,
            defaults={"start_date": validated_data["start_date"]},
        )
        return enrollment

    def validate(self, attrs):
        group = self.context["group"]
        active_count = group.enrollments.filter(status=Enrollment.Status.ACTIVE).count()
        if active_count >= group.capacity:
            raise serializers.ValidationError("Guruh to'lgan (capacity limitiga yetdi).")
        return attrs


class EnrollmentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.__str__", read_only=True)

    class Meta:
        model = Enrollment
        fields = [
            "id",
            "student",
            "student_name",
            "group",
            "start_date",
            "status",
            "created_at",
            "updated_at",
        ]


class AttendanceSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="enrollment.student.__str__", read_only=True)
    group = serializers.PrimaryKeyRelatedField(source="enrollment.group", read_only=True)

    class Meta:
        model = Attendance
        fields = [
            "id",
            "enrollment",
            "student_name",
            "group",
            "lesson_date",
            "status",
            "created_at",
            "updated_at",
        ]


class AttendanceBulkRecordSerializer(serializers.Serializer):
    enrollment = serializers.PrimaryKeyRelatedField(queryset=Enrollment.objects.all())
    status = serializers.ChoiceField(choices=Attendance.Status.choices)


class AttendanceBulkSerializer(serializers.Serializer):
    group = serializers.PrimaryKeyRelatedField(queryset=Group.objects.all())
    lesson_date = serializers.DateField()
    records = AttendanceBulkRecordSerializer(many=True)

    def validate_records(self, value):
        if not value:
            raise serializers.ValidationError("records bo'sh bo'lmasligi kerak.")
        return value

    def create(self, validated_data):
        group = validated_data["group"]
        lesson_date = validated_data["lesson_date"]
        results = []
        for record in validated_data["records"]:
            enrollment = record["enrollment"]
            if enrollment.group_id != group.id:
                raise serializers.ValidationError(
                    f"enrollment {enrollment.id} bu guruhga tegishli emas."
                )
            attendance, _ = Attendance.objects.update_or_create(
                enrollment=enrollment,
                lesson_date=lesson_date,
                defaults={"status": record["status"]},
            )
            results.append(attendance)
        return results


class WaitingListSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.__str__", read_only=True)
    course_name = serializers.CharField(source="course.name", read_only=True)

    class Meta:
        model = WaitingList
        fields = [
            "id",
            "student",
            "student_name",
            "course",
            "course_name",
            "branch",
            "created_at",
        ]
