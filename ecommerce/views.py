from django.db import transaction
from django.db.models import Avg, Value, DecimalField, Q
from django.db.models.functions import Coalesce
from django.db.models.deletion import ProtectedError
from rest_framework import viewsets, mixins, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, OpenApiExample
from .models import Producto, Categoria, Vendedor, Carrito, Orden, Resena
from .serializers import (ProductoSerializer, CategoriaSerializer, VendedorSerializer, CarritoSerializer,
    CartInputSerializer, CouponInputSerializer, CheckoutSerializer, OrdenSerializer, EstadoSerializer, ResenaSerializer)
from .permissions import PuedeVender, EsCompradorVerificado, IsOwnerOrReadOnly
from .pagination import ProductPagination, OrderPagination
from .filters import ProductoFilter
from .throttling import SHOP_THROTTLES, CheckoutRateThrottle
from .services import modificar_carrito, checkout, cambiar_estado, lock_cart


class ShopMixin:
    throttle_classes = SHOP_THROTTLES


@extend_schema(tags=['E-commerce · Productos'], examples=[OpenApiExample('Producto', value={
    'sku': 'DEMO-NEW', 'nombre': 'Dell Inspiron', 'descripcion': 'Laptop de trabajo', 'marca': 'Dell',
    'categoria_id': 1, 'vendedor_id': 1, 'precio': '2500.00', 'stock': 10,
    'descuento': '10.00', 'especificaciones': {'RAM': '16 GB'}, 'imagenes': []}, request_only=True)])
class ProductoViewSet(ShopMixin, viewsets.ModelViewSet):
    queryset = Producto.objects.select_related('categoria', 'vendedor').prefetch_related('imagenes', 'resenas').annotate(
        rating_promedio=Coalesce(Avg('resenas__calificacion'), Value(0.0), output_field=DecimalField(max_digits=4, decimal_places=2)))
    serializer_class = ProductoSerializer
    permission_classes = [PuedeVender]
    pagination_class = ProductPagination
    filterset_class = ProductoFilter
    search_fields = ['nombre', 'descripcion']
    ordering_fields = ['precio', 'rating_promedio', 'fecha_creacion']
    ordering = ['id']

    @transaction.atomic
    def perform_create(self, serializer):
        serializer.save()

    @transaction.atomic
    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError('Producto con órdenes o carritos asociados. Conserve su historial.')

    @extend_schema(responses=ResenaSerializer(many=True))
    @action(detail=True, methods=['get'])
    def resenas(self, request, pk=None):
        qs = self.get_object().resenas.select_related('usuario', 'producto').all()
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(ResenaSerializer(page, many=True, context=self.get_serializer_context()).data)


@extend_schema(tags=['E-commerce · Catálogos'])
class CategoriaViewSet(ShopMixin, viewsets.ReadOnlyModelViewSet):
    queryset = Categoria.objects.all().order_by('id')
    serializer_class = CategoriaSerializer
    permission_classes = [AllowAny]


@extend_schema(tags=['E-commerce · Vendedores'])
class VendedorViewSet(ShopMixin, viewsets.ReadOnlyModelViewSet):
    queryset = Vendedor.objects.filter(activo=True).order_by('id')
    serializer_class = VendedorSerializer
    permission_classes = [AllowAny]


@extend_schema(tags=['E-commerce · Carrito'])
class CarritoViewSet(ShopMixin, viewsets.GenericViewSet):
    serializer_class = CarritoSerializer
    permission_classes = [IsAuthenticated]
    queryset = Carrito.objects.none()

    def current_cart(self):
        cart, _ = Carrito.objects.get_or_create(usuario=self.request.user)
        return Carrito.objects.select_related('cupon').prefetch_related('items__producto').get(pk=cart.pk)

    def list(self, request):
        return Response(self.get_serializer(self.current_cart()).data)

    @extend_schema(request=CartInputSerializer, responses=CarritoSerializer)
    @action(detail=False, methods=['post'])
    def agregar(self, request):
        data = CartInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        modificar_carrito(request.user, **data.validated_data, agregar=True)
        return self.list(request)

    @extend_schema(request=CartInputSerializer, responses=CarritoSerializer)
    @action(detail=False, methods=['post'])
    def actualizar(self, request):
        data = CartInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        modificar_carrito(request.user, **data.validated_data)
        return self.list(request)

    @extend_schema(request=CartInputSerializer, responses=CarritoSerializer)
    @action(detail=False, methods=['post'])
    @transaction.atomic
    def eliminar(self, request):
        data = CartInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        lock_cart(request.user).items.filter(producto=data.validated_data['producto']).delete()
        return self.list(request)

    @extend_schema(request=None, responses=CarritoSerializer)
    @action(detail=False, methods=['post'])
    @transaction.atomic
    def vaciar(self, request):
        cart = lock_cart(request.user)
        cart.items.all().delete()
        cart.cupon = None
        cart.save(update_fields=['cupon'])
        return self.list(request)

    @extend_schema(request=CouponInputSerializer, responses=CarritoSerializer)
    @action(detail=False, methods=['post'])
    @transaction.atomic
    def cupon(self, request):
        data = CouponInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        cart = lock_cart(request.user)
        cart.cupon = data.validated_data['codigo']
        cart.save(update_fields=['cupon'])
        return self.list(request)

    @extend_schema(request=CheckoutSerializer, responses={201: OrdenSerializer, 200: OrdenSerializer},
        examples=[OpenApiExample('Checkout', value={'direccion_envio': 'Av. Real 123, Huancayo',
            'metodo_pago': 'simulado', 'idempotency_key': 'mi-compra-001'}, request_only=True)])
    @action(detail=False, methods=['post'], throttle_classes=SHOP_THROTTLES + [CheckoutRateThrottle])
    def checkout(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order, created = checkout(request.user, **serializer.validated_data)
        return Response(OrdenSerializer(order).data, status=201 if created else 200)


@extend_schema(tags=['E-commerce · Órdenes'])
class OrdenViewSet(ShopMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = OrdenSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = OrderPagination

    def get_queryset(self):
        qs = Orden.objects.select_related('usuario').prefetch_related('items__producto', 'items__vendedor')
        if getattr(self, 'swagger_fake_view', False):
            return qs.none()
        user = self.request.user
        if user.is_staff:
            return qs
        if self.action == 'partial_update':
            # La regla de todos los productos del mismo vendedor se valida en el servicio.
            return qs.filter(items__vendedor__usuario=user).distinct()
        return qs.filter(usuario=user)

    @extend_schema(request=CheckoutSerializer, responses={201: OrdenSerializer, 200: OrdenSerializer})
    def create(self, request):
        data = CheckoutSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        order, created = checkout(request.user, **data.validated_data)
        return Response(self.get_serializer(order).data, status=201 if created else 200)

    def get_throttles(self):
        classes = self.throttle_classes + ([CheckoutRateThrottle] if self.action == 'create' else [])
        return [c() for c in classes]

    @extend_schema(request=EstadoSerializer, responses=OrdenSerializer)
    def partial_update(self, request, pk=None):
        data = EstadoSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        order = cambiar_estado(self.get_object(), data.validated_data['estado'], request.user)
        return Response(self.get_serializer(order).data)

    @extend_schema(request=None, responses=OrdenSerializer)
    @action(detail=True, methods=['post'])
    def cancelar(self, request, pk=None):
        order = cambiar_estado(self.get_object(), 'cancelada', request.user)
        return Response(self.get_serializer(order).data)

    @action(detail=False, methods=['get'], url_path='mis-ordenes')
    def mis_ordenes(self, request):
        qs = self.get_queryset().filter(usuario=request.user)
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)


@extend_schema(tags=['E-commerce · Reseñas'])
class ResenaViewSet(ShopMixin, mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
                    mixins.DestroyModelMixin, viewsets.GenericViewSet):
    queryset = Resena.objects.select_related('usuario', 'producto').all()
    serializer_class = ResenaSerializer
    permission_classes = [EsCompradorVerificado, IsOwnerOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)
