# Despliegue en Render

Guía para el equipo. La aplicación corre como **un solo servicio web en Render**: Django atiende la API, las descargas y los reportes, y además entrega la interfaz en React ya compilada. La base de datos es SQLite y vive en un **disco persistente** del mismo servicio.

```
Usuario ──HTTPS──► Render (un servicio web, plan Starter)
                     ├─ /api, /documentos, reportes ──► Django (gunicorn)
                     └─ todo lo demás ──► React compilado (WhiteNoise)
                                │
                     Disco persistente /var/data
                       ├─ talento.sqlite3       (base de datos y documentos)
                       └─ backups/              (copias diarias, se conservan 14)
```

## Costo aproximado

| Concepto | Valor |
| --- | --- |
| Servicio web, plan Starter (0,5 CPU, 512 MB) | ~US$7 al mes |
| Disco de 1 GB | ~US$0,25 al mes |
| **Total** | **~US$7–8 al mes** |

El plan gratuito de Render no permite discos persistentes: sin disco, la base de datos se borraría en cada despliegue.

## Archivos del despliegue

| Archivo | Para qué |
| --- | --- |
| `render.yaml` | Describe el servicio: plan, región, disco y variables de entorno |
| `Dockerfile` | Compila React y arma la imagen de Django con gunicorn |
| `deploy/start.sh` | Al arrancar: respaldo, migraciones, festivos, respaldo diario y gunicorn |
| `talento/urls_spa.py` | Rutas de producción: API y descargas en Django, el resto lo resuelve React |
| `core/spa.py` | Entrega `index.html` de React y las páginas de error de producción |

Las migraciones corren al **arrancar** y no en el paso previo al despliegue, porque en Render ese paso no tiene acceso al disco.

## Paso a paso (primera vez)

1. **Cuenta de Render.** Lo ideal es que quede a nombre de la Contraloría o de un correo institucional, no de un practicante. Se necesita una tarjeta para el plan Starter.
2. **Fusionar la rama `feature/despliegue` en `main`.** Render despliega desde `main`.
3. En Render: **New → Blueprint**, elegir el repositorio `ContraloriaApp` y confirmar. Render lee `render.yaml` y crea el servicio `talento-contraloria` con su disco.
4. **Esperar la primera compilación** (unos 5 minutos). En «Logs» deben aparecer las migraciones, los festivos y `Listening at: http://0.0.0.0:…`. La dirección queda así: `https://talento-contraloria.onrender.com`.
5. **Crear el primer administrador.** En el servicio → **Shell**:
   ```sh
   python manage.py bootstrap
   ```
   Pide nombre, usuario, dependencia y una contraseña de al menos 12 caracteres. En producción no existe la pantalla web de configuración inicial, por seguridad.
6. **Entrar con el administrador** y, en **Usuarios y permisos**, crear las cuentas. Para que funcionen las vacaciones, cada funcionario necesita su **fecha de ingreso**, y cada área su **jefe**.
7. **Aprobar las versiones de procedimiento.** Con un usuario de rol `autoridad`, en **Parámetros y normativa**. Sin una versión confirmada, el sistema permite probar los trámites pero **no deja cerrarlos**.

## Lista de chequeo para el día de la prueba

- [ ] Se puede entrar desde el computador y desde el celular de cada persona.
- [ ] Un funcionario crea una solicitud y **sube un PDF de 5–8 MB** desde el celular.
- [ ] Se sube una **foto tomada con el celular** (JPG). En iPhone, el teléfono normalmente la convierte a JPG al adjuntarla; si no, se puede escanear como PDF.
- [ ] El documento se puede **ver y descargar** desde otro usuario con permiso.
- [ ] Talento Humano sube un documento de **hoja de vida de hasta 10 MB**.
- [ ] Un archivo de más de 8 MB en una solicitud se rechaza con un mensaje claro.

Límites de tamaño: solicitudes, hasta 8 MB; hojas de vida y acuerdos sindicales, hasta 10 MB. Formatos: PDF, JPG y PNG (las hojas de vida también aceptan DOC y DOCX).

## Respaldos

Hay dos niveles:

1. **Copias propias de la aplicación.** Son consistentes aunque la aplicación esté en uso. Se crean:
   - al arrancar o desplegar, antes de migrar,
   - cada 24 horas mientras el servicio esté encendido.

   Quedan en `/var/data/backups/` y se conservan las 14 más recientes.
2. **Instantánea diaria del disco**, que hace Render automáticamente y guarda al menos 7 días. Render advierte que las instantáneas de una base de datos en uso pueden quedar inconsistentes; por eso, para restaurar se usan las copias del punto 1, que están dentro del disco.

**Crear una copia manual** (Shell):
```sh
python manage.py backup --conservar 14
```

**Restaurar una copia** (Shell). Se recomienda hacerlo fuera del horario de trabajo:
```sh
ls -lt /var/data/backups/                       # elegir la copia
cp /var/data/talento.sqlite3 /var/data/antes-de-restaurar.sqlite3
cp /var/data/backups/talento-AAAAMMDD-HHMMSS-XXXXXX.sqlite3 /var/data/talento.sqlite3
```
Luego, en el panel de Render: **Manual Deploy → Restart service**.

**Pendiente:** guardar copias **fuera de Render**, por ejemplo semanalmente en un almacenamiento institucional. Hay que acordarlo con la Contraloría, porque las copias contienen datos personales.

## Actualizaciones

Cada `git push` a `main` despliega solo. Durante el despliegue hay una **pausa de alrededor de un minuto**, porque un servicio con disco no puede tener dos instancias al mismo tiempo. Conviene fusionar los cambios fuera del horario laboral.

## Dominio propio

En el servicio → **Settings → Custom Domains**, agregar el dominio (por ejemplo `talento.contraloria-pasto-narino.gov.co`) y crear el registro DNS que indique Render. Después, en **Environment**, agregar:

```
DJANGO_ALLOWED_HOSTS = talento.contraloria-pasto-narino.gov.co
```

El dominio de Render se sigue agregando solo.

## Variables de entorno

| Variable | Valor en Render | Para qué |
| --- | --- | --- |
| `TALENTO_PRODUCTION` | `1` | HTTPS obligatorio, cookies seguras, sin modo de depuración |
| `TALENTO_SERVE_FRONTEND` | `1` | Django entrega la interfaz en React |
| `TALENTO_TRUST_FORWARDED_FOR` | `1` | Toma la IP real del usuario detrás del proxy de Render (para el bloqueo por intentos fallidos) |
| `TALENTO_DATA_DIR` | `/var/data` | Carpeta del disco persistente. Si no es una ruta absoluta, la aplicación se niega a arrancar, para no perder datos |
| `DJANGO_SECRET_KEY` | La genera Render | Firma de sesiones. No compartirla |
| `DJANGO_ALLOWED_HOSTS` | Solo con dominio propio | Dominios adicionales permitidos |

## Problemas comunes

| Síntoma | Causa y solución |
| --- | --- |
| El servicio no arranca: `TALENTO_DATA_DIR debe ser una ruta absoluta…` | La variable está mal escrita. Debe ser exactamente `/var/data` |
| Error 400 «Bad Request» con un dominio propio | Falta agregarlo en `DJANGO_ALLOWED_HOSTS` |
| «La interfaz no está compilada» | Falló la compilación de React; revisar los logs del paso `npm run build` |
| Un documento grande no sube | Probar con un archivo menor de 8 MB. Si falla también, revisar «Logs» y la conexión del equipo |
| «Demasiados intentos» | Cinco contraseñas erradas seguidas bloquean ese usuario, desde esa conexión, por 15 minutos |

## Probar la imagen de producción en el propio computador

Con Docker Desktop abierto:

```sh
docker build -t talento-contraloria .
docker run --rm -p 8080:8000 \
  -e TALENTO_PRODUCTION=1 -e TALENTO_SERVE_FRONTEND=1 -e TALENTO_TRUST_FORWARDED_FOR=1 \
  -e TALENTO_DATA_DIR=/var/data -e DJANGO_SECRET_KEY=una-clave-larga-de-prueba \
  -e DJANGO_ALLOWED_HOSTS=localhost -e TALENTO_SSL_REDIRECT=0 \
  -v talento-datos:/var/data talento-contraloria
```

Abrir `http://localhost:8080`. `TALENTO_SSL_REDIRECT=0` solo se usa en esta prueba local, nunca en Render.

**En Windows con Git Bash**, anteponer `MSYS_NO_PATHCONV=1` al comando `docker run`. Si no, Git Bash convierte `/var/data` en `C:/Program Files/Git/var/data`. (La protección de la aplicación lo detecta y no arranca.)

## Datos personales

Esta aplicación guarda **datos sensibles**: incapacidades, exámenes médicos y cédulas. Antes de cargar documentos **reales**, la Contraloría debe autorizar dónde se alojan: Render los guarda en Estados Unidos. Para una prueba sin esa autorización, usar documentos de ejemplo.
