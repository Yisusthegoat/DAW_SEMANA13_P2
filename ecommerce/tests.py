from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib import admin
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework.exceptions import ValidationError, PermissionDenied
from .models import (Cliente, Vendedor, Categoria, Producto, ImagenProducto, Cupon, Carrito,
    ItemCarrito, Orden, DetalleOrden, Resena)
from .services import modificar_carrito, checkout, cambiar_estado


class ShopTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.admin = User.objects.create_user('admin', is_staff=True, is_superuser=True)
        cls.customer = User.objects.create_user('cliente')
        cls.other = User.objects.create_user('otro')
        cls.seller_user = User.objects.create_user('vendedor')
        cls.seller2_user = User.objects.create_user('vendedor2')
        cls.seller = Vendedor.objects.create(usuario=cls.seller_user, nombre='Tienda uno')
        cls.seller2 = Vendedor.objects.create(usuario=cls.seller2_user, nombre='Tienda dos')
        cls.cat = Categoria.objects.create(nombre='Laptops', slug='laptops', descripcion='Portátiles')
        cls.product = Producto.objects.create(sku='TM-001', nombre='Dell gaming laptop', descripcion='Laptop gaming',
            marca='Dell', categoria=cls.cat, vendedor=cls.seller, precio=Decimal('1000'), stock=20, descuento=10)
        ImagenProducto.objects.create(producto=cls.product, url='https://example.test/image.jpg')
        Cliente.objects.create(usuario=cls.customer)

    def setUp(self):
        cache.clear()

    def login(self, user=None):
        self.client.force_authenticate(user or self.customer)

    def order(self, user=None, key='test-001', product=None):
        user = user or self.customer
        modificar_carrito(user, product or self.product, 2)
        return checkout(user, direccion_envio='Calle Real 123, Huancayo', metodo_pago='simulado', idempotency_key=key)[0]

    def test_product_nested_calculations_and_filters(self):
        for query in ['', '?categoria=laptops', '?marca=dell', '?precio_min=500&precio_max=2000',
            '?disponible=true', '?search=gaming laptop', '?ordering=-precio', '?ordering=rating_promedio', '?ordering=-fecha_creacion']:
            with self.subTest(query=query):
                response = self.client.get('/api/productos/'+query)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.data['count'], 1)
        data = response.data['results'][0]
        self.assertEqual(data['categoria']['nombre'], 'Laptops')
        self.assertEqual(data['precio_con_descuento'], '900.00')
        self.assertEqual(data['rating_promedio'], '0.00')
        self.assertTrue(data['disponible'])
        self.assertEqual(len(data['imagenes']), 1)
        self.assertIn('/api/vendedores/', data['vendedor'])
        self.assertEqual(data['resenas'], [])
        self.assertEqual(self.client.get('/api/productos/?disponible=false').data['count'], 0)
        self.assertEqual(self.client.get('/api/productos/?precio_min=abc').status_code, 400)

    def test_product_crud_roles(self):
        payload = {'sku': 'NEW', 'nombre': 'Laptop nueva', 'descripcion': 'Prueba', 'marca': 'HP', 'precio': '500.00',
            'stock': 4, 'categoria_id': self.cat.pk, 'imagenes': [{'url': 'https://example.test/new.jpg'}], 'especificaciones': {'RAM': '8GB'}}
        self.assertEqual(self.client.post('/api/productos/', payload).status_code, 401)
        self.login()
        self.assertEqual(self.client.post('/api/productos/', payload).status_code, 403)
        self.login(self.seller_user)
        created = self.client.post('/api/productos/', payload)
        self.assertEqual(created.status_code, 201, created.data)
        url = f'/api/productos/{created.data["id"]}/'
        self.assertEqual(Producto.objects.get(pk=created.data['id']).vendedor, self.seller)
        self.assertEqual(self.client.patch(url, {'imagenes': [], 'nombre': 'Editada'}).status_code, 200)
        self.assertEqual(self.client.put(url, payload).status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.assertEqual(self.client.patch(url, {'vendedor_id': self.seller2.pk}).status_code, 400)
        self.assertEqual(self.client.patch(url, {'especificaciones': []}).status_code, 400)
        self.assertEqual(self.client.patch(url, {'precio': '-1'}).status_code, 400)
        self.assertEqual(self.client.patch(url, {'descuento': '101'}).status_code, 400)
        self.login(self.seller2_user)
        self.assertEqual(self.client.patch(url, {'stock': 8}).status_code, 403)
        self.login(self.admin)
        self.assertEqual(self.client.post('/api/productos/', {**payload, 'sku': 'ADMIN'}).status_code, 400)
        self.assertEqual(self.client.post('/api/productos/', {**payload, 'sku': 'ADMIN', 'vendedor_id': self.seller.pk}).status_code, 201)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_product_pagination(self):
        Producto.objects.bulk_create([Producto(sku=f'P-{i}', nombre=f'Equipo {i}', descripcion='x', marca='HP',
            categoria=self.cat, vendedor=self.seller, precio=100+i, stock=0) for i in range(30)])
        response = self.client.get('/api/productos/')
        self.assertEqual(len(response.data['results']), 24)
        self.assertEqual(len(self.client.get('/api/productos/?page=2').data['results']), 7)
        self.assertEqual(self.client.get('/api/productos/?disponible=false').data['count'], 30)

    def test_cart_actions_and_coupon(self):
        self.assertEqual(self.client.get('/api/carrito/').status_code, 401)
        self.login()
        self.assertEqual(self.client.get('/api/carrito/').data['cantidad_items'], 0)
        response = self.client.post('/api/carrito/agregar/', {'producto': self.product.pk, 'cantidad': 2})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['subtotal'], '1800.00')
        self.assertEqual(response.data['impuestos'], '324.00')
        self.assertEqual(response.data['total'], '2124.00')
        self.assertEqual(self.client.post('/api/carrito/agregar/', {'producto': self.product.pk, 'cantidad': 1}).data['cantidad_items'], 3)
        self.assertEqual(self.client.post('/api/carrito/actualizar/', {'producto': self.product.pk, 'cantidad': 4}).data['cantidad_items'], 4)
        self.assertEqual(self.client.post('/api/carrito/actualizar/', {'producto': self.product.pk, 'cantidad': 21}).status_code, 400)
        self.assertEqual(self.client.post('/api/carrito/agregar/', {'producto': self.product.pk, 'cantidad': 0}).status_code, 400)
        Cupon.objects.create(codigo='PROMO', porcentaje=10, vence=timezone.localdate()+timedelta(days=1))
        result = self.client.post('/api/carrito/cupon/', {'codigo': 'PROMO'})
        self.assertEqual(result.data['total_con_descuento'], '3823.20')
        self.assertEqual(self.client.post('/api/carrito/eliminar/', {'producto': self.product.pk}).data['cantidad_items'], 0)
        self.client.post('/api/carrito/agregar/', {'producto': self.product.pk})
        self.assertEqual(self.client.post('/api/carrito/vaciar/').data['cantidad_items'], 0)
        self.assertIsNone(self.client.get('/api/carrito/').data['cupon'])
        self.login(self.other)
        self.assertEqual(self.client.get('/api/carrito/').data['cantidad_items'], 0)
        self.assertEqual(Carrito.objects.count(), 2)

    def test_expired_coupon_and_atomic_checkout(self):
        expired = Cupon.objects.create(codigo='OLD', porcentaje=10, vence=timezone.localdate()-timedelta(days=1))
        self.login()
        self.assertEqual(self.client.post('/api/carrito/cupon/', {'codigo': 'OLD'}).status_code, 400)
        modificar_carrito(self.customer, self.product, 2)
        cart = Carrito.objects.get(usuario=self.customer)
        cart.cupon = expired
        cart.save()
        with self.assertRaises(ValidationError):
            checkout(self.customer, direccion_envio='x', metodo_pago='simulado', idempotency_key='bad-coupon')
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 20)
        self.assertEqual(Orden.objects.count(), 0)
        self.assertEqual(cart.items.count(), 1)

    def test_checkout_snapshot_idempotency(self):
        self.login()
        self.client.post('/api/carrito/agregar/', {'producto': self.product.pk, 'cantidad': 2})
        payload = {'direccion_envio': 'Calle Real 123', 'metodo_pago': 'simulado', 'idempotency_key': 'api-order-001'}
        result = self.client.post('/api/carrito/checkout/', payload)
        self.assertEqual(result.status_code, 201, result.data)
        self.assertEqual(result.data['total'], '2124.00')
        self.assertEqual(result.data['items'][0]['precio_unitario'], '900.00')
        self.assertEqual(self.client.get('/api/carrito/').data['cantidad_items'], 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 18)
        retry = self.client.post('/api/carrito/checkout/', payload)
        self.assertEqual(retry.status_code, 200)
        self.assertEqual(retry.data['id'], result.data['id'])
        self.assertEqual(Orden.objects.count(), 1)
        self.assertEqual(self.client.post('/api/carrito/checkout/', {**payload, 'direccion_envio': 'Otra'}).status_code, 400)
        self.product.precio = 1500
        self.product.save()
        self.assertEqual(self.client.get(f'/api/ordenes/{result.data["id"]}/').data['items'][0]['precio_unitario'], '900.00')
        self.assertEqual(self.client.post('/api/ordenes/', {**payload, 'idempotency_key': 'empty'}).status_code, 400)
        self.client.post('/api/carrito/agregar/', {'producto': self.product.pk})
        self.assertEqual(self.client.post('/api/ordenes/', {**payload, 'idempotency_key': 'next'}).status_code, 201)
        self.assertEqual(self.client.post('/api/ordenes/', {**payload, 'idempotency_key': 'next'}).status_code, 200)

    def test_coupon_discount_snapshot(self):
        coupon = Cupon.objects.create(codigo='TEN', porcentaje=10, vence=timezone.localdate())
        modificar_carrito(self.customer, self.product, 1)
        Carrito.objects.filter(usuario=self.customer).update(cupon=coupon)
        order, _ = checkout(self.customer, direccion_envio='x', metodo_pago='simulado', idempotency_key='coupon')
        self.assertEqual(order.total, Decimal('955.80'))
        self.assertEqual(order.descuento_cupon, Decimal('10'))

    def test_recheck_stock_rollback(self):
        modificar_carrito(self.customer, self.product, 2)
        second = Producto.objects.create(sku='SECOND', nombre='Otro', descripcion='x', marca='HP',
            categoria=self.cat, vendedor=self.seller, precio=20, stock=2)
        modificar_carrito(self.customer, second, 2)
        second.stock = 1
        second.save()
        with self.assertRaises(ValidationError):
            checkout(self.customer, direccion_envio='x', metodo_pago='simulado', idempotency_key='rollback')
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 20)
        self.assertEqual(Orden.objects.count(), 0)
        self.assertEqual(ItemCarrito.objects.count(), 2)

    def test_order_privacy_transitions_tracking_and_cancel(self):
        order = self.order()
        self.login(self.other)
        self.assertEqual(self.client.get('/api/ordenes/').data['count'], 0)
        self.assertEqual(self.client.get(f'/api/ordenes/{order.pk}/').status_code, 404)
        self.assertEqual(self.client.post(f'/api/ordenes/{order.pk}/cancelar/').status_code, 404)
        self.login()
        self.assertEqual(self.client.get('/api/ordenes/mis-ordenes/?limit=1&offset=0').data['count'], 1)
        self.assertEqual(self.client.patch(f'/api/ordenes/{order.pk}/', {'estado': 'pagada'}).status_code, 404)
        self.login(self.seller_user)
        self.assertEqual(self.client.patch(f'/api/ordenes/{order.pk}/', {'estado': 'entregada'}).status_code, 400)
        self.assertEqual(self.client.patch(f'/api/ordenes/{order.pk}/', {'estado': 'pagada'}).status_code, 200)
        result = self.client.patch(f'/api/ordenes/{order.pk}/', {'estado': 'enviada'})
        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.data['numero_seguimiento'].startswith('TMP-'))
        self.assertEqual(self.client.patch(f'/api/ordenes/{order.pk}/', {'estado': 'entregada'}).status_code, 200)
        self.login()
        self.assertEqual(self.client.post(f'/api/ordenes/{order.pk}/cancelar/').status_code, 400)
        pending = self.order(key='pending')
        self.assertEqual(self.client.post(f'/api/ordenes/{pending.pk}/cancelar/').status_code, 200)
        self.assertEqual(self.client.post(f'/api/ordenes/{pending.pk}/cancelar/').status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 18)
        self.login(self.admin)
        self.assertEqual(self.client.get('/api/ordenes/').data['count'], 2)
        self.assertEqual(self.client.delete(f'/api/productos/{self.product.pk}/').status_code, 400)

    def test_multivendor_permission_service(self):
        second = Producto.objects.create(sku='OTHER', nombre='Otro', descripcion='x', marca='HP',
            categoria=self.cat, vendedor=self.seller2, precio=20, stock=3)
        modificar_carrito(self.customer, second, 1)
        order = self.order()
        with self.assertRaises(PermissionDenied):
            cambiar_estado(order, 'pagada', self.seller_user)
        with self.assertRaises(PermissionDenied):
            cambiar_estado(order, 'cancelada', self.seller_user)
        with self.assertRaises(PermissionDenied):
            cambiar_estado(order, 'pagada', self.other)
        self.login(self.seller_user)
        self.assertEqual(self.client.patch(f'/api/ordenes/{order.pk}/', {'estado': 'pagada'}).status_code, 403)
        self.assertEqual(cambiar_estado(order, 'pagada', self.admin).estado, 'pagada')

    def test_reviews_verified_and_ownership(self):
        self.assertEqual(self.client.post('/api/resenas/', {}).status_code, 401)
        self.login()
        payload = {'producto': self.product.pk, 'calificacion': 5, 'titulo': 'Bien', 'comentario': 'Excelente'}
        self.assertEqual(self.client.post('/api/resenas/', payload).status_code, 403)
        order = self.order()
        self.assertEqual(self.client.post('/api/resenas/', payload).status_code, 403)
        cambiar_estado(order, 'pagada', self.admin)
        self.assertEqual(self.client.post('/api/resenas/', {**payload, 'calificacion': 6}).status_code, 400)
        result = self.client.post('/api/resenas/', payload)
        self.assertEqual(result.status_code, 201, result.data)
        self.assertTrue(result.data['es_compra_verificada'])
        self.assertEqual(self.client.post('/api/resenas/', payload).status_code, 400)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get('/api/resenas/').status_code, 200)
        self.assertEqual(self.client.get('/api/reseñas/').status_code, 200)
        self.assertEqual(self.client.get(f'/api/productos/{self.product.pk}/reseñas/').status_code, 200)
        self.assertEqual(self.client.get(f'/api/productos/{self.product.pk}/resenas/').data['count'], 1)
        data = self.client.get(f'/api/productos/{self.product.pk}/').data
        self.assertEqual(data['rating_promedio'], '5.00')
        self.assertIn('/api/resenas/', data['resenas'][0])
        self.login(self.other)
        self.assertEqual(self.client.delete(f'/api/resenas/{result.data["id"]}/').status_code, 403)
        self.login()
        self.assertEqual(self.client.delete(f'/api/resenas/{result.data["id"]}/').status_code, 204)

    def test_shop_throttles(self):
        for _ in range(60):
            self.assertEqual(self.client.get('/api/productos/').status_code, 200)
        self.assertEqual(self.client.get('/api/productos/').status_code, 429)
        cache.clear()
        self.login()
        for _ in range(10):
            self.assertEqual(self.client.post('/api/carrito/checkout/', {}).status_code, 400)
        self.assertEqual(self.client.post('/api/carrito/checkout/', {}).status_code, 429)
        cache.clear()
        for _ in range(100):
            self.assertEqual(self.client.get('/api/productos/?search=gaming').status_code, 200)
        self.assertEqual(self.client.get('/api/productos/?search=gaming').status_code, 429)
        self.assertEqual(self.client.get('/api/productos/').status_code, 200)

    def test_shop_cors_and_catalogs(self):
        for origin in ['https://tecnomarket.pe', 'https://app.tecnomarket.pe', 'https://admin.tecnomarket.pe']:
            result = self.client.options('/api/productos/', HTTP_ORIGIN=origin, HTTP_ACCESS_CONTROL_REQUEST_METHOD='POST')
            self.assertEqual(result['Access-Control-Allow-Origin'], origin)
        for url in ['/api/vendedores/', f'/api/vendedores/{self.seller.pk}/', '/api/categorias-productos/']:
            self.assertEqual(self.client.get(url).status_code, 200)

    def test_admin_models_and_str(self):
        order = self.order()
        self.client.force_login(self.admin)
        for model in [Cliente, Vendedor, Categoria, Producto, ImagenProducto, Cupon, Carrito, ItemCarrito, Orden, DetalleOrden, Resena]:
            self.assertEqual(self.client.get(f'/admin/ecommerce/{model._meta.model_name}/').status_code, 200)
        self.assertEqual(str(self.seller), 'Tienda uno')
        self.assertEqual(str(self.product), 'Dell gaming laptop')
        self.assertEqual(str(self.cat), 'Laptops')
        self.assertEqual(str(self.customer.cliente), 'cliente')
        self.assertIn('pendiente', str(order))
        self.assertEqual(str(Cupon(codigo='DEMO')), 'DEMO')
        for model in [Orden, DetalleOrden, Carrito, ItemCarrito, Resena]:
            model_admin = admin.site._registry[model]
            request = type('Req', (), {'user': self.admin})()
            self.assertFalse(model_admin.has_add_permission(request))
            self.assertFalse(model_admin.has_delete_permission(request))
