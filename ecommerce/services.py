"""Reglas compartidas por API, población y acciones administrativas."""
import hashlib
import json
import uuid
from decimal import Decimal
from django.db import transaction
from django.db.models import F
from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError, PermissionDenied
from .models import Carrito, ItemCarrito, Producto, Orden, DetalleOrden, Cupon, money


def lock_cart(user):
    get_user_model().objects.select_for_update().get(pk=user.pk)
    cart, _ = Carrito.objects.get_or_create(usuario=user)
    return Carrito.objects.select_for_update().get(pk=cart.pk)


@transaction.atomic
def modificar_carrito(user, producto, cantidad, agregar=False):
    cart = lock_cart(user)
    product = Producto.objects.get(pk=producto.pk)
    item = ItemCarrito.objects.filter(carrito=cart, producto=product).first()
    requested = cantidad + (item.cantidad if item and agregar else 0)
    if cantidad <= 0 or requested > product.stock:
        raise ValidationError({'cantidad': 'Cantidad positiva y no superior al stock disponible.'})
    ItemCarrito.objects.update_or_create(carrito=cart, producto=product, defaults={'cantidad': requested})
    return cart


@transaction.atomic
def checkout(user, *, direccion_envio, metodo_pago, idempotency_key):
    cart = lock_cart(user)
    fingerprint = hashlib.sha256(json.dumps([direccion_envio, metodo_pago], ensure_ascii=True).encode()).hexdigest()
    existing = Orden.objects.filter(usuario=user, idempotency_key=idempotency_key).first()
    if existing:
        if existing.request_fingerprint != fingerprint:
            raise ValidationError({'idempotency_key': 'Clave ya utilizada con otros datos.'})
        return existing, False
    items = list(cart.items.select_related('producto').order_by('producto_id'))
    if not items:
        raise ValidationError('El carrito está vacío.')
    products = {p.pk: p for p in Producto.objects.select_for_update().filter(pk__in=[i.producto_id for i in items]).order_by('pk')}
    subtotal = Decimal(0)
    for item in items:
        product = products[item.producto_id]
        if not Producto.objects.filter(pk=product.pk, stock__gte=item.cantidad).update(stock=F('stock') - item.cantidad):
            raise ValidationError({'stock': f'Stock insuficiente para {product.nombre}.'})
        subtotal += product.precio_con_descuento * item.cantidad
    percent = Decimal(0)
    if cart.cupon_id:
        coupon = Cupon.objects.select_for_update().get(pk=cart.cupon_id)
        if not coupon.valido:
            raise ValidationError({'cupon': 'Cupón vencido o inactivo.'})
        percent = coupon.porcentaje
    subtotal = money(subtotal)
    net = money(subtotal * (1 - percent / Decimal(100)))
    tax = money(net * Decimal('0.18'))
    order = Orden.objects.create(usuario=user, direccion_envio=direccion_envio, metodo_pago=metodo_pago,
        idempotency_key=idempotency_key, request_fingerprint=fingerprint, subtotal=subtotal,
        impuestos=tax, total=net + tax, descuento_cupon=percent)
    DetalleOrden.objects.bulk_create([DetalleOrden(orden=order, producto=products[i.producto_id],
        vendedor=products[i.producto_id].vendedor, nombre=products[i.producto_id].nombre,
        sku=products[i.producto_id].sku, precio_unitario=products[i.producto_id].precio_con_descuento,
        cantidad=i.cantidad) for i in items])
    cart.items.all().delete()
    cart.cupon = None
    cart.save(update_fields=['cupon'])
    return order, True


@transaction.atomic
def cambiar_estado(orden, nuevo_estado, actor):
    order = Orden.objects.select_for_update().get(pk=orden.pk)
    is_admin = actor.is_staff
    owner = order.usuario_id == actor.pk
    sellers = set(order.items.values_list('vendedor__usuario_id', flat=True))
    # Una orden con varios vendedores requiere coordinación del administrador.
    seller = sellers == {actor.pk}
    if nuevo_estado == 'cancelada':
        if not (owner or is_admin):
            raise PermissionDenied('Solo propietario o administrador puede cancelar.')
        if order.estado != 'pendiente':
            raise ValidationError('Solo se cancelan órdenes pendientes.')
        for item in order.items.all():
            Producto.objects.filter(pk=item.producto_id).update(stock=F('stock') + item.cantidad)
    else:
        if not (is_admin or seller):
            raise PermissionDenied('No puede gestionar esta orden.')
        transitions = {'pendiente': 'pagada', 'pagada': 'enviada', 'enviada': 'entregada'}
        if transitions.get(order.estado) != nuevo_estado:
            raise ValidationError('Transición de estado inválida.')
        if nuevo_estado == 'enviada':
            order.numero_seguimiento = f'TMP-{uuid.uuid4().hex[:16].upper()}'
    order.estado = nuevo_estado
    order.save(update_fields=['estado', 'numero_seguimiento'])
    return order
