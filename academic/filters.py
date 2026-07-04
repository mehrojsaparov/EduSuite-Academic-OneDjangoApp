import django_filters as filters

from .models import Attendance, Group, Room, Student, WaitingList


class RoomFilter(filters.FilterSet):
    branch = filters.NumberFilter(field_name="branch_id")

    class Meta:
        model = Room
        fields = ["branch"]


class StudentFilter(filters.FilterSet):
    branch = filters.NumberFilter(field_name="branch_id")

    class Meta:
        model = Student
        fields = ["branch"]


class GroupFilter(filters.FilterSet):
    branch = filters.NumberFilter(field_name="branch_id")
    status = filters.CharFilter(field_name="status")

    class Meta:
        model = Group
        fields = ["branch", "status"]


class AttendanceFilter(filters.FilterSet):
    group = filters.NumberFilter(field_name="enrollment__group_id")
    lesson_date = filters.DateFilter(field_name="lesson_date")

    class Meta:
        model = Attendance
        fields = ["group", "lesson_date"]


class WaitingListFilter(filters.FilterSet):
    course = filters.NumberFilter(field_name="course_id")

    class Meta:
        model = WaitingList
        fields = ["course"]
