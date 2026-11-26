from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase, APIClient
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import ValidationError
from .models import Autor, Categoria, Libro, Perfil, Prestamo, Reserva, SolicitudAdquisicion
from .services import crear_prestamo, devolver_prestamo
from .serializers import PublicPerfilSerializer


class LibraryTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.admin = User.objects.create_user('admin', password='Test-local-123', is_staff=True, is_superuser=True)
        cls.staff = User.objects.create_user('bibliotecario')
        cls.student = User.objects.create_user('estudiante', password='Test-local-123', first_name='Ana')
        cls.other = User.objects.create_user('otro')
        cls.teacher = User.objects.create_user('docente')
        for user, tipo in [(cls.staff, 'bibliotecario'), (cls.student, 'estudiante'), (cls.other, 'estudiante'), (cls.teacher, 'docente')]:
            Perfil.objects.create(usuario=user, tipo=tipo)
        cls.autor = Autor.objects.create(nombre='Cormen', nacionalidad='Estados Unidos', biografia='Algoritmos')
        cls.cat = Categoria.objects.create(nombre='Ingeniería', slug='ingenieria')
        cls.book = Libro.objects.create(isbn='9780132350884', titulo='Algoritmos', autor=cls.autor, editorial='UNCP',
            anio=2024, categoria=cls.cat, stock=20, estante='A', piso=1)

    def setUp(self):
        cache.clear()

    def login(self, user):
        self.client.force_authenticate(user)

    def loan(self, **kwargs):
        data = dict(usuario=self.student, libro=self.book, fecha_devolucion=timezone.localdate()+timedelta(days=7))
        data.update(kwargs)
        return crear_prestamo(**data)

    def test_catalog_serialization_and_filters(self):
        for query in ['', '?categoria=ingenieria', '?anio__gte=2020', '?año__gte=2020', '?disponible=true',
                      '?search=Cormen', '?ordering=-año', '?ordering=título']:
            with self.subTest(query=query):
                response = self.client.get('/api/libros/'+query)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.data['count'], 1)
        data = response.data['results'][0]
        self.assertTrue(data['disponible'])
        self.assertEqual(data['autor']['nombre'], 'Cormen')
        self.assertIn('/api/libros/1/', data['url'])
        self.assertEqual(self.client.get('/api/libros/?disponible=false').data['count'], 0)
        self.assertEqual(self.client.get('/api/libros/?año__gte=abc').status_code, 400)
        self.assertEqual(self.client.get('/api/libros/?anio__gte=abc').status_code, 400)

    def test_pagination_order_search(self):
        Libro.objects.bulk_create([Libro(isbn=f'978000000{i:04}', titulo=f'Redes {i:02}', autor=self.autor,
            editorial='UNCP', anio=2000+i, categoria=self.cat, stock=0, estante='B') for i in range(25)])
        data = self.client.get('/api/libros/').data
        self.assertEqual(len(data['results']), 20)
        self.assertIsNotNone(data['next'])
        self.assertEqual(len(self.client.get('/api/libros/?page=2').data['results']), 6)
        self.assertEqual(self.client.get('/api/libros/?search=Redes').data['count'], 25)
        rows = self.client.get('/api/libros/?ordering=-anio').data['results']
        self.assertGreaterEqual(rows[0]['anio'], rows[-1]['anio'])

    def test_crud_and_permissions(self):
        payload = {'isbn': '9780000000011', 'titulo': 'Nuevo', 'autor_id': self.autor.pk, 'editorial': 'UNCP',
                   'anio': 2025, 'categoria_id': self.cat.pk, 'stock': 3, 'estante': 'B', 'piso': 2}
        self.assertEqual(self.client.post('/api/libros/', payload).status_code, 401)
        self.login(self.student)
        self.assertEqual(self.client.post('/api/libros/', payload).status_code, 403)
        self.login(self.staff)
        created = self.client.post('/api/libros/', payload)
        self.assertEqual(created.status_code, 201, created.data)
        url = f'/api/libros/{created.data["id"]}/'
        self.assertEqual(self.client.patch(url, {'titulo': 'Actualizado'}).status_code, 200)
        self.assertEqual(self.client.put(url, payload).status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.login(self.admin)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)
        payload['isbn'] = 'incorrecto'
        self.assertEqual(self.client.post('/api/libros/', payload).status_code, 400)

    def test_loan_stock_and_return(self):
        self.login(self.staff)
        response = self.client.post('/api/prestamos/', {'usuario': self.student.pk, 'libro': self.book.pk,
            'fecha_devolucion': str(timezone.localdate()+timedelta(days=5))})
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['dias_restantes'], 5)
        self.book.refresh_from_db()
        self.assertEqual(self.book.stock, 19)
        url = f'/api/prestamos/{response.data["id"]}/devolver/'
        self.assertEqual(self.client.post(url).status_code, 200)
        self.assertEqual(self.client.post(url).status_code, 400)
        self.book.refresh_from_db()
        self.assertEqual(self.book.stock, 20)

    def test_limit_and_atomic_validation(self):
        for _ in range(5):
            self.loan()
        with self.assertRaises(ValidationError):
            self.loan()
        self.login(self.staff)
        self.assertEqual(self.client.post('/api/prestamos/', {'usuario': self.student.pk,
            'libro': self.book.pk, 'fecha_devolucion': str(timezone.localdate())}).status_code, 403)
        self.assertEqual(Prestamo.objects.count(), 5)
        self.book.refresh_from_db()
        self.assertEqual(self.book.stock, 15)

    def test_unavailable_and_dates(self):
        self.book.stock = 0
        self.book.save()
        with self.assertRaises(ValidationError):
            self.loan()
        self.assertEqual(Prestamo.objects.count(), 0)
        self.book.stock = 5
        self.book.save()
        with self.assertRaises(ValidationError):
            self.loan(fecha_devolucion=timezone.localdate()-timedelta(days=1))
        with self.assertRaises(ValidationError):
            self.loan(fecha_prestamo=timezone.localdate()+timedelta(days=1))
        with self.assertRaises(ValidationError):
            self.loan(usuario=self.staff)
        self.assertEqual(Prestamo.objects.count(), 0)

    def test_overdue_fine_and_private_history(self):
        loan = self.loan(fecha_prestamo=timezone.localdate()-timedelta(days=10),
                         fecha_devolucion=timezone.localdate()-timedelta(days=3))
        self.assertEqual(loan.estado, 'vencido')
        self.assertEqual(loan.multa, Decimal('6.00'))
        self.login(self.student)
        self.assertEqual(self.client.get('/api/prestamos/vencidos/').data['count'], 1)
        self.assertEqual(self.client.get('/api/prestamos/?limit=1&offset=0').data['count'], 1)
        self.assertEqual(self.client.post(f'/api/prestamos/{loan.pk}/devolver/').status_code, 403)
        self.login(self.other)
        self.assertEqual(self.client.get('/api/prestamos/').data['count'], 0)
        self.assertEqual(self.client.get(f'/api/prestamos/{loan.pk}/').status_code, 404)
        self.login(self.admin)
        self.assertEqual(self.client.get(f'/api/prestamos/{loan.pk}/').status_code, 200)
        self.assertEqual(self.client.delete(f'/api/libros/{self.book.pk}/').status_code, 400)
        returned = devolver_prestamo(loan)
        self.assertEqual(returned.estado, 'devuelto')
        self.assertEqual(returned.multa, Decimal('6.00'))

    def test_profile_privacy(self):
        self.loan()
        self.assertEqual(self.client.get('/api/usuarios/').status_code, 401)
        self.login(self.student)
        self.assertEqual(self.client.get('/api/usuarios/').status_code, 403)
        data = self.client.get('/api/usuarios/perfil/').data
        self.assertEqual(data['prestamos_activos'], 1)
        self.assertEqual(len(data['historial']), 1)
        self.assertIn('email', data)
        self.assertEqual(self.client.get(f'/api/usuarios/{self.other.pk}/').status_code, 404)
        self.assertEqual(self.client.get(f'/api/usuarios/{self.student.pk}/').status_code, 200)
        self.assertNotIn('email', PublicPerfilSerializer(self.student.perfil_biblioteca).data)
        self.login(self.admin)
        self.assertEqual(self.client.get('/api/usuarios/').data['count'], 4)
        self.assertEqual(self.client.get(f'/api/usuarios/{self.other.pk}/').status_code, 200)

    def test_teacher_and_catalog_resources(self):
        self.login(self.student)
        self.assertEqual(self.client.post('/api/reservas/', {'libro': self.book.pk}).status_code, 403)
        self.login(self.teacher)
        self.assertEqual(self.client.post('/api/reservas/', {'libro': self.book.pk}).status_code, 201)
        self.assertEqual(self.client.post('/api/reservas/', {'libro': self.book.pk}).status_code, 400)
        self.assertEqual(self.client.get('/api/reservas/').data['count'], 1)
        self.assertEqual(self.client.post('/api/solicitudes-adquisicion/', {'titulo': 'IA', 'justificacion': 'Investigación'}).status_code, 201)
        self.assertEqual(self.client.get('/api/solicitudes-adquisicion/').data['count'], 1)
        self.login(self.admin)
        self.assertEqual(self.client.get('/api/reservas/').data['count'], 1)
        self.assertEqual(self.client.get('/api/solicitudes-adquisicion/').data['count'], 1)
        author = self.client.post('/api/autores/', {'nombre': 'Nuevo', 'nacionalidad': 'Perú'})
        self.assertEqual(author.status_code, 201)
        self.assertEqual(self.client.delete(f'/api/autores/{author.data["id"]}/').status_code, 204)
        self.assertEqual(self.client.delete(f'/api/autores/{self.autor.pk}/').status_code, 400)
        self.assertEqual(self.client.get('/api/categorias-biblioteca/').status_code, 200)
        self.assertEqual(self.client.delete(f'/api/categorias-biblioteca/{self.cat.pk}/').status_code, 400)

    def test_token_expiration_and_session_csrf(self):
        response = self.client.post('/api/token/', {'username': 'estudiante', 'password': 'Test-local-123'})
        self.assertEqual(response.status_code, 200)
        token = response.data['token']
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION='Token '+token)
        self.assertEqual(client.get('/api/usuarios/perfil/').status_code, 200)
        Token.objects.filter(key=token).update(created=timezone.now()-timedelta(days=2))
        self.assertEqual(client.get('/api/usuarios/perfil/').status_code, 401)
        response = self.client.post('/api/token/', {'username': 'estudiante', 'password': 'Test-local-123'})
        self.assertNotEqual(token, response.data['token'])
        self.assertEqual(self.client.post('/api/token/', {'username': 'estudiante', 'password': 'incorrecta'}).status_code, 400)
        session = APIClient(enforce_csrf_checks=True)
        session.force_login(self.admin)
        self.assertEqual(session.post('/api/libros/', {}).status_code, 403)
        token, _ = Token.objects.get_or_create(user=self.admin)
        session.credentials(HTTP_AUTHORIZATION='Token '+token.key)
        self.assertEqual(session.post('/api/libros/', {}).status_code, 400)

    def test_cors_and_429(self):
        response = self.client.get('/api/libros/', HTTP_ORIGIN='https://campus.uncp.edu.pe')
        self.assertEqual(response['Access-Control-Allow-Origin'], 'https://campus.uncp.edu.pe')
        self.assertEqual(response['Access-Control-Allow-Credentials'], 'true')
        self.assertNotIn('Access-Control-Allow-Origin', self.client.get('/api/libros/', HTTP_ORIGIN='https://evil.test'))
        cache.clear()
        for _ in range(20):
            self.assertEqual(self.client.get('/api/libros/').status_code, 200)
        response = self.client.get('/api/libros/')
        self.assertEqual(response.status_code, 429)
        self.assertIn('Retry-After', response)

    def test_main_routes_and_admin(self):
        for url in ['/', '/biblioteca/', '/ecommerce/', '/api/', '/api/docs/', '/api/redoc/', '/api/schema/']:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(self.admin)
        for model in [Libro, Autor, Categoria, Perfil, Prestamo, Reserva, SolicitudAdquisicion]:
            self.assertEqual(self.client.get(f'/admin/biblioteca/{model._meta.model_name}/').status_code, 200)
        self.assertEqual(str(self.autor), 'Cormen')
        self.assertEqual(str(self.cat), 'Ingeniería')
        self.assertEqual(str(self.book), 'Algoritmos')
        self.assertEqual(str(self.student.perfil_biblioteca), 'estudiante')
        self.assertIn('estudiante', str(self.loan()))
