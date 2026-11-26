from django.contrib import admin, messages
from rest_framework.exceptions import APIException
from .models import Autor, Categoria, Libro, Perfil, Prestamo, Reserva, SolicitudAdquisicion
from .services import devolver_prestamo


@admin.register(Libro)
class LibroAdmin(admin.ModelAdmin):
    list_display = ['id', 'titulo', 'isbn', 'autor', 'categoria', 'stock', 'disponible']
    list_filter = ['categoria', 'anio', 'piso']
    search_fields = ['titulo', 'isbn', 'autor__nombre']
    ordering = ['titulo']
    list_select_related = ['autor', 'categoria']


@admin.register(Autor)
class AutorAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'nacionalidad']
    list_filter = ['nacionalidad']
    search_fields = ['nombre']
    ordering = ['nombre']


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'slug']
    search_fields = ['nombre']
    ordering = ['nombre']


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'tipo', 'carrera', 'telefono']
    list_filter = ['tipo', 'carrera']
    search_fields = ['usuario__username', 'usuario__email']
    ordering = ['usuario__username']
    list_select_related = ['usuario']


class BusinessReadOnlyAdmin(admin.ModelAdmin):
    """Las escrituras de negocio se realizan mediante servicios, nunca edición cruda."""
    actions = None
    ordering = ['-id']

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]


@admin.register(Prestamo)
class PrestamoAdmin(BusinessReadOnlyAdmin):
    list_display = ['id', 'usuario', 'libro', 'fecha_devolucion', 'estado', 'multa']
    list_filter = ['devuelto_el', 'fecha_devolucion']
    search_fields = ['usuario__username', 'libro__titulo']
    list_select_related = ['usuario', 'libro']
    actions = ['devolver']

    @admin.action(description='Devolver seleccionados con reposición de stock')
    def devolver(self, request, queryset):
        for obj in queryset:
            try:
                devolver_prestamo(obj)
            except APIException as error:
                self.message_user(request, str(error.detail), messages.WARNING)


@admin.register(Reserva)
class ReservaAdmin(BusinessReadOnlyAdmin):
    list_display = ['id', 'usuario', 'libro', 'fecha']
    search_fields = ['usuario__username', 'libro__titulo']
    list_filter = ['fecha']


@admin.register(SolicitudAdquisicion)
class SolicitudAdmin(BusinessReadOnlyAdmin):
    list_display = ['id', 'usuario', 'titulo', 'fecha']
    search_fields = ['titulo', 'usuario__username']
    list_filter = ['fecha']
