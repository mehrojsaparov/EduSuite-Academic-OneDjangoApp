# EduSuite — Academic moduli (Django + DRF)

Bu repo EduSuite platformasining **Academic** qismini amalga oshiradi: Branches, Courses,
Rooms, Teachers, Students, Groups, Attendance, Waiting List.

Barcha endpointlar `/api/academic/v1/...` prefiksi ostida ishlaydi (siz bergan spetsifikatsiyaga mos).

## 1. O'rnatish

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser  # ixtiyoriy, /admin/ uchun
python manage.py runserver
```

Server: `http://127.0.0.1:8000/`

## 2. Loyihaning tuzilishi

```
edusuite/
├── edusuite/           # asosiy Django settings/urls
└── academic/
    ├── models.py       # Branch, Course, Room, Teacher, Student,
    │                   # Group, Enrollment, Attendance, WaitingList
    ├── serializers.py
    ├── filters.py      # django-filter FilterSet'lar (branch, status, course, group...)
    ├── pagination.py   # limit/offset pagination (default_limit=20)
    ├── views.py        # ModelViewSet'lar + custom @action'lar
    ├── urls.py         # DefaultRouter
    └── admin.py
```

## 3. Modellar haqida qisqacha izoh

Siz bergan "misol" modellarga qo'shimcha qilib men quyidagilarni qo'shdim (yaxshilash sifatida):

- Har bir modelda **`created_at` / `updated_at`** (audit uchun, `TimeStampedModel` orqali abstract qilingan).
- **`Enrollment`** — bu spetsifikatsiyada aytilmagan, lekin zarur bo'lgan oraliq model:
  Student va Group orasidagi bog'lanishni ifodalaydi (`group/{id}/enroll/` shu yerga yozadi),
  va Attendance aynan shu `enrollment` ga bog'lanadi (chunki bitta student bir nechta guruhda
  bo'lishi mumkin — attendance qaysi guruh doirasida ekanini aniq bilish uchun).
- `Course.currency` va `Group.status` — `TextChoices` bilan cheklangan (validatsiya uchun).
- `Group.schedule` — JSONField, `{"days": ["mon","wed","fri"]}` formatida, validatsiya bilan
  (faqat mon..sun qiymatlar qabul qilinadi).
- Takroriy yozuvlarning oldini olish uchun `unique_together`/`UniqueConstraint`:
  - bitta student bitta guruhga faqat bir marta enroll bo'ladi;
  - bitta enrollment uchun bitta kunda faqat bitta attendance yozuvi bo'ladi (`update_or_create`
    orqali qayta yuborilsa — yangilanadi, xato bermaydi);
  - bitta student bitta course uchun waiting-list'da faqat bir marta bo'ladi.

## 4. Endpointlar (hammasi test qilindi ✅)

| Resurs | Metod & yo'l | Izoh |
|---|---|---|
| Branches | `GET/POST /branches/`, `GET/PATCH/DELETE /branches/{id}/` | `?search=` qo'llab-quvvatlanadi |
| Courses | `GET/POST /courses/`, `GET/PATCH/DELETE /courses/{id}/` | |
| Rooms | `GET/POST /rooms/?branch=`, `GET/PATCH/DELETE /rooms/{id}/` | |
| Teachers | `GET/POST /teachers/?search=`, `GET/PATCH/DELETE /teachers/{id}/` | |
| Students | `GET/POST /students/?branch=&search=`, `GET/PATCH/DELETE /students/{id}/` | |
| | `GET /students/{id}/attendance/?from=&to=` | shu studentning barcha guruhlaridagi davomat tarixi |
| Groups | `GET/POST /groups/?status=&branch=`, `GET/PATCH/DELETE /groups/{id}/` | |
| | `POST /groups/{id}/enroll/` | body: `{student, start_date}`, capacity tekshiriladi |
| | `GET /groups/{id}/schedule/?from=&to=` | `schedule.days` asosida dars kunlarini hisoblab beradi |
| | `POST /groups/{id}/complete/` | statusni `completed` qiladi |
| Attendance | `POST /attendance/` | bitta yozuv: `{enrollment, lesson_date, status}` |
| | `POST /attendance/bulk/` | `{group, lesson_date, records:[{enrollment, status}]}` |
| | `GET /attendance/?group=&lesson_date=` | |
| | `PATCH /attendance/{id}/` | |
| Waiting list | `GET /waiting-list/?course=`, `POST /waiting-list/`, `DELETE /waiting-list/{id}/` | |

Pagination hamma list endpointlarda `?limit=&offset=` bilan ishlaydi (`limit` default = 20,
max = 100), javob formati: `{"count", "next", "previous", "results"}`.

## 5. Tezkor test

```bash
curl -X POST http://127.0.0.1:8000/api/academic/v1/branches/ \
  -H "Content-Type: application/json" \
  -d '{"name":"Chilonzor filiali","address":"Toshkent","phone":"+998901112233"}'
```

## 6. Keyingi qadamlar (agar kerak bo'lsa aytasiz — qo'shib beraman)

- Autentifikatsiya/ruxsatlar (JWT yoki SimpleJWT, branch bo'yicha permission).
- `Enrollment` uchun alohida CRUD endpoint (hozir faqat `enroll` orqali yaratiladi).
- Swagger/OpenAPI hujjatlari (`drf-spectacular`).
- Testlar (`pytest-django`).
