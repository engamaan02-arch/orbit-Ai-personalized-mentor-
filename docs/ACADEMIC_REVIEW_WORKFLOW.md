# Academic Review & Staff Setup Workflow (Phase 5D.1)

## Current Personal DB Gap

Personal `db.sqlite3` has **0 staff accounts** and **0 reviewer accounts** (only 2 non-staff users). **Never elevate the student account** and never let the content uploader self-approve `Reviewed` material.

## Least-Privilege Roles

| Role | Flags | Required Django Permissions | Forbidden |
| --- | --- | --- | --- |
| **Student** | `is_staff=False` | None (app views only) | `/admin/`, `/qi/`, approvals |
| **Content Uploader** | `is_staff=True` | `study.view_question`, `study.add_question`, `study.add_academicsource`, `study.view_syllabusversion`, `study.add_syllabusversion`, `study.add_syllabusnode`, `study.add_dependency`, `study.add_concept`, `intelligence.add_document`, `intelligence.add_generationrequest`, `intelligence.add_embedding` | `study.review_question`, `intelligence.review_document`, `intelligence.review_candidate` |
| **Independent Reviewer** | `is_staff=True` | `study.view_question`, `study.review_question`, `study.review_coaching_mapping`, `intelligence.view_document`, `intelligence.review_document`, `intelligence.review_candidate`, `intelligence.view_questioncandidate` | Approving own uploaded docs/candidates (`uploader != reviewer` enforced in code!) |
| **Owner Admin** | `is_superuser=True` | Break-glass operations & user/permission setup only | Self-approving `Reviewed` academic items |

## Exact Manual Setup Commands (Run Only When Authorized)

Do **not** store passwords in scripts, chat, or Git. Run interactively on the local Mac inside `.venv`:

```sh
source .venv/bin/activate

# 1. Owner break-glass admin (prompted securely for password)
ORBIT_ENV=local ORBIT_DB=sqlite ORBIT_AI_MODE=off ORBIT_AI_STOP=1 python manage.py createsuperuser --username orbit_admin

# 2. Create Content Uploader & Independent Reviewer accounts (non-superuser staff)
ORBIT_ENV=local ORBIT_DB=sqlite ORBIT_AI_MODE=off ORBIT_AI_STOP=1 python manage.py shell -c '
from django.contrib.auth.models import Group, Permission, User
uploader_perms = ["add_question","view_question","add_academicsource","add_syllabusversion","add_syllabusnode","add_dependency","add_concept","add_document","add_generationrequest","add_embedding"]
reviewer_perms = ["view_question","review_question","review_coaching_mapping","view_document","review_document","review_candidate","view_questioncandidate"]
ug, _ = Group.objects.get_or_create(name="content_uploader")
rg, _ = Group.objects.get_or_create(name="academic_reviewer")
ug.permissions.set(Permission.objects.filter(codename__in=uploader_perms))
rg.permissions.set(Permission.objects.filter(codename__in=reviewer_perms))
print("Groups ready:", ug.permissions.count(), rg.permissions.count())
'
```

Then create separate named staff users via `/admin/auth/user/` (with strong unique passwords) and assign `content_uploader` to the author and `academic_reviewer` to the independent specialist.

## Two-Person Review Gate

1. Uploader previews & imports candidate CSV/JSON (`Pending` only) or lesson doc (`pending`).
2. Specialist independently solves question / verifies source rights & citation / checks answer-key leakage.
3. Reviewer records decision + evidence notes (`study.content.decide()` / `intelligence.documents.review()` / `intelligence.qi_service.review_candidate()`).
