# Imagen de producción de TrackOC (Cloud Run).
# Etapa 1: instala dependencias en un entorno virtual aislado.
FROM python:3.12-slim AS dependencias

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install -r requirements.txt

# Etapa 2: imagen final, solo con el entorno virtual y el código (sin herramientas de compilación).
FROM python:3.12-slim

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

# Usuario sin privilegios: si alguien comprometiera la app, no sería root dentro del contenedor.
RUN useradd --create-home --uid 10001 trackoc

COPY --from=dependencias /opt/venv /opt/venv
WORKDIR /app
COPY --chown=trackoc:trackoc backend/app ./backend/app
COPY --chown=trackoc:trackoc frontend ./frontend

USER trackoc
WORKDIR /app/backend

# Cloud Run indica el puerto en la variable PORT; --proxy-headers para respetar HTTPS del balanceador.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
