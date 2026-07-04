from django.contrib import admin, messages
from django.db.models import Count, Q
from django.utils.html import format_html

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

# ---------------------------------------------------------------------------
# Umumiy yordamchilar
# ---------------------------------------------------------------------------

STATUS_COLORS = {
    # Group.Status
    "active": "#16a34a",
    "paused": "#d97706",
    "completed": "#2563eb",
    "cancelled": "#dc2626",
    # Enrollment.Status
    "dropped": "#dc2626",
    # Attendance.Status
    "present": "#16a34a",
    "late": "#d97706",
    "absent": "#dc2626",
}


def status_badge(value):
    color = STATUS_COLORS.get(value, "#6b7280")
    return format_html(
        '<span style="display:inline-block;padding:2px 10px;border-radius:999px;'
        'font-size:11px;font-weight:600;color:#fff;background:{}">{}</span>',
        color,
        value.upper() if value else "-",
    )


def make_status_action(model, field, target_value, label):
    """Bitta tugma bosish bilan tanlangan qatorlarning statusini o'zgartiruvchi
    admin action yaratadi (masalan: 'Faollashtirish', 'Yakunlash', ...)."""

    @admin.action(description=label)
    def _action(modeladmin, request, queryset):
        updated = queryset.update(**{field: target_value})
        modeladmin.message_user(
            request,
            f"{updated} ta yozuv uchun {field} = '{target_value}' qilib o'zgartirildi.",
            level=messages.SUCCESS,
        )

    _action.__name__ = f"set_{model}_{field}_{target_value}"
    return _action


# ---------------------------------------------------------------------------
# Inlines
# ---------------------------------------------------------------------------

class RoomInline(admin.TabularInline):
    model = Room
    extra = 0
    fields = ["name", "capacity"]


class GroupInline(admin.TabularInline):
    model = Group
    extra = 0
    fields = ["name", "course", "teacher", "status", "start_date", "capacity"]
    autocomplete_fields = ["course", "teacher"]
    show_change_link = True


class EnrollmentInline(admin.TabularInline):
    model = Enrollment
    extra = 0
    fields = ["student", "group", "start_date", "status"]
    autocomplete_fields = ["student", "group"]
    show_change_link = True


class AttendanceInline(admin.TabularInline):
    model = Attendance
    extra = 0
    fields = ["lesson_date", "status"]
    ordering = ["-lesson_date"]


# ---------------------------------------------------------------------------
# Branch
# ---------------------------------------------------------------------------

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ["name", "phone", "address", "students_count", "groups_count", "rooms_count"]
    search_fields = ["name", "phone", "address"]
    list_per_page = 25
    ordering = ["name"]
    inlines = [RoomInline, GroupInline]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(
            _students_count=Count("students", distinct=True),
            _groups_count=Count("groups", distinct=True),
            _rooms_count=Count("rooms", distinct=True),
        )

    @admin.display(description="O'quvchilar", ordering="_students_count")
    def students_count(self, obj):
        return obj._students_count

    @admin.display(description="Guruhlar", ordering="_groups_count")
    def groups_count(self, obj):
        return obj._groups_count

    @admin.display(description="Xonalar", ordering="_rooms_count")
    def rooms_count(self, obj):
        return obj._rooms_count


# ---------------------------------------------------------------------------
# Course
# ---------------------------------------------------------------------------

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ["name", "level", "duration_months", "formatted_price", "currency", "groups_count"]
    list_filter = ["level", "currency"]
    search_fields = ["name", "level", "description"]
    list_per_page = 25
    ordering = ["name"]
    inlines = [GroupInline]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_groups_count=Count("groups", distinct=True))

    @admin.display(description="Narx", ordering="price")
    def formatted_price(self, obj):
        return f"{obj.price:,.0f} {obj.currency}"

    @admin.display(description="Guruhlar", ordering="_groups_count")
    def groups_count(self, obj):
        return obj._groups_count


# ---------------------------------------------------------------------------
# Room
# ---------------------------------------------------------------------------

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ["name", "branch", "capacity"]
    list_filter = ["branch"]
    search_fields = ["name", "branch__name"]
    autocomplete_fields = ["branch"]
    list_per_page = 25
    ordering = ["branch__name", "name"]


# ---------------------------------------------------------------------------
# Teacher
# ---------------------------------------------------------------------------

@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ["full_name", "phone", "email", "specialization", "active_groups_count"]
    list_filter = ["specialization"]
    search_fields = ["first_name", "last_name", "phone", "email", "specialization"]
    list_per_page = 25
    ordering = ["first_name", "last_name"]
    inlines = [GroupInline]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _active_groups=Count("groups", filter=Q(groups__status=Group.Status.ACTIVE), distinct=True)
        )

    @admin.display(description="F.I.Sh.", ordering="first_name")
    def full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}"

    @admin.display(description="Faol guruhlar", ordering="_active_groups")
    def active_groups_count(self, obj):
        return obj._active_groups


# ---------------------------------------------------------------------------
# Student
# ---------------------------------------------------------------------------

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ["full_name", "phone", "parent_phone", "birth_date", "branch", "active_enrollments_count"]
    list_filter = ["branch"]
    search_fields = ["first_name", "last_name", "phone", "parent_phone"]
    autocomplete_fields = ["branch"]
    list_per_page = 25
    ordering = ["first_name", "last_name"]
    date_hierarchy = "birth_date"
    inlines = [EnrollmentInline]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _active_enrollments=Count(
                "enrollments", filter=Q(enrollments__status=Enrollment.Status.ACTIVE), distinct=True
            )
        )

    @admin.display(description="F.I.Sh.", ordering="first_name")
    def full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}"

    @admin.display(description="Faol guruhlari", ordering="_active_enrollments")
    def active_enrollments_count(self, obj):
        return obj._active_enrollments


# ---------------------------------------------------------------------------
# Group
# ---------------------------------------------------------------------------

@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "course",
        "teacher",
        "branch",
        "colored_status",
        "start_date",
        "time_range",
        "days_display",
        "occupancy",
    ]
    list_filter = ["status", "branch", "course", "teacher"]
    search_fields = ["name", "course__name", "teacher__first_name", "teacher__last_name", "branch__name"]
    autocomplete_fields = ["course", "teacher", "branch"]
    list_per_page = 25
    ordering = ["-start_date"]
    date_hierarchy = "start_date"
    inlines = [EnrollmentInline]

    actions = [
        make_status_action("group", "status", Group.Status.ACTIVE, "✅ Faollashtirish (active)"),
        make_status_action("group", "status", Group.Status.PAUSED, "⏸️ To'xtatib turish (paused)"),
        make_status_action("group", "status", Group.Status.COMPLETED, "🏁 Yakunlash (completed)"),
        make_status_action("group", "status", Group.Status.CANCELLED, "🚫 Bekor qilish (cancelled)"),
    ]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _active_count=Count(
                "enrollments", filter=Q(enrollments__status=Enrollment.Status.ACTIVE), distinct=True
            )
        )

    @admin.display(description="Status", ordering="status")
    def colored_status(self, obj):
        return status_badge(obj.status)

    @admin.display(description="Vaqt")
    def time_range(self, obj):
        start = obj.schedule_start_time or "-"
        end = obj.schedule_end_time or "-"
        return f"{start}–{end}"

    @admin.display(description="Kunlar")
    def days_display(self, obj):
        labels = {"mon": "Du", "tue": "Se", "wed": "Ch", "thu": "Pa", "fri": "Ju", "sat": "Sh", "sun": "Ya"}
        return ", ".join(labels.get(d, d) for d in obj.schedule_days) or "-"

    @admin.display(description="Bandlik", ordering="_active_count")
    def occupancy(self, obj):
        count = obj._active_count
        color = "#dc2626" if count >= obj.capacity else "#16a34a"
        return format_html('<b style="color:{}">{}</b> / {}', color, count, obj.capacity)


# ---------------------------------------------------------------------------
# Enrollment
# ---------------------------------------------------------------------------

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ["student", "group", "start_date", "colored_status"]
    list_filter = ["status", "group__branch", "group"]
    search_fields = ["student__first_name", "student__last_name", "group__name"]
    autocomplete_fields = ["student", "group"]
    list_per_page = 25
    ordering = ["-start_date"]
    inlines = [AttendanceInline]

    actions = [
        make_status_action("enrollment", "status", Enrollment.Status.ACTIVE, "✅ Faol qilish (active)"),
        make_status_action("enrollment", "status", Enrollment.Status.COMPLETED, "🏁 Yakunlash (completed)"),
        make_status_action("enrollment", "status", Enrollment.Status.DROPPED, "🚫 Chiqarish (dropped)"),
    ]

    @admin.display(description="Status", ordering="status")
    def colored_status(self, obj):
        return status_badge(obj.status)


# ---------------------------------------------------------------------------
# Attendance
# ---------------------------------------------------------------------------

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ["student_name", "group_name", "lesson_date", "colored_status"]
    list_filter = ["status", "enrollment__group__branch", "enrollment__group"]
    search_fields = ["enrollment__student__first_name", "enrollment__student__last_name", "enrollment__group__name"]
    autocomplete_fields = ["enrollment"]
    list_per_page = 50
    ordering = ["-lesson_date"]
    date_hierarchy = "lesson_date"

    actions = [
        make_status_action("attendance", "status", Attendance.Status.PRESENT, "✅ Keldi (present)"),
        make_status_action("attendance", "status", Attendance.Status.LATE, "⏰ Kechikdi (late)"),
        make_status_action("attendance", "status", Attendance.Status.ABSENT, "❌ Kelmadi (absent)"),
    ]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("enrollment__student", "enrollment__group")

    @admin.display(description="O'quvchi", ordering="enrollment__student__first_name")
    def student_name(self, obj):
        return str(obj.enrollment.student)

    @admin.display(description="Guruh", ordering="enrollment__group__name")
    def group_name(self, obj):
        return str(obj.enrollment.group)

    @admin.display(description="Status", ordering="status")
    def colored_status(self, obj):
        return status_badge(obj.status)


# ---------------------------------------------------------------------------
# WaitingList
# ---------------------------------------------------------------------------

@admin.register(WaitingList)
class WaitingListAdmin(admin.ModelAdmin):
    list_display = ["student", "course", "branch", "created_at"]
    list_filter = ["branch", "course"]
    search_fields = ["student__first_name", "student__last_name", "course__name"]
    autocomplete_fields = ["student", "course", "branch"]
    list_per_page = 25
    ordering = ["-created_at"]
    date_hierarchy = "created_at"
