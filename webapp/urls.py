from django.urls import path

from . import views

app_name = "webapp"

urlpatterns = [
    path("", views.SpaView.as_view(), name="index"),
]
