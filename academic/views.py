from datetime import datetime, timedelta

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters as drf_filters
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .filters import AttendanceFilter, GroupFilter, RoomFilter, StudentFilter, WaitingListFilter
from .models import Attendance, Branch, Course, Group, Room, Student, Teacher, WaitingList
from .pagination import DefaultLimitOffsetPagination
from .serializers import (
    AttendanceBulkSerializer,
    AttendanceSerializer,
    BranchSerializer,
    CourseSerializer,
    EnrollmentSerializer,
    GroupEnrollSerializer,
    GroupSerializer,
    RoomSerializer,
    StudentSerializer,
    TeacherSerializer,
    WaitingListSerializer,
)


def _parse_date(value):
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d").date()


class BranchViewSet(viewsets.ModelViewSet):
    queryset = Branch.objects.all()
    serializer_class = BranchSerializer
    pagination_class = DefaultLimitOffsetPagination
    filter_backends = [drf_filters.SearchFilter]
    search_fields = ["name", "phone", "address"]


class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    pagination_class = DefaultLimitOffsetPagination
    filter_backends = [drf_filters.SearchFilter]
    search_fields = ["name", "level"]


class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.select_related("branch").all()
    serializer_class = RoomSerializer
    pagination_class = DefaultLimitOffsetPagination
    filter_backends = [DjangoFilterBackend]
    filterset_class = RoomFilter


class TeacherViewSet(viewsets.ModelViewSet):
    queryset = Teacher.objects.all()
    serializer_class = TeacherSerializer
    pagination_class = DefaultLimitOffsetPagination
    filter_backends = [drf_filters.SearchFilter]
    search_fields = ["first_name", "last_name", "phone", "email", "specialization"]


class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.select_related("branch").all()
    serializer_class = StudentSerializer
    pagination_class = DefaultLimitOffsetPagination
    filter_backends = [DjangoFilterBackend, drf_filters.SearchFilter]
    filterset_class = StudentFilter
    search_fields = ["first_name", "last_name", "phone", "parent_phone"]

    @action(detail=True, methods=["get"], url_path="attendance")
    def attendance(self, request, pk=None):
        """GET /students/{id}/attendance/?from=YYYY-MM-DD&to=YYYY-MM-DD"""
        student = self.get_object()
        date_from = _parse_date(request.query_params.get("from"))
        date_to = _parse_date(request.query_params.get("to"))

        qs = Attendance.objects.filter(enrollment__student=student).select_related(
            "enrollment", "enrollment__group"
        )
        if date_from:
            qs = qs.filter(lesson_date__gte=date_from)
        if date_to:
            qs = qs.filter(lesson_date__lte=date_to)

        page = self.paginate_queryset(qs)
        serializer = AttendanceSerializer(page if page is not None else qs, many=True)
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)


class GroupViewSet(viewsets.ModelViewSet):
    queryset = Group.objects.select_related("course", "teacher", "branch").all()
    serializer_class = GroupSerializer
    pagination_class = DefaultLimitOffsetPagination
    filter_backends = [DjangoFilterBackend]
    filterset_class = GroupFilter

    @action(detail=True, methods=["post"], url_path="enroll")
    def enroll(self, request, pk=None):
        """POST /groups/{id}/enroll/ -> {student, start_date}"""
        group = self.get_object()
        serializer = GroupEnrollSerializer(data=request.data, context={"group": group})
        serializer.is_valid(raise_exception=True)
        enrollment = serializer.save()
        return Response(EnrollmentSerializer(enrollment).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], url_path="schedule")
    def schedule(self, request, pk=None):
        """GET /groups/{id}/schedule/?from=YYYY-MM-DD&to=YYYY-MM-DD
        Guruhning haftalik jadvaliga (schedule.days) asosan berilgan
        oraliqdagi barcha dars sanalarini qaytaradi.
        """
        group = self.get_object()
        date_from = _parse_date(request.query_params.get("from")) or group.start_date
        date_to = _parse_date(request.query_params.get("to"))
        if not date_to:
            return Response(
                {"detail": "'to' query parametri majburiy."}, status=status.HTTP_400_BAD_REQUEST
            )

        weekday_map = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
        active_weekdays = {weekday_map[d] for d in group.schedule_days if d in weekday_map}

        lessons = []
        current = date_from
        start_time_str = group.schedule_start_time
        end_time_str = group.schedule_end_time
        while current <= date_to:
            if current.weekday() in active_weekdays:
                lessons.append(
                    {
                        "date": current.isoformat(),
                        "start_time": start_time_str,
                        "end_time": end_time_str,
                    }
                )
            current += timedelta(days=1)

        return Response(
            {
                "group": group.id,
                "from": date_from.isoformat(),
                "to": date_to.isoformat(),
                "lessons": lessons,
            }
        )

    @action(detail=True, methods=["post"], url_path="complete")
    def complete(self, request, pk=None):
        """POST /groups/{id}/complete/"""
        group = self.get_object()
        group.status = Group.Status.COMPLETED
        group.save(update_fields=["status", "updated_at"])
        return Response(GroupSerializer(group).data)


class AttendanceViewSet(viewsets.ModelViewSet):
    queryset = Attendance.objects.select_related(
        "enrollment", "enrollment__student", "enrollment__group"
    ).all()
    serializer_class = AttendanceSerializer
    pagination_class = DefaultLimitOffsetPagination
    filter_backends = [DjangoFilterBackend]
    filterset_class = AttendanceFilter
    http_method_names = ["get", "post", "patch", "head", "options"]

    @action(detail=False, methods=["post"], url_path="bulk")
    def bulk(self, request):
        """POST /attendance/bulk/ -> {group, lesson_date, records:[{enrollment,status}]}"""
        serializer = AttendanceBulkSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        results = serializer.save()
        return Response(
            AttendanceSerializer(results, many=True).data, status=status.HTTP_201_CREATED
        )


class WaitingListViewSet(viewsets.ModelViewSet):
    queryset = WaitingList.objects.select_related("student", "course", "branch").all()
    serializer_class = WaitingListSerializer
    pagination_class = DefaultLimitOffsetPagination
    filter_backends = [DjangoFilterBackend]
    filterset_class = WaitingListFilter
    http_method_names = ["get", "post", "delete", "head", "options"]
