from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.utils import timezone


class Autor(models.Model):
    nombre = models.CharField(max_length=180)
    nacionalidad = models.CharField(max_length=80)
    biografia = models.TextField(blank=True)

    def __str__(self):
        return self.nombre


class Categoria(models.Model):
    nombre = models.CharField(max_length=80)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.nombre


class Perfil(models.Model):
    TIPOS = [(x, x.title()) for x in ['estudiante', 'docente', 'investigador', 'bibliotecario', 'externo']]
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='perfil_biblioteca')
    tipo = models.CharField(max_length=20, choices=TIPOS, default='estudiante')
    carrera = models.CharField(max_length=100, default='Ingeniería de Sistemas')
    telefono = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return str(self.usuario)


class Libro(models.Model):
    isbn = models.CharField(max_length=13, unique=True)
    titulo = models.CharField(max_length=200, db_index=True)
    autor = models.ForeignKey(Autor, on_delete=models.PROTECT, related_name='libros')
    editorial = models.CharField(max_length=100)
    anio = models.PositiveIntegerField(validators=[MinValueValidator(1000), MaxValueValidator(2100)])
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name='libros')
    stock = models.PositiveIntegerField(default=0)
    estante = models.CharField(max_length=30)
    piso = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ['id']
        constraints = [models.CheckConstraint(condition=models.Q(stock__gte=0), name='libro_stock_no_negativo')]

    @property
    def disponible(self) -> bool:
        return self.stock > 0

    def __str__(self):
        return self.titulo


class Prestamo(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='prestamos')
    libro = models.ForeignKey(Libro, on_delete=models.PROTECT, related_name='prestamos')
    fecha_prestamo = models.DateField(default=timezone.localdate)
    fecha_devolucion = models.DateField(db_index=True)
    devuelto_el = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['-id']
        indexes = [models.Index(fields=['usuario', 'devuelto_el'])]
        constraints = [models.CheckConstraint(condition=models.Q(fecha_devolucion__gte=models.F('fecha_prestamo')),
                                               name='prestamo_fechas_validas')]

    @property
    def estado(self) -> str:
        if self.devuelto_el:
            return 'devuelto'
        return 'vencido' if self.fecha_devolucion < timezone.localdate() else 'activo'

    @property
    def dias_restantes(self) -> int:
        return (self.fecha_devolucion - (self.devuelto_el or timezone.localdate())).days

    @property
    def multa(self) -> Decimal:
        return Decimal(max(0, -self.dias_restantes)) * Decimal('2.00')

    def __str__(self):
        return f'{self.usuario} / {self.libro}'


class Reserva(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    libro = models.ForeignKey(Libro, on_delete=models.PROTECT)
    fecha = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['usuario', 'libro'], name='reserva_unica')]
        ordering = ['-id']


class SolicitudAdquisicion(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    titulo = models.CharField(max_length=200)
    justificacion = models.TextField()
    fecha = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-id']
