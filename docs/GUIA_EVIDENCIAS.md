# Guía de presentación y capturas

## Preparación rápida

1. Abre el workspace en VS Code y una terminal PowerShell.
2. Ejecuta `.\venv\Scripts\python.exe manage.py runserver`.
3. Abre http://127.0.0.1:8000/ y captura la página principal: universidad, ambos casos e indicadores.
4. Abre `.env` **sin capturarlo** y utiliza su `DEMO_PASSWORD`. Todos los usuarios de demostración recién generados comparten esa clave local.
5. Guarda capturas en `evidencias/01_configuracion`, `evidencias/02_biblioteca`, `evidencias/03_ecommerce` y `evidencias/04_documentacion`. Puedes crear esas subcarpetas al guardar.

No muestres contraseñas, tokens completos ni datos personales reales. El contenido del generador usa datos ficticios.

## 1. Configuración inicial

En VS Code abre `config/settings.py` y `config/base.py`. Captura `INSTALLED_APPS`, SQLite, las dos aplicaciones, DRF, spectacular, corsheaders, autenticación y paginación. El archivo settings importa base para mantener una entrada sencilla.

Captura también el explorador con `config`, `biblioteca`, `ecommerce`, `templates`, `static`, `postman`, `docs`, `populate_data.py` y `requirements.txt`.

## 2. Serializadores

Abre `biblioteca/serializers.py`: muestra `LibroSerializer` con `url`, autor anidado y disponibilidad. Muestra `PrestamoSerializer` con multa y días restantes. En `ecommerce/serializers.py`, captura categoría anidada, imágenes, hipervínculos, precio con descuento y `OrdenSerializer` con detalles históricos.

## 3. ViewSets y routers

Captura `biblioteca/urls.py`, `ecommerce/urls.py`, `config/urls.py`. Luego muestra las acciones `devolver`, `checkout`, `cancelar` y `mis_ordenes` en sus respectivas vistas. Explica que los servicios aplican transacciones y validaciones compartidas.

## 4. Swagger y ReDoc

Abre `/api/docs/`. Captura el título y los grupos Biblioteca y E-commerce. Abre GET `/api/libros/`, pulsa **Try it out → Execute** y captura URL, código 200 y respuesta. Abre `/api/redoc/` y captura la estructura de un producto y los recursos disponibles.

## 5. Autenticación con tokens

En Swagger abre POST `/api/token/`. Introduce:

```json
{"username":"bibliotecario","password":"TU_CLAVE_LOCAL"}
```

Ejecuta y captura el código 200 y `expires_at`, ocultando el token. Copia el token y pulsa **Authorize**: introduce `Token VALOR_DEL_TOKEN`. Cada vez que cambies de rol, reemplaza la autorización; una sesión web de admin no debe confundirse con el token del usuario de la captura.

En Browsable API puedes usar `/api-auth/login/`. Para operaciones POST con sesión, usa el formulario de DRF que incluye CSRF. Los clientes de Postman usan token.

## 6. Biblioteca: catálogo, filtros y paginación

Abre estas direcciones en el navegador (consulta pública):

```text
http://127.0.0.1:8000/api/libros/
http://127.0.0.1:8000/api/libros/?page=2
http://127.0.0.1:8000/api/libros/?categoria=ingenieria&anio__gte=2020&disponible=true
http://127.0.0.1:8000/api/libros/?search=algoritmos&ordering=-anio
```

Captura `count`, `next`, `previous`, los 20 registros de la página y el autor anidado. En el detalle del libro muestra `url`, `stock`, `disponible`, categoría, piso y estante.

## 7. Biblioteca: préstamo y devolución

1. En `/admin/`, como `admin`, abre Usuarios de autenticación y busca `estudiante01`. Anota su ID. Abre Libros y elige uno con stock; anota su ID y stock.
2. En Swagger autoriza con token de `bibliotecario`.
3. POST `/api/prestamos/` con `usuario`, `libro` y una `fecha_devolucion` futura. Ejemplo: `{"usuario":5,"libro":1,"fecha_devolucion":"2026-12-20"}`. **Ajusta IDs y fecha si corresponde**.
4. Captura código 201, ID del préstamo, días restantes y multa cero.
5. Consulta GET del libro y captura el stock reducido en uno.
6. POST `/api/prestamos/{id}/devolver/` sin cuerpo. Captura 200 y estado devuelto. Revisa stock recuperado.
7. Repite la devolución y captura 400, sin reposición adicional.
8. Con token de `admin`, GET `/api/prestamos/vencidos/`: captura multas de S/ 2 por día vencido.
9. Con token de `docente`, crea una reserva en `/api/reservas/` con `{"libro":49}` y una solicitud en `/api/solicitudes-adquisicion/` con título y justificación.

Para demostrar el límite de cinco, elige un estudiante con menos de cinco préstamos sin devolver y registra hasta llegar a cinco; el siguiente POST devuelve 403 por el permiso personalizado. El servicio también verifica el límite dentro de la transacción. No es necesario alterar las reglas para la captura.

## 8. Usuarios y permisos

- Sin token, GET `/api/usuarios/`: 401.
- Token de `estudiante01`, GET `/api/usuarios/`: 403.
- Mismo token, GET `/api/usuarios/perfil/`: 200 con su historial.
- Mismo token, GET `/api/usuarios/{id_otro_estudiante}/`: 404 para proteger existencia e información ajena.
- Token de estudiante, POST `/api/libros/` con cualquier cuerpo válido: 403.
- Token de bibliotecario, DELETE de un libro: 403.

Captura una respuesta 403 junto a la identidad del rol que estás demostrando, sin revelar el token.

## 9. Productos y filtros

Abre `/api/productos/`, `?page=2`, `?categoria=laptops&marca=dell`, `?precio_min=500&precio_max=2000`, `?disponible=false`, `?search=gaming&ordering=-precio`. Captura una página de 24 productos y un detalle con imágenes, especificaciones, descuento, rating y enlaces de vendedor/reseñas.

Para creación usa `vendedor1` y un SKU nuevo. El sistema asigna el vendedor propietario automáticamente. Copia la categoría ID desde `/api/categorias-productos/` y envía:

```json
{"sku":"DEMO-CAPTURA-001","nombre":"Laptop para demostración","descripcion":"Equipo de estudio","marca":"Dell","categoria_id":1,"precio":"2000.00","stock":10,"descuento":"10.00","especificaciones":{"RAM":"16 GB"},"imagenes":[{"url":"https://placehold.co/640x480?text=Laptop","descripcion":"Vista principal"}]}
```

Captura 201. Con `vendedor2`, intenta PATCH de ese producto: 403. Usa SKU distinto si repites la creación.

## 10. Carrito, cupón y checkout

1. Autoriza con token `cliente01`.
2. POST `/api/carrito/vaciar/` para empezar tu demostración sin items previos.
3. Elige un producto con stock, preferentemente uno de `vendedor1`, anota su ID.
4. POST `/api/carrito/agregar/` con `{"producto":1,"cantidad":2}`. Ajusta producto.
5. GET `/api/carrito/`. Captura items, subtotal, IGV, total y cantidades.
6. POST `/api/carrito/cupon/` con `{"codigo":"BIENVENIDO10"}`; captura total con descuento (si el cupón continúa vigente).
7. POST `/api/carrito/actualizar/` con cantidad superior al stock. Captura 400.
8. POST `/api/carrito/checkout/`:

```json
{"direccion_envio":"Av. Real 123, Huancayo","metodo_pago":"simulado","idempotency_key":"captura-compra-001"}
```

9. Captura 201, detalles y precios históricos. Repite exactamente el cuerpo y captura 200 con el mismo ID.
10. GET `/api/carrito/`: vacío. GET del producto: stock reducido. Una compra nueva requiere otra clave.

No hay cargos de dinero ni mensajes a servicios externos.

## 11. Estados, cancelación y reseñas

Para cancelar, usa una orden pendiente propia: POST `/api/ordenes/{id}/cancelar/`, captura cancelación y reposición de stock. Repetir produce 400. Para mostrar el flujo completo crea otra compra y con token de `admin` ejecuta PATCH `{"estado":"pagada"}`, luego `{"estado":"enviada"}` y después `{"estado":"entregada"}`. Captura el número de seguimiento al enviar.

Con token del comprador, POST `/api/resenas/` con el ID del producto de esa compra:

```json
{"producto":1,"calificacion":5,"titulo":"Buena compra","comentario":"Equipo adecuado para mis cursos."}
```

El par usuario/producto solo puede tener una reseña. Si cliente01 ya reseñó ese producto en los datos iniciales, elige otro producto que aún no haya comprado o reseñado y realiza una compra nueva. Captura 201 y `es_compra_verificada=true`. Un producto no comprado devuelve 403. GET `/api/productos/{id}/resenas/` muestra la reseña pública.

## 12. CORS en DevTools

Con el servidor iniciado, puedes usar PowerShell para una petición real con Origin:

```powershell
curl.exe -i -H "Origin: https://campus.uncp.edu.pe" http://127.0.0.1:8000/api/libros/
curl.exe -i -H "Origin: https://tecnomarket.pe" http://127.0.0.1:8000/api/productos/
```

Captura `Access-Control-Allow-Origin` igual al origen enviado y `Access-Control-Allow-Credentials: true`.

Para mostrarlo en **DevTools**, en Chrome abre DevTools → Network, recarga `/api/productos/`, selecciona la petición → **Copy → Copy as fetch**. En Sources → Snippets crea un snippet de demostración y usa una petición desde una página cuyo origen sea uno de los permitidos, si tienes acceso. El navegador determina Origin y no permite falsificarlo en `fetch`.

Alternativa local reproducible sin depender de otro sitio: en Postman ejecuta la petición con encabezado Origin permitido y visualiza Headers; en Chrome DevTools Network usa **Edit and Resend** si tu versión permite editar Origin. Si esa opción no está disponible, captura los headers en Postman/PowerShell junto a `CORS_ALLOWED_ORIGINS` en el código. No afirmes haber visto un Origin permitido en DevTools si solo hiciste una petición del mismo origen localhost.

## 13. Throttling 429 (opcional para capturar, sin cambiar límites)

No se ejecuta automáticamente como parte de la entrega. Si necesitas la captura, reinicia el servidor para limpiar solo la caché en memoria, sin borrar la base. Ejecuta 21 veces GET `/api/libros/` en menos de un minuto con el mismo IP y sin token. Las primeras 20 responden 200; la siguiente 429 con `Retry-After`. Desde PowerShell:

```powershell
1..21 | ForEach-Object {
    curl.exe -s -o NUL -w "%{http_code}\n" http://127.0.0.1:8000/api/libros/
}
curl.exe -i http://127.0.0.1:8000/api/libros/
```

No combines esta captura con una sesión que ya agotó el límite. Espera el tiempo indicado o reinicia el proceso local después de obtener la evidencia. Los valores de settings no se modifican.

## 14. Datos y Django Admin

Captura `/biblioteca/`, `/ecommerce/` y las listas del Admin. Deben mostrar los mínimos; las cantidades pueden aumentar con tus demostraciones. En Admin muestra filtros por categoría, estado de orden, búsqueda de usuarios y las acciones de devolución/cambio de estado. Evita ejecutar acciones masivas solo para una captura.

## 15. Pruebas automatizadas y GitHub

Por solicitud del usuario no se ejecutan más tests. Puedes capturar los archivos `biblioteca/tests.py` y `ecommerce/tests.py`. La última corrida previa a esa instrucción registró 26 pruebas exitosas y coverage 98 % de ambas aplicaciones. No hay capturas fabricadas ni una nueva ejecución posterior.

Las ramas y Pull Requests requieren contribuciones y revisión reales. Después de revisar y autorizar personalmente el push, sigue los comandos del README. Captura las ramas visibles, un PR de cada integrante y la revisión real del compañero. Estos elementos están pendientes; no se simularon ni se subió código a GitHub.
