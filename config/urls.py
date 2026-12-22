from django.urls import path

from events import views

urlpatterns = [
    path("", views.home, name="home"),
    path("events/new", views.create_event, name="create"),
    path("events/<int:pk>", views.show_event, name="event"),
    path("events/<int:pk>/edit", views.edit_event, name="edit"),
    path("events/<int:pk>/cancel", views.cancel_event, name="cancel"),
    path("events/<int:pk>/signup", views.sign_up, name="signup"),
    path("events/<int:pk>/withdraw", views.withdraw, name="withdraw"),
    path("events/<int:pk>/signups.csv", views.download_csv, name="csv"),
    path("healthz", views.healthz, name="healthz"),
]
