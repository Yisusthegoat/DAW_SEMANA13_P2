import django_filters as filters
from rest_framework.filters import OrderingFilter
from .models import Libro


class LibroFilter(filters.FilterSet):
    categoria = filters.CharFilter(field_name='categoria__slug', lookup_expr='iexact')
    anio__gte = filters.NumberFilter(field_name='anio', lookup_expr='gte')
    disponible = filters.BooleanFilter(method='filter_disponible')

    def filter_disponible(self, queryset, name, value):
        return queryset.filter(stock__gt=0) if value else queryset.filter(stock=0)

    class Meta:
        model = Libro
        fields = []


class SpanishOrderingFilter(OrderingFilter):
    def get_ordering(self, request, queryset, view):
        value = request.query_params.get('ordering', '')
        if value:
            fields = [v.replace('año', 'anio').replace('título', 'titulo') for v in value.split(',')]
            return self.remove_invalid_fields(queryset, fields, view, request)
        return self.get_default_ordering(view)
