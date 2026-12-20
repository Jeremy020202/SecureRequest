# Uso de inteligencia artificial

**Herramienta utilizada:** ChatGPT (OpenAI).

## ¿Para qué se utilizó?

Se utilizó para organizar el modelo de amenazas de SecureRequest, proponer la estructura del proyecto y generar un primer borrador de la aplicación Flask, los modelos de datos, la interfaz HTML/CSS, los controles de seguridad y las pruebas. También se utilizó para preparar las instrucciones de ejecución y el borrador de documentación de los controles.

## Prompts representativos

Fragmentos de solicitudes realizadas durante la conversación:

1. «Por ahora no se si me puedas ayudar con el documento del check 1 [...] si puedes generarme la estructura general tambien puedes hacerla».
2. «Con toda esta info quiero que analises nuestro punto [...] y me vas diciendo como empezamos a trabajar la aplicacion».
3. «Ya tengo mi laptop aqui a mano, aun no tenemos nada de repositorio, estoy listo para que me ayudes a generar todo».

## Revisión y ajustes

Durante la preparación del borrador, se tomó en cuenta la observación del Check 2 sobre sesiones revocables en el servidor. Se evitó utilizar únicamente una sesión de Flask en el navegador para acreditar la autenticación después del cierre de sesión. Se agregó la comprobación de propietario y estado en la escritura, se sustituyeron las opciones de formulario obsoletas detectadas en las pruebas y se dejaron los secretos fuera del código.

Se ejecutaron pruebas automatizadas en una base de datos temporal y se revisaron dependencias. Aún corresponde al equipo revisar y entender el código, comprobar el contenedor con PostgreSQL, ejecutar las pruebas en su entorno y completar las evidencias del repositorio.

**Pendiente de completar por los integrantes antes de entregar:** indicar las correcciones que efectivamente realizaron después de su revisión local, los resultados obtenidos y cualquier otro uso de IA en los siguientes checks. No se incluyeron tokens ni contraseñas reales en el código generado.
