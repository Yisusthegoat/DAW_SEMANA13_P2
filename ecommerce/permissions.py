from rest_framework.permissions import BasePermission, SAFE_METHODS
from .models import Vendedor, DetalleOrden


class PuedeVender(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        if not request.user.is_authenticated:
            return False
        if request.user.is_staff:
            return True
        return request.method != 'DELETE' and Vendedor.objects.filter(usuario=request.user, activo=True).exists()

    def has_object_permission(self, request, view, obj):
        return request.method in SAFE_METHODS or request.user.is_staff or obj.vendedor.usuario_id == request.user.pk


class IsOwnerOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.method in SAFE_METHODS or request.user.is_staff or obj.usuario_id == request.user.pk


class EsCompradorVerificado(BasePermission):
    message = 'Se requiere una compra pagada, enviada o entregada de este producto.'

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        if not request.user.is_authenticated:
            return False
        if view.action != 'create':
            return True
        product_id = request.data.get('producto')
        if not str(product_id).isdigit():
            return False
        return DetalleOrden.objects.filter(orden__usuario=request.user, producto_id=product_id,
            orden__estado__in=['pagada', 'enviada', 'entregada']).exists()
