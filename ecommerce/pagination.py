from rest_framework.pagination import PageNumberPagination, LimitOffsetPagination


class ProductPagination(PageNumberPagination):
    page_size = 24


class OrderPagination(LimitOffsetPagination):
    default_limit = 50
    max_limit = 100
