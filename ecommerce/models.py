from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.utils import timezone


def money(value):
    return Decimal(value).quantize(Decimal('0.01'))


class Cliente(models.Model):
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cliente')
    telefono = models.CharField(max_length=20, blank=True)
    def __str__(self):
        return str(self.usuario)


class Vendedor(models.Model):
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='vendedor')
    nombre = models.CharField(max_length=120)
    activo = models.BooleanField(default=True)
    def __str__(self):
        return self.nombre


class Categoria(models.Model):
    nombre = models.CharField(max_length=80)
    slug = models.SlugField(unique=True)
    descripcion = models.TextField(blank=True)
    imagen = models.URLField(blank=True)
    def __str__(self):
        return self.nombre


class Producto(models.Model):
    sku = models.CharField(max_length=50, unique=True)
    nombre = models.CharField(max_length=180, db_index=True)
    descripcion = models.TextField()
    marca = models.CharField(max_length=80, db_index=True)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name='productos')
    vendedor = models.ForeignKey(Vendedor, on_delete=models.PROTECT, related_name='productos')
    precio = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    stock = models.PositiveIntegerField(default=0)
    especificaciones = models.JSONField(default=dict)
    descuento = models.DecimalField(max_digits=5, decimal_places=2, default=0,
                                    validators=[MinValueValidator(0), MaxValueValidator(100)])
    fecha_creacion = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['id']
        constraints = [
            models.CheckConstraint(condition=models.Q(precio__gt=0), name='producto_precio_positivo'),
            models.CheckConstraint(condition=models.Q(stock__gte=0), name='producto_stock_no_negativo'),
            models.CheckConstraint(condition=models.Q(descuento__gte=0, descuento__lte=100), name='descuento_valido')]

    @property
    def precio_con_descuento(self) -> Decimal:
        return money(self.precio * (1 - self.descuento / Decimal(100)))

    @property
    def disponible(self) -> bool:
        return self.stock > 0

    def __str__(self):
        return self.nombre


class ImagenProducto(models.Model):
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name='imagenes')
    url = models.URLField()
    descripcion = models.CharField(max_length=180, blank=True)


class Cupon(models.Model):
    codigo = models.CharField(max_length=40, unique=True)
    porcentaje = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(100)])
    activo = models.BooleanField(default=True)
    vence = models.DateField()

    @property
    def valido(self):
        return self.activo and self.vence >= timezone.localdate()

    def __str__(self):
        return self.codigo


class Carrito(models.Model):
    # OneToOne mantiene un solo carrito persistente y activo por usuario.
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='carrito')
    cupon = models.ForeignKey(Cupon, null=True, blank=True, on_delete=models.SET_NULL)

    @property
    def subtotal(self) -> Decimal:
        return money(sum((i.producto.precio_con_descuento * i.cantidad for i in self.items.all()), Decimal(0)))

    @property
    def impuestos(self) -> Decimal:
        return money(self.subtotal * Decimal('0.18'))

    @property
    def total(self) -> Decimal:
        return self.subtotal + self.impuestos

    @property
    def total_con_descuento(self) -> Decimal:
        base = self.subtotal
        if self.cupon and self.cupon.valido:
            base = money(base * (1 - self.cupon.porcentaje / Decimal(100)))
        return money(base * Decimal('1.18'))

    @property
    def cantidad_items(self) -> int:
        return sum(i.cantidad for i in self.items.all())


class ItemCarrito(models.Model):
    carrito = models.ForeignKey(Carrito, on_delete=models.CASCADE, related_name='items')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        constraints = [models.UniqueConstraint(fields=['carrito', 'producto'], name='item_carrito_unico'),
                       models.CheckConstraint(condition=models.Q(cantidad__gt=0), name='cantidad_carrito_positiva')]


class Orden(models.Model):
    ESTADOS = [(s, s.title()) for s in ['pendiente', 'pagada', 'enviada', 'entregada', 'cancelada']]
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='ordenes')
    direccion_envio = models.CharField(max_length=300)
    metodo_pago = models.CharField(max_length=30, choices=[('simulado', 'Simulado'), ('transferencia', 'Transferencia (sin cobro)')])
    estado = models.CharField(max_length=15, choices=ESTADOS, default='pendiente', db_index=True)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2)
    impuestos = models.DecimalField(max_digits=14, decimal_places=2)
    total = models.DecimalField(max_digits=14, decimal_places=2)
    descuento_cupon = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    numero_seguimiento = models.CharField(max_length=80, blank=True, editable=False)
    idempotency_key = models.CharField(max_length=80)
    request_fingerprint = models.CharField(max_length=64)

    class Meta:
        ordering = ['-id']
        constraints = [models.UniqueConstraint(fields=['usuario', 'idempotency_key'], name='checkout_unico')]

    def __str__(self):
        return f'Orden {self.pk} · {self.estado}'


class DetalleOrden(models.Model):
    orden = models.ForeignKey(Orden, on_delete=models.CASCADE, related_name='items')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT, related_name='compras')
    vendedor = models.ForeignKey(Vendedor, on_delete=models.PROTECT)
    nombre = models.CharField(max_length=180)
    sku = models.CharField(max_length=50)
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2)
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])


class Resena(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='resenas')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name='resenas')
    calificacion = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    titulo = models.CharField(max_length=160)
    comentario = models.TextField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-id']
        constraints = [models.UniqueConstraint(fields=['usuario', 'producto'], name='resena_unica'),
                       models.CheckConstraint(condition=models.Q(calificacion__gte=1, calificacion__lte=5), name='rating_valido')]

    @property
    def es_compra_verificada(self) -> bool:
        return DetalleOrden.objects.filter(orden__usuario=self.usuario, producto=self.producto,
            orden__estado__in=['pagada', 'enviada', 'entregada']).exists()
