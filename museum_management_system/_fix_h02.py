# -*- coding: utf-8 -*-
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "museum.settings")
django.setup()

from museums.models import Hall

name = "Зал маркиза И из Цзэн / 曾侯乙展厅"
n = Hall.objects.filter(code="H02").update(name=name)
print("H02 updated:", n, repr(Hall.objects.get(code="H02").name))
