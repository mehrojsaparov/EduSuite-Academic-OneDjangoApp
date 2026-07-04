import os
import django
import random
from datetime import date

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'edusuite.settings')
django.setup()

from academic.models import Branch, Course, Room, Teacher, Student, Group, Enrollment


def load_demo_data():
    print("🚀 Demo ma'lumotlar yuklanmoqda...")

    try:
        # ==================== BRANCH ====================
        branches = [
            Branch.objects.get_or_create(name="Chilonzor Filiali", address="Chilonzor 1", phone="+998901234567")[0],
            Branch.objects.get_or_create(name="Yunusobod Filiali", address="Yunusobod 4", phone="+998911234567")[0],
        ]

        # ==================== COURSE ====================
        courses = [
            Course.objects.get_or_create(
                name="IELTS Intensive", level="B1-B2", duration_months=3,
                price=2500000, currency="UZS"
            )[0],
            Course.objects.get_or_create(
                name="General English", level="A1-A2", duration_months=4,
                price=1800000, currency="UZS"
            )[0],
        ]

        # ==================== ROOM ====================
        for branch in branches:
            for i in range(1, 4):
                Room.objects.get_or_create(
                    name=f"Room {i}",
                    branch=branch,
                    capacity=random.randint(12, 20)
                )

        # ==================== TEACHER ====================
        teachers = [
            Teacher.objects.get_or_create(first_name="Aziza", last_name="Karimova", specialization="IELTS")[0],
            Teacher.objects.get_or_create(first_name="Jamshid", last_name="Rasulov", specialization="English")[0],
        ]

        # ==================== STUDENT ====================
        first_names = ["Sardor", "Dilnoza", "Shoxrux", "Kamola", "Aziz", "Laylo", "Farrux"]
        last_names = ["Abdullayev", "Tohirova", "Karimov", "Rasulova", "Ahmedov"]

        students = []
        for i in range(15):
            student = Student.objects.get_or_create(
                first_name=random.choice(first_names),
                last_name=random.choice(last_names),
                phone=f"+9989{random.randint(1000000,9999999)}",
                branch=random.choice(branches)
            )[0]
            students.append(student)

        # ==================== GROUP ====================
        groups = []
        for i, course in enumerate(courses):
            group = Group.objects.get_or_create(
                name=f"{course.name} - G{i+1}",
                course=course,
                teacher=random.choice(teachers),
                branch=random.choice(branches),
                start_date=date(2026, 7, 15),
                capacity=15,
                status="active",
                schedule={"days": ["mon", "wed", "fri"]}
            )[0]
            groups.append(group)

        # ==================== ENROLLMENT ====================
        for student in students[:12]:
            Enrollment.objects.get_or_create(
                student=student,
                group=random.choice(groups),
                start_date=date(2026, 7, 15),
                status="active"
            )

        print("✅ Demo ma'lumotlar muvaffaqiyatli yuklandi!")
        print(f"Branch: {Branch.objects.count()} | Course: {Course.objects.count()} | "
              f"Student: {Student.objects.count()} | Group: {Group.objects.count()} | "
              f"Enrollment: {Enrollment.objects.count()}")

    except Exception as e:
        print(f"❌ Xatolik: {e}")


if __name__ == "__main__":
    load_demo_data()