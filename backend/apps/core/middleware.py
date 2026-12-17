"""Conservative cache headers for API responses that can contain private data."""


class NoStoreApiResponsesMiddleware:
    """Keep authenticated and public API payloads out of shared/browser caches.

    Static files are served by WhiteNoise/Nginx and receive their own asset
    policy. Applying no-store to the API boundary avoids accidentally caching
    tenant, role, financial, student, or authentication data.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.path_info.startswith("/api/"):
            response["Cache-Control"] = "private, no-store, no-cache, max-age=0, must-revalidate"
            response["Pragma"] = "no-cache"
            response["Expires"] = "0"
        return response
