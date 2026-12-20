# Check 3 — Desarrollo seguro

**Aplicación:** SecureRequest  
**Integrantes:** Jeremy Sánchez, Melly Santo y Lucia Tapia  
**Asignatura:** Aplicaciones Seguras — Universidad Tecnológica de Panamá

## 1. Implementación

La aplicación se desarrolló tomando como base el modelo de amenazas del Check 1 y los riesgos del Check 2. Se utilizó Flask para el servidor, HTML y CSS para la interfaz, SQLAlchemy para acceder a PostgreSQL y Argon2id para almacenar los hashes de las contraseñas. Los permisos y las validaciones se comprueban en el servidor.

## 2. Controles implementados

Los enlaces que se muestran en esta tabla apuntan a las líneas de código del borrador actual. **Pendiente:** una vez publicado el repositorio, sustituir los enlaces relativos por enlaces permanentes al commit revisado (GitHub: seleccionar líneas → Copy permalink). No se deben entregar como enlaces permanentes hasta realizar ese paso.

| Control | Implementación y referencia de código | Verificación |
| --- | --- | --- |
| Contraseñas con Argon2id | Se aplica un hash al crear las cuentas y se verifica al iniciar sesión. [Hash y verificación](../app/security.py#L16-L27), [creación de usuario](../app/__init__.py#L172-L189). | Prueba de hash Argon2id y creación de cuenta. |
| Sesiones seguras | Cookie HttpOnly, SameSite=Lax y Secure en producción; identificador de sesión aleatorio, guardado como hash en PostgreSQL con expiración. [Cookies y expiración](../app/__init__.py#L61-L68), [sesiones](../app/security.py#L43-L78). | Pruebas de atributos de cookie y expiración. Falta verificar HTTPS en Render. |
| Cierre de sesión | Cierre mediante POST con CSRF; se borra la sesión de la base y se limpia la cookie. [Ruta](../app/auth.py#L41-L45), [invalidación](../app/security.py#L81-L87). | La cookie anterior no da acceso después de cerrar sesión. |
| Control de acceso por rol | Trabajador y administrador tienen rutas con roles autorizados. [Decoradores](../app/security.py#L90-L109), [decisión](../app/routes.py#L97-L119). | Un trabajador no puede aprobar una solicitud; un administrador no puede crear solicitudes de trabajador. |
| Control de acceso por objeto | Se filtran los registros por propietario en las consultas y se comprueba propietario y estado al editar. [Consulta](../app/security.py#L112-L121), [listado](../app/routes.py#L24-L39), [edición](../app/routes.py#L69-L94). | Un trabajador no puede consultar ni modificar una solicitud ajena. |
| Validación y SQL parametrizado | Límites, campos definidos y valores permitidos en formularios; las operaciones se realizan con SQLAlchemy y los datos se tratan como texto. [Formularios](../app/forms.py#L10-L32), [creación](../app/routes.py#L42-L59), [modelos](../app/models.py#L12-L56). | Campos inválidos rechazados; los campos adicionales no cambian roles, propietario ni estado. |
| Protección CSRF | Flask-WTF protege de forma global los métodos de escritura. [Configuración](../app/__init__.py#L90-L92), [formulario de decisión](../app/templates/detail.html). | Inicio de sesión y decisión sin token se rechazan con 400. |
| Límite de intentos | Cinco intentos por ventana de 60 segundos por cuenta y por origen; los contadores se actualizan atómicamente. [Contadores](../app/security.py#L124-L166), [inicio de sesión](../app/auth.py#L18-L37). | El sexto intento recibe 429 y queda registrado; las pruebas también verifican límites independientes por origen y cuenta. |
| Errores sin detalles internos | Mensajes genéricos; debug desactivado y parámetros de SQL ocultos en los errores. [Configuración](../app/__init__.py#L57-L75), [gestión de errores](../app/__init__.py#L130-L159). | Se verifica respuesta 401 genérica, errores 400, 403, 404, 409 y 413. |
| Secretos fuera del código | Clave y URL de base de datos mediante variables de entorno. [Configuración](../app/__init__.py#L49-L85), [generación local](../setup_local.py), [exclusiones](../.gitignore). | La aplicación exige configuración; no se incluye el archivo .env real. Escaneo de historial pendiente en Check 5. |
| XSS y cabeceras | Escape automático de la plantilla y política CSP; no se utiliza el filtro safe para el contenido de solicitudes. [Plantilla](../app/templates/detail.html), [cabeceras](../app/__init__.py#L102-L117). | La entrada HTML se muestra como texto. Se comprueban CSP, nosniff y X-Frame-Options. |
| Integridad de decisiones | Solo solicitudes pendientes pueden aprobarse, rechazarse o editarse. [Edición y decisión](../app/routes.py#L69-L119). | Una segunda decisión y una modificación tras aprobarse reciben 409. |
| Registro de eventos y disponibilidad | Auditoría de acciones y mensajes de log sin contraseñas ni cookies, endpoint /health. [Eventos](../app/security.py#L34-L40), [salud](../app/routes.py#L17-L21). | Se comprueba el registro de decisiones, el evento de límite y la salud. Alertas y retención pendientes de Check 7. |

## 3. Pruebas

En la preparación del borrador se ejecutaron **25 pruebas automatizadas**, todas aprobadas, con **91 % de cobertura total** de los módulos Python. Se utilizó una base SQLite temporal; estas pruebas no sustituyen la comprobación de PostgreSQL en Docker ni del despliegue. Se realizó una revisión preliminar de dependencias con pip-audit sin vulnerabilidades conocidas reportadas al momento de esa ejecución.

Los casos de prueba se encuentran en [tests/test_security.py](../tests/test_security.py).

Pendiente de verificación por el equipo: iniciar el contenedor y PostgreSQL, probar los roles en el navegador, ejecutar nuevamente pytest en el entorno de trabajo y copiar los enlaces permanentes al commit. Las evidencias de SonarQube, pipeline, despliegue y monitoreo corresponden a los siguientes checks.

## 4. Uso de IA

Se incluye el borrador de [USO_DE_IA.md](../USO_DE_IA.md), que el equipo completará después de revisar y probar el código.
