"""Failed-password throttling using Django's cache (works with the default local-memory cache).

A scope ("login" or "reauth"), a username and the client address form a key. After
LOGIN_MAX_FAILURES failures inside LOGIN_LOCK_SECONDS that key is locked until the window ends,
even for the correct password. A looser per-address key also limits one address that tries many
usernames. Nothing identifying is logged: only the scope and the address.

Limitations (documented in docs/SECURITY_PRIVACY.md): the local-memory cache is per process and is
cleared on restart; behind a reverse proxy REMOTE_ADDR is the proxy, not the client.
"""
import hashlib
import logging
import time

from django.conf import settings
from django.core.cache import cache

log = logging.getLogger("ilp.security")


def client_ip(request):
    return request.META.get("REMOTE_ADDR", "") or "unknown"


def _key(scope, ident, ip):
    digest = hashlib.sha256(f"{scope}|{ident.strip().lower()}|{ip}".encode()).hexdigest()[:32]
    return f"ilp-rl:{digest}"


def _limits():
    n = int(getattr(settings, "LOGIN_MAX_FAILURES", 5))
    return n, int(getattr(settings, "LOGIN_LOCK_SECONDS", 900))


def retry_after(scope, ident, ip):
    """Seconds until the key may try again (0 when not locked)."""
    worst = 0
    for who in (ident, "*"):
        until = cache.get(_key(scope, who, ip) + ":lock")
        if until:
            worst = max(worst, int(until - time.time()) + 1)
    return max(worst, 0)


def record_failure(scope, ident, ip):
    n_max, window = _limits()
    for who, limit in ((ident, n_max), ("*", n_max * 4)):
        k = _key(scope, who, ip)
        cache.add(k, 0, window)
        try:
            n = cache.incr(k)
        except ValueError:  # expired between add and incr
            cache.set(k, 1, window)
            n = 1
        if n >= limit and not cache.get(k + ":lock"):
            cache.set(k + ":lock", time.time() + window, window)
            log.warning("sign-in lockout started scope=%s address=%s", scope, ip)


def record_success(scope, ident, ip):
    k = _key(scope, ident, ip)
    cache.delete_many([k, k + ":lock"])


def minutes(seconds):
    return max(1, (seconds + 59) // 60)


def lock_message(seconds):
    return f"Too many incorrect attempts. Please wait about {minutes(seconds)} minute(s) and try again."
