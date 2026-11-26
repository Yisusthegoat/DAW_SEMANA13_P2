from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import viewsets, mixins, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiExample
from .models import Autor, Categoria, Libro, Perfil, Prestamo, Reserva, SolicitudAdquisicion
from .serializers import (AutorSerializer, CategoriaSerializer, LibroSerializer, PrestamoSerializer,
    PrivatePerfilSerializer, PublicPerfilSerializer, ReservaSerializer, SolicitudSerializer)
from .permissions import CatalogPermission, PuedeCrearPrestamo, IsOwnerOrReadOnly, EsDocente, es_admin
from .pagination import CatalogPagination, HistoryPagination
from .filters import LibroFilter, SpanishOrderingFilter
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter
from .services import devolver_prestamo


@extend_schema(tags=['Biblioteca · Libros'], examples=[OpenApiExample('Libro', value={
    'isbn': '9780132350884', 'titulo': 'Código limpio', 'autor_id': 1, 'editorial': 'Pearson',
    'anio': 2024, 'categoria_id': 1, 'stock': 5, 'estante': 'A-01', 'piso': 1})])
class LibroViewSet(viewsets.ModelViewSet):
    queryset = Libro.objects.select_related('autor', 'categoria').all()
    serializer_class = LibroSerializer
    permission_classes = [CatalogPermission]
    pagination_class = CatalogPagination
    filterset_class = LibroFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, SpanishOrderingFilter]
    search_fields = ['titulo', 'autor__nombre']
    ordering_fields = ['anio', 'titulo']

    def filter_queryset(self, queryset):
        # Alias UTF-8 de la guía; se conserva también anio__gte.
        if 'año__gte' in self.request.query_params:
            try:
                queryset = queryset.filter(anio__gte=int(self.request.query_params['año__gte']))
            except ValueError:
                raise ValidationError({'año__gte': 'Ingrese un entero.'})
        return super().filter_queryset(queryset)

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError('No se puede eliminar un libro con historial o reservas.')


@extend_schema(tags=['Biblioteca · Catálogos'])
class AutorViewSet(viewsets.ModelViewSet):
    queryset = Autor.objects.all().order_by('id')
    serializer_class = AutorSerializer
    permission_classes = [CatalogPermission]

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError('Registro utilizado por libros.')


@extend_schema(tags=['Biblioteca · Catálogos'])
class CategoriaViewSet(AutorViewSet):
    queryset = Categoria.objects.all().order_by('id')
    serializer_class = CategoriaSerializer


@extend_schema(tags=['Biblioteca · Préstamos'], examples=[OpenApiExample('Registrar préstamo',
    value={'usuario': 3, 'libro': 1, 'fecha_devolucion': '2026-12-20'}, request_only=True)])
class PrestamoViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = PrestamoSerializer
    permission_classes = [IsAuthenticated, PuedeCrearPrestamo]
    pagination_class = HistoryPagination

    def get_queryset(self):
        qs = Prestamo.objects.select_related('usuario', 'libro')
        if getattr(self, 'swagger_fake_view', False):
            return qs.none()
        # El personal puede tramitar una devolución por ID, sin listar historiales ajenos.
        return qs if es_admin(self.request.user) or self.action == 'devolver' else qs.filter(usuario=self.request.user)

    @extend_schema(request=None, responses=PrestamoSerializer)
    @action(detail=True, methods=['post'])
    def devolver(self, request, pk=None):
        return Response(self.get_serializer(devolver_prestamo(self.get_object())).data)

    @action(detail=False, methods=['get'])
    def vencidos(self, request):
        qs = self.get_queryset().filter(devuelto_el__isnull=True, fecha_devolucion__lt=timezone.localdate())
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)


@extend_schema(tags=['Biblioteca · Usuarios'])
class PerfilViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PrivatePerfilSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
    lookup_field = 'usuario_id'
    lookup_url_kwarg = 'pk'

    def get_permissions(self):
        if self.action == 'list':
            return [IsAdminUser()]
        return super().get_permissions()

    def get_queryset(self):
        qs = Perfil.objects.select_related('usuario').prefetch_related('usuario__prestamos').order_by('usuario_id')
        if getattr(self, 'swagger_fake_view', False):
            return qs.none()
        return qs if es_admin(self.request.user) else qs.filter(usuario=self.request.user)

    @action(detail=False, methods=['get'])
    def perfil(self, request):
        obj = get_object_or_404(self.get_queryset(), usuario=request.user)
        return Response(self.get_serializer(obj).data)


@extend_schema(tags=['Biblioteca · Docentes'])
class ReservaViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = ReservaSerializer
    permission_classes = [EsDocente]

    def get_queryset(self):
        qs = Reserva.objects.select_related('usuario', 'libro').all()
        if getattr(self, 'swagger_fake_view', False):
            return qs.none()
        return qs if es_admin(self.request.user) else qs.filter(usuario=self.request.user)

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)


@extend_schema(tags=['Biblioteca · Docentes'])
class SolicitudViewSet(ReservaViewSet):
    serializer_class = SolicitudSerializer

    def get_queryset(self):
        qs = SolicitudAdquisicion.objects.select_related('usuario').all()
        if getattr(self, 'swagger_fake_view', False):
            return qs.none()
        return qs if es_admin(self.request.user) else qs.filter(usuario=self.request.user)
