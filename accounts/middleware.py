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
