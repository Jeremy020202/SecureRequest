# CHECK 4 — ANÁLISIS ESTÁTICO DE SEGURIDAD (SAST)

**Módulo relacionado:** M4  
**Proyecto:** SecureRequest  
**Repositorio:** Jeremy020202/SecureRequest  
**Rama analizada:** `main`  
**Herramienta:** SonarQube Cloud  
**Organización:** `mellys17`  
**Clave del proyecto:** `mellys17_SecureRequest`

## 1. Objetivo

Implementar el análisis estático de seguridad (SAST) en el proyecto SecureRequest mediante SonarQube Cloud, con el propósito de identificar y corregir problemas de seguridad y calidad en el código fuente antes de que los cambios lleguen a producción.

Para cumplir este objetivo, se integró SonarQube Cloud con GitHub Actions, se revisaron los resultados de los análisis, se corrigieron problemas relacionados con la instalación de dependencias y la cobertura del código, y se completó la revisión de los Security Hotspots.

Como resultado del trabajo realizado, se obtuvo un **Quality Gate aprobado (Passed)** y se alcanzó un **100 % de Security Hotspots revisados** en la rama `main`.

## 2. Integración del repositorio con SonarQube Cloud

Se realizó la integración del repositorio SecureRequest con SonarQube Cloud para automatizar el análisis del código fuente.

Durante esta actividad se presentó una dificultad con el reconocimiento del repositorio, debido a que este pertenecía a la cuenta `Jeremy020202`, mientras que la integración de SonarQube se gestionaba desde la organización `mellys17`.

Para resolver la configuración de integración, se revisaron los permisos de acceso al repositorio y la vinculación entre GitHub y SonarQube Cloud.

También se verificó la configuración de la organización y la clave del proyecto para que los análisis se asociaran con el proyecto correspondiente.

Los datos de configuración utilizados fueron:

| Parámetro | Configuración |
|---|---|
| Organización | `mellys17` |
| Proyecto | `mellys17_SecureRequest` |
| Repositorio | `Jeremy020202/SecureRequest` |
| Rama principal | `main` |
| Herramienta | SonarQube Cloud |

Se configuró la autenticación mediante el secreto `SONAR_TOKEN`, evitando almacenar directamente las credenciales dentro de los archivos del repositorio.

## 3. Configuración del análisis SAST

Se trabajó en el archivo `sonar-project.properties` para establecer correctamente los directorios que SonarQube debía analizar.

Inicialmente, el análisis utilizaba una configuración general que no diferenciaba adecuadamente el código de la aplicación y los archivos de pruebas.

Para corregirlo, se estableció la siguiente configuración:

```properties
sonar.projectKey=mellys17_SecureRequest
sonar.organization=mellys17

sonar.sources=app
sonar.tests=tests
sonar.test.inclusions=tests/**/*.py

sonar.exclusions=**/node_modules/**,**/vendor/**,**/dist/**

sonar.coverage.exclusions=app/main.py

sonar.python.coverage.reportPaths=coverage.xml
```

Con estos cambios se definió el directorio `app` como código fuente y `tests` como directorio de pruebas.

También se estableció la ubicación del informe `coverage.xml`, generado durante la ejecución de las pruebas automatizadas.

Esta configuración permitió ajustar el alcance del análisis y mejorar la interpretación de los resultados de cobertura.

## 4. Integración de SonarQube Cloud en GitHub Actions

Se incorporó el análisis SAST al workflow de GitHub Actions mediante un job denominado `sast`.

Se configuró el proceso para realizar las siguientes actividades:

1. Descargar el repositorio.
2. Configurar Python 3.12.
3. Instalar las dependencias de desarrollo.
4. Ejecutar las pruebas automatizadas.
5. Generar el informe de cobertura.
6. Verificar la existencia de `coverage.xml`.
7. Ejecutar el análisis de SonarQube Cloud.
8. Esperar el resultado del Quality Gate.

Para controlar el resultado del análisis se incorporó la propiedad:

```text
-Dsonar.qualitygate.wait=true
```

Con esta configuración, el pipeline espera la respuesta de SonarQube antes de finalizar el job de análisis.

De esta manera, el análisis estático quedó integrado al proceso automatizado de revisión del proyecto.

## 5. Hallazgos identificados y correcciones realizadas

Durante los análisis de SonarQube se trabajó en tres hallazgos relacionados con la instalación de dependencias y la cobertura del código.

Las correcciones se aplicaron sobre la configuración del proyecto, el Dockerfile y los workflows de GitHub Actions.

### 5.1. Hallazgo 1: Instalación de dependencias sin versiones bloqueadas

**Mensaje identificado en SonarQube:**

`Using dependencies without locking resolved versions is security-sensitive.`

**Ubicación:** Dockerfile y pipeline de GitHub Actions.

Se identificó que las instalaciones de dependencias no tenían completamente controladas las versiones resueltas de los paquetes.

Esto podía provocar que diferentes ejecuciones instalaran versiones distintas de una misma dependencia.

**Antes de la corrección:**

En el pipeline se utilizaba una instalación de herramientas sin especificar versiones y hashes para todos los paquetes:

```yaml
- name: Instalar pip-tools
  run: python -m pip install --upgrade pip pip-tools
```

También se revisó la instalación de dependencias realizada durante la construcción de la imagen Docker.

**Correcciones realizadas:**

Se incorporó `pip-tools` para generar archivos de dependencias bloqueadas mediante `pip-compile --generate-hashes`.

Se trabajó con los siguientes archivos:

- `requirements.lock.txt`
- `requirements-dev.lock.txt`

Estos archivos contienen las versiones resueltas y los hashes SHA-256 de las dependencias.

Para las herramientas utilizadas temporalmente en GitHub Actions se creó un archivo `tools.lock`, almacenado dentro del directorio temporal del runner:

```text
$RUNNER_TEMP/tools.lock
```

La instalación se configuró utilizando:

```bash
python -m pip install \
  --no-cache-dir \
  --require-hashes \
  -r "$RUNNER_TEMP/tools.lock"
```

También se actualizó `pip-tools` a la versión `7.7.0`, debido a un problema de compatibilidad detectado al utilizar la versión anterior `7.5.0` junto con pip `26.3.1`.

Adicionalmente, se creó un workflow independiente para automatizar la generación de los archivos de bloqueo cuando se modifican los archivos originales de dependencias o cuando se ejecuta manualmente.

**Resultado obtenido:**

Se implementó un mecanismo para controlar las versiones de las dependencias y verificar su integridad mediante hashes, tanto en la construcción de la imagen Docker como en las instalaciones realizadas por GitHub Actions.

### 5.2. Hallazgo 2: Cobertura de código en 0 %

**Mensaje identificado en SonarQube:**

`Coverage on New Code: 0.0%`

Se identificó que SonarQube mostraba una cobertura del 0 % en el código nuevo.

Al revisar la configuración, se trabajó en la separación de los archivos de producción y los archivos de pruebas, así como en la generación del informe de cobertura.

**Antes de la corrección:**

Se utilizaba una configuración general:

```properties
sonar.sources=.
```

Esta configuración no diferenciaba correctamente los directorios de la aplicación y de pruebas.

**Correcciones realizadas:**

Se modificó la configuración de SonarQube:

```properties
sonar.sources=app
sonar.tests=tests
sonar.test.inclusions=tests/**/*.py
sonar.python.coverage.reportPaths=coverage.xml
```

También se incorporó la ejecución de pytest con cobertura en el pipeline:

```yaml
- name: Ejecutar pruebas y generar cobertura
  run: |
    python -m pytest \
      --cov=app \
      --cov-report=term-missing \
      --cov-report=xml:coverage.xml
```

Se agregó una comprobación para verificar que el archivo se hubiera generado:

```yaml
- name: Verificar informe de cobertura
  run: test -f coverage.xml
```

**Resultado obtenido:**

Se corrigió la configuración del análisis y se incorporó la generación y validación del informe de cobertura.

Con esto, SonarQube dispone de la ruta del informe para calcular la cobertura a partir de las pruebas ejecutadas.

La configuración permite importar la cobertura, aunque el porcentaje final depende de que las pruebas ejecuten realmente el código nuevo.

### 5.3. Hallazgo 3: Omisión de la opción `--only-binary=:all:`

**Mensaje identificado en SonarQube:**

`Omitting "--only-binary :all:" can lead to the execution of setup scripts. Make sure it is safe here.`

Se identificó una advertencia relacionada con la instalación de paquetes desde distribuciones de código fuente, ya que estas pueden ejecutar scripts durante su construcción o instalación.

**Antes de la corrección:**

Algunos comandos de instalación no incluían una restricción para utilizar únicamente distribuciones binarias.

**Correcciones realizadas:**

Se agregó la opción:

```text
--only-binary=:all:
```

en los comandos de instalación de dependencias.

Por ejemplo:

```bash
python -m pip install \
  --no-cache-dir \
  --only-binary=:all: \
  --require-hashes \
  -r requirements-dev.lock.txt
```

También se incorporó esta restricción en la generación de los archivos de bloqueo:

```bash
pip-compile \
  --generate-hashes \
  --pip-args="--only-binary=:all:" \
  --output-file=requirements.lock.txt \
  requirements.txt
```

Finalmente, se incluyó la misma opción en el archivo temporal `tools.lock`.

**Resultado obtenido:**

Se restringieron las instalaciones a distribuciones binarias disponibles, complementando el control de versiones y la verificación de integridad mediante hashes.

## 6. Resultados de la revisión de Security Hotspots

Se completó la revisión de los Security Hotspots del proyecto SecureRequest en la rama principal `main`.

Como resultado del proceso de revisión, SonarQube Cloud muestra los siguientes indicadores:

| Indicador | Resultado |
|---|---|
| Rama analizada | `main` |
| Security Hotspots reviewed | **100 %** |
| Quality Gate | **Passed** |

Se alcanzó el 100 % de Security Hotspots revisados, cumpliendo con el requisito de revisión establecido para el análisis SAST.

El resultado fue verificado directamente en el panel de SonarQube Cloud, donde se muestra el indicador `100% Security hotspots reviewed` junto con el estado `Quality gate: Passed`.

**Evidencia:** captura del panel de SonarQube Cloud correspondiente a la rama `main`.

## 7. Resultado del Quality Gate

Después de los trabajos de configuración y revisión, el panel de SonarQube Cloud muestra el siguiente resultado para la rama `main`:

**Quality Gate: Passed**

Este resultado confirma que el análisis asociado a esa rama cumple las condiciones del Quality Gate configurado en el proyecto.

También se cuenta con el indicador de 100 % de Security Hotspots revisados.

La integración de `-Dsonar.qualitygate.wait=true` permite que el pipeline espere el resultado de SonarQube durante la ejecución del análisis.

Por lo tanto, el resultado aprobado representa una evidencia importante del cumplimiento del control SAST.

## 8. Evidencias del CHECK 4

Para respaldar el trabajo realizado se consideran las siguientes evidencias:

| N.º | Evidencia | Descripción |
|---|---|---|
| 1 | Proyecto SonarQube Cloud | Proyecto SecureRequest asociado al repositorio. |
| 2 | Configuración SAST | Archivo `sonar-project.properties` actualizado. |
| 3 | Pipeline SAST | Workflow con pruebas, cobertura y análisis de SonarQube. |
| 4 | Hallazgo 1 | Corrección de dependencias sin versiones bloqueadas en Dockerfile y pipeline. |
| 5 | Hallazgo 2 | Corrección de la configuración de cobertura de código. |
| 6 | Hallazgo 3 | Incorporación de `--only-binary=:all:` en las instalaciones. |
| 7 | Security Hotspots | Captura del indicador 100 % revisado. |
| 8 | Quality Gate | Captura del estado `Passed` en la rama `main`. |

## 9. Conclusión

La implementación del análisis estático de seguridad en SecureRequest permitió integrar SonarQube Cloud al proceso de desarrollo y establecer un mecanismo automatizado de revisión del código fuente.

Durante el trabajo se resolvieron problemas relacionados con la configuración del análisis, la instalación de dependencias y la generación del informe de cobertura.

En particular, se trabajó en el bloqueo de versiones y hashes de las dependencias tanto en el Dockerfile como en el pipeline de GitHub Actions. También se incorporó la opción `--only-binary=:all:` para restringir las instalaciones a distribuciones binarias disponibles.

Se ajustó la configuración de SonarQube para separar el código de producción de los archivos de pruebas y se incorporó la generación del informe `coverage.xml` mediante pytest.

Finalmente, se completó la revisión de los Security Hotspots, alcanzando un 100 % de revisión, y se obtuvo el resultado **Quality Gate: Passed** en la rama principal `main`.

Estos resultados representan un avance en el cumplimiento de los requisitos del CHECK 4 y permiten disponer de un proceso de análisis estático integrado al ciclo de desarrollo de SecureRequest.

---

## 10. Enlaces de entrega

**Proyecto SonarQube Cloud:**  
https://sonarcloud.io/project/overview?id=mellys17_SecureRequest

**Repositorio:**  
https://github.com/Jeremy020202/SecureRequest

**Documento solicitado:**  
`docs/04-sast.md`

Cambios de presentación: organicé el documento con encabezados jerárquicos, tablas uniformes, bloques de código, resultados destacados y espacios para las capturas de evidencia. Conservé la información técnica original y diferencié la cobertura configurada de una cobertura porcentual efectivamente alcanzada.
