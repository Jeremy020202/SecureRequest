# Check 3 — Controles de seguridad implementados

Aplicación: **SecureRequest**. Cada fila enlaza con un permalink a las líneas de código que implementan el control y, cuando existe, a la evidencia de su verificación.



## Resumen

| # | Control (requisito del Check 3) | Estado |
|---|---|---|
| 1 | Contraseñas con Argon2id | Verificado |
| 2 | Sesiones seguras y cierre de sesión real | Verificado |
| 3 | Control de acceso por rol y por objeto | Verificado |
| 4 | Validación de entradas y consultas parametrizadas (ORM) | Verificado (una prueba de longitud por repetir) |
| 5 | Protección CSRF | Verificado |
| 6 | Límite de intentos de inicio de sesión | Verificado |
| 7 | Errores sin detalles internos | Pendiente de verificar |
| 8 | Secretos solo en variables de entorno | Pendiente de verificar |
| 9 | `USO_DE_IA.md` completo | Actualizado; pendiente de revisión final del equipo |

## 1. Contraseñas con Argon2id

| Qué | Dónde (código) |
|---|---|
| Hasher configurado con `PasswordHasher(type=Type.ID)` | `app/security.py` — https://github.com/Jeremy020202/SecureRequest/blob/3361ceb7304dfc70fdb0c35482f077708cea4e89/app/security.py |
| Hash al crear la cuenta (`hash()`)  |
| Verificación al iniciar sesión (`verify()`)  |

**Verificación:** en la tabla `users` (base `securerequest`), la columna `password_hash` empieza con `$argon2id$`. Solo se muestra el prefijo.

Evidencia: `docs/evidencias/hash-argon2id.png`

## 2. Sesiones seguras y cierre de sesión real

| Qué | Dónde (código) |
|---|---|
| Cookie `HttpOnly`, `SameSite=Lax` y `Secure` (`SESSION_COOKIE_*`) | `app/__init__.py` — https://github.com/Jeremy020202/SecureRequest/blob/3361ceb7304dfc70fdb0c35482f077708cea4e89/app/__init__.py |
| Revocación de la sesión al cerrar sesión | `app/security.py` — https://github.com/Jeremy020202/SecureRequest/blob/3361ceb7304dfc70fdb0c35482f077708cea4e89/app/security.py  |
| Validación de la sesión contra la tabla `login_sessions` en cada petición |

**Verificación:**

- La cookie `securerequest_session` tiene `HttpOnly` y `SameSite=Lax`. `Secure` se desactiva solo en el perfil local (HTTP en localhost) y está activa en producción; se comprueba en el Check 6.
- Tras cerrar sesión, reutilizar el valor antiguo de la cookie devuelve al inicio de sesión: la sesión se invalida en el servidor.

Evidencia: `docs/evidencias/cookie-sesion.png`

## 3. Control de acceso por rol y por objeto

La decisión de aprobar o rechazar se toma en la misma pantalla de revisión de la solicitud. El trabajador no ve esos controles y el servidor no acepta la decisión de un trabajador, aunque se manipule el formulario.

| Qué | Dónde (código) |
|---|---|
| Comprobación de rol (`employee` / `admin`) en el servidor  |
| Comprobación de propietario de la solicitud (`owner_id`) |
| Actualización atómica con condición de estado pendiente (`update(...).where(...)`) | `app/routes.py` (líneas ~81 y ~107) |

**Verificación:**

| Prueba | Resultado esperado | Obtenido |
|---|---|---|
| `trabajador2` abre la solicitud de `trabajador` cambiando el id en la URL | 403 / 404 | 404 |
| `trabajador2` abre la URL de edición de esa solicitud | 403 / 404 | 404 |
| `trabajador` no ve controles de decisión en la pantalla de edición | No aparecen | Cumple |
| `trabajador` envía un formulario manipulado con un campo de decisión | El estado no cambia | Cumple |
| `administrador` aprueba o rechaza con observación | El estado cambia | Cumple |
| `trabajador` edita una solicitud ya resuelta | Bloqueado | Cumple |

Evidencia sugerida: `docs/evidencias/acceso-objeto-404.png` y `docs/evidencias/decision-trabajador-bloqueada.png`

## 4. Validación de entradas y consultas parametrizadas

| Qué | Dónde (código) |
|---|---|
| Validación de campos (longitud, tipo) | `app/forms.py` — https://github.com/Jeremy020202/SecureRequest/blob/3361ceb7304dfc70fdb0c35482f077708cea4e89/app/forms.py|
| Consultas con SQLAlchemy ORM, sin SQL armado con texto | `app/routes.py` (líneas ~81 y ~107) y `app/security.py` (líneas ~67 y ~133) — https://github.com/Jeremy020202/SecureRequest/blob/3361ceb7304dfc70fdb0c35482f077708cea4e89/app/routes.py |

**Revisión del código:** una búsqueda de `text(`, `execute(` y sentencias SQL en `app/` no encontró SQL concatenado. Todas las llamadas a `execute()` reciben expresiones de SQLAlchemy (`select`, `update`, `delete`, `insert`).

**Pruebas manuales:**

| Prueba | Resultado esperado | Obtenido |
|---|---|---|
| `' OR 1=1 --` en los campos de la solicitud | Texto literal o validación, sin error 500 | Como se esperaba |
| `trabajador' --` en el inicio de sesión | Falla con mensaje genérico | Como se esperaba |
| `<script>alert(1)</script>` en un campo de texto | Se muestra como texto, sin alerta | Como se esperaba |
| Id inválido en la URL (`/requests/abc`) | 404 genérico | Como se esperaba |
| Texto de 5000 caracteres | Error de validación de longitud | Por repetir |

Evidencia sugerida: `docs/evidencias/xss-escapado.png` y `docs/evidencias/id-invalido-404.png`

## 5. Protección CSRF

| Qué | Dónde (código) |
|---|---|
| Token CSRF en formularios (Flask-WTF) | `app/forms.py` — https://github.com/Jeremy020202/SecureRequest/blob/3361ceb7304dfc70fdb0c35482f077708cea4e89/app/forms.py |

**Verificación:** al eliminar el campo `csrf_token` del formulario y enviarlo, el servidor responde **400**.

Evidencia sugerida: `docs/evidencias/csrf-400.png`

## 6. Límite de intentos de inicio de sesión

| Qué | Dónde (código) |
|---|---|
| Límite de 5 intentos por minuto por cuenta y por origen | `app/security.py` — https://github.com/Jeremy020202/SecureRequest/blob/3361ceb7304dfc70fdb0c35482f077708cea4e89/app/security.py |
| Mensaje de error que no revela si el usuario existe |

**Verificación:** al superar el límite de intentos fallidos en un minuto, el servidor responde **429**.

Riesgo conocido: un atacante podría bloquear temporalmente una cuenta a propósito; el bloqueo expira solo.

Evidencia sugerida: `docs/evidencias/limite-429.png`

## 7. Errores sin detalles internos

| Qué | Dónde (código) |
|---|---|
| Manejadores de error genéricos | `app/__init__.py` — https://github.com/Jeremy020202/SecureRequest/blob/3361ceb7304dfc70fdb0c35482f077708cea4e89/app/__init__.py |

**Verificación (a completar):** una URL inexistente y un id inválido no muestran traceback ni rutas internas; el modo debug no está activo.

## 8. Secretos solo en variables de entorno

| Qué | Dónde (código) |
|---|---|
| `SECRET_KEY` y `DATABASE_URL` leídos desde el entorno (`compose.yml` los toma de `.env`) | https://github.com/Jeremy020202/SecureRequest/blob/3361ceb7304dfc70fdb0c35482f077708cea4e89/compose.yml|
| `.env` excluido del repositorio | `.gitignore` — https://github.com/Jeremy020202/SecureRequest/blob/3361ceb7304dfc70fdb0c35482f077708cea4e89/.gitignore |

**Verificación (a completar):** `git ls-files` no incluye `.env` y no hay secretos escritos en el código.

## 9. Uso de IA

Enlace a `USO_DE_IA.md`: https://github.com/Jeremy020202/SecureRequest/blob/3361ceb7304dfc70fdb0c35482f077708cea4e89/USO_DE_IA.md

