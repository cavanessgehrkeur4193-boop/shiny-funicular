# -*- coding: utf-8 -*-
import os
import socket
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "museum.settings")
django.setup()

from django.contrib.auth import get_user_model
from museums.models import Hall, MapMarker, Order, UserProfile

Order.objects.filter(pk__gt=1).delete()
visitor = get_user_model().objects.get(username="visitor1")
visitor.email = "visitor1@museum.local"
visitor.save(update_fields=["email"])
UserProfile.objects.filter(user=visitor).update(phone="13800000001")
Hall.objects.filter(code="H02").update(image_url="")
MapMarker.objects.update(avatar_url="")

s = socket.socket()
s.settimeout(1)
try:
    s.bind(("127.0.0.1", 8000))
    print("PORT_8000_FREE")
except OSError as e:
    print("PORT_8000_BUSY", e)
finally:
    s.close()
print("DB:", Order.objects.count(), "orders,", Hall.objects.count(), "halls")
