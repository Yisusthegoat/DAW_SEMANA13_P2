"""Genera una colección Postman 2.1 sin tokens, contraseñas ni ejecución de tests."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
groups = {}


def add(group, name, method, path, body=None, expected=200, public=False, headers=None):
    request = {'method': method, 'header': headers or [], 'url': '{{base_url}}'+path,
               'description': f'Resultado esperado: HTTP {expected}. Sustituir IDs y datos locales antes de ejecutar.'}
    if public:
        request['auth'] = {'type': 'noauth'}
    if body is not None:
        request['header'].append({'key': 'Content-Type', 'value': 'application/json'})
        request['body'] = {'mode': 'raw', 'raw': json.dumps(body, ensure_ascii=False, indent=2),
                           'options': {'raw': {'language': 'json'}}}
    groups.setdefault(group, []).append({'name': name, 'request': request, 'response': []})


add('Autenticación', 'Obtener token (copiar a variable token)', 'POST', '/api/token/',
    {'username': '{{username}}', 'password': '{{password}}'}, public=True)
add('Autenticación', 'Índice de la API', 'GET', '/api/', public=True)
add('Autenticación', 'Esquema OpenAPI', 'GET', '/api/schema/', public=True)
add('Libros', 'Listar catálogo público', 'GET', '/api/libros/', public=True)
add('Libros', 'Detalle con autor y HATEOAS', 'GET', '/api/libros/{{libro_id}}/', public=True)
book = {'isbn': '9780001234567', 'titulo': 'Diseño de APIs REST', 'autor_id': 1, 'editorial': 'UNCP',
        'anio': 2026, 'categoria_id': 1, 'stock': 8, 'estante': 'D-01', 'piso': 2}
add('Libros', 'Crear (admin/bibliotecario, ISBN nuevo)', 'POST', '/api/libros/', book, 201)
add('Libros', 'Actualizar parcialmente', 'PATCH', '/api/libros/{{libro_id}}/', {'titulo': 'Diseño avanzado de APIs'})
add('Libros', 'Actualizar completo', 'PUT', '/api/libros/{{libro_id}}/', book)
add('Libros', 'Eliminar libro sin historial (admin)', 'DELETE', '/api/libros/{{libro_id}}/', expected=204)
add('Biblioteca', 'Autores', 'GET', '/api/autores/', public=True)
add('Biblioteca', 'Categorías', 'GET', '/api/categorias-biblioteca/', public=True)
add('Biblioteca', 'Reservas propias (docente)', 'GET', '/api/reservas/')
add('Biblioteca', 'Reservar (docente)', 'POST', '/api/reservas/', {'libro': '{{libro_id}}'}, 201)
add('Biblioteca', 'Solicitudes propias', 'GET', '/api/solicitudes-adquisicion/')
add('Biblioteca', 'Solicitar adquisición (docente)', 'POST', '/api/solicitudes-adquisicion/',
    {'titulo': 'Sistemas distribuidos', 'justificacion': 'Bibliografía de investigación'}, 201)
add('Préstamos', 'Listar historial permitido', 'GET', '/api/prestamos/')
add('Préstamos', 'Detalle propio o admin', 'GET', '/api/prestamos/{{prestamo_id}}/')
add('Préstamos', 'Registrar (bibliotecario)', 'POST', '/api/prestamos/',
    {'usuario': '{{usuario_id}}', 'libro': '{{libro_id}}', 'fecha_devolucion': '2026-12-20'}, 201)
add('Préstamos', 'Devolver una vez (bibliotecario)', 'POST', '/api/prestamos/{{prestamo_id}}/devolver/')
add('Préstamos', 'Vencidos y multas', 'GET', '/api/prestamos/vencidos/')
add('Usuarios', 'Listar (admin)', 'GET', '/api/usuarios/')
add('Usuarios', 'Detalle propio o admin', 'GET', '/api/usuarios/{{usuario_id}}/')
add('Usuarios', 'Mi perfil', 'GET', '/api/usuarios/perfil/')
add('Productos', 'Catálogo público', 'GET', '/api/productos/', public=True)
add('Productos', 'Detalle con imágenes', 'GET', '/api/productos/{{producto_id}}/', public=True)
product = {'sku': 'POSTMAN-NUEVO-001', 'nombre': 'Laptop de demostración', 'descripcion': 'Equipo de estudio',
    'marca': 'Dell', 'categoria_id': 1, 'precio': '2500.00', 'stock': 10, 'descuento': '10.00',
    'especificaciones': {'RAM': '16 GB'}, 'imagenes': [{'url': 'https://placehold.co/640x480?text=Laptop'}]}
add('Productos', 'Crear (vendedor; SKU nuevo)', 'POST', '/api/productos/', product, 201)
add('Productos', 'Actualizar producto propio', 'PATCH', '/api/productos/{{producto_id}}/', {'stock': 12})
add('Productos', 'Actualizar completo propio', 'PUT', '/api/productos/{{producto_id}}/', product)
add('Productos', 'Eliminar sin historial (admin)', 'DELETE', '/api/productos/{{producto_id}}/', expected=204)
add('Productos', 'Categorías', 'GET', '/api/categorias-productos/', public=True)
add('Productos', 'Vendedores', 'GET', '/api/vendedores/', public=True)
add('Carrito', 'Mi carrito', 'GET', '/api/carrito/')
for action, body in [('agregar', {'producto': '{{producto_id}}', 'cantidad': 2}),
    ('actualizar', {'producto': '{{producto_id}}', 'cantidad': 1}), ('eliminar', {'producto': '{{producto_id}}'}),
    ('cupon', {'codigo': 'BIENVENIDO10'}), ('vaciar', None)]:
    add('Carrito', action.title(), 'POST', f'/api/carrito/{action}/', body)
purchase = {'direccion_envio': 'Av. Real 123, Huancayo', 'metodo_pago': 'simulado', 'idempotency_key': '{{idempotency_key}}'}
add('Carrito', 'Checkout (clave nueva por compra)', 'POST', '/api/carrito/checkout/', purchase, 201)
add('Carrito', 'Reintento checkout (misma orden)', 'POST', '/api/carrito/checkout/', purchase, 200)
add('Órdenes', 'Crear desde carrito', 'POST', '/api/ordenes/', purchase, 201)
add('Órdenes', 'Mis órdenes', 'GET', '/api/ordenes/mis-ordenes/')
add('Órdenes', 'Lista permitida', 'GET', '/api/ordenes/')
add('Órdenes', 'Detalle histórico', 'GET', '/api/ordenes/{{orden_id}}/')
for state in ['pagada', 'enviada', 'entregada']:
    add('Órdenes', f'Cambiar a {state} (admin/vendedor)', 'PATCH', '/api/ordenes/{{orden_id}}/', {'estado': state})
add('Órdenes', 'Cancelar pendiente propia', 'POST', '/api/ordenes/{{orden_id}}/cancelar/')
add('Reseñas', 'Lista pública ASCII', 'GET', '/api/resenas/', public=True)
add('Reseñas', 'Alias UTF-8', 'GET', '/api/reseñas/', public=True)
add('Reseñas', 'Por producto', 'GET', '/api/productos/{{producto_id}}/resenas/', public=True)
add('Reseñas', 'Crear compra verificada', 'POST', '/api/resenas/', {'producto': '{{producto_id}}',
    'calificacion': 5, 'titulo': 'Buena compra', 'comentario': 'Equipo útil para estudiar.'}, 201)
add('Reseñas', 'Eliminar propia o admin', 'DELETE', '/api/resenas/{{resena_id}}/', expected=204)
add('Permisos', '401: carrito sin token', 'GET', '/api/carrito/', expected=401, public=True)
add('Permisos', '403: listar usuarios con token estudiante', 'GET', '/api/usuarios/', expected=403)
add('Permisos', '404: recurso inexistente', 'GET', '/api/libros/999999999/', expected=404, public=True)
add('Permisos', '400: cantidad inválida', 'POST', '/api/carrito/agregar/', {'producto': '{{producto_id}}', 'cantidad': 0}, 400)
add('Throttling', 'Biblioteca: repetir 21 veces en un minuto para 429', 'GET', '/api/libros/', public=True)
add('Throttling', 'Productos: repetir hasta límite 60 por hora', 'GET', '/api/productos/', public=True)
for name, path in [
    ('Biblioteca por categoría, año y stock', '/api/libros/?categoria=ingenieria&anio__gte=2020&disponible=true'),
    ('Biblioteca búsqueda y orden', '/api/libros/?search=algoritmos&ordering=-anio'),
    ('Biblioteca página 2', '/api/libros/?page=2'),
    ('Productos por precio y marca', '/api/productos/?marca=dell&precio_min=500&precio_max=2000'),
    ('Productos búsqueda', '/api/productos/?search=gaming&ordering=-precio'),
    ('Productos página 2', '/api/productos/?page=2'),
    ('Productos agotados', '/api/productos/?disponible=false')]:
    add('Filtrado y paginación', name, 'GET', path, public=True)
add('Filtrado y paginación', 'Préstamos limit/offset', 'GET', '/api/prestamos/?limit=20&offset=0')
add('Filtrado y paginación', 'Órdenes limit/offset', 'GET', '/api/ordenes/?limit=50&offset=0')
for name, resource, origin in [('Campus', 'libros', 'https://campus.uncp.edu.pe'),
    ('TecnoMarket', 'productos', 'https://tecnomarket.pe')]:
    add('CORS', name+' (ver Headers de respuesta)', 'GET', f'/api/{resource}/', public=True,
        headers=[{'key': 'Origin', 'value': origin}])

variables = {'base_url': 'http://127.0.0.1:8000', 'token': '', 'username': '', 'password': '',
             'libro_id': '1', 'producto_id': '1', 'usuario_id': '', 'prestamo_id': '', 'orden_id': '',
             'resena_id': '', 'idempotency_key': 'postman-compra-001'}
collection = {'info': {'name': 'UNCP · Semana 13 · Biblioteca y TecnoMarket',
    'schema': 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json',
    'description': 'Colección manual. No contiene secretos ni scripts de tests. Elegir rol, obtener token y pegarlo en la variable token. No ejecutar toda la colección en lote: contiene operaciones que modifican datos y requieren roles distintos.'},
    'auth': {'type': 'apikey', 'apikey': [{'key': 'key', 'value': 'Authorization', 'type': 'string'},
        {'key': 'value', 'value': 'Token {{token}}', 'type': 'string'}, {'key': 'in', 'value': 'header', 'type': 'string'}]},
    'variable': [{'key': k, 'value': v} for k, v in variables.items()],
    'item': [{'name': name, 'item': items} for name, items in groups.items()]}
(ROOT/'Semana13.postman_collection.json').write_text(json.dumps(collection, ensure_ascii=False, indent=2), encoding='utf-8')
environment = {'name': 'Semana 13 · Local', '_postman_variable_scope': 'environment',
               'values': [{'key': k, 'value': v, 'type': 'secret' if k in ['password', 'token'] else 'default',
                           'enabled': True} for k, v in variables.items()]}
(ROOT/'Local.postman_environment.json').write_text(json.dumps(environment, ensure_ascii=False, indent=2), encoding='utf-8')
print('Colección y entorno Postman escritos sin credenciales ni tests.')
