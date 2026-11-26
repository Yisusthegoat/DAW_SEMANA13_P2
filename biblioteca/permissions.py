from rest_framework.permissions import BasePermission, SAFE_METHODS
from .models import Perfil, Prestamo


def es_admin(user):
    return user.is_authenticated and user.is_staff


def es_bibliotecario(user):
    return user.is_authenticated and (es_admin(user) or Perfil.objects.filter(usuario=user, tipo='bibliotecario').exists())


class CatalogPermission(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return es_admin(request.user) if request.method == 'DELETE' else es_bibliotecario(request.user)


class IsOwnerOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        return es_admin(request.user) or getattr(obj, 'usuario_id', None) == request.user.pk


class PuedeCrearPrestamo(BasePermission):
    message = 'Solo personal de biblioteca; el usuario debe tener menos de cinco préstamos abiertos.'

    def has_permission(self, request, view):
        if view.action not in ['create', 'devolver']:
            return request.user.is_authenticated
        if not es_bibliotecario(request.user):
            return False
        # La validación de límite se repite dentro de la transacción para impedir carreras.
        if view.action == 'create':
            usuario_id = request.data.get('usuario')
            if str(usuario_id).isdigit():
                return Prestamo.objects.filter(usuario_id=usuario_id, devuelto_el__isnull=True).count() < 5
        return True


class EsDocente(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (es_admin(request.user) or Perfil.objects.filter(
            usuario=request.user, tipo__in=['docente', 'investigador']).exists())
