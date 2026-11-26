from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import ProductoViewSet, CategoriaViewSet, VendedorViewSet, CarritoViewSet, OrdenViewSet, ResenaViewSet

app_name = 'ecommerce'
router = DefaultRouter()
router.register('productos', ProductoViewSet, basename='producto')
router.register('categorias-productos', CategoriaViewSet, basename='categoria')
router.register('vendedores', VendedorViewSet, basename='vendedor')
router.register('carrito', CarritoViewSet, basename='carrito')
router.register('ordenes', OrdenViewSet, basename='orden')
router.register('resenas', ResenaViewSet, basename='resena')
urlpatterns = [
    path('reseñas/', ResenaViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('reseñas/<int:pk>/', ResenaViewSet.as_view({'get': 'retrieve', 'delete': 'destroy'})),
    path('productos/<int:pk>/reseñas/', ProductoViewSet.as_view({'get': 'resenas'})),
] + router.urls
