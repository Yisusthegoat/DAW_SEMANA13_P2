# INFORME TÉCNICO · PRÁCTICA GRUPAL SEMANA 13

**Universidad Nacional del Centro del Perú**  
Facultad de Ingeniería de Sistemas  
Asignatura: Desarrollo de Aplicaciones Web (IS093A)  
Unidad II: Desarrollo Web Fullstack  
Tema: Diseño de APIs RESTful con Django REST Framework  
Fecha: 26 de noviembre de 2026

Integrante 1: ____________________________________  
Código: _________________________________________  
Integrante 2: ____________________________________  
Código: _________________________________________

Casos desarrollados: Biblioteca Universitaria y TecnoMarket Perú.  
Repositorio: https://github.com/Yisusthegoat/DAW_SEMANA13_P2  
Estado de publicación: pendiente de revisión del usuario; no se realizó push.

## Introducción

Se desarrollaron dos APIs REST independientes dentro del proyecto Django `config`. Biblioteca administra libros, perfiles y préstamos con control de inventario. TecnoMarket administra productos, carritos, órdenes y reseñas verificadas. Ambas aplicaciones comparten autenticación y documentación manteniendo sus modelos y reglas de negocio separados.

## Objetivos

- Diseñar recursos REST mediante serializers, ViewSets y routers de DRF.
- Aplicar permisos por rol, autenticación con tokens, sesiones seguras y límites de solicitudes.
- Mantener consistencia entre inventario, préstamos, devoluciones y órdenes.
- Facilitar demostración mediante Swagger, ReDoc, Browsable API, Admin y datos reproducibles.

## Arquitectura

Python 3.12, Django 5.2, Django REST Framework, SQLite, django-filter, drf-spectacular y django-cors-headers. Las vistas delegan cambios de negocio a servicios transaccionales. Los modelos incluyen restricciones y relaciones protegidas. Las plantillas consultan indicadores reales de la base de datos.

Insertar los diagramas de [DIAGRAMAS.md](DIAGRAMAS.md): arquitectura general y modelos entidad-relación de ambos casos.

## Desarrollo del Caso 1: Biblioteca

Modelos: Autor, Categoria, Libro, Perfil, Prestamo, Reserva y SolicitudAdquisicion. El catálogo incluye autor anidado, enlace de detalle y disponibilidad calculada. La paginación es de 20; los préstamos usan LimitOffset. Se filtra por categoría, año mínimo y disponibilidad, con búsqueda por título/autor y ordenamiento.

Los préstamos validan usuario, fechas, stock y límite de cinco abiertos; los vencidos también cuentan. El registro descuenta una unidad y la devolución la repone una sola vez. El estado se deriva de las fechas; la multa es S/ 2 diarios de atraso y deja de crecer al devolver. Los usuarios solo consultan sus historiales, y docentes/investigadores pueden reservar y solicitar adquisiciones.

## Desarrollo del Caso 2: Ecommerce

Modelos: Cliente, Vendedor, Categoria, Producto, ImagenProducto, Cupon, Carrito, ItemCarrito, Orden, DetalleOrden y Resena. El catálogo contiene categoría anidada, imágenes, especificaciones JSON, precio con descuento, rating y relaciones hipervinculadas. Productos: 24 por página; órdenes: LimitOffset de 50.

El checkout revalida stock y cupón, almacena snapshots de nombre/SKU/precio/vendedor, crea la orden, descuenta stock y vacía el carrito en una transacción. La clave idempotente evita duplicar compras en reintentos. Solo se cancelan órdenes pendientes y se repone stock una vez. Los estados avanzan secuencialmente y el seguimiento se genera al enviar. Las reseñas requieren compras pagadas, enviadas o entregadas.

Los pagos y seguimiento son demostrativos; no existen operaciones financieras ni integraciones externas reales.

## Seguridad

Tokens con expiración de 24 horas y renovación mediante credenciales; sesiones con CSRF habilitado. Permisos custom para biblioteca, vendedores y compradores verificados. CORS restringido a los cinco orígenes exigidos. Throttling separado por caso y para búsquedas/checkout. Auditoría de método, ruta, estado, usuario y duración sin datos secretos.

## Evidencias por fase (insertar capturas reales)

1. Configuración inicial y entorno: [PENDIENTE: captura].
2. Modelos y serializers: [PENDIENTE: captura].
3. ViewSets, routers y acciones: [PENDIENTE: captura].
4. Endpoints request/response en Postman: [PENDIENTE: captura].
5. Swagger y ReDoc: [PENDIENTE: captura].
6. Filtrado y paginación de ambos casos: [PENDIENTE: captura].
7. Token y acceso privado: [PENDIENTE: captura sin secretos].
8. Permisos 403 y recursos ajenos 404: [PENDIENTE: captura].
9. Throttling 429: [PENDIENTE: captura].
10. Encabezados CORS: [PENDIENTE: captura].
11. Admin y datos reales: [PENDIENTE: captura].
12. Ramas y PR con revisión real: [PENDIENTE: publicación y colaboración].

Seguir [GUIA_EVIDENCIAS.md](GUIA_EVIDENCIAS.md) para cada recorrido.

## Resultados registrados

Se ejecutaron migraciones y población automática. La base local quedó con 50 libros, 12 perfiles de biblioteca, 30 préstamos, 100 productos, 20 clientes, 3 vendedores, 55 órdenes y 100 reseñas válidas. Una segunda ejecución del generador mantuvo esas cantidades.

Antes de la instrucción posterior de no ejecutar más pruebas, se ejecutaron 26 pruebas exitosas. Coverage reportó 98 % para `biblioteca,ecommerce`, excluyendo migraciones, pruebas y apps.py. Este dato corresponde a esa ejecución previa; no se afirma una nueva corrida de la versión final. Los archivos de pruebas permanecen disponibles.

Los objetivos de carga, latencia y SLA de producción no han sido medidos. El entorno SQLite es de desarrollo local. Consultar [PRODUCCION.md](PRODUCCION.md) para las decisiones de despliegue y limitaciones.

## Reflexión individual del integrante 1

[Completar personalmente en 2–3 párrafos: aprendizajes técnicos, dificultades reales, decisiones y contribución propia.]

## Reflexión individual del integrante 2

[Completar personalmente en 2–3 párrafos: aprendizajes técnicos, dificultades reales, decisiones y contribución propia.]

## Conclusiones

La implementación proporciona recursos documentados para ambos casos, con serialización avanzada, control de acceso y servicios que mantienen inventario y registros consistentes. La población reproducible y las interfaces de exploración facilitan su evaluación local.

Quedan como mejoras de producción la base PostgreSQL, caché distribuida, pruebas de carga, observabilidad y proveedores reales de pago/logística. Para la entrega académica deben completarse las capturas, datos de integrantes, reflexiones y flujo colaborativo auténtico en GitHub.
