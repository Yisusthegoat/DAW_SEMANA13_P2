import django_filters as filters
from .models import Producto


class ProductoFilter(filters.FilterSet):
    categoria = filters.CharFilter(field_name='categoria__slug', lookup_expr='iexact')
    marca = filters.CharFilter(lookup_expr='iexact')
    precio_min = filters.NumberFilter(field_name='precio', lookup_expr='gte')
    precio_max = filters.NumberFilter(field_name='precio', lookup_expr='lte')
    disponible = filters.BooleanFilter(method='filter_disponible')

    def filter_disponible(self, queryset, name, value):
        return queryset.filter(stock__gt=0) if value else queryset.filter(stock=0)

    class Meta:
        model = Producto
        fields = []
