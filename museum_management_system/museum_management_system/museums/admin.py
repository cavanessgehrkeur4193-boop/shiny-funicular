from django.contrib import admin

from .models import Exhibit, Hall, MapMarker, Order, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "phone")
    list_filter = ("role",)
    search_fields = ("user__username", "phone")


@admin.register(Hall)
class HallAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "floor", "is_active")
    list_filter = ("is_active", "floor")
    search_fields = ("name", "code")


@admin.register(Exhibit)
class ExhibitAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "hall", "dynasty", "is_published")
    list_filter = ("hall", "is_published")
    search_fields = ("name", "code", "dynasty")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "hall", "visit_date", "time_slot", "status")
    list_filter = ("status", "hall", "visit_date")
    search_fields = ("user__username", "hall__name")


@admin.register(MapMarker)
class MapMarkerAdmin(admin.ModelAdmin):
    list_display = ("hall", "label_x", "label_y")
    search_fields = ("hall__name",)
