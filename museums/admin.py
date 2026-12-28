from django.contrib import admin

from .models import Exhibit, Exhibition, Hall, MapMarker, Order, Payment, Review, Ticket, UserProfile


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


@admin.register(Exhibition)
class ExhibitionAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "category", "hall", "start_date", "end_date", "is_featured")
    list_filter = ("category", "hall", "is_featured", "is_active")
    search_fields = ("name", "code")


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "exhibition", "price", "is_active")
    list_filter = ("exhibition", "is_active")
    search_fields = ("name", "code")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "hall", "exhibition", "ticket_type", "visit_date", "status")
    list_filter = ("status", "hall", "exhibition", "visit_date")
    search_fields = ("user__username", "hall__name", "exhibition__name")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "amount", "method", "status", "paid_at")
    list_filter = ("status", "method")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "exhibition", "exhibit", "rating", "created_at")
    list_filter = ("rating", "exhibition")


@admin.register(MapMarker)
class MapMarkerAdmin(admin.ModelAdmin):
    list_display = ("hall", "label_x", "label_y")
    search_fields = ("hall__name",)
