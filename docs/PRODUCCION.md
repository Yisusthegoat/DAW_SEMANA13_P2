# Decisiones y límites de producción

## Entorno entregado

Un proceso Django local y SQLite. Transacciones atómicas, actualizaciones de stock condicionadas y restricciones previenen inventario negativo en los servicios. En SQLite se usa modo de transacción IMMEDIATE para serializar escrituras; `select_for_update` cobra efecto real al migrar a PostgreSQL. SQLite tiene concurrencia de escritura limitada y puede producir esperas bajo carga; no se presenta como solución para 50 000 usuarios concurrentes.

El carrito no reserva inventario. Agregar verifica el stock actual; checkout vuelve a verificarlo. El precio se recalcula al comprar y se congela en el detalle. La clave idempotente es por usuario y debe conservarse en los reintentos de una misma compra. Se registra una huella de dirección/método, y se devuelve la misma orden incluso si el carrito ya está vacío. Una compra distinta requiere clave nueva.

Las órdenes de varios vendedores no pueden ser cambiadas por un solo vendedor. Se evita concederle control de productos ajenos. Una arquitectura más completa necesita subórdenes por vendedor. No se implementó devolución comercial/reembolso porque no hay pagos reales; la cancelación permitida es solo de pendiente.

## HTTPS y configuración

Para producción establece `DJANGO_DEBUG=false`, una clave secreta aleatoria y `DJANGO_ALLOWED_HOSTS` con el dominio real. Al desactivar DEBUG se habilitan redirección HTTPS, cookies seguras y HSTS. Configura TLS en un proxy confiable, certificados renovables y una política correcta de `SECURE_PROXY_SSL_HEADER` solo si el proxy elimina cabeceras entrantes falsificadas. El servidor `runserver` es solo de desarrollo.

Los tokens expiran por antigüedad y se renuevan con usuario/contraseña. No se revocan en cada petición. Para invalidar un token se elimina desde el administrador de tokens o mediante mantenimiento autorizado. Se recomienda añadir revocación explícita, límites distribuidos para login y un proveedor de identidad cuando la integración real lo requiera. No hay JWT en esta entrega.

Los logs van a consola y no contienen cuerpos, tokens ni query strings. En producción se requiere agregación centralizada, retención, alertas, control de acceso y correlación de eventos. Las operaciones por token quedan asociadas al usuario autenticado de DRF.

## Arquitectura necesaria para los objetivos de la guía

- PostgreSQL administrado con índices y backups comprobados; replicación y recuperación ensayada.
- Redis compartido para throttling/caché entre workers. LocMemCache actual solo coordina un proceso.
- Proxy/balanceador, múltiples workers WSGI/ASGI, despliegue con health checks y escalado horizontal.
- CDN o almacenamiento de objetos para imágenes. Esta versión usa URLs y placeholders; no necesita Pillow.
- Colas para notificaciones y logística; webhooks firmados e idempotentes solo al implementar proveedores reales.
- Métricas de latencia p50/p95/p99, tasa de error, bloqueo de base, stock, duplicados e inventario.
- Pruebas de carga con datos, usuarios y distribución de solicitudes representativos antes de prometer capacidad.
- SLA de 99.9 % requiere monitoreo externo, redundancia, despliegue gradual y plan de incidentes.

Biblioteca: objetivos de menos de 200 ms para consultas simples, 500 ms para complejas y 10 000 solicitudes/hora. Ecommerce: catálogo menor a 150 ms, checkout menor a 300 ms y 50 000 concurrentes. **Son objetivos de diseño pendientes de medición de carga, no resultados alcanzados o certificados.** No se realizó un benchmark de rendimiento de esta versión.

La búsqueda usa `SearchFilter` con `icontains`. Para búsqueda lingüística a gran escala, usar índices de texto de PostgreSQL u otro motor después de definir idiomas y relevancia. El catálogo usa relaciones anticipadas y agregación de rating; las reseñas comprueban compra verificada con consulta a detalles de órdenes. Una optimización futura es anotar esa existencia para evitar consultas por reseña al listar muchas.

## Integración de clientes

El contrato es OpenAPI 3.0.3 en `/api/schema/`. Postman incluye los recursos principales. Un cliente móvil puede generar tipos/SDK desde ese contrato con su herramienta elegida. No se incluye un SDK móvil generado o verificado; tampoco integraciones con Culqi, Niubiz, MercadoPago, Olva o Shalom.

Ejemplo mínimo JavaScript compatible con `fetch` (sustituir URL por HTTPS en un dispositivo):

```javascript
async function obtenerCarrito(baseUrl, token) {
  const response = await fetch(`${baseUrl}/api/carrito/`, {
    headers: {Authorization: `Token ${token}`}
  });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}
```

En móviles, almacenar tokens en el almacén seguro del sistema. No empaquetar credenciales de administrador dentro de una app.
