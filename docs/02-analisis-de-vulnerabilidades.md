# Check 2 — Análisis de vulnerabilidades

**Aplicación:** SecureRequest  
**Integrantes:** Jeremy Sánchez, Melly Santo, Lucia Tapia y Ricardo Rosales  
**Asignatura:** Aplicaciones Seguras — Universidad Tecnológica de Panamá

## 1. Alcance y metodología

Este análisis parte del [modelo de amenazas](01-modelo-de-amenazas.md) y del diseño propuesto (Flask, PostgreSQL, contenedor y Render). La aplicación todavía está en diseño, por lo que los elementos descritos son **riesgos anticipados**, no vulnerabilidades comprobadas. Se verificarán durante los checks 3, 4 y 5.

Se utilizan:

- **OWASP Top 10:2025** para revisar las categorías de riesgo.
- **CWE** para identificar el tipo de debilidad.
- **CVSS v4.0** (métricas base, CVSS-B) para puntuar cada riesgo en el escenario en que **el control no esté implementado**.

## 2. Revisión contra OWASP Top 10:2025

| Categoría | ¿Aplica? | Cómo podría explotarse en SecureRequest | Control preventivo | Relación |
| --- | --- | --- | --- | --- |
| A01 Broken Access Control | Sí | Un trabajador cambia el ID de la URL para ver o editar solicitudes ajenas, llama a la ruta de aprobación, envía el campo `role` o se falsifica una petición (CSRF). | Autorización en el servidor por rol y por objeto, denegar por defecto, lista de campos permitidos y token CSRF. | H01, H02, H06; I01, E01, E02 |
| A02 Security Misconfiguration | Sí | Modo debug activo, errores detallados, cabeceras de seguridad ausentes o base de datos accesible desde Internet. | Debug apagado, configuración por variables de entorno, cabeceras de seguridad, HTTPS y acceso restringido a PostgreSQL. | F1, F2 |
| A03 Software Supply Chain Failures | Sí | Se instala un paquete vulnerable, falso o comprometido, o se altera una Action del pipeline. | Versiones fijadas, verificación de paquetes, `pip-audit`, Dependabot, Trivy, SBOM y Actions fijadas por SHA. | A10 |
| A04 Cryptographic Failures | Sí | Contraseñas con hash débil, tráfico sin cifrar o clave de sesión predecible. | Argon2id, HTTPS, conexión TLS a la base de datos y `SECRET_KEY` aleatoria. | S01, S02; H08 |
| A05 Injection | Sí | Inyección SQL en formularios o filtros; XSS almacenado en la descripción u observación. | ORM y consultas parametrizadas, validación de entradas y escape automático de Jinja2. | H04, H07; T01 |
| A06 Insecure Design | Sí | Editar una solicitud ya aprobada, decidir dos veces o abusar de operaciones sin límite. | Máquina de estados en el servidor, límites de tamaño y frecuencia, y pruebas de los casos de abuso. | T02, D02 |
| A07 Authentication Failures | Sí | Fuerza bruta, reutilización de una sesión tras cerrar sesión o uso de secretos expuestos. | Límite de intentos, mensajes genéricos, sesiones revocables en el servidor y secretos fuera del código. | H03, H05, H08; S01, S02 |
| A08 Software or Data Integrity Failures | Sí | Se despliega una imagen distinta de la revisada o se cambia `main` sin aprobación. | Ruleset, CODEOWNERS, revisión de otro integrante, aprobación de producción y despliegue de la imagen exacta. | A10 |
| A09 Security Logging and Alerting Failures | Sí | Un ataque o una decisión disputada no deja rastro, o nadie recibe la alerta. | Registro de eventos sin datos sensibles, historial de decisiones, monitoreo y alertas por correo. | R01, R02 |
| A10 Mishandling of Exceptional Conditions | Sí | Un error muestra detalles internos, deja una transacción a medias o permite continuar cuando falla una validación. | Manejo centralizado de errores, `rollback`, denegar ante fallos y mensajes genéricos. | T02, D02 |

SSRF forma parte de A01 en esta edición. El diseño actual no solicita URL al usuario ni hace peticiones a direcciones indicadas por él, así que no se identificó un punto de entrada para SSRF.

## 3. Riesgos identificados

### 3.1 Tabla resumen (ordenada por prioridad)

| Prioridad | ID | Riesgo | CWE | CVSS v4.0 | Severidad |
| --- | --- | --- | --- | --- | --- |
| 1 | H08 | Clave secreta o credenciales publicadas en el repositorio | CWE-798 | 9.3 | Crítica |
| 2 | H03 | Fuerza bruta en el inicio de sesión | CWE-307 | 9.1 | Crítica |
| 3 | H05 | Sesión que sigue válida después de cerrar sesión | CWE-613 | 9.1 | Crítica |
| 4 | H01 | Acceso o edición de solicitudes ajenas (IDOR) | CWE-639 | 8.6 | Alta |
| 5 | H02 | Aprobación sin rol de administrador | CWE-862 | 7.1 | Alta |
| 6 | H04 | Inyección SQL | CWE-89 | 8.7 | Alta |
| 7 | H06 | Falsificación de petición (CSRF) en una decisión | CWE-352 | 6.0 | Media |
| 8 | H07 | XSS almacenado en solicitudes | CWE-79 | 5.1 | Media |

### 3.2 Detalle

Todos los vectores comienzan con `CVSS:4.0/`.

| ID | Escenario de explotación | Vector | Control y forma de verificarlo |
| --- | --- | --- | --- |
| H01 | El trabajador A cambia el ID de una solicitud en la URL y accede a la del trabajador B. | `AV:N/AC:L/AT:N/PR:L/UI:N/VC:H/VI:H/VA:N/SC:N/SI:N/SA:N` | Filtrar por propietario en el servidor. **Prueba:** A intenta ver y editar una solicitud de B y recibe 403 o 404. |
| H02 | Un trabajador envía directamente la petición de aprobación, aunque no vea el botón. | `AV:N/AC:L/AT:N/PR:L/UI:N/VC:L/VI:H/VA:N/SC:N/SI:N/SA:N` | Comprobar el rol en cada ruta administrativa. **Prueba:** la petición de un trabajador recibe 403 y el estado no cambia. |
| H03 | Un atacante prueba contraseñas hasta entrar. Requiere que la cuenta tenga una contraseña adivinable (AT:P); se evalúa el caso de una cuenta de administrador. | `AV:N/AC:L/AT:P/PR:N/UI:N/VC:H/VI:H/VA:N/SC:N/SI:N/SA:N` | Límite de 5 intentos por minuto por cuenta y origen, contraseñas robustas. **Prueba:** el sexto intento recibe 429 y queda registrado. |
| H04 | La entrada de un formulario o filtro se concatena en una consulta SQL. | `AV:N/AC:L/AT:N/PR:L/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N` | ORM o parámetros; cuenta de base de datos con mínimo privilegio. **Prueba:** cargas de inyección se tratan como texto; revisión con SonarQube. |
| H05 | Alguien que obtuvo una cookie la reutiliza después de que el usuario cerró sesión (AT:P: debe haberla capturado antes). | `AV:N/AC:L/AT:P/PR:N/UI:N/VC:H/VI:H/VA:N/SC:N/SI:N/SA:N` | Guardar las sesiones en el servidor, con expiración, y borrarlas al salir. **Prueba:** reenviar la cookie anterior no da acceso. |
| H06 | Un administrador con sesión abierta visita una página maliciosa que envía una aprobación (requiere que las defensas del navegador no la bloqueen). | `AV:N/AC:L/AT:P/PR:N/UI:P/VC:N/VI:H/VA:N/SC:N/SI:N/SA:N` | Token CSRF en todo formulario que cambie datos y cookie SameSite. **Prueba:** un POST sin token se rechaza. |
| H07 | Un trabajador guarda código en la descripción y este se ejecuta en el navegador del administrador, por ejemplo si se desactiva el escape con `\|safe`. | `AV:N/AC:L/AT:N/PR:L/UI:P/VC:N/VI:N/VA:N/SC:L/SI:L/SA:N` | Mantener el escape de Jinja2 y agregar Content-Security-Policy. **Prueba:** una etiqueta `<script>` se muestra como texto. |
| H08 | La `SECRET_KEY` o una credencial queda en el repositorio público y un atacante la usa para falsificar sesiones o acceder a servicios. | `AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:N/SC:N/SI:N/SA:N` | Secretos en variables de entorno, `.env` excluido y Gitleaks. Si se filtra, revocar y rotar. **Prueba:** el escaneo del historial no encuentra secretos. |

## 4. Priorización: qué se corrige primero y por qué

El orden considera la puntuación CVSS, la probabilidad en nuestro contexto y la dependencia entre controles. Por eso no sigue estrictamente el puntaje.

1. **Secretos (H08), antes del primer commit de código.** El repositorio es público y un secreto permanece en el historial aunque se borre.
2. **Autenticación y sesiones (H03, H05).** Son la base de los demás permisos y permitirían suplantar a un administrador.
3. **Control de acceso (H01, H02).** Se explota con solo una cuenta válida y cambiando una petición. Va antes que H04, pese a que H04 puntúa más, porque es más probable: cada ruta necesita su comprobación, mientras que el ORM parametriza las consultas por defecto.
4. **Inyección SQL (H04).** Se previene usando el ORM desde el inicio y se confirma con SAST.
5. **CSRF y XSS (H06, H07).** Tienen menor puntaje y necesitan la interacción de la víctima. Deben quedar corregidos antes del despliegue.

## 5. Observación sobre el diseño de sesiones

El DFD indica que las sesiones se guardan en PostgreSQL. La sesión predeterminada de Flask se guarda en una cookie firmada en el navegador, por lo que borrarla al salir no invalida una copia capturada. En el check 3 se debe implementar un almacenamiento de sesiones en el servidor para cumplir las mitigaciones S02 y H05.

## 6. Referencias

- OWASP Top 10:2025: https://owasp.org/Top10/2025/
- MITRE CWE: https://cwe.mitre.org/
- FIRST, CVSS v4.0: https://www.first.org/cvss/v4-0/
