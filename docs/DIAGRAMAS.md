# Diagramas del proyecto

## Arquitectura general

```mermaid
flowchart TD
    C[Postman / Swagger / Apps] --> R[config.urls]
    R --> A[Autenticación y autorización]
    A --> B[biblioteca: serializers y ViewSets]
    A --> E[ecommerce: serializers y ViewSets]
    B --> S1[Servicios de préstamos]
    E --> S2[Servicios de carrito y checkout]
    S1 --> D[(SQLite local)]
    S2 --> D
    Admin[Django Admin] --> S1
    Admin --> S2
    H[Plantillas e indicadores] --> D
```

## Modelo entidad-relación: biblioteca

```mermaid
erDiagram
    USER ||--o| PERFIL : tiene
    USER ||--o{ PRESTAMO : solicita
    AUTOR ||--o{ LIBRO : escribe
    CATEGORIA ||--o{ LIBRO : clasifica
    LIBRO ||--o{ PRESTAMO : registra
    USER ||--o{ RESERVA : realiza
    LIBRO ||--o{ RESERVA : recibe
    USER ||--o{ SOLICITUD_ADQUISICION : propone
    LIBRO {
        int id PK
        string isbn UK
        string titulo
        int anio
        int stock
        string estante
        int piso
    }
    PRESTAMO {
        int id PK
        date fecha_prestamo
        date fecha_devolucion
        date devuelto_el
    }
    PERFIL {
        int usuario_id UK
        string tipo
        string carrera
        string telefono
    }
```

## Modelo entidad-relación: ecommerce

```mermaid
erDiagram
    USER ||--o| CLIENTE : tiene
    USER ||--o| VENDEDOR : representa
    VENDEDOR ||--o{ PRODUCTO : publica
    CATEGORIA ||--o{ PRODUCTO : clasifica
    PRODUCTO ||--o{ IMAGEN_PRODUCTO : muestra
    USER ||--o| CARRITO : posee
    CUPON |o--o{ CARRITO : aplica
    CARRITO ||--o{ ITEM_CARRITO : contiene
    PRODUCTO ||--o{ ITEM_CARRITO : agregado
    USER ||--o{ ORDEN : compra
    ORDEN ||--|{ DETALLE_ORDEN : conserva
    PRODUCTO ||--o{ DETALLE_ORDEN : referencia
    VENDEDOR ||--o{ DETALLE_ORDEN : snapshot
    USER ||--o{ RESENA : escribe
    PRODUCTO ||--o{ RESENA : recibe
    ORDEN {
        int id PK
        string estado
        decimal subtotal
        decimal impuestos
        decimal total
        string idempotency_key
        string numero_seguimiento
    }
    DETALLE_ORDEN {
        string sku
        string nombre
        decimal precio_unitario
        int cantidad
    }
```

## Flujo del préstamo

```mermaid
flowchart LR
    A[Personal autorizado] --> B[Transacción y bloqueo del usuario]
    B --> C{Usuario activo y menos de 5 abiertos?}
    C -->|No| X[Rechazo sin alterar stock]
    C -->|Sí| D{Stock y fechas válidos?}
    D -->|No| X
    D -->|Sí| E[Descontar stock y crear préstamo]
    E --> F[Activo]
    F --> G[Vencido si pasa la fecha]
    F --> H[Devolver una vez]
    G --> H
    H --> I[Fecha de devolución real y stock +1]
```

## Flujo del checkout

```mermaid
flowchart TD
    A[Cliente autenticado y carrito] --> B[Transacción: bloquear usuario y carrito]
    B --> C{Clave idempotente existente?}
    C -->|Sí: datos iguales| D[200: misma orden]
    C -->|Sí: datos distintos| E[400: clave reutilizada]
    C -->|No| F[Revalidar stock y cupón]
    F -->|Fallo| G[Rollback completo]
    F -->|Válido| H[Crear orden y detalles históricos]
    H --> I[Descontar stock y vaciar carrito]
    I --> J[201: orden pendiente]
    J --> K[Pagada]
    J --> L[Cancelada y stock repuesto una vez]
    K --> M[Enviada y seguimiento generado]
    M --> N[Entregada]
```

## Roles y permisos

```mermaid
flowchart LR
    Admin[Administrador is_staff] --> Catalogos[CRUD de catálogos]
    Admin --> Historial[Todos los historiales]
    Admin --> Estados[Gestionar órdenes]
    B[Bibliotecario] --> Libros[Crear y actualizar libros]
    B --> Prestamos[Registrar y devolver préstamos]
    Est[Estudiante] --> Propio[Perfil e historial propios]
    Doc[Docente / investigador] --> Propio
    Doc --> Solicitudes[Reservar y solicitar adquisiciones]
    V[Vendedor] --> Productos[Crear y actualizar productos propios]
    V --> OrdenPropia[Estados de órdenes solo con sus productos]
    Cliente[Cliente autenticado] --> Compras[Carrito y órdenes propias]
    Cliente --> Review[Reseñar compras pagadas verificadas]
    Publico[Invitado / sistema externo de biblioteca] --> Lectura[Catálogos públicos]
```
