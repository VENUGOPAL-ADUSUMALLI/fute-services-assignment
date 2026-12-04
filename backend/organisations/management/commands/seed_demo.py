"""
Idempotent demo seed: organisations, projects, users and Beta's first document.
Onboarding a third organisation is just another entry in ORGANISATIONS (or a row in the admin).
Run: python manage.py seed_demo
"""
import os
import secrets
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand

from accounts.models import Role, User
from documents.models import DocumentVersion
from documents.services import create_document_version
from organisations.models import Organisation
from projects.models import Project

SAMPLE_DIR = settings.BASE_DIR.parent / "sample_data"

ORGANISATIONS = [
    {
        "name": "Alpha", "slug": "alpha", "primary_colour": "#1d4ed8", "logo_initials": "AL",
        "projects": [{"name": "Project A: Cedar Heights", "description": "Residential development (fictional)."}],
        "users": [
            ("alpha.designer@example.com", "Alpha Designer", Role.DESIGNER),
            ("alpha.reviewer@example.com", "Alpha Reviewer", Role.REVIEWER),
            ("alpha.marketing@example.com", "Alpha Marketing", Role.MARKETING),
            ("alpha.sales@example.com", "Alpha Sales", Role.SALES),
        ],
    },
    {
        "name": "Beta", "slug": "beta", "primary_colour": "#0f766e", "logo_initials": "BE",
        "projects": [{"name": "Project B: Maple Court", "description": "Residential development (fictional)."}],
        "users": [("beta.reviewer@example.com", "Beta Reviewer", Role.REVIEWER)],
        "seed_document": ("Project B: Maple Court", "beta_project_b_v1.txt"),
    },
]


class Command(BaseCommand):
    help = "Seed demo organisations, projects and users (safe to run repeatedly)."

    def handle(self, *args, **options):
        password = os.environ.get("DEMO_PASSWORD", "")
        generated = False
        if not password:
            password = secrets.token_urlsafe(12)
            generated = True

        for org_cfg in ORGANISATIONS:
            org, _ = Organisation.objects.update_or_create(
                slug=org_cfg["slug"],
                defaults={"name": org_cfg["name"], "primary_colour": org_cfg["primary_colour"],
                          "logo_initials": org_cfg["logo_initials"]},
            )
            projects = {}
            for p in org_cfg["projects"]:
                projects[p["name"]], _ = Project.objects.update_or_create(
                    organisation=org, name=p["name"], defaults={"description": p["description"]}
                )
            for email, full_name, role in org_cfg["users"]:
                user, created = User.objects.get_or_create(
                    email=email, defaults={"full_name": full_name, "role": role, "organisation": org}
                )
                if created:
                    user.set_password(password)
                    user.save()
                self.stdout.write(f"  {org.name:5} {role:10} {email} {'(created)' if created else '(exists)'}")

            if seed := org_cfg.get("seed_document"):
                project = projects[seed[0]]
                if not DocumentVersion.objects.filter(project=project).exists():
                    path = Path(SAMPLE_DIR / seed[1])
                    uploader = User.objects.filter(organisation=org).first()
                    create_document_version(
                        project=project,
                        uploaded_file=SimpleUploadedFile(path.name, path.read_bytes(), "text/plain"),
                        user=uploader,
                    )
                    self.stdout.write(f"  seeded {path.name} as v1 of {project.name}")

        self.stdout.write(self.style.SUCCESS("Seed complete."))
        if generated:
            self.stdout.write(self.style.WARNING(
                f"DEMO_PASSWORD was not set. Generated password for newly created accounts: {password}"
            ))
        else:
            self.stdout.write("Demo accounts use the password from DEMO_PASSWORD (not printed).")
