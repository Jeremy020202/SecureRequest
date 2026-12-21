# Check 3 — Desarrollo seguro

**Aplicación:** SecureRequest  
**Integrantes:** Jeremy Sánchez, Melly Santo, Lucia Tapia y Ricardo Rosales  
**Asignatura:** Aplicaciones Seguras — Universidad Tecnológica de Panamá

## 1. Implementación

La aplicación se desarrolló tomando como base el modelo de amenazas del Check 1 y los riesgos del Check 2. Se utilizó Flask para el servidor, HTML y CSS para la interfaz, SQLAlchemy para acceder a PostgreSQL y Argon2id para almacenar los hashes de las contraseñas. Los permisos y las validaciones se comprueban en el servidor.

## 2. Controles implementados

Los enlaces de esta tabla apuntan a líneas de código del [commit de implementación inicial](https://github.com/Jeremy020202/SecureRequest/commit/d2f91a5a89c1d99d69c131927d0a7adba14d2952). De esta forma se puede consultar la versión utilizada para las pruebas, aunque la aplicación se modifique en los siguientes checks.

| Control | Implementación y referencia de código | Verificación |
| --- | --- | --- |
| Contraseñas con Argon2id | Se aplica un hash al crear las cuentas y se verifica al iniciar sesión. [Hash y verificación](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/security.py#L16-L27), [creación de usuario](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/__init__.py#L172-L189). | Prueba de hash Argon2id y creación de cuenta. |
| Sesiones seguras | Cookie HttpOnly, SameSite=Lax y Secure en producción; identificador de sesión aleatorio, guardado como hash en PostgreSQL con expiración. [Cookies y expiración](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/__init__.py#L61-L68), [sesiones](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/security.py#L43-L78). | Pruebas de atributos de cookie y expiración. Falta verificar HTTPS en Render. |
| Cierre de sesión | Cierre mediante POST con CSRF; se borra la sesión de la base y se limpia la cookie. [Ruta](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/auth.py#L41-L45), [invalidación](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/security.py#L81-L87). | La cookie anterior no da acceso después de cerrar sesión. |
| Control de acceso por rol | Trabajador y administrador tienen rutas con roles autorizados. [Decoradores](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/security.py#L90-L109), [decisión](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/routes.py#L97-L119). | Un trabajador no puede aprobar una solicitud; un administrador no puede crear solicitudes de trabajador. |
| Control de acceso por objeto | Se filtran los registros por propietario en las consultas y se comprueba propietario y estado al editar. [Consulta](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/security.py#L112-L121), [listado](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/routes.py#L24-L39), [edición](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/routes.py#L69-L94). | Un trabajador no puede consultar ni modificar una solicitud ajena. |
| Validación y SQL parametrizado | Límites, campos definidos y valores permitidos en formularios; las operaciones se realizan con SQLAlchemy y los datos se tratan como texto. [Formularios](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/forms.py#L10-L32), [creación](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/routes.py#L42-L59), [modelos](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/models.py#L12-L56). | Campos inválidos rechazados; los campos adicionales no cambian roles, propietario ni estado. |
| Protección CSRF | Flask-WTF protege de forma global los métodos de escritura. [Configuración](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/__init__.py#L90-L92), [formulario de decisión](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/templates/detail.html#L23-L30). | Inicio de sesión y decisión sin token se rechazan con 400. |
| Límite de intentos | Cinco intentos por ventana de 60 segundos por cuenta y por origen; los contadores se actualizan atómicamente. [Contadores](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/security.py#L124-L166), [inicio de sesión](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/auth.py#L18-L37). | El sexto intento recibe 429 y queda registrado; las pruebas también verifican límites independientes por origen y cuenta. |
| Errores sin detalles internos | Mensajes genéricos; debug desactivado y parámetros de SQL ocultos en los errores. [Configuración](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/__init__.py#L57-L75), [gestión de errores](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/__init__.py#L130-L159). | Se verifica respuesta 401 genérica, errores 400, 403, 404, 409 y 413. |
| Secretos fuera del código | Clave y URL de base de datos mediante variables de entorno. [Configuración](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/__init__.py#L49-L85), [generación local](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/setup_local.py#L5-L13), [exclusiones](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/.gitignore#L1-L10). | La aplicación exige configuración; no se incluye el archivo .env real. Escaneo de historial pendiente en Check 5. |
| XSS y cabeceras | Escape automático de la plantilla y política CSP; no se utiliza el filtro safe para el contenido de solicitudes. [Plantilla](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/templates/detail.html#L12-L22), [cabeceras](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/__init__.py#L102-L117). | La entrada HTML se muestra como texto. Se comprueban CSP, nosniff y X-Frame-Options. |
| Integridad de decisiones | Solo solicitudes pendientes pueden aprobarse, rechazarse o editarse. [Edición y decisión](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/routes.py#L69-L119). | Una segunda decisión y una modificación tras aprobarse reciben 409. |
| Registro de eventos y disponibilidad | Auditoría de acciones y mensajes de log sin contraseñas ni cookies, endpoint /health. [Eventos](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/security.py#L34-L40), [salud](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/app/routes.py#L17-L21). | Se comprueba el registro de decisiones, el evento de límite y la salud. Alertas y retención pendientes de Check 7. |

## 3. Pruebas

El 20 de diciembre de 2026 se ejecutaron **25 pruebas automatizadas**, todas aprobadas, con **91 % de cobertura total** de los módulos Python. Se obtuvieron los mismos resultados en el entorno de desarrollo y en la laptop Windows (Python 3.12.10). Las pruebas utilizaron una base SQLite temporal. De forma adicional, se realizó una revisión preliminar con pip-audit que no reportó vulnerabilidades conocidas en las dependencias al momento de esa ejecución.

Los casos de prueba se encuentran en [tests/test_security.py](https://github.com/Jeremy020202/SecureRequest/blob/d2f91a5a89c1d99d69c131927d0a7adba14d2952/tests/test_security.py).

También se ejecutó la aplicación mediante Docker Compose con PostgreSQL en la laptop. Se comprobó que ambos contenedores iniciaron correctamente, que la ruta `/health` devolvió `ok` y que el puerto web estaba limitado a localhost.

| Prueba funcional local | Resultado observado |
| --- | --- |
| Inicio de sesión como trabajador | Correcto |
| Crear y consultar una solicitud pendiente | Correcto |
| Consultar las solicitudes desde otro trabajador | Listado vacío; acceso directo a la solicitud ajena rechazado con 404 |
| Revisar y aprobar la solicitud como administrador | Correcto; se guardó una observación |
| Consultar la solicitud aprobada como propietario | Se observó la decisión y ya no apareció la opción de edición |

Durante el arranque se corrigió un error de permisos del socket de administración de Gunicorn, deshabilitando esa interfaz opcional sin elevar privilegios del contenedor. La aplicación inició posteriormente sin ese error.

### Verificación manual del Check 3

Además de las pruebas automatizadas, el equipo comprobó los controles directamente contra la aplicación local (Docker Compose con PostgreSQL) y revisó el código.

| Control | Prueba realizada | Resultado |
| --- | --- | --- |
| Contraseñas con Argon2id | Consulta a la tabla `users` de la base `securerequest`, mostrando solo el inicio de `password_hash` | El hash empieza con `$argon2id$` |
| Sesiones seguras | Revisión de la cookie `securerequest_session` en las herramientas del navegador | `HttpOnly` y `SameSite=Lax`; `Secure` desactivada solo en el perfil local (HTTP) |
| Cierre de sesión | Reutilizar el valor anterior de la cookie después de cerrar sesión | La aplicación devuelve al inicio de sesión |
| Control de acceso por objeto | Un segundo trabajador abre la solicitud de otro y su URL de edición cambiando el id | 404 en ambos casos |
| Control de acceso por rol | Un trabajador intenta aprobar o rechazar desde la pantalla de la solicitud | No puede decidir; solo el administrador resuelve |
| Protección CSRF | Enviar el formulario sin el campo `csrf_token` | 400 |
| Límite de intentos | Intentos de inicio de sesión fallidos repetidos en menos de un minuto | 429 |
| Validación y XSS | Entradas `' OR 1=1 --` y `<script>alert(1)</script>` en la solicitud, `trabajador' --` en el inicio de sesión e id inválido en la URL | Sin errores 500; el HTML se muestra como texto; el login falla con mensaje genérico; el id inválido devuelve 404 |
| SQL parametrizado | Búsqueda de `text(`, `execute(` y sentencias SQL en `app/` | Sin SQL concatenado; todas las llamadas a `execute()` reciben expresiones de SQLAlchemy (`select`, `update`, `delete`, `insert`) |
| Validación de longitud | Texto de 5000 caracteres en los campos de la solicitud | Se rechaza con un mensaje de validación, sin error 500 |
| Modo debug | Búsqueda de `debug` en el código y revisión de las páginas de error | Debug desactivado; los errores no muestran detalles internos |
| Secretos fuera del repositorio | `git ls-files` y búsqueda de claves escritas en el código | El archivo `.env` no está versionado y no hay secretos en el código |

**Pendiente:** revisión final por el equipo y consolidación de las capturas en `docs/evidencias/`. La verificación de HTTPS y cookies Secure en producción, SonarQube, pipeline, despliegue y monitoreo corresponden a los siguientes checks.

## 4. Uso de IA

Se incluye [USO_DE_IA.md](../USO_DE_IA.md), donde se documentan el apoyo recibido, las pruebas efectuadas y las correcciones realizadas. El equipo deberá mantener el registro actualizado durante su revisión final y los siguientes checks.
