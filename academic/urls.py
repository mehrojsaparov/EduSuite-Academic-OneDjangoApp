from rest_framework.routers import DefaultRouter

from .views import (
    AttendanceViewSet,
    BranchViewSet,
    CourseViewSet,
    GroupViewSet,
    RoomViewSet,
    StudentViewSet,
    TeacherViewSet,
    WaitingListViewSet,
)

router = DefaultRouter()
router.register("branches", BranchViewSet, basename="branch")
router.register("courses", CourseViewSet, basename="course")
router.register("rooms", RoomViewSet, basename="room")
router.register("teachers", TeacherViewSet, basename="teacher")
router.register("students", StudentViewSet, basename="student")
router.register("groups", GroupViewSet, basename="group")
router.register("attendance", AttendanceViewSet, basename="attendance")
router.register("waiting-list", WaitingListViewSet, basename="waiting-list")

urlpatterns = router.urls
