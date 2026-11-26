"""Datos locales deterministas. Reejecutable sin duplicar ni reiniciar inventario."""
import os
import secrets
from pathlib import Path
from datetime import timedelta
from decimal import Decimal

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from faker import Faker
from biblioteca.models import Autor, Categoria as BCategoria, Libro, Perfil, Prestamo, Reserva, SolicitudAdquisicion
from biblioteca.services import crear_prestamo, devolver_prestamo
from ecommerce.models import (Categoria, Cliente, Vendedor, Producto, ImagenProducto, Cupon,
                              Orden, Resena)
from ecommerce.services import modificar_carrito, checkout, cambiar_estado


def local_password():
    if os.environ.get('DEMO_PASSWORD'):
        return os.environ['DEMO_PASSWORD']
    path = Path(__file__).resolve().parent / '.env'
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            if line.startswith('DEMO_PASSWORD='):
                return line.split('=', 1)[1]
    password = secrets.token_urlsafe(18)
    with path.open('a', encoding='utf-8') as file:
        file.write(f'\nDEMO_PASSWORD={password}\n')
    return password


@transaction.atomic
def populate():
    password = local_password()
    fake = Faker('es_ES')
    fake.seed_instance(13)
    today = timezone.localdate()
    User = get_user_model()

    def user(name, admin=False):
        obj, created = User.objects.get_or_create(username=name, defaults={
            'first_name': fake.first_name(), 'last_name': fake.last_name(),
            'email': f'{name}@example.test', 'is_staff': admin, 'is_superuser': admin})
        if created:
            obj.set_password(password)
            obj.save()
        return obj

    admin = user('admin', True)
    librarian = user('bibliotecario')
    Perfil.objects.get_or_create(usuario=librarian, defaults={'tipo': 'bibliotecario'})
    external = user('sistema_externo')
    Perfil.objects.get_or_create(usuario=external, defaults={'tipo': 'externo'})
    members = []
    for i in range(10):
        member = user('docente' if i == 0 else f'estudiante{i:02}')
        Perfil.objects.get_or_create(usuario=member, defaults={'tipo': 'docente' if i == 0 else 'estudiante',
                                                              'telefono': f'9641000{i:02}'})
        members.append(member)
    authors = [Autor.objects.get_or_create(nombre=name, defaults={'nacionalidad': nation,
        'biografia': f'Autor de referencia en {topic}.'})[0] for name, nation, topic in [
        ('Robert C. Martin', 'Estados Unidos', 'ingeniería de software'),
        ('Thomas H. Cormen', 'Estados Unidos', 'algoritmos'), ('Abraham Silberschatz', 'Israel', 'bases de datos'),
        ('Andrew S. Tanenbaum', 'Países Bajos', 'redes y sistemas'), ('César Vallejo', 'Perú', 'literatura')]]
    cats = [BCategoria.objects.get_or_create(slug=slug, defaults={'nombre': name})[0] for slug, name in
            [('ingenieria', 'Ingeniería'), ('ciencias', 'Ciencias'), ('literatura', 'Literatura')]]
    books = []
    topics = ['Algoritmos y estructuras de datos', 'Ingeniería de software', 'Redes de computadoras',
              'Sistemas de bases de datos', 'Literatura peruana']
    for i in range(50):
        book, _ = Libro.objects.get_or_create(isbn=f'978{1000000000+i}', defaults={'titulo': f'{topics[i%5]} · Volumen {i+1}',
            'autor': authors[i % 5], 'editorial': ['Pearson', 'McGraw-Hill', 'UNCP'][i % 3],
            'anio': 2015 + i % 12, 'categoria': cats[i % 3], 'stock': 0 if i >= 45 else 12,
            'estante': f'A-{i//10+1:02}', 'piso': 1 + i % 3})
        books.append(book)
    # Una referencia estable por usuario/libro permite reejecutar sin reabrir préstamos.
    for i in range(30):
        member, book = members[i % 10], books[i]
        if not Prestamo.objects.filter(usuario=member, libro=book).exists():
            loan = crear_prestamo(usuario=member, libro=book, fecha_prestamo=today-timedelta(days=20),
                fecha_devolucion=today+timedelta(days=7) if i % 3 == 0 else today-timedelta(days=3))
            if i % 3 == 2:
                devolver_prestamo(loan)
    Reserva.objects.get_or_create(usuario=members[0], libro=books[48])
    SolicitudAdquisicion.objects.get_or_create(usuario=members[0], titulo='Sistemas distribuidos modernos',
        defaults={'justificacion': 'Bibliografía de investigación para el semestre.'})

    sellers = [Vendedor.objects.get_or_create(usuario=user(f'vendedor{i}'), defaults={'nombre': f'Tecno Andes {i}'})[0]
               for i in range(1, 4)]
    clients = []
    for i in range(20):
        client = user(f'cliente{i+1:02}')
        Cliente.objects.get_or_create(usuario=client, defaults={'telefono': f'9876500{i:02}'})
        clients.append(client)
    categories = [Categoria.objects.get_or_create(slug=slug, defaults={'nombre': name,
        'descripcion': f'{name} para estudio, trabajo y entretenimiento.', 'imagen': 'https://placehold.co/480x320?text='+slug})[0]
        for slug, name in [('laptops', 'Laptops'), ('smartphones', 'Smartphones'), ('componentes', 'Componentes'), ('accesorios', 'Accesorios')]]
    brands = ['Dell', 'Lenovo', 'Samsung', 'HP', 'Asus']
    products = []
    for i in range(100):
        product, _ = Producto.objects.get_or_create(sku=f'TM-{i+1:04}', defaults={
            'nombre': f'{brands[i%5]} {categories[i%4].nombre} {i+1:03}',
            'descripcion': f'Equipo tecnológico para gaming y trabajo. Modelo {i+1}. Garantía local de demostración.',
            'marca': brands[i%5], 'categoria': categories[i%4], 'vendedor': sellers[i%3],
            'precio': Decimal(100 + i*45), 'stock': 80, 'descuento': Decimal(10 if i%5 == 0 else 0),
            'especificaciones': {'RAM': '16 GB', 'conexion': 'USB-C', 'garantia': '12 meses'}})
        for n in range(2):
            ImagenProducto.objects.get_or_create(producto=product, url=f'https://placehold.co/640x480?text=TM-{i+1}-{n}',
                                                  defaults={'descripcion': f'Vista {n+1}'})
        products.append(product)
    Cupon.objects.get_or_create(codigo='BIENVENIDO10', defaults={'porcentaje': 10, 'vence': today+timedelta(days=90)})
    for i in range(55):
        client = clients[i % 20]
        key = f'seed-order-{i+1:03}'
        if Orden.objects.filter(usuario=client, idempotency_key=key).exists():
            continue
        for product in products[(i*2)%100:(i*2)%100+2]:
            modificar_carrito(client, product, 1)
        order, _ = checkout(client, direccion_envio=f'Av. Real {100+i}, Huancayo, Junín',
            metodo_pago='simulado', idempotency_key=key)
        if i < 50:
            order = cambiar_estado(order, 'pagada', admin)
            if i % 3 != 0:
                order = cambiar_estado(order, 'enviada', admin)
            if i % 3 == 2:
                order = cambiar_estado(order, 'entregada', admin)
            for item in order.items.all():
                Resena.objects.get_or_create(usuario=client, producto=item.producto, defaults={
                    'calificacion': 3 + i%3, 'titulo': 'Compra recibida según lo esperado',
                    'comentario': 'Producto adecuado para mis actividades de estudio y trabajo.'})
        elif i >= 53:
            cambiar_estado(order, 'cancelada', client)
    # Agotados que ya tienen compras históricas; no afectan el stock al reejecutar.
    if not Producto.objects.filter(stock=0).exists():
        Producto.objects.filter(pk__in=[p.pk for p in products[-5:]]).update(stock=0)
    counts = {'libros': Libro.objects.count(), 'usuarios_biblioteca': Perfil.objects.count(),
              'prestamos': Prestamo.objects.count(), 'productos': Producto.objects.count(),
              'clientes': Cliente.objects.count(), 'ordenes': Orden.objects.count(), 'resenas': Resena.objects.count()}
    minimum = dict(libros=50, usuarios_biblioteca=10, prestamos=30, productos=100, clientes=20, ordenes=50, resenas=100)
    assert all(counts[key] >= value for key, value in minimum.items()), counts
    assert all(r.es_compra_verificada for r in Resena.objects.all())
    print(counts)
    print('Credenciales locales: DEMO_PASSWORD del proceso o archivo .env (ignorado por Git).')
    return counts


if __name__ == '__main__':
    populate()
