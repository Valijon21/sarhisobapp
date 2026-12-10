from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class OptionalPageNumberPagination(PageNumberPagination):
    def paginate_queryset(self, queryset, request, view=None):
        if self.page_query_param not in request.query_params:
            return None
        if not isinstance(queryset, list):
            ordering = queryset.query.order_by or queryset.model._meta.ordering
            queryset = queryset.order_by(*ordering, "pk")
        return super().paginate_queryset(queryset, request, view)

    def list_response(self, queryset, request, serializer_class):
        page = self.paginate_queryset(queryset, request)
        serializer = serializer_class(page if page is not None else queryset, many=True, context={"request": request})
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)
