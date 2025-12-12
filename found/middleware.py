# found/middleware.py
from django.conf import settings
from django.http import HttpResponse, HttpResponseNotFound
from django.urls import resolve, Resolver404


class RestrictAnonymousMiddleware:
    """
    Allow anonymous users to access only the views listed in settings.ANON_ALLOWED_VIEWS
    (namespaced view names like 'found:search_found') plus static/media files.
    Any other request from an anonymous user returns 404 (not found).

    Authenticated users are unaffected.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        # sensible defaults if settings doesn't override
        self.default_allowed = [
            'found:search_found',    # public search page
            'found:paynow_result',   # paynow server->server callback (must be public)
            'found:paynow_return',   # browser return after payment (optional)
        ]

    def __call__(self, request):
        # Authenticated users may access everything
        if request.user.is_authenticated:
            return self.get_response(request)

        # Allow assets in dev (STATIC_URL / MEDIA_URL)
        static_url = getattr(settings, 'STATIC_URL', '/static/')
        media_url = getattr(settings, 'MEDIA_URL', '/media/')
        if request.path.startswith(static_url) or request.path.startswith(media_url):
            return self.get_response(request)

        # Build allowed list from settings or default
        allowed = getattr(settings, 'ANON_ALLOWED_VIEWS', self.default_allowed)

        # Try to resolve the incoming path to a view_name
        try:
            match = resolve(request.path_info)
            view_name = match.view_name  # may be None
        except Resolver404:
            # If URL doesn't resolve, return 404 for anonymous users
            return HttpResponseNotFound("Not found")

        # If resolved view name is explicitly allowed, proceed
        if view_name in allowed:
            return self.get_response(request)

        # Otherwise, hide the resource from anonymous users by returning 404
        return HttpResponseNotFound("Not found")
