# SecureRequest

Aplicación web para que los trabajadores de una empresa ficticia registren solicitudes de cambios de software y un administrador pueda revisarlas, aprobarlas o rechazarlas. Proyecto académico de Aplicaciones Seguras (UTP).

## Integrantes

Jeremy Sánchez, Melly Santo, Lucia Tapia y Ricardo Rosales.

## Ejecutar en Windows con Docker Desktop

Requisitos: Docker Desktop iniciado, Docker Compose, Python 3.12 y PowerShell. No se instala PostgreSQL directamente en Windows.

1. Clona el [repositorio de SecureRequest](https://github.com/Jeremy020202/SecureRequest) con GitHub Desktop (File → Clone repository → URL), o abre la copia local si ya la tienes. Abre PowerShell en la carpeta que contiene `compose.yml`.
2. Ejecuta:

   ```powershell
   python setup_local.py
   docker compose up --build -d
   docker compose ps
   docker compose logs web
   ```

   Espera a que el servicio web indique que Gunicorn está escuchando. La base de datos se inicia automáticamente, sin exponer su puerto al host. El script genera un archivo `.env` local con valores aleatorios; no lo compartas ni lo subas a GitHub.

3. Crea dos cuentas ficticias (solo se solicitan las contraseñas en la terminal):

   ```powershell
   docker compose exec web python -m flask --app app:create_app create-user trabajador --role employee
   docker compose exec web python -m flask --app app:create_app create-user administrador --role admin
   ```

   Ejecuta estos comandos solo una vez por cuenta. Escoge contraseñas distintas de 12 a 128 caracteres. No utilices credenciales personales. Si quieres probar el aislamiento de usuarios, crea una tercera cuenta:

   ```powershell
   docker compose exec web python -m flask --app app:create_app create-user trabajador2 --role employee
   ```

4. Abre en el navegador: **http://localhost:8000**.

   - Trabajador: crea una solicitud, consúltala y edítala mientras esté pendiente.
   - Administrador: consulta la solicitud y apruébala o recházala con una observación.
   - Trabajador: vuelve a entrar para consultar el resultado.

5. Comprueba la salud:

   ```powershell
   Invoke-RestMethod http://localhost:8000/health
   ```

Cada equipo ejecuta su propia instancia de SecureRequest y su propia base PostgreSQL local. Las cuentas y las solicitudes no se comparten entre computadoras. En el futuro, al desplegar la aplicación en Render con una base de datos común, los usuarios podrán trabajar sobre la misma instancia según su rol.

Para parar la aplicación sin eliminar los datos:

```powershell
docker compose down
```

Para reiniciarla: `docker compose up -d`. No borres el volumen ni regeneres `.env` mientras conserves la base; podrías perder el acceso o los datos. Si hay un fallo, revisa `docker compose ps` y `docker compose logs web` sin compartir secretos. El puerto 8000 debe estar libre.

## Ejecutar las pruebas

En Windows, desde la raíz del repositorio:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q --cov=app --cov-report=term-missing --cov-report=xml
```

Las pruebas crean una base SQLite temporal separada de la aplicación real; nunca tocan PostgreSQL de producción. El reporte `coverage.xml` puede utilizarse en SonarQube. Gunicorn se ejecuta dentro del contenedor Linux, no directamente en Windows. El pipeline debe instalar las dependencias de desarrollo y ejecutar las pruebas antes de publicar.

## Seguridad y estructura

- `app/__init__.py`: configuración, cookies, errores, cabeceras, CLI.
- `app/security.py`: Argon2id, sesiones revocables, permisos, límites, auditoría.
- `app/models.py`: modelos SQLAlchemy.
- `app/auth.py`: inicio y cierre de sesión.
- `app/routes.py`: operaciones de solicitudes y comprobación de salud.
- `app/forms.py`: validación de entradas y formularios CSRF.
- `app/templates/`, `app/static/`: interfaz HTML y CSS.
- `tests/`: pruebas automatizadas aisladas.
- `docs/`: modelo de amenazas, análisis de riesgos y controles.
- `Dockerfile`, `compose.yml`: ejecución local y base para el pipeline.

## Consideraciones para los siguientes checks (no desplegado todavía)

El perfil local desactiva únicamente la bandera Secure de la cookie para probar por HTTP en localhost. Docker Compose publica el puerto web solo en 127.0.0.1 y no publica PostgreSQL. No uses este perfil en una red pública.

En Render utiliza el modo de producción (por defecto), una `SECRET_KEY` aleatoria distinta, una base PostgreSQL persistente y su `DATABASE_URL` como secretos del servicio. La aplicación exige TLS para esa conexión en producción; utiliza verificación de certificado y nombre de host (`sslmode=verify-full`) cuando la configuración del proveedor lo permita. La cookie Secure está activada en producción y se incluye HSTS. Configura el HTTPS exclusivo en Render, su hostname mediante `APP_HOST` si no se detecta automáticamente, y valida las cabeceras y el proxy antes de publicar. `TRUST_PROXY=1` se habilita solo si se ha verificado que el proxy de confianza sanitiza las cabeceras y que no hay acceso directo al servidor; de lo contrario permanece desactivado. Si no se configura, los clientes que compartan proxy pueden compartir límite de origen. No se admite SQLite en producción.

El contenedor ejecuta Gunicorn como usuario no root. `init-db` crea tablas si no existen, pero no es un sistema de migraciones. Las cuentas se provisionan mediante una operación administrativa autorizada en el entorno de producción; no existen contraseñas predeterminadas ni registro público. Mantén la base fuera del acceso público. La configuración local crea un rol PostgreSQL no superusuario para la aplicación.

El límite de cinco intentos por minuto se aplica por cuenta y por origen, con contadores persistentes de ventana de 60 segundos; no sustituye mecanismos adicionales de protección contra abuso distribuido ni evita por completo el bloqueo intencionado de cuentas. Se registran eventos sin datos sensibles. Los logs del proveedor y su retención se revisarán en el Check 7.

El modelo de amenazas y el Check 2 se conservaron como referencia. Los documentos del despliegue, workflow, SonarQube y monitoreo se completarán por el equipo en sus checks correspondientes.

## Referencias de implementación

- Flask: https://flask.palletsprojects.com/en/stable/web-security/
- Flask-WTF: https://flask-wtf.readthedocs.io/en/latest/csrf/
- Argon2-cffi: https://argon2-cffi.readthedocs.io/
- SQLAlchemy: https://docs.sqlalchemy.org/en/20/dialects/postgresql.html
