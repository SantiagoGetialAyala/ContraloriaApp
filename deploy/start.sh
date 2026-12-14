#!/bin/sh
# Arranque del servicio en Render (o en cualquier contenedor).
# Las migraciones corren aquí y no en el paso previo al despliegue, porque en Render ese paso
# no tiene acceso al disco donde vive la base de datos.
set -eu

DATA="${TALENTO_DATA_DIR:-/var/data}"
echo "Datos en: $DATA"

# Copia consistente antes de migrar, por si una actualización sale mal.
if [ -f "$DATA/talento.sqlite3" ]; then
  python manage.py backup --conservar 14
fi

python manage.py migrate --noinput

# Festivos del año actual y del siguiente (no modifica los que ya existan).
YEAR=$(date +%Y)
python manage.py cargar_festivos "$YEAR" "$((YEAR + 1))"

# Respaldo diario mientras el servicio esté encendido; se conservan las 14 copias más recientes.
(
  while true; do
    sleep 86400
    python manage.py backup --conservar 14 || echo "ATENCIÓN: falló el respaldo diario"
  done
) &

# Tiempo de espera amplio para que las cargas de documentos desde conexiones lentas no se corten.
exec gunicorn talento.wsgi:application \
  --bind "0.0.0.0:${PORT:-8000}" \
  --workers 2 --threads 4 \
  --timeout 120 \
  --access-logfile - --error-logfile -
