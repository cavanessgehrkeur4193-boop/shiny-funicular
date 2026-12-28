from django.urls import path

from . import api, views

urlpatterns = [
    # JSON API для Android-клиента / Android 客户端 JSON 接口
    path("api/register/", api.api_register, name="api_register"),
    path("api/login/", api.api_login, name="api_login"),
    path("api/halls/", api.api_halls, name="api_halls"),
    path("api/exhibits/", api.api_exhibits, name="api_exhibits"),
    path("api/exhibits/<int:exhibit_id>/", api.api_exhibit_detail, name="api_exhibit_detail"),
    path("api/orders/", api.api_order_create, name="api_order_create"),
    path("api/orders/list/", api.api_order_list, name="api_order_list"),
    path("api/markers/", api.api_markers, name="api_markers"),
    path("api/profile/", api.api_profile, name="api_profile"),
    path("api/search/", api.api_search, name="api_search"),
    path("api/permissions/", api.api_permissions, name="api_permissions"),
    path("api/stats/", api.api_stats, name="api_stats"),
    path("api/exhibitions/", api.api_exhibitions, name="api_exhibitions"),
    path("api/exhibitions/<int:exhibition_id>/", api.api_exhibition_detail, name="api_exhibition_detail"),
    path("api/tickets/", api.api_tickets, name="api_tickets"),
    path("api/reviews/", api.api_reviews, name="api_reviews"),
    path("api/payments/", api.api_payments, name="api_payments"),

    # Пользовательские страницы / 用户端页面
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("login/", views.login, name="login"),
    path("admin-login/", views.admin_login, name="admin_login"),
    path("admin-accounts/", views.admin_accounts, name="admin_accounts"),
    path("logout/", views.logout_view, name="logout"),
    path("halls/", views.hall_list, name="hall_list"),
    path("halls/<int:hall_id>/", views.hall_detail, name="hall_detail"),
    path("exhibits/", views.exhibit_list, name="exhibit_list"),
    path("exhibits/<int:exhibit_id>/", views.exhibit_detail, name="exhibit_detail"),
    path("orders/create/", views.order_create, name="order_create"),
    path("orders/", views.order_list, name="order_list"),
    path("profile/", views.profile, name="profile"),
    path("map/", views.map_page, name="map"),

    # Административные страницы / 管理端页面
    path("management/", views.management_home, name="management_home"),
    path("management/halls/", views.management_halls, name="management_halls"),
    path("management/exhibits/", views.management_exhibits, name="management_exhibits"),
    path("management/orders/", views.management_orders, name="management_orders"),
    path(
        "management/map-markers/",
        views.management_markers,
        name="management_map_markers",
    ),
    path("management/users/", views.management_users, name="management_users"),
    path("management/stats/", views.management_stats, name="management_stats"),
]
