# Check 1 — Propuesta y modelo de amenazas

**Aplicación:** SecureRequest  
**Integrantes:** Jeremy Sánchez, Melly Santo, Lucia Tapia y Ricardo Rosales  
**Asignatura:** Aplicaciones Seguras — Universidad Tecnológica de Panamá

## 1. Descripción de la aplicación

SecureRequest es una aplicación web interna para una empresa ficticia que permite a los trabajadores registrar solicitudes de cambios en el software. Un administrador puede revisar estas solicitudes, aprobarlas o rechazarlas y dejar una observación. De esta forma se mantiene un registro de las solicitudes y de las decisiones tomadas.

La aplicación se limitará a gestionar las solicitudes de cambios. No realizará cambios directamente en el código ni en los sistemas de la empresa. Se utilizarán únicamente datos ficticios para el desarrollo y las pruebas.

### Roles y funcionalidades

| Rol | Funcionalidades y permisos |
| --- | --- |
| Trabajador | Iniciar sesión, crear solicitudes, consultar sus propias solicitudes, editar las que se encuentren pendientes, consultar las observaciones del administrador y cerrar sesión. |
| Administrador | Iniciar sesión, consultar todas las solicitudes, aprobarlas o rechazarlas, registrar una observación y cerrar sesión. |

Las solicitudes tendrán un título, una descripción, el sistema o software que se desea modificar, su estado (pendiente, aprobada o rechazada), el usuario que la creó y las fechas correspondientes. También se registrará quién tomó la decisión y su observación.

Se propone desarrollar la aplicación en Python con Flask, utilizar HTML y CSS para la interfaz y PostgreSQL para almacenar los datos. La aplicación se ejecutará en un contenedor y posteriormente se desplegará en Render. Estos componentes corresponden al diseño inicial y podrán ajustarse durante el desarrollo.

## 2. Identificación de activos

Se utilizarán tres niveles de criticidad: **alta** cuando un compromiso puede afectar directamente la seguridad o funcionamiento del sistema, **media** cuando afecta de forma parcial a la operación o al seguimiento, y **baja** cuando su impacto es limitado.

| ID | Activo | Criticidad | Justificación |
| --- | --- | --- | --- |
| A01 | Cuentas, identificadores y roles de usuarios | Alta | Permiten identificar a los usuarios y determinar qué acciones pueden realizar. |
| A02 | Hashes de contraseñas | Alta | Su exposición podría comprometer las cuentas de los usuarios. |
| A03 | Sesiones de los usuarios | Alta | Una sesión comprometida podría permitir realizar acciones en nombre de otro usuario. |
| A04 | Solicitudes de cambios y sus estados | Alta | Contienen información interna y deben mantenerse íntegras para evitar cambios o aprobaciones no autorizadas. |
| A05 | Decisiones y observaciones del administrador | Alta | Permiten conocer quién autorizó o rechazó una solicitud y por qué. |
| A06 | Base de datos PostgreSQL | Alta | Almacena la información principal de la aplicación y permite su funcionamiento. |
| A07 | Credenciales de base de datos, claves y tokens del sistema | Alta | Permiten el acceso a componentes y servicios de la aplicación. |
| A08 | Registros de actividad y seguridad | Alta | Son necesarios para identificar eventos sospechosos y dar seguimiento a las acciones realizadas. |
| A09 | Aplicación web y servicio de alojamiento | Alta | Su indisponibilidad impediría que los usuarios accedan al sistema. |
| A10 | Código fuente y pipeline de CI/CD | Alta | Un cambio no autorizado podría afectar la aplicación que se despliega. |
| A11 | Interfaz y recursos visuales | Baja | Su alteración podría afectar la presentación, pero no debería modificar los permisos ni los datos. |

## 3. Diagrama de flujo de datos (DFD)

El siguiente diagrama representa cómo interactúan los trabajadores y el administrador con la aplicación, cómo se almacenan los datos y dónde se encuentran los límites de confianza.

![DFD de SecureRequest con límites de confianza](evidencias/dfd-securerequest.png)

**Fronteras de confianza**

- **F1 — Navegador e Internet ↔ aplicación web:** los datos provenientes de los usuarios no se consideran confiables. Se usará HTTPS, autenticación, autorización y validación de las entradas.
- **F2 — Aplicación web ↔ base de datos:** el acceso a PostgreSQL se realizará únicamente desde el servidor de la aplicación, mediante una cuenta con los permisos necesarios y una conexión protegida.
- **F3 — Aplicación web ↔ registros de operación:** los registros se enviarán al sistema de logs del alojamiento. Su consulta quedará restringida a los responsables autorizados.

El trabajador y el administrador utilizarán la misma aplicación, pero las acciones disponibles dependerán de los permisos que se validen en el servidor. Los usuarios no tendrán acceso directo a la base de datos. El repositorio y el pipeline forman parte del alcance de seguridad del proyecto, aunque no aparecen en este DFD, que representa los flujos de datos durante la operación de la aplicación.

## 4. Matriz STRIDE

A partir de los activos y las fronteras de confianza identificamos las siguientes amenazas y los controles que se propone implementar para reducir los riesgos.

| ID | Categoría STRIDE | Amenaza | Activo / ubicación | Mitigación propuesta |
| --- | --- | --- | --- | --- |
| S01 | Suplantación (S) | Una persona intenta iniciar sesión con las credenciales de otro usuario. | A01, A02 — F1 / inicio de sesión | Almacenar las contraseñas con Argon2id, utilizar mensajes de error genéricos y limitar los intentos de inicio de sesión. |
| S02 | Suplantación (S) | Una persona utiliza una sesión comprometida para hacerse pasar por un usuario autenticado. | A03 — F1 / sesiones | Usar HTTPS, cookies de sesión HttpOnly, Secure y SameSite=Lax, expiración de sesiones e invalidación al cerrar sesión. |
| T01 | Manipulación (T) | Se intenta modificar la información de una solicitud mediante entradas no válidas o consultas manipuladas. | A04, A06 — F1/F2 / gestión de solicitudes | Validar las entradas en el servidor y utilizar consultas parametrizadas a través de un ORM. |
| T02 | Manipulación (T) | Un usuario autenticado realiza una modificación que no corresponde al estado actual de una solicitud. | A04, A05 — F1 / solicitudes | Validar las transiciones de estado en el servidor, impedir edición de solicitudes cerradas y proteger formularios con tokens CSRF. |
| R01 | Repudio (R) | Un trabajador niega haber creado o modificado una solicitud. | A04, A08 — F3 / registros | Registrar el identificador del usuario, la acción, la solicitud y la fecha de creación o modificación. |
| R02 | Repudio (R) | Un administrador niega haber aprobado o rechazado una solicitud. | A05, A08 — F3 / registros | Registrar quién tomó la decisión, cuándo y sobre qué solicitud; restringir el acceso a los registros de actividad. |
| I01 | Divulgación de información (I) | Un trabajador accede a solicitudes de otros trabajadores. | A04, A05 — F1 / consulta de solicitudes | Validar en el servidor que cada solicitud corresponda al usuario autenticado, salvo que sea un administrador autorizado. |
| I02 | Divulgación de información (I) | Se exponen credenciales en el código, en el historial del repositorio o en los registros. | A07, A08, A10 — configuración y CI/CD | Utilizar variables de entorno y secretos de GitHub o Render, excluir archivos .env y evitar registrar valores sensibles; incorporar escaneo de secretos. |
| D01 | Denegación de servicio (D) | Una cantidad excesiva de solicitudes al inicio de sesión afecta el funcionamiento de la aplicación. | A09 — F1 / inicio de sesión | Limitar los intentos de autenticación por cuenta y origen, y monitorear los intentos repetidos. |
| D02 | Denegación de servicio (D) | El envío excesivo de solicitudes o de datos demasiado grandes consume recursos del servidor o de la base de datos. | A06, A09 — F1/F2 / formularios | Limitar el tamaño de las peticiones y los campos, paginar los listados y aplicar límites de frecuencia a las operaciones de escritura. |
| E01 | Elevación de privilegios (E) | Un trabajador intenta aprobar o rechazar solicitudes sin tener el rol de administrador. | A01, A05 — F1 / aprobación | Validar el rol en el servidor antes de ejecutar cada acción administrativa y denegar por defecto las acciones no autorizadas. |
| E02 | Elevación de privilegios (E) | Un usuario intenta modificar su propio rol mediante los datos enviados al servidor. | A01 — F1/F2 / cuentas | No permitir que los usuarios modifiquen sus roles; aceptar solamente los campos previstos en cada operación y asignar permisos desde el servidor. |

## 5. Consideraciones de seguridad

Los principales controles se enfocarán en proteger las cuentas, separar los permisos de los trabajadores y del administrador, validar los datos que recibe la aplicación y mantener un registro de las acciones realizadas. La protección no dependerá solamente de lo que se muestre en la interfaz, sino de las validaciones que se realicen en el servidor.

La matriz STRIDE servirá como base para el desarrollo seguro de la aplicación. Los controles descritos son propuestas de diseño y se deberán implementar y verificar en los siguientes checks del proyecto.
