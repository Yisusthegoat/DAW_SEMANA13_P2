# Postman

Importa `Semana13.postman_collection.json` y `Local.postman_environment.json`. Selecciona el entorno **Semana 13 · Local**. Completa `username` y `password` solo en tus valores locales, ejecuta **Obtener token**, copia el token de respuesta y pégalo en la variable `token`.

La autenticación heredada envía `Authorization: Token {{token}}`. Las consultas públicas tienen `noauth`. Cambia de token según el rol descrito en cada petición. Ajusta IDs antes de escribir datos. El generador usa IDs estables en una base recién creada, pero debes obtener el ID real desde Admin o los listados.

Cada solicitud describe el código HTTP esperado. Por la instrucción de no realizar más tests, no se añadieron scripts de aserciones ni se ejecutó una colección de pruebas. La carpeta Throttling contiene peticiones manuales opcionales para capturar 429, sin modificar los límites.

No ejecutes toda la colección con Runner: contiene borrados de demostración, transiciones secuenciales y operaciones con roles diferentes. Los borrados deben apuntar a registros que tú hayas creado para la captura y que no tengan historial.

`idempotency_key` debe cambiar para una compra nueva y permanecer igual en el reintento. Las variables `token` y `password` están vacías en los archivos versionables. No exportes el entorno con valores secretos después de completarlos.

Para regenerar los archivos: `.\venv\Scripts\python.exe postman/generar_coleccion.py`.
