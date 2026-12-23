from django.urls import path

from . import views

urlpatterns = [
    path("", views.club_list, name="club_list"),
    path("create/", views.club_create, name="club_create"),
    path("manage/", views.club_manage, name="club_manage"),
    path("<int:pk>/", views.club_detail, name="club_detail"),
    path("<int:pk>/join/", views.club_join, name="club_join"),
    path("<int:pk>/requests/", views.club_requests, name="club_requests"),
    path("<int:pk>/announce/", views.club_announce, name="club_announce"),
    path("<int:pk>/status/<str:action>/", views.club_status, name="club_status"),
    path("membership/<int:pk>/<str:action>/", views.membership_action, name="membership_action"),
]
