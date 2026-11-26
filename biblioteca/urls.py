from rest_framework.routers import DefaultRouter
from .views import LibroViewSet, AutorViewSet, CategoriaViewSet, PrestamoViewSet, PerfilViewSet, ReservaViewSet, SolicitudViewSet

app_name = 'biblioteca'
router = DefaultRouter()
router.register('libros', LibroViewSet, basename='libro')
router.register('autores', AutorViewSet, basename='autor')
router.register('categorias-biblioteca', CategoriaViewSet, basename='categoria')
router.register('prestamos', PrestamoViewSet, basename='prestamo')
router.register('usuarios', PerfilViewSet, basename='usuario')
router.register('reservas', ReservaViewSet, basename='reserva')
router.register('solicitudes-adquisicion', SolicitudViewSet, basename='solicitud')
urlpatterns = router.urls
