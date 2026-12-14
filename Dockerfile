# Imagen única de producción: compila la interfaz en React y la sirve junto con Django.

# --- Etapa 1: compilar Front_Contraloria -------------------------------------------------------
FROM node:24-slim AS frontend
WORKDIR /front
COPY Front_Contraloria/package.json Front_Contraloria/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY Front_Contraloria/ ./
RUN npm run build

# --- Etapa 2: Django + gunicorn -----------------------------------------------------------------
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=America/Bogota
WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY manage.py ./
COPY talento ./talento
COPY core ./core
COPY deploy ./deploy
COPY --from=frontend /front/dist ./Front_Contraloria/dist

# Archivos estáticos de Django; los datos reales viven en el disco montado en TALENTO_DATA_DIR.
RUN sed -i 's/\r$//' deploy/start.sh \
    && chmod +x deploy/start.sh \
    && TALENTO_DATA_DIR=/tmp/build-data python manage.py collectstatic --noinput \
    && rm -rf /tmp/build-data

EXPOSE 8000
CMD ["./deploy/start.sh"]
