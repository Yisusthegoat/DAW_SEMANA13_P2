from rest_framework.pagination import PageNumberPagination, LimitOffsetPagination


class CatalogPagination(PageNumberPagination):
    page_size = 20


class HistoryPagination(LimitOffsetPagination):
    default_limit = 20
    max_limit = 100
