from django.utils.dateparse import parse_datetime
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from common.pagination import OptionalPageNumberPagination
from search.services import global_search


class GlobalSearchView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        query = request.query_params.get("q", "").strip()
        item_type = request.query_params.get("type", "all").strip()

        # Parse advanced filters
        status_val = request.query_params.get("status")
        priority_val = request.query_params.get("priority")

        start_date_str = request.query_params.get("start_date")
        end_date_str = request.query_params.get("end_date")

        filters = {}
        if status_val:
            filters["status"] = status_val
        if priority_val:
            filters["priority"] = priority_val

        if start_date_str:
            filters["start_date"] = parse_datetime(start_date_str)
        if end_date_str:
            filters["end_date"] = parse_datetime(end_date_str)

        try:
            results = global_search(request.user, query, item_type=item_type, filters=filters)
        except Exception as e:
            return Response(
                {"error": f"Qidiruvda xatolik yuz berdi: {e}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        paginator = OptionalPageNumberPagination()
        page = paginator.paginate_queryset(results, request)
        return paginator.get_paginated_response(page) if page is not None else Response(results)
