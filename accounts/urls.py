from django.urls import path

from . import views

urlpatterns = [
    path("", views.family, name="family"),
    path("unlock/", views.unlock, name="unlock"),
    path("password/", views.password_change, name="password_change"),
    path("learner/new/", views.learner_new, name="learner_new"),
    path("learner/<uuid:lid>/", views.dashboard, name="dashboard"),
    path("learner/<uuid:lid>/edit/", views.learner_edit, name="learner_edit"),
    path("learner/<uuid:lid>/start/", views.start, name="start_learning"),
    path("learner/<uuid:lid>/export/", views.export, name="export"),
    path("learner/<uuid:lid>/delete/", views.delete, name="delete"),
]
