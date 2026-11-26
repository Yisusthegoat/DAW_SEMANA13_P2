# UNCP · Práctica Grupal Semana 13

Desarrollo de Aplicaciones Web (IS093A). Proyecto nuevo e independiente con dos APIs: **Biblioteca Universitaria** y **TecnoMarket Perú**. Implementado con Python 3.12, Django 5.2, Django REST Framework y SQLite.

El proyecto incluye catálogos públicos, permisos por rol, préstamos con control de inventario, carrito, checkout transaccional, órdenes con precios históricos, reseñas verificadas, documentación OpenAPI, Django Admin y paneles con indicadores reales.

## Abrir ahora

El entorno `venv`, las migraciones y la base de datos local ya fueron creados. Desde la terminal PowerShell de este workspace:

```powershell
.\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

También puedes ejecutar ` .\iniciar.ps1`. Abre:

- Principal: http://127.0.0.1:8000/
- Biblioteca: http://127.0.0.1:8000/biblioteca/
- TecnoMarket: http://127.0.0.1:8000/ecommerce/
- Browsable API: http://127.0.0.1:8000/api/
- Swagger: http://127.0.0.1:8000/api/docs/
- ReDoc: http://127.0.0.1:8000/api/redoc/
- Esquema: http://127.0.0.1:8000/api/schema/
- Administración: http://127.0.0.1:8000/admin/
- Inicio de sesión DRF: http://127.0.0.1:8000/api-auth/login/

## Instalación en Windows y PowerShell

Para una instalación nueva con Python 3.12 en PATH:

```powershell
git clone https://github.com/Yisusthegoat/DAW_SEMANA13_P2.git
cd DAW_SEMANA13_P2
python --version
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python populate_data.py
python manage.py runserver
```

Si PowerShell bloquea la activación, usa directamente `.\venv\Scripts\python.exe` delante de los comandos. No es necesario cambiar permanentemente la política de ejecución. `instalar.ps1` automatiza instalación, migraciones y población; no ejecuta pruebas.

Las migraciones están versionadas en cada aplicación. Solo al cambiar modelos: `python manage.py makemigrations`. Para un administrador propio: `python manage.py createsuperuser`.

## Credenciales de demostración

Usuarios disponibles:

- `admin`: administrador y superusuario de Django Admin.
- `bibliotecario`: crea préstamos, devuelve libros y mantiene el catálogo.
- `docente`: consulta su historial, reserva libros y solicita adquisiciones.
- `estudiante01` a `estudiante09`: catálogo y su propio historial.
- `sistema_externo`: catálogo de biblioteca de solo lectura.
- `vendedor1`, `vendedor2`, `vendedor3`: gestionan sus productos.
- `cliente01` a `cliente20`: carrito, compras y reseñas de compras verificadas.

La contraseña local se genera aleatoriamente al poblar y se conserva en **`.env`**, excluido de Git. Ábrelo en VS Code para ver `DEMO_PASSWORD`. No publiques ese archivo ni captures la contraseña. Puedes definir una contraseña antes de la primera población:

```powershell
$env:DEMO_PASSWORD = 'elige-una-clave-local'
.\venv\Scripts\python.exe populate_data.py
```

Reejecutar el generador conserva las contraseñas existentes, las órdenes y el inventario. Para cambiar una contraseña existente usa `python manage.py changepassword nombre_usuario`. La configuración lee variables del proceso; `.env` solo guarda la contraseña del generador y no se importa automáticamente a settings.

## Datos incluidos

La población ejecutada generó 50 libros, 12 perfiles de biblioteca, 30 préstamos, 100 productos, 20 clientes, 3 vendedores, 55 órdenes y 100 reseñas. Incluye préstamos activos, devueltos y vencidos; productos agotados; descuentos; cupón `BIENVENIDO10`; imágenes por URL y órdenes en cinco estados. Las 100 reseñas corresponden a compras pagadas, enviadas o entregadas.

```powershell
.\venv\Scripts\python.exe populate_data.py
```

El comando es idempotente: utiliza ISBN, SKU, nombres de usuario y claves estables por orden. Se ejecutó dos veces conservando las mismas cantidades. Las fechas iniciales son relativas al día de generación: con el paso de los días algunos préstamos vencerán y los cupones expirarán.

## Arquitectura

```mermaid
flowchart LR
    Cliente[Swagger / Postman / Browsable API] --> URL[config.urls]
    URL --> Auth[Token con expiración / Sesión con CSRF]
    Auth --> Permisos[Permisos y throttling por caso]
    Permisos --> B[biblioteca: ViewSets y serializers]
    Permisos --> E[ecommerce: ViewSets y serializers]
    B --> BS[Servicios de préstamos]
    E --> ES[Servicios de carrito y órdenes]
    BS --> DB[(SQLite)]
    ES --> DB
    Admin[Django Admin: acciones seguras] --> BS
    Admin --> ES
    Panel[Paneles Django: indicadores] --> DB
```

```text
config/           Configuración, autenticación, auditoría, esquema y rutas
biblioteca/       Modelos, servicios, serializers, permisos, filtros, paginación y throttling
ecommerce/        Modelos, servicios, serializers, permisos, filtros, paginación y throttling
templates/        Página principal y paneles por caso
static/           Estilos responsive propios
docs/             Informe base, guía de evidencias, diagramas y esquema OpenAPI
postman/          Colección y entorno local sin credenciales
evidencias/       Destino para las capturas del informe
populate_data.py  Generador idempotente
manage.py         Entrada de Django
```

Los modelos de usuario de Django se comparten; los perfiles de biblioteca, clientes y vendedores son entidades independientes. Los diagramas de entidades, estados y roles se encuentran en [docs/DIAGRAMAS.md](docs/DIAGRAMAS.md).

## Endpoints de Biblioteca

- `/api/libros/`: GET público, POST administrador/bibliotecario.
- `/api/libros/{id}/`: GET público; PUT/PATCH administrador/bibliotecario; DELETE administrador.
- `/api/autores/` y `/api/categorias-biblioteca/`: CRUD con las mismas reglas del catálogo.
- `/api/prestamos/`: GET propios o todos para administrador; POST personal de biblioteca.
- `/api/prestamos/{id}/`: GET propietario o administrador.
- `/api/prestamos/{id}/devolver/`: POST bibliotecario/administrador.
- `/api/prestamos/vencidos/`: GET con el mismo aislamiento de historial.
- `/api/usuarios/`: GET solo administrador.
- `/api/usuarios/{id}/`: GET propio o administrador. El ID corresponde al usuario de Django.
- `/api/usuarios/perfil/`: GET del usuario autenticado.
- `/api/reservas/`: GET propias y POST para docentes/investigadores; administrador ve todas.
- `/api/solicitudes-adquisicion/`: GET propias y POST para docentes/investigadores.

Las reservas registran interés y no descuentan stock ni crean préstamos automáticamente. Las adquisiciones registran solicitudes; no compran material. Se ofrece un serializador público reducido (`PublicPerfilSerializer`), pero el directorio de usuarios y los detalles personales permanecen privados según los requisitos de acceso.

Ejemplo POST de préstamo con token de bibliotecario (sustituye IDs por los del administrador):

```json
{"usuario": 5, "libro": 1, "fecha_devolucion": "2026-12-20"}
```

La respuesta 201 incluye `estado`, `dias_restantes` y `multa`. El inventario baja una unidad. `devolver/` repone una unidad y rechaza repetir la devolución. El límite de cinco incluye préstamos vencidos sin devolver. La multa se fija al devolver y deja de crecer después de la devolución.

## Endpoints de TecnoMarket

- `/api/productos/`: GET público; POST administrador/vendedor.
- `/api/productos/{id}/`: GET público; PUT/PATCH vendedor propietario o administrador; DELETE administrador.
- `/api/productos/{id}/resenas/`: GET de reseñas del producto.
- `/api/categorias-productos/` y `/api/vendedores/`: GET de lista y detalle públicos.
- `/api/carrito/`: GET del carrito propio autenticado.
- `/api/carrito/agregar/`: POST `{ "producto": 1, "cantidad": 2 }` suma unidades.
- `/api/carrito/actualizar/`: POST con el mismo cuerpo reemplaza la cantidad.
- `/api/carrito/eliminar/`: POST `{ "producto": 1 }` quita el producto.
- `/api/carrito/vaciar/`: POST sin cuerpo vacía items y cupón.
- `/api/carrito/cupon/`: POST `{ "codigo": "BIENVENIDO10" }`.
- `/api/carrito/checkout/`: POST convierte el carrito en orden.
- `/api/ordenes/`: GET propias o todas para administrador; POST desde carrito.
- `/api/ordenes/{id}/`: GET propietario/administrador y PATCH estado para administrador/vendedor autorizado.
- `/api/ordenes/{id}/cancelar/`: POST propietario/administrador, solo pendiente.
- `/api/ordenes/mis-ordenes/`: GET propias.
- `/api/resenas/`: GET público y POST comprador verificado.
- `/api/resenas/{id}/`: GET público; DELETE propietario o administrador.

Las rutas `/api/reseñas/`, `/api/reseñas/{id}/` y `/api/productos/{id}/reseñas/` son alias UTF-8 compatibles. Para herramientas y SDK se recomienda usar las rutas ASCII.

Ejemplo checkout:

```json
{"direccion_envio": "Av. Real 123, Huancayo", "metodo_pago": "simulado", "idempotency_key": "compra-unica-001"}
```

Primera solicitud: 201. Reintento con la misma clave y mismos datos: 200 con la misma orden. Reutilizar la clave para otra dirección/método: 400. Usa una clave nueva para cada compra nueva. Se revalida stock, se guarda SKU/nombre/precio/vendedor históricos, se descuenta inventario y se vacía el carrito dentro de una transacción.

Precios de catálogo sin IGV. Se aplica primero el descuento del producto, después el cupón y finalmente IGV del 18 %, redondeando a dos decimales. La orden conserva el descuento del cupón y los impuestos históricos.

Flujo: `pendiente → pagada → enviada → entregada`. Solo se cancela desde pendiente, reponiendo inventario una vez. El seguimiento es un identificador local generado al enviar, no una integración con un courier. Los plazos son tres a cinco días calendario. Un vendedor puede cambiar estados de órdenes cuyos **todos** los items le pertenecen; las órdenes con varios vendedores requieren administrador. El vendedor recibe el detalle mediante PATCH autorizado, pero no puede listar historiales privados de clientes.

**No hay cobros reales, webhooks ni conexión a pasarelas o servicios de logística.** El método `transferencia` es solo una etiqueta de demostración. Marcar una orden pagada requiere administrador o vendedor autorizado.

## Autenticación y permisos

`POST /api/token/` recibe `username` y `password` y devuelve `token` y `expires_at`. En Swagger, pulsa **Authorize** y escribe `Token ` seguido del valor. No incluyas las comillas.

```powershell
$credenciales = @{ username = 'cliente01'; password = 'TU_CLAVE_LOCAL' } | ConvertTo-Json
$sesion = Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/api/token/' -ContentType 'application/json' -Body $credenciales
$headers = @{ Authorization = "Token $($sesion.token)" }
Invoke-RestMethod 'http://127.0.0.1:8000/api/carrito/' -Headers $headers
```

Tokens DRF con expiración verificable de 24 horas (`TOKEN_TTL_SECONDS`). Un token vencido produce 401; al autenticar nuevamente se emite otro. Las sesiones del Admin y Browsable API conservan CSRF. Los clientes con token no requieren CSRF. No hay exención global. Evita usar un token de administrador cuando estés mostrando permisos de otro rol. JWT es opcional y no se implementó.

Los recursos privados ajenos responden 404 para evitar revelar su existencia. Una operación conocida sin permiso produce 403. `is_staff` identifica al administrador de plataforma; no lo asignes a bibliotecarios o vendedores para darles acceso a la API. El permiso del bibliotecario se obtiene de su perfil.

## Filtrado y paginación

```text
/api/libros/?categoria=ingenieria&anio__gte=2020&disponible=true
/api/libros/?search=algoritmos&ordering=-anio&page=2
/api/libros/?año__gte=2020&ordering=título
/api/productos/?categoria=laptops&marca=dell&precio_min=500&precio_max=2000
/api/productos/?search=gaming%20laptop&ordering=-precio&page=2
/api/productos/?ordering=rating_promedio
/api/prestamos/?limit=20&offset=0
/api/ordenes/?limit=50&offset=0
```

Libros: 20 por página; productos: 24. Préstamos: LimitOffset de 20; órdenes: LimitOffset de 50, máximo 100. La búsqueda de DRF usa coincidencias parciales de palabras sobre título/autor o nombre/descripción. No se afirma búsqueda lingüística indexada de PostgreSQL en SQLite.

## Seguridad y límites

Biblioteca: 100/h anónimos, 1000/h autenticados y ráfaga de 20/min. TecnoMarket: 60/h anónimos, 2000/h autenticados, 10/h checkout y 100/h búsquedas. Los scopes son distintos. Las respuestas 429 incluyen `Retry-After`. La caché local se reinicia al reiniciar el servidor; en producción se requiere Redis compartido.

CORS permite exactamente los cinco orígenes de la guía y credenciales. El middleware registra método, ruta, usuario, estado y duración sin cuerpos, contraseñas, tokens ni query strings. Registra también los bloqueos 429. CORS limita navegadores; no reemplaza autenticación.

## Django Admin

Entra como `admin`. Los modelos se agrupan por aplicación y ofrecen columnas, filtros y búsqueda. Productos incluyen imágenes inline. Las órdenes incluyen los precios históricos inline. Préstamos, reservas, solicitudes, carritos, detalles y reseñas se consultan sin edición cruda que pueda saltarse reglas de negocio.

Acciones seguras: devolución de préstamos y cambio secuencial de estados/cancelación de órdenes. Los registros con historial se protegen contra borrado. Para crear préstamos, compras y reseñas usa Swagger o Browsable API. El catálogo y los cupones sí se mantienen desde Admin.

## Documentación y entrega

- [Guía de capturas](docs/GUIA_EVIDENCIAS.md): recorrido paso a paso para presentar.
- [Informe técnico base](docs/INFORME_TECNICO.md): completar nombres, códigos, capturas y reflexiones reales.
- [Diagramas Mermaid](docs/DIAGRAMAS.md): arquitectura, entidades, préstamos, checkout y roles.
- [Matriz de cumplimiento](docs/MATRIZ_CUMPLIMIENTO.md): implementación y pendientes reales.
- [Producción y decisiones](docs/PRODUCCION.md): HTTPS, caché, concurrencia y límites de SQLite.
- [Colección Postman](postman/Semana13.postman_collection.json) y entorno local en la misma carpeta. Importa ambos, selecciona el entorno y completa las credenciales localmente.

El esquema está disponible en `/api/schema/` y `docs/openapi.yaml`. Los ejemplos generados automáticamente describen estructuras; sustituye IDs y valores antes de ejecutar. Los ejemplos explícitos de libro, producto y checkout están listos para adaptar.

## Pruebas existentes (ejecución opcional)

Por la última indicación del usuario, no se siguen ejecutando pruebas. Antes de esa indicación se ejecutaron 26 pruebas, todas exitosas, y coverage informó 98 % sobre `biblioteca,ecommerce` (excluye migraciones, pruebas y apps.py). Ese resultado corresponde a aquella ejecución; no certifica los cambios posteriores de documentación/esquema. Los archivos de pruebas se conservan para uso posterior:

```powershell
python manage.py test
python -m coverage run manage.py test
python -m coverage report
```

No hay medición de carga de producción, SLA, 50 000 concurrentes ni certificación de los objetivos de latencia de la guía.

## Git y colaboración (sin push realizado)

El repositorio ya apunta al origin solicitado. Aún no hay commits iniciales; las ramas con historia requieren el primer commit. Después de revisar los archivos:

```powershell
git add .
git commit -m "Implementa biblioteca y ecommerce de Semana 13"
git branch dev/integrante-1
git branch dev/integrante-2
# Solo después de tu revisión:
git push -u origin main
git push origin dev/integrante-1 dev/integrante-2
```

Cada integrante debe hacer su contribución real en su rama, crear un Pull Request contra main y solicitar revisión del compañero. El compañero revisa permisos, reglas de negocio y documentación, aprueba si corresponde y se hace merge sin conflictos. No se simulan autorías, contribuciones ni aprobaciones. Si el remoto ya tiene commits, primero integrar su historia conscientemente; no usar push forzado.

Para CI futuro, ejecutar migraciones, checks, pruebas y validación del esquema en una base temporal con Python 3.12. No se activó publicación ni despliegue automático.

## Referencias técnicas

Implementación basada en las APIs oficiales de [DRF: filtrado](https://www.django-rest-framework.org/api-guide/filtering/), [Django 5.2](https://docs.djangoproject.com/en/5.2/) y [drf-spectacular](https://drf-spectacular.readthedocs.io/en/stable/). El PDF académico define los requisitos; las decisiones y los pendientes del proyecto están documentados aquí.
