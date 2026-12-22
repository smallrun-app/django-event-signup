"""Who is signed in. SmallRun signs people in and sends these headers.

SmallRun removes the headers when a client sends them, so they can be trusted.
"""

from dataclasses import dataclass
from functools import wraps
from urllib.parse import urlencode

from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


@dataclass
class Person:
    id: str
    name: str


def read_person(request):
    user_id = request.headers.get("X-SmallRun-User-Id", "")
    if not user_id:
        return None
    # WSGI decodes headers as Latin-1. Names are UTF-8.
    name = request.headers.get("X-SmallRun-User-Name", "")
    name = name.encode("latin-1", "replace").decode("utf-8", "replace").strip()
    return Person(id=user_id, name=name[:200] or "No name")


class IdentityMiddleware:
    """Set request.person (None for a visitor) and request.sign_in_url."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.person = read_person(request)
        # Return to this page after sign-in, if it is a page of this app.
        can_return = request.method == "GET" and not request.path.startswith("//")
        next_path = request.path if can_return else "/"
        request.sign_in_url = "/.smallrun/login?" + urlencode({"next": next_path})
        return self.get_response(request)


def sign_in_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.person:
            return view(request, *args, **kwargs)
        if request.method == "GET":
            return redirect(request.sign_in_url)
        raise PermissionDenied("Sign in first.")

    return wrapper
