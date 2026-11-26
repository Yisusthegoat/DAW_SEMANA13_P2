from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from .models import Libro, Perfil, Prestamo


@transaction.atomic
def crear_prestamo(*, usuario, libro, fecha_devolucion, fecha_prestamo=None):
    get_user_model().objects.select_for_update().get(pk=usuario.pk)
    if not usuario.is_active or not Perfil.objects.filter(usuario=usuario, tipo__in=['estudiante', 'docente', 'investigador']).exists():
        raise ValidationError({'usuario': 'Se requiere un usuario activo de biblioteca.'})
    if Prestamo.objects.filter(usuario=usuario, devuelto_el__isnull=True).count() >= 5:
        raise ValidationError({'usuario': 'Máximo cinco préstamos sin devolver (incluye vencidos).'})
    fecha_prestamo = fecha_prestamo or timezone.localdate()
    if fecha_prestamo > timezone.localdate() or fecha_devolucion < fecha_prestamo:
        raise ValidationError({'fecha_devolucion': 'Fechas de préstamo inválidas.'})
    if not Libro.objects.filter(pk=libro.pk, stock__gt=0).update(stock=F('stock') - 1):
        raise ValidationError({'libro': 'No hay stock disponible.'})
    return Prestamo.objects.create(usuario=usuario, libro=libro, fecha_prestamo=fecha_prestamo,
                                    fecha_devolucion=fecha_devolucion)


@transaction.atomic
def devolver_prestamo(prestamo):
    prestamo = Prestamo.objects.select_for_update().get(pk=prestamo.pk)
    if prestamo.devuelto_el:
        raise ValidationError('El préstamo ya fue devuelto.')
    prestamo.devuelto_el = timezone.localdate()
    prestamo.save(update_fields=['devuelto_el'])
    Libro.objects.filter(pk=prestamo.libro_id).update(stock=F('stock') + 1)
    return prestamo
