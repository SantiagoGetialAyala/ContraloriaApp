# Puesta en marcha en Render (después del pago)

Lista de pasos para el día en que se registra la tarjeta. Tiempo estimado: **unos 40 minutos**, sin contar la creación de todas las cuentas.

Los detalles técnicos (respaldos, dominio propio, variables, problemas comunes) están en [despliegue.md](despliegue.md).

## Antes de empezar

Tener a mano:

- [ ] La tarjeta de la Contraloría, habilitada para compras internacionales en dólares.
- [ ] El correo y la contraseña de la cuenta de Render de la Contraloría.
- [ ] La **lista de personas** que van a usar la aplicación en la prueba, con estos datos:

| Nombre completo | Usuario | Dependencia | Qué hace en la aplicación | Fecha de ingreso | ¿Es jefe de su área? |
| --- | --- | --- | --- | --- | --- |
| | | | Funcionario / Talento Humano / Contralor… | | Sí / No |

- [ ] **Documentos de ejemplo** para la prueba: un PDF de 5 a 8 MB, una foto tomada con el celular y un PDF de más de 8 MB. Mientras la Contraloría no autorice guardar datos personales en servidores de Estados Unidos, no se usan incapacidades, cédulas ni exámenes médicos reales.

## 1. Registrar el pago (5 minutos)

1. En Render, ir a **Billing** y agregar la tarjeta.
2. Si pregunta por el plan del espacio de trabajo («workspace plan»), elegir **Hobby** (gratis). No elegir «Professional»: cobra aparte por persona y no hace falta.

## 2. Crear el servicio (10 minutos, casi todo de espera)

1. Ir a **+ New → Blueprint**. Si no aparece, entrar a `https://dashboard.render.com/blueprints` y elegir **New Blueprint Instance**.
2. Elegir el repositorio **ContraloriaApp**, rama **main**.
3. Render muestra lo que va a crear: el servicio **talento-contraloria** (plan Starter) y el disco **datos** de 1 GB. Hacer clic en **Apply**.
4. Esperar. La primera vez tarda entre 5 y 10 minutos. En **Logs** deben aparecer, en este orden:
   - la compilación (`npm run build`, `pip install`…)
   - `Operations to perform` / `Apply all migrations` (crea la base de datos)
   - los festivos del año
   - `Listening at: http://0.0.0.0:…`
5. Cuando arriba diga **Live**, el servicio está publicado.

Si Blueprint no está disponible, usar el camino manual: **New → Web Service** con los datos de la tabla de variables en [despliegue.md](despliegue.md#variables-de-entorno), el disco `datos` en `/var/data` y el «Health Check Path» `/api/health/`.

## 3. Comprobar que está vivo (2 minutos)

- Abrir `https://talento-contraloria.onrender.com/api/health/`. Debe decir **ok**.
- Abrir `https://talento-contraloria.onrender.com`. Debe aparecer la pantalla de ingreso con el logo.

(Si Render le asignó otra dirección, aparece arriba en la página del servicio.)

## 4. Crear el primer administrador (3 minutos)

En el servicio, pestaña **Shell**, escribir:

```sh
python manage.py bootstrap
```

Pide nombre, usuario, dependencia y una contraseña de **al menos 12 caracteres**. La contraseña no se ve mientras se escribe; es normal.

Guardar esa contraseña en un lugar seguro. Esta cuenta solo sirve para administrar, no para hacer solicitudes.

## 5. Primera copia de seguridad (1 minuto)

En la misma **Shell**:

```sh
python manage.py backup --conservar 14
```

Debe responder con el nombre de la copia creada. Desde ahí, la aplicación hace una copia sola cada día.

## 6. Crear las cuentas de la prueba

Entrar a la aplicación con el administrador → **Usuarios y permisos**. Por cada persona de la lista:

| Qué hace la persona | Rol que se le asigna |
| --- | --- |
| Pide vacaciones, incapacidades, viáticos… | Funcionario / solicitante |
| Trabaja en Talento Humano | Talento Humano |
| Es el Contralor o quien aprueba | Contralor / autoridad competente |

Además:

- **Fecha de ingreso**: obligatoria para que el sistema calcule las vacaciones.
- **«Es jefe inmediato de su dependencia»**: marcarlo solo a los jefes. Son quienes dan el visto bueno a las vacaciones de su área.
- **Contraseña temporal**: entregarla en persona, no por chat grupal, y pedir que cada uno la cambie al entrar en **Cambiar contraseña** (abajo en el menú).

## 7. Parámetros y normativa: dejarlos en «provisional»

Durante la prueba **no hace falta aprobar** las versiones de procedimiento en **Parámetros y normativa**. Así:

- se pueden crear solicitudes, subir documentos y pasar por los pasos del trámite;
- el sistema **no deja cerrar** los trámites y los marca como **de prueba**.

Cuando el Contralor confirme cómo debe quedar cada procedimiento, una persona con rol de autoridad aprueba la versión. Los trámites de la prueba siguen marcados como prueba.

## 8. Prueba en los equipos de trabajo

Con cada persona, en **su propio** computador o celular:

- [ ] Entra con su usuario y contraseña.
- [ ] Crea una solicitud y **sube el PDF de 5 a 8 MB**.
- [ ] Sube una **foto tomada con el celular**.
- [ ] Intenta subir el **PDF de más de 8 MB** y ve un mensaje claro de rechazo.
- [ ] Otra persona con permiso (Talento Humano) **abre y descarga** el documento.
- [ ] Talento Humano sube un documento a una **hoja de vida** (hasta 10 MB).
- [ ] Un jefe ve la solicitud de vacaciones de alguien de su área.

Anotar en qué equipo y en qué paso falló algo, con una foto de la pantalla.

## 9. Revisión técnica

Enviar a Johan (para revisión técnica) la dirección del servicio y **un usuario de prueba** con rol de funcionario. Desde ahí se revisa:

- la seguridad de la conexión (HTTPS, encabezados),
- la subida de archivos grandes a través de Render (es lo único que no se pudo probar fuera de Render),
- la vista en celular y en computador.

Al terminar la prueba, ese usuario se desactiva.

## Lo que no se debe hacer

- **No fusionar cambios en `main` en horario de trabajo.** Cada fusión publica una versión nueva y la aplicación se detiene cerca de un minuto.
- **No cargar documentos personales reales** hasta que la Contraloría autorice dónde se guardan.
- **No compartir** la contraseña del administrador ni el valor de `DJANGO_SECRET_KEY`.
- **No borrar el disco «datos»** en Render: ahí están la base de datos y los documentos.

## Si algo falla

| Qué pasa | Qué hacer |
| --- | --- |
| El servicio no llega a **Live** | Revisar **Logs**, copiar las últimas 30 líneas y enviarlas al equipo |
| `/api/health/` no dice «ok» | Esperar 2 minutos; si sigue, **Manual Deploy → Restart service** |
| «Ya existe un usuario» al crear el administrador | El administrador ya se creó; entrar con él |
| Un documento grande no sube | Probar con uno más pequeño y anotar el tamaño exacto y el equipo |
| «Demasiados intentos» | Esperar 15 minutos: cinco contraseñas erradas seguidas bloquean ese usuario |
| Una persona olvidó su contraseña | El administrador le asigna una nueva en **Usuarios y permisos** |
