from getpass import getpass

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    def handle(self, **kwargs):
        if User.objects.filter(username="student").exists():
            raise CommandError("Use manage.py changepassword student")
        password = getpass("Private password for student: ")
        try:
            validate_password(password, User(username="student"))
        except ValidationError as e:
            raise CommandError(" ".join(e.messages))
        if password != getpass("Repeat password: "):
            raise CommandError("Passwords differ")
        User.objects.create_user("student", password=password)
