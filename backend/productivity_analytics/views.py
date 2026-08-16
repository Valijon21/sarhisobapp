from django.core.cache import cache
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from productivity_analytics.services import get_productivity_stats


class ProductivityStatsView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        range_type = request.query_params.get("range", "week").strip().lower()
        if range_type not in ["week", "month"]:
            range_type = "week"

        cache_key = f"user_analytics_{request.user.id}_{range_type}"
        cached_stats = cache.get(cache_key)
        if cached_stats is not None:
            return Response(cached_stats)

        try:
            stats = get_productivity_stats(request.user, range_type=range_type)
            cache.set(cache_key, stats, timeout=300)  # Cache for 5 minutes
            return Response(stats)
        except Exception as e:
            return Response(
                {"error": f"Statistika yuklashda xatolik yuz berdi: {e}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
