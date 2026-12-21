from django.urls import path

from . import views

urlpatterns = [
    # Пользовательские страницы / 用户端页面
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("login/", views.login, name="login"),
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
