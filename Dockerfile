

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Usuario sin privilegios
RUN groupadd --system appuser && useradd --system --gid appuser --no-create-home appuser

# Instalar dependencias verificando sus hashes
COPY requirements.lock.txt .

RUN pip install \
    --no-cache-dir \
    --only-binary=:all: \
    --require-hashes \
    -r requirements.lock.txt

# Copiar aplicación
COPY app ./app
COPY docker/start.sh ./start.sh

RUN chmod 0555 /app/start.sh

# Ejecutar como usuario no privilegiado
USER appuser

EXPOSE 8000

CMD ["/app/start.sh"]

