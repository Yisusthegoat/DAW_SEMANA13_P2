from django.contrib import admin, messages
from rest_framework.exceptions import APIException
from biblioteca.admin import BusinessReadOnlyAdmin
from .models import (Cliente, Vendedor, Categoria, Producto, ImagenProducto, Cupon, Carrito,
                     ItemCarrito, Orden, DetalleOrden, Resena)
from .services import cambiar_estado


class ImagenInline(admin.TabularInline):
    model = ImagenProducto
    extra = 1


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ['id', 'sku', 'nombre', 'marca', 'precio', 'stock', 'vendedor']
    list_filter = ['categoria', 'marca', 'vendedor']
    search_fields = ['sku', 'nombre']
    ordering = ['nombre']
    readonly_fields = ['fecha_creacion']
    list_select_related = ['categoria', 'vendedor']
    inlines = [ImagenInline]


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'slug']
    search_fields = ['nombre']
    ordering = ['nombre']


@admin.register(Vendedor)
class VendedorAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'usuario', 'activo']
    list_filter = ['activo']
    search_fields = ['nombre', 'usuario__username']
    ordering = ['nombre']


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'telefono']
    search_fields = ['usuario__username']
    ordering = ['usuario__username']


@admin.register(Cupon)
class CuponAdmin(admin.ModelAdmin):
    list_display = ['codigo', 'porcentaje', 'activo', 'vence']
    list_filter = ['activo', 'vence']
    search_fields = ['codigo']
    ordering = ['codigo']


class DetalleInline(admin.TabularInline):
    model = DetalleOrden
    extra = 0
    can_delete = False
    readonly_fields = ['producto', 'vendedor', 'nombre', 'sku', 'precio_unitario', 'cantidad']

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Orden)
class OrdenAdmin(BusinessReadOnlyAdmin):
    list_display = ['id', 'usuario', 'estado', 'total', 'numero_seguimiento', 'fecha_creacion']
    list_filter = ['estado', 'fecha_creacion']
    search_fields = ['usuario__username', 'numero_seguimiento']
    inlines = [DetalleInline]
    actions = ['marcar_pagada', 'marcar_enviada', 'marcar_entregada', 'cancelar']

    def transition(self, request, queryset, state):
        for order in queryset:
            try:
                cambiar_estado(order, state, request.user)
            except APIException as error:
                self.message_user(request, str(error.detail), messages.WARNING)

    @admin.action(description='Confirmar pago simulado')
    def marcar_pagada(self, request, queryset):
        self.transition(request, queryset, 'pagada')

    @admin.action(description='Marcar enviadas y generar seguimiento')
    def marcar_enviada(self, request, queryset):
        self.transition(request, queryset, 'enviada')

    @admin.action(description='Marcar entregadas')
    def marcar_entregada(self, request, queryset):
        self.transition(request, queryset, 'entregada')

    @admin.action(description='Cancelar pendientes y reponer stock')
    def cancelar(self, request, queryset):
        self.transition(request, queryset, 'cancelada')


@admin.register(Resena)
class ResenaAdmin(BusinessReadOnlyAdmin):
    list_display = ['id', 'usuario', 'producto', 'calificacion', 'es_compra_verificada']
    list_filter = ['calificacion']
    search_fields = ['titulo', 'usuario__username', 'producto__nombre']


@admin.register(Carrito)
class CarritoAdmin(BusinessReadOnlyAdmin):
    list_display = ['id', 'usuario', 'cantidad_items', 'total_con_descuento']
    search_fields = ['usuario__username']


@admin.register(ItemCarrito)
class ItemAdmin(BusinessReadOnlyAdmin):
    list_display = ['id', 'carrito', 'producto', 'cantidad']
    search_fields = ['producto__nombre']


@admin.register(DetalleOrden)
class DetalleAdmin(BusinessReadOnlyAdmin):
    list_display = ['orden', 'nombre', 'precio_unitario', 'cantidad']
    search_fields = ['nombre', 'sku']


@admin.register(ImagenProducto)
class ImagenAdmin(admin.ModelAdmin):
    list_display = ['producto', 'descripcion', 'url']
    search_fields = ['producto__nombre']
