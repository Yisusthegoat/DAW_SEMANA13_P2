# Matriz de cumplimiento de la rúbrica

No se asigna una nota automática. Los estados distinguen implementación, ejecución ya observada y evidencias pendientes. No se ejecutaron más pruebas después de la indicación del usuario.

## 1. Serialización avanzada · 3 puntos

- **Requisito:** ModelSerializer, campos calculados, nested, hipervínculos y validación.
- **Archivos:** `biblioteca/serializers.py`, `ecommerce/serializers.py`, ambos `models.py`.
- **Evidencia:** corrida previa de pruebas de catálogo, precios, autor, categoría, HATEOAS y validaciones; capturas pendientes.
- **Estado:** completado en implementación y verificado en la corrida previa. Los ejemplos automáticos posteriores del esquema no se volvieron a probar.

## 2. ViewSets y routers · 3 puntos

- **Requisito:** CRUD, routers automáticos y acciones custom.
- **Archivos:** `biblioteca/views.py`, `ecommerce/views.py`, rutas de ambas apps y `config/urls.py`.
- **Evidencia:** corrida previa de CRUD, devolver, carrito, checkout, cancelar, reseñas y perfil.
- **Estado:** completado. Se restringen métodos que el contrato no permite (por ejemplo borrar préstamos u órdenes).

## 3. Filtrado y paginación · 3 puntos

- **Requisito:** DjangoFilterBackend, SearchFilter, OrderingFilter, PageNumber y LimitOffset.
- **Archivos:** `filters.py` y `pagination.py` en ambas aplicaciones; `config/base.py`.
- **Evidencia:** corrida previa de filtros, búsquedas, ordenamiento y páginas de 20/24; préstamos y órdenes con limit/offset.
- **Estado:** completado en la corrida previa; capturas de navegador por obtener.

## 4. Autenticación y permisos · 3 puntos

- **Requisito:** TokenAuthentication, SessionAuthentication, roles, permisos custom, CORS y throttling.
- **Archivos:** `config/authentication.py`, `config/token_views.py`, `config/base.py`, `config/middleware.py`, permisos y throttling de ambas apps.
- **Evidencia:** corrida previa de expiración/renovación, CSRF, recursos ajenos, CORS, límites de búsqueda/checkout y respuestas 401/403/404/429.
- **Estado:** completado para desarrollo local. HTTPS y caché distribuida dependen del despliegue de producción.

## 5. Documentación · 2 puntos

- **Requisito:** Swagger, ReDoc, OpenAPI y ejemplos.
- **Archivos:** `config/urls.py`, `config/schema.py`, `docs/openapi.yaml`, `README.md`, `postman/` y `docs/`.
- **Evidencia:** las rutas Swagger, ReDoc y esquema respondieron 200 en la corrida previa. Esquema YAML generado. Guía e informe base disponibles.
- **Estado:** parcial para la entrega completa: faltan capturas, nombres, códigos, reflexiones y exportar el informe final a PDF. No se inventaron evidencias ni se hicieron nuevas pruebas por indicación del usuario.

## 6. Git/GitHub Workflow · 2 puntos

- **Requisito:** main, ramas por integrante, PR, revisión y merge.
- **Archivos:** `.gitignore`, instrucciones del README. Origin configurado al repositorio solicitado.
- **Evidencia:** repositorio local en main, todavía sin commit inicial ni push.
- **Estado:** pendiente de revisión del usuario y trabajo colaborativo real. Las ramas se crean después del commit inicial usando los comandos incluidos.

## 7. Datos de prueba · 1 punto

- **Requisito:** mínimo biblioteca 50 libros/10 usuarios/30 préstamos; ecommerce 100 productos/20 usuarios/50 órdenes/100 reseñas.
- **Archivo:** `populate_data.py`.
- **Evidencia:** población ejecutada dos veces: 50 libros, 12 perfiles, 30 préstamos, 100 productos, 20 clientes, 55 órdenes, 100 reseñas verificadas.
- **Estado:** completado; la base y el entorno se conservan localmente y se excluyen de Git.

## 8. Trabajo colaborativo · 1 punto

- **Requisito:** contribución equitativa y revisión de código efectiva.
- **Evidencia:** pendiente de aportaciones auténticas de ambos integrantes.
- **Estado:** pendiente. No se simularon identidades, autorías ni aprobaciones.

## 9. Calidad del código · 2 puntos

- **Requisito:** modularidad, reglas consistentes, tests y buenas prácticas DRF.
- **Archivos:** servicios, modelos y pruebas de ambas apps; `.coveragerc`; documentación de producción.
- **Evidencia:** migraciones ejecutadas, 26 pruebas exitosas y cobertura 98 % en la corrida anterior a la instrucción de detener tests.
- **Estado:** completado en aquella ejecución; producción, SDK móvil generado y pruebas de carga siguen pendientes. No se presenta SQLite como solución de 50 000 concurrentes.
