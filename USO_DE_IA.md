# Uso de inteligencia artificial

**Herramientas utilizadas:** ChatGPT (OpenAI) y Claude (Anthropic).

## ¿Para qué se utilizó?

**ChatGPT:** se utilizó para organizar el modelo de amenazas de SecureRequest, proponer la estructura del proyecto y generar un primer borrador de la aplicación Flask, los modelos de datos, la interfaz HTML/CSS, los controles de seguridad y las pruebas. También se utilizó para preparar las instrucciones de ejecución y el borrador de documentación de los controles.

**Claude:** se utilizó como apoyo para entender y verificar el trabajo ya hecho, no para escribir el código de la aplicación. En concreto:

- Explicar cómo funcionan Docker y Docker Compose en el proyecto (imagen, contenedor, volumen) y resolver el error de conexión con Docker Desktop.
- Elaborar la lista de verificación del Check 3 y guiar cada prueba manual: hash Argon2id en PostgreSQL, atributos de la cookie de sesión, cierre de sesión real, aislamiento entre usuarios, CSRF, límite de intentos y entradas maliciosas.
- Explicar conceptos de seguridad (SameSite Lax/Strict, códigos HTTP y manejadores de error).
- Preparar la plantilla de `docs/03-controles.md`.

No se compartieron contraseñas, tokens ni el contenido del archivo `.env`.

## Prompts representativos

Fragmentos de solicitudes realizadas durante las conversaciones:

**ChatGPT**

1. «Por ahora no se si me puedas ayudar con el documento del check 1 [...] si puedes generarme la estructura general tambien puedes hacerla».
2. «Con toda esta info quiero que analises nuestro punto [...] y me vas diciendo como empezamos a trabajar la aplicacion».
3. «Ya tengo mi laptop aqui a mano, aun no tenemos nada de repositorio, estoy listo para que me ayudes a generar todo».

**Claude**

4. «Podrias explicarme como funciona todo? como se creo una imagen para el docker?».
5. «Que deberia hacer para verificar que todos los pasos del check 3 esten completos?».
6. «como sabe que errores debe mandar?».

## Revisión y ajustes

Durante la preparación del borrador, se tomó en cuenta la observación del Check 2 sobre sesiones revocables en el servidor. Se evitó utilizar únicamente una sesión de Flask en el navegador para acreditar la autenticación después del cierre de sesión. Se agregó la comprobación de propietario y estado en la escritura, se sustituyeron las opciones de formulario obsoletas detectadas en las pruebas y se dejaron los secretos fuera del código.

Se ejecutaron pruebas automatizadas en una base de datos temporal y se revisaron dependencias. Posteriormente se ejecutaron las pruebas en la laptop Windows (25 aprobadas y 91 % de cobertura), se verificó el funcionamiento con Docker y PostgreSQL y se probaron de forma manual los roles de trabajador y administrador. Durante el arranque se detectó un error de permisos del socket de administración de Gunicorn; se corrigió en docker/start.sh mediante la opción --no-control-socket, sin cambiar el usuario no root del contenedor.

**Correcciones sobre lo que sugirió Claude durante la verificación del Check 3:**

- Claude supuso que existía una ruta separada para aprobar o rechazar solicitudes. En SecureRequest la decisión se toma en la misma pantalla de revisión, así que la prueba se replanteó: comprobar que un trabajador no puede forzar la decisión manipulando el formulario.
- El primer comando sugerido para consultar la base usaba las variables del contenedor, que apuntan a la base `postgres`. La aplicación usa la base `securerequest`, por lo que se corrigió después de revisar `compose.yml`.

Cada resultado de las pruebas del Check 3 (hash `$argon2id$`, banderas de la cookie, códigos 400, 404 y 429, búsqueda de SQL concatenado) fue comprobado por el equipo directamente en la aplicación y en el código.

**Pendiente de completar por los integrantes:** revisión final del código por el equipo y registro de cualquier ajuste adicional o uso de IA en los siguientes checks. No se incluyeron tokens ni contraseñas reales en el código generado.
