import time

from django.conf import settings
from django.contrib.auth import logout
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import render
from django.urls import reverse

from . import ratelimit


class SecurityHeadersMiddleware:
    """CSP and Permissions-Policy (Charter §13/§17: no microphone, camera or location).

    All scripts and styles are same-origin static files; no inline script, remote
    fonts, CDNs, analytics or trackers are used.
    """
    CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; "
           "media-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")
    PERMISSIONS = "microphone=(), camera=(), geolocation=(), display-capture=(), usb=(), payment=()"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault("Content-Security-Policy", self.CSP)
        response["Permissions-Policy"] = self.PERMISSIONS
        if getattr(request, "learner", None) is not None or request.path.startswith(("/learn/", "/family/")):
            response["Cache-Control"] = "no-store"
        return response


SESSION_LAST_SEEN = "last_seen"


class LoginThrottleMiddleware:
    """Locks the parent sign-in after repeated failures (per username + address).

    The sign-in page is Django's LoginView, which re-renders (200) on failure and redirects (302)
    on success; the outcome is read from the response so the view itself needs no changes. The
    error text stays generic: it never says whether the username exists.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method != "POST" or request.path != reverse("login"):
            return self.get_response(request)
        who = (request.POST.get("username") or "")[:150]
        ip = ratelimit.client_ip(request)
        wait = ratelimit.retry_after("login", who, ip)
        if wait:
            return render(request, "accounts/locked.html", {"minutes": ratelimit.minutes(wait)}, status=429)
        response = self.get_response(request)
        if response.status_code == 302 and request.user.is_authenticated:
            ratelimit.record_success("login", who, ip)
        elif response.status_code == 200:
            ratelimit.record_failure("login", who, ip)
        return response


class ParentIdleTimeoutMiddleware:
    """Signs the parent out after PARENT_IDLE_SECONDS without any request.

    Child mode is exempt while a lesson is in use (learner activity keeps the session alive); the
    parent password is still needed to leave it. Sensitive actions additionally re-ask the password.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            now = int(time.time())
            last = request.session.get(SESSION_LAST_SEEN)
            idle = int(getattr(settings, "PARENT_IDLE_SECONDS", 900))
            if last and now - last > idle and not request.session.get("learner_id"):
                logout(request)
                return redirect_to_login(request.get_full_path())
            if not last or now - last > 20:  # avoid a session write on every request
                request.session[SESSION_LAST_SEEN] = now
        return self.get_response(request)
