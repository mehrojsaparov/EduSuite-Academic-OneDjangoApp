import uuid

from django.db import models


class TimeStampedModel(models.Model):
    """Har bir modelga created_at/updated_at qo'shib beradigan abstract model."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Branch(TimeStampedModel):
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=500, blank=True)
    phone = models.CharField(max_length=32, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Course(TimeStampedModel):
    class Currency(models.TextChoices):
        UZS = "UZS", "UZS"
        USD = "USD", "USD"
        EUR = "EUR", "EUR"

    name = models.CharField(max_length=255)
    level = models.CharField(max_length=64, blank=True)  # masalan: beginner, intermediate...
    description = models.TextField(blank=True)
    duration_months = models.PositiveSmallIntegerField()
    price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(
        max_length=3, choices=Currency.choices, default=Currency.UZS
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Room(TimeStampedModel):
    name = models.CharField(max_length=255)
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="rooms")
    capacity = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["branch_id", "name"]

    def __str__(self):
        return f"{self.name} ({self.branch.name})"


class Teacher(TimeStampedModel):
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=32, blank=True)
    email = models.EmailField(blank=True)
    specialization = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["first_name", "last_name"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Student(TimeStampedModel):
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=32, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    parent_phone = models.CharField(max_length=32, blank=True)
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="students")

    class Meta:
        ordering = ["first_name", "last_name"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Group(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    name = models.CharField(max_length=255)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="groups")
    teacher = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, related_name="groups")
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="groups")
    start_date = models.DateField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    capacity = models.PositiveSmallIntegerField()
    # {"days": ["mon", "wed", "fri"], "start_time": "09:00", "end_time": "10:30"}
    schedule = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return self.name

    @property
    def schedule_days(self):
        return self.schedule.get("days", []) if isinstance(self.schedule, dict) else []

    @property
    def schedule_start_time(self):
        return self.schedule.get("start_time") if isinstance(self.schedule, dict) else None

    @property
    def schedule_end_time(self):
        return self.schedule.get("end_time") if isinstance(self.schedule, dict) else None


class Enrollment(TimeStampedModel):
    """Student <-> Group bog'lovchi model (group/enroll/ orqali yaratiladi)."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        DROPPED = "dropped", "Dropped"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="enrollments")
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="enrollments")
    start_date = models.DateField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        ordering = ["-start_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "group"], name="unique_student_group_enrollment"
            )
        ]

    def __str__(self):
        return f"{self.student} -> {self.group}"


class Attendance(TimeStampedModel):
    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        LATE = "late", "Late"
        ABSENT = "absent", "Absent"

    enrollment = models.ForeignKey(
        Enrollment, on_delete=models.CASCADE, related_name="attendances"
    )
    lesson_date = models.DateField()
    status = models.CharField(max_length=16, choices=Status.choices)

    class Meta:
        ordering = ["-lesson_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["enrollment", "lesson_date"], name="unique_enrollment_lesson_date"
            )
        ]

    def __str__(self):
        return f"{self.enrollment} - {self.lesson_date} - {self.status}"


class WaitingList(TimeStampedModel):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="waiting_list_entries")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="waiting_list_entries")
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="waiting_list_entries")

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "course"], name="unique_student_course_waiting"
            )
        ]

    def __str__(self):
        return f"{self.student} -> {self.course} ({self.branch})"
