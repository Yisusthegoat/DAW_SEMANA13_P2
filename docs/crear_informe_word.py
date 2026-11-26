"""Genera la base editable del informe académico con python-docx."""
from pathlib import Path
from docx import Document
from docx.shared import Cm, Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
TMP = ROOT.parent / 'tmp' / 'word'
TMP.mkdir(parents=True, exist_ok=True)

# Diagrama de arquitectura, no una captura simulada del sistema.
image = Image.new('RGB', (1500, 800), 'white')
draw = ImageDraw.Draw(image)
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 29)
small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 25)

def box(coords, title, subtitle=''):
    draw.rounded_rectangle(coords, radius=14, fill='#f1f4f7', outline='#485463', width=3)
    x1,y1,x2,y2 = coords
    draw.text(((x1+x2)/2,y1+24), title, font=font, fill='black', anchor='mt')
    if subtitle:
        draw.text(((x1+x2)/2,y1+67), subtitle, font=small, fill='#334155', anchor='mt')

def arrow(a, b):
    draw.line([a,b], fill='#485463', width=4)
    x,y=b
    draw.polygon([(x,y),(x-9,y-16),(x+9,y-16)],fill='#485463')

box((390,15,1110,125),'Clientes de la API','Swagger   Postman   Browsable API')
box((390,170,1110,280),'config','Rutas   Autenticación   Permisos   Throttling')
box((80,335,705,455),'biblioteca','Libros   Usuarios   Préstamos   Reservas')
box((795,335,1420,455),'ecommerce','Productos   Carrito   Órdenes   Reseñas')
box((80,500,705,610),'Servicios de biblioteca','Préstamos y devoluciones atómicos')
box((795,500,1420,610),'Servicios de ecommerce','Checkout y estados consistentes')
box((390,665,1110,780),'SQLite','Datos y restricciones de integridad')
arrow((750,125),(750,170))
draw.line([(750,280),(750,305),(392,305)],fill='#485463',width=4)
draw.line([(750,305),(1107,305)],fill='#485463',width=4)
arrow((392,305),(392,335)); arrow((1107,305),(1107,335))
arrow((392,455),(392,500)); arrow((1107,455),(1107,500))
draw.line([(392,610),(392,635),(750,635)],fill='#485463',width=4)
draw.line([(1107,610),(1107,635),(750,635)],fill='#485463',width=4)
arrow((750,635),(750,665))
diagram = TMP/'arquitectura.png'
image.save(diagram)

doc = Document()
section = doc.sections[0]
section.page_width = Cm(21)
section.page_height = Cm(29.7)
section.top_margin = Cm(2.1)
section.bottom_margin = Cm(2.1)
section.left_margin = Cm(2.4)
section.right_margin = Cm(2.4)
for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3']:
    style=doc.styles[name]
    style.font.name='Arial'
    style.font.color.rgb=RGBColor(0,0,0)
    style.font.size=Pt(11 if name=='Normal' else 20 if name=='Title' else 15 if name=='Heading 1' else 12)
    style.paragraph_format.space_after=Pt(7)
doc.styles['Normal'].paragraph_format.line_spacing=1.15
doc.styles['Heading 1'].paragraph_format.space_before=Pt(12)
doc.styles['Heading 2'].paragraph_format.space_before=Pt(10)
doc.core_properties.title='Informe técnico de las APIs de Biblioteca Universitaria y TecnoMarket Perú'
doc.core_properties.subject='Práctica grupal Semana 13'
doc.core_properties.author=''

def p(text='', bold=False, center=False, size=None):
    para=doc.add_paragraph()
    if center: para.alignment=WD_ALIGN_PARAGRAPH.CENTER
    run=para.add_run(text); run.bold=bold
    if size: run.font.size=Pt(size)
    return para

def page(title):
    doc.add_page_break()
    doc.add_heading(title,level=1)

def h(title): doc.add_heading(title,level=2)
def bullet(text): doc.add_paragraph(text,style='List Bullet')

def slot(number,title,steps,caption):
    h(f'{number} {title}')
    p(steps)
    para=p('[Insertar aquí la captura real]')
    para.runs[0].italic=True
    para.runs[0].font.color.rgb=RGBColor(100,100,100)
    para.paragraph_format.space_after=Pt(92)
    p(f'Figura {number}. {caption}',size=9)
    p('Descripción del resultado observado: [Completar después de ejecutar la operación].',size=10)

# 1 Carátula
p('UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ',True,True,15)
p('FACULTAD DE INGENIERÍA DE SISTEMAS',True,True,12)
p('Programa de Ingeniería de Sistemas',center=True)
p('')
title=doc.add_paragraph('Informe técnico de APIs RESTful',style='Title')
title.alignment=WD_ALIGN_PARAGRAPH.CENTER
p('Práctica grupal Semana 13',True,True,15)
p('Desarrollo de Aplicaciones Web IS093A',center=True)
p('')
p('Caso 1',True,True)
p('Sistema de Gestión de Biblioteca Universitaria',center=True)
p('Caso 2',True,True)
p('Plataforma de E commerce de Productos Tecnológicos',center=True)
p('TecnoMarket Perú',center=True)
p('')
p('Integrante 1: [Nombres y apellidos completos]')
p('Código de estudiante: [Completar]')
p('Integrante 2: [Nombres y apellidos completos]')
p('Código de estudiante: [Completar]')
p('Docente: [Completar]')
p('')
p('Huancayo Perú',center=True)
p('26 de noviembre de 2026',center=True)

# 2 Introducción
page('1 Introducción y objetivos')
p('El proyecto desarrolla dos APIs RESTful para resolver necesidades de gestión bibliotecaria y comercio electrónico. La primera permite consultar el catálogo universitario, gestionar perfiles y registrar préstamos y devoluciones. La segunda organiza un catálogo tecnológico, el carrito de compras, las órdenes y las reseñas de compradores verificados.')
p('La solución utiliza un único proyecto Django llamado config y dos aplicaciones independientes, biblioteca y ecommerce. Se emplean Django REST Framework y SQLite para ofrecer recursos documentados, control de acceso por roles y operaciones que mantienen la consistencia del inventario.')
h('1 1 Objetivo general')
p('Implementar dos APIs RESTful funcionales y documentadas que apliquen serialización avanzada, autenticación, autorización, filtrado y reglas de negocio para los casos de Biblioteca Universitaria y TecnoMarket Perú.')
h('1 2 Objetivos específicos')
for text in ['Diseñar modelos relacionados, serializadores anidados y campos calculados para ambos casos.',
    'Exponer recursos mediante ViewSets, routers y acciones personalizadas de Django REST Framework.',
    'Controlar préstamos, devoluciones y compras con validaciones, transacciones y actualización consistente de stock.',
    'Aplicar tokens con expiración, permisos por rol, protección CSRF de sesiones, CORS y límites de solicitudes.',
    'Generar datos reproducibles y facilitar la demostración con Swagger, ReDoc, Browsable API y Django Admin.']:
    bullet(text)
h('1 3 Alcance')
p('La implementación corresponde a un entorno local de demostración académica. Incluye pagos simulados y seguimiento local; no realiza cobros ni integra pasarelas o transportistas externos. Los objetivos de disponibilidad y carga de producción requieren una arquitectura y mediciones adicionales.')

# 3 Arquitectura
page('2 Arquitectura de la API')
p('Las rutas del proyecto dirigen las solicitudes a las vistas de cada aplicación. Los serializadores transforman y validan los datos; los permisos restringen las operaciones según el usuario. Los servicios reúnen las reglas de negocio y utilizan transacciones para escribir en SQLite.')
doc.add_picture(str(diagram),width=Cm(16.0))
p('Figura 1. Arquitectura lógica del proyecto y separación de ambas aplicaciones.',size=9)
h('2 1 Estructura del proyecto')
structure='config/          Configuración, autenticación y rutas\nbiblioteca/      Modelos, serializers, ViewSets y servicios\necommerce/       Modelos, serializers, ViewSets y servicios\ntemplates/       Página principal y paneles\nstatic/          Estilos de la interfaz\npostman/         Colección exportada y entorno local\ndocs/            Documentación y diagramas\nevidencias/      Capturas reales para la entrega\nmanage.py        Entrada de comandos Django\npopulate_data.py Generación idempotente de datos\nrequirements.txt Dependencias del proyecto'
para=p(structure,size=9)
para.paragraph_format.line_spacing=1.0
for run in para.runs: run.font.name='Consolas'

# 4 Desarrollo
page('3 Desarrollo de los casos')
h('3 1 Biblioteca Universitaria')
p('Se implementaron autores, categorías, libros, perfiles, préstamos, reservas y solicitudes de adquisición. El catálogo expone ISBN, título, autor completo, editorial, año, categoría, stock y ubicación. La disponibilidad se calcula a partir del stock y cada libro incluye un enlace a su detalle.')
p('El registro de préstamos valida usuario activo, fechas, stock y un máximo de cinco préstamos abiertos, incluidos los vencidos. Al registrar se descuenta una unidad; al devolver se repone una sola vez. El estado se obtiene de las fechas y la multa corresponde a S/ 2 por día de atraso.')
p('El catálogo permite filtros por categoría, año y disponibilidad, búsqueda por título y autor y ordenamiento. Los libros se paginan en grupos de 20. Los historiales privados solo se consultan por el propietario o administrador.')
h('3 2 TecnoMarket Perú')
p('Se implementaron categorías, productos, vendedores, imágenes, clientes, cupones, carritos, órdenes, detalles y reseñas. Los productos incluyen especificaciones JSON, imágenes múltiples, descuento, disponibilidad y rating promedio. La lista de productos utiliza páginas de 24 registros.')
p('El checkout vuelve a validar inventario y cupón, conserva precios y datos históricos de cada producto, crea la orden, reduce stock y vacía el carrito en una transacción. Una clave por compra evita duplicados cuando se reintenta la misma solicitud.')
p('Las órdenes avanzan de pendiente a pagada, enviada y entregada. Solo una orden pendiente puede cancelarse, con reposición de inventario. Un vendedor gestiona estados solo si todos los productos de la orden le pertenecen. Las reseñas requieren una compra pagada, enviada o entregada.')
h('3 3 Autenticación y seguridad')
p('Se utiliza autenticación por token DRF con vencimiento de 24 horas y autenticación por sesión con CSRF habilitado. Los permisos controlan roles y propiedad de recursos. CORS admite únicamente los orígenes especificados en la práctica. Los límites de solicitudes se separan por caso, búsquedas y checkout.')

# 5-9 Evidencias
page('4 Evidencias de implementación')
p('Reemplazar los espacios siguientes por capturas reales y completar sus descripciones. No incluir contraseñas ni tokens completos.')
slot('2','Configuración inicial','Abrir config/settings.py y config/base.py en VS Code. Mostrar INSTALLED_APPS, biblioteca, ecommerce, DRF, spectacular y la configuración SQLite.','Configuración del proyecto y aplicaciones instaladas.')
slot('3','Serializadores implementados','Mostrar LibroSerializer y ProductoSerializer en sus archivos serializers.py. Destacar autor o categoría anidada, hipervínculos y campos calculados.','Serializadores avanzados de ambos casos.')

page('4 Evidencias de implementación continuación')
slot('4','ViewSets y routers','Mostrar los archivos urls.py de ambas aplicaciones y las acciones devolver, checkout y cancelar en sus vistas.','Recursos registrados mediante routers y acciones personalizadas.')
slot('5','Endpoints en Postman o Thunder Client','Importar la colección, obtener token y ejecutar una consulta o creación. La captura debe mostrar método, URL, cuerpo enviado cuando corresponda, estado HTTP y respuesta JSON.','Solicitud y respuesta real de un endpoint de la API.')

page('4 Evidencias de documentación y consultas')
slot('6','Swagger UI funcional','Abrir http://127.0.0.1:8000/api/docs/. Desplegar GET de libros o productos y ejecutar Try it out. Mostrar los grupos de ambos casos y la respuesta.','Documentación interactiva de la API con Swagger UI.')
slot('7','Filtrado y paginación','Abrir /api/libros/?categoria=ingenieria&anio__gte=2020 o /api/productos/?page=2. Mostrar parámetros, count, next, previous y results.','Aplicación de filtros y navegación de resultados paginados.')

page('4 Evidencias de protección de la API')
slot('8','Throttling con respuesta 429','Para la captura opcional, realizar 21 solicitudes al catálogo de libros en menos de un minuto desde el mismo IP. Mostrar respuesta 429 y Retry-After. No modificar los límites configurados.','Límite de ráfaga aplicado al catálogo de biblioteca.')
slot('9','CORS y encabezados en DevTools','Mostrar CORS_ALLOWED_ORIGINS y una respuesta con Access-Control-Allow-Origin para un origen autorizado. Usar Network de DevTools desde ese origen; Postman permite enviar Origin explícito como evidencia complementaria.','Encabezados de respuesta y configuración de orígenes permitidos.')

page('4 Evidencias de autenticación y datos')
slot('10','Autenticación con tokens','En Postman ejecutar POST /api/token/ con un usuario local y luego un recurso privado con Authorization: Token. Ocultar contraseña y token; dejar visibles estado HTTP y expires_at.','Obtención de token y acceso autenticado a recursos privados.')
slot('11','Paneles y Django Admin','Abrir los paneles /biblioteca/ y /ecommerce/ y el administrador. Mostrar indicadores y listas de registros, sin exponer credenciales.','Datos de demostración disponibles en ambos casos.')

# 10 Datos y repositorio
page('5 Repositorio y datos de prueba')
h('5 1 Repositorio de código')
p('Enlace del repositorio: https://github.com/Yisusthegoat/DAW_SEMANA13_P2')
p('El repositorio local contiene el código de ambas APIs, README con instalación y endpoints, diagrama de arquitectura, decisiones de diseño, dependencias, .gitignore, generador de datos y colección Postman. La base SQLite y venv se excluyen del historial de Git y se reconstruyen con migraciones y el generador.')
p('Publicación del repositorio: [Completar después de revisar y subir el código]. Visibilidad pública: [Confirmar en GitHub].')
p('Rama dev/integrante-1: [Añadir enlace]. Rama dev/integrante-2: [Añadir enlace].')
p('Pull Request del integrante 1: [Añadir enlace y revisión real]. Pull Request del integrante 2: [Añadir enlace y revisión real].')
p('Evidencia de ramas y revisiones: [Insertar captura real de GitHub].')
h('5 2 Población automática')
p('El script populate_data.py genera registros reproducibles sin duplicar al reejecutarse. La población realizada registró las siguientes cantidades:')
for text in ['Biblioteca: 50 libros, 12 perfiles de usuarios y 30 préstamos.',
             'Ecommerce: 100 productos, 20 clientes, 3 vendedores, 55 órdenes y 100 reseñas.',
             'Casos incluidos: libros y productos agotados, préstamos vencidos, devoluciones, descuentos y órdenes en distintos estados.',
             'Las reseñas generadas corresponden a productos de compras pagadas, enviadas o entregadas.']:
    bullet(text)
p('Comando para generar los datos: .\\venv\\Scripts\\python.exe populate_data.py',size=10)
p('Captura de cantidades actuales: [Insertar resultado del generador o indicadores de ambos paneles].')
h('5 3 Entrega de la base local')
p('Si se solicita entregar el archivo SQLite, adjuntar una copia mediante el canal académico autorizado, fuera de GitHub. Entregar también las migraciones y el script generador. No adjuntar venv, .env ni tokens de acceso.')

# 11 Reflexiones
page('6 Reflexiones individuales')
h('6 1 Integrante 1')
p('Nombre y código: [Completar]')
p('Párrafo 1 sobre aprendizajes técnicos: [Explicar qué aprendiste sobre modelos, serializers, ViewSets, autenticación o documentación, con un ejemplo de tu participación].')
p('Párrafo 2 sobre dificultades y solución: [Describir un problema que realmente encontraste, cómo lo identificaste y cómo lo resolviste].')
p('Párrafo 3 opcional sobre decisiones: [Justificar una decisión de diseño y mencionar una mejora que propondrías].')
p('')
h('6 2 Integrante 2')
p('Nombre y código: [Completar]')
p('Párrafo 1 sobre aprendizajes técnicos: [Explicar qué aprendiste y qué parte del trabajo realizaste personalmente].')
p('Párrafo 2 sobre dificultades y solución: [Describir una dificultad real y los pasos que seguiste para resolverla].')
p('Párrafo 3 opcional sobre decisiones: [Explicar una decisión que analizaste y sus ventajas o limitaciones].')
p('Cada integrante debe redactar dos o tres párrafos con su propia experiencia.',size=10)

# 12 Conclusiones
page('7 Conclusiones y mejoras futuras')
p('Se implementaron dos APIs RESTful dentro de un proyecto modular, con recursos documentados y separación de las reglas de biblioteca y comercio electrónico. La serialización anidada, los campos calculados y los enlaces a recursos facilitan el consumo de ambas APIs.')
p('Las operaciones de préstamo, devolución, checkout y cancelación mantienen la relación entre los registros y el inventario mediante validaciones y transacciones. La autenticación y los permisos restringen las operaciones por rol y protegen los historiales de los usuarios.')
p('Los datos de demostración y las interfaces Swagger, ReDoc, Browsable API y Django Admin permiten explorar los recursos y obtener evidencias de su funcionamiento. La generación automática alcanza los mínimos de registros requeridos para ambos casos.')
p('Como mejoras futuras se propone utilizar PostgreSQL, caché distribuida y monitoreo para un despliegue real. Los objetivos de latencia, concurrencia y disponibilidad requieren mediciones específicas. También pueden incorporarse integraciones reales de pago y logística y un flujo de revisión colaborativa continuo.')
h('7 1 Revisión antes de entregar')
for text in ['Completar nombres, códigos, docente y fecha de la carátula.',
    'Reemplazar todos los espacios de evidencia por capturas reales con descripciones.',
    'Redactar dos o tres párrafos de reflexión por integrante.',
    'Publicar el repositorio solo después de revisar su contenido y confirmar que no contiene secretos.',
    'Incluir ramas y Pull Requests con contribuciones y revisiones reales.',
    'Guardar este documento en Word y exportar la versión final como PDF para la entrega.']:
    bullet(text)

footer=section.footer.paragraphs[0]
footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT
run=footer.add_run('Página ');run.font.size=Pt(9)
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
out=ROOT/'INFORME_TECNICO_BASE_SEMANA13.docx'
doc.save(out)
print(out)
