from django.shortcuts import render
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.reverse import reverse
from drf_spectacular.utils import extend_schema
from biblioteca.models import Libro, Perfil, Prestamo
from ecommerce.models import Producto, Cliente, Orden, Resena


def home(request, caso=None):
    library = {'Libros': Libro.objects.count(), 'Disponibles': Libro.objects.filter(stock__gt=0).count(),
        'Usuarios': Perfil.objects.count(), 'Préstamos activos': Prestamo.objects.filter(devuelto_el__isnull=True,
        fecha_devolucion__gte=timezone.localdate()).count(), 'Vencidos': Prestamo.objects.filter(
        devuelto_el__isnull=True, fecha_devolucion__lt=timezone.localdate()).count()}
    shop = {'Productos': Producto.objects.count(), 'Clientes': Cliente.objects.count(), 'Órdenes': Orden.objects.count(),
            'Reseñas': Resena.objects.count(), 'Agotados': Producto.objects.filter(stock=0).count()}
    return render(request, 'home.html', {'biblioteca': library, 'ecommerce': shop, 'caso': caso})


@extend_schema(exclude=True)
@api_view(['GET'])
@permission_classes([AllowAny])
def api_root(request):
    routes = {'libros': 'biblioteca:libro-list', 'prestamos': 'biblioteca:prestamo-list',
        'usuarios': 'biblioteca:usuario-list', 'autores': 'biblioteca:autor-list',
        'categorias-biblioteca': 'biblioteca:categoria-list', 'reservas': 'biblioteca:reserva-list',
        'solicitudes-adquisicion': 'biblioteca:solicitud-list', 'productos': 'ecommerce:producto-list',
        'carrito': 'ecommerce:carrito-list', 'ordenes': 'ecommerce:orden-list', 'resenas': 'ecommerce:resena-list',
        'vendedores': 'ecommerce:vendedor-list', 'categorias-productos': 'ecommerce:categoria-list',
        'docs': 'swagger-ui', 'redoc': 'redoc', 'schema': 'schema', 'token': 'token'}
    return Response({key: reverse(route, request=request) for key, route in routes.items()})
