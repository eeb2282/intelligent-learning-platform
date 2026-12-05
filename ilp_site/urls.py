from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.views.generic import RedirectView

from accounts.views import health

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="family", permanent=False)),
    path("health/", health, name="health"),
    path("accounts/login/", auth_views.LoginView.as_view(redirect_authenticated_user=True), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("family/", include("accounts.urls")),
    path("learn/", include("learning.urls")),
]
