"""Public exchange-rate endpoint used for indicative currency displays."""
from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.platform.services.currency_rates import CurrencyRatesUnavailable, get_currency_rates


class CurrencyRatesView(APIView):
    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        base = request.query_params.get("base", "UGX").upper()
        try:
            rates = get_currency_rates(base)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except CurrencyRatesUnavailable:
            return Response(
                {
                    "detail": "Exchange rates are temporarily unavailable.",
                    "base": base,
                    "rates": {},
                    "as_of": None,
                    "source": "Frankfurter",
                    "stale": False,
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response(rates)