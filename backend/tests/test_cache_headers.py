from django.test import RequestFactory, SimpleTestCase
from django.http import HttpResponse

from apps.core.middleware import NoStoreApiResponsesMiddleware


class NoStoreApiResponsesMiddlewareTests(SimpleTestCase):
    def test_api_payloads_are_not_cacheable(self):
        middleware = NoStoreApiResponsesMiddleware(lambda request: HttpResponse("ok"))
        response = middleware(RequestFactory().get("/api/v1/students/"))

        self.assertEqual(
            response["Cache-Control"],
            "private, no-store, no-cache, max-age=0, must-revalidate",
        )
        self.assertEqual(response["Pragma"], "no-cache")
        self.assertEqual(response["Expires"], "0")

    def test_non_api_response_policy_is_left_unchanged(self):
        middleware = NoStoreApiResponsesMiddleware(lambda request: HttpResponse("ok"))
        response = middleware(RequestFactory().get("/health/"))

        self.assertNotIn("Cache-Control", response)
