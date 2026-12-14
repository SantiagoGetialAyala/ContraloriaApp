# Manual de usuario del Sistema de Talento Humano

Este manual explica cómo ingresar y trabajar en el Sistema de Talento Humano de la Contraloría Municipal de Pasto. Está dirigido a funcionarios, responsables de trámite y administradores que usan el programa por primera vez. La aplicación organiza solicitudes, documentos, decisiones y seguimientos en expedientes; cada usuario ve y modifica únicamente lo permitido por sus funciones.

## 1. Antes de empezar

Necesita una cuenta habilitada por el administrador y el nombre de usuario y contraseña que le hayan asignado. Abra la dirección institucional que le haya indicado soporte. En la instalación local de desarrollo se usa `http://127.0.0.1:5173/`; esa dirección solo funciona mientras estén iniciados los dos servidores del proyecto en el equipo donde corre la aplicación.

Use un navegador actualizado. El sistema requiere conexión al servidor. Si ve “No se pudo conectar con el servidor”, avise a soporte para que revise que los servicios estén iniciados y luego seleccione **Reintentar conexión**. No guarde información institucional en equipos compartidos ni comparta su contraseña.

La aplicación maneja información personal y documentos de acceso restringido. Adjunte únicamente soportes pertinentes, verifique el destinatario antes de registrar observaciones y cierre la sesión al terminar.

## 2. Ingresar y salir

1. Abra la dirección del sistema.
2. Escriba su usuario y contraseña y seleccione **Ingresar al sistema**.
3. Al ingresar verá **Inicio**, su nombre, los roles asignados y el menú de trabajo.
4. Para salir, use **Cerrar sesión** en la esquina superior derecha.

La sesión puede terminar por inactividad o por una política del servidor. Si ocurre, vuelva a ingresar. El sistema bloquea temporalmente intentos fallidos repetidos; si no recuerda la contraseña, solicite al administrador que la restablezca. Una vez dentro puede usar **Cambiar contraseña** debajo de su nombre. Escriba la contraseña actual y una nueva de al menos 12 caracteres dos veces.

En una instalación recién preparada sin usuarios, aparece **Crear administrador**. Esta opción es únicamente para la configuración inicial local; no se ofrece para crear administradores en producción. La primera persona que complete el formulario crea la cuenta inicial. Después, el administrador registra a los demás usuarios desde **Usuarios y permisos**.

## 3. Cómo se organizan las funciones y permisos

El acceso depende de los roles que el administrador asigna a cada cuenta. Una misma persona puede tener más de un rol. Tener el rol de administrador permite gestionar cuentas, pero por sí solo no autoriza a aprobar trámites.

| Rol | Función habitual en el sistema |
|---|---|
| Funcionario / solicitante | Crear sus solicitudes, adjuntar soportes y completar las etapas que le correspondan. |
| Jefe inmediato | Dar visto bueno a vacaciones de su dependencia. La relación se determina por la dependencia registrada. |
| Talento Humano | Revisar y gestionar etapas de su competencia, mantener hojas de vida y realizar seguimientos. |
| Asesoría Jurídica | Revisar los asuntos que le sean asignados, como la revisión jurídica de incapacidades. |
| Tesorería | Registrar los movimientos financieros que le correspondan y sus evidencias. |
| Contabilidad | Consultar y actuar en los controles contables permitidos. |
| Presupuesto | Consultar y actuar en los controles presupuestales permitidos. |
| Secretaría de Despacho | Atender actuaciones que le sean asignadas por el procedimiento configurado. |
| Contralor / autoridad competente | Registrar las autorizaciones expresas de su competencia. |
| Control Interno | Consultar y actuar en los controles de su competencia. |
| Administrador del sistema | Crear usuarios, asignar roles, activar o desactivar cuentas y restablecer contraseñas. No obtiene facultades de aprobación solo por ser administrador. |

Los responsables y la visibilidad pueden variar con el procedimiento vigente y la configuración de cada trámite. Si una opción no aparece o el expediente indica “Acceso restringido”, solicite al administrador que revise su cuenta y al responsable del proceso que confirme la asignación. No use la cuenta de otra persona.

## 4. Navegación principal

El menú lateral incluye **Inicio** y los cuatro módulos de trámite: **Incapacidades**, **Viáticos y viajes**, **Vacaciones** y **Compensatorios**. Según sus permisos también puede mostrar **Hojas de vida**, **Procedimientos**, **Parámetros y normativa**, **Usuarios y permisos** y **Auditoría**. En pantallas pequeñas, abra el menú con el botón ☰.

En cada lista puede buscar y filtrar los expedientes visibles. El acceso a un expediente no significa que usted pueda editarlo: la sección **Gestión de etapa** informa el responsable actual. Puede abrir el resumen, documentos e historial si sus permisos lo permiten.

Las listas de expedientes ofrecen filtros de texto, estado y fechas de registro. Seleccione **Aplicar filtros** para consultar y **Limpiar filtros** para volver a la lista completa. **Exportar CSV** descarga los registros visibles para su usuario y los filtros aplicados; guarde ese archivo únicamente en ubicaciones autorizadas, porque puede contener datos personales.

## 5. Inicio

La página **Inicio** reúne los pendientes asignados a su usuario, alertas de seguimiento, expedientes recientes e indicadores sobre los trámites que puede consultar. Use los filtros de funcionario o dependencia, fechas y estado y seleccione **Aplicar filtros**. Use **Limpiar** para volver a la vista sin filtros.

Seleccione un expediente pendiente o reciente para abrirlo. Las alertas sirven para orientar el seguimiento; no reemplazan las fechas, actos, soportes ni verificaciones exigidos por el procedimiento.

## 6. Conceptos básicos de los expedientes

Un expediente conserva la solicitud, sus datos, los documentos, la etapa actual y un historial de actuaciones. Las etapas pasan de un responsable a otro siguiendo el flujo del módulo. El sistema registra quién actuó y cuándo.

Los estados más comunes son:

- **Borrador:** la solicitud fue guardada, pero todavía no se ha enviado a revisión.
- **En revisión:** el expediente está en una etapa a cargo del responsable indicado.
- **En corrección:** un responsable devolvió el expediente e indicó qué debe corregirse.
- **Cerrado:** el flujo terminó y el expediente queda disponible para consulta según permisos.
- **Rechazado:** la solicitud fue rechazada con una justificación y queda como registro.

### Crear y enviar una solicitud

1. Abra el módulo correspondiente y seleccione **Nueva solicitud**.
2. Complete los campos del formulario. Los campos marcados con asterisco son obligatorios. Revise fechas, valores, funcionario y dependencia antes de guardar.
3. Seleccione **Guardar borrador**. Se abrirá el expediente recién creado.
4. Revise la sección **Gestión de etapa** y la lista **Documentos exigidos para continuar**.
5. En **Documentos**, adjunte cada soporte en la categoría correcta. Se aceptan archivos PDF, PNG o JPG de hasta 8 MB. Compruebe que el archivo sea legible y corresponda al trámite.
6. Vuelva a **Gestión de etapa**, complete o corrija los datos y seleccione **Guardar datos** cuando esté disponible.
7. Escriba una observación útil si necesita explicar un dato y seleccione el botón de avance mostrado para esa etapa. Confirme la actuación.

Guardar el borrador no lo envía por sí solo a revisión; debe completar el avance de etapa. Antes de confirmar, compruebe que los datos estén guardados y que todos los documentos requeridos estén adjuntos. Si el sistema señala que falta un dato o soporte, atienda el mensaje antes de continuar.

### Tramitar una etapa asignada

1. Abra el expediente desde **Pendientes a mi cargo** o desde la lista del módulo.
2. En **Gestión de etapa**, confirme que el responsable sea su rol y revise la información, soportes y etapas anteriores.
3. Si necesita modificar campos, guárdelos antes de decidir. Escriba las observaciones de la actuación con hechos verificables y referencias claras.
4. Para continuar, seleccione el botón de avance. Para solicitar ajustes, use **Devolver** e indique exactamente qué campo o documento se debe corregir. Para terminar el trámite sin aprobarlo, use **Rechazar** únicamente si está habilitado y registre la justificación solicitada.
5. Confirme la acción. Después podrá revisar el cambio en **Historial de actuaciones**.

Una devolución envía el expediente a la etapa anterior correspondiente. La persona responsable de esa etapa corrige los datos o documentos y lo vuelve a enviar. Los documentos nuevos se adjuntan como una versión adicional; no retire un soporte anterior para ocultar el historial.

### Secciones dentro de un expediente

- **Gestión de etapa:** datos editables, persona o rol responsable, requisitos, observaciones y botones para avanzar, devolver o rechazar.
- **Documentos:** lista de soportes disponibles, opciones para ver o descargar y formulario para adjuntar archivos permitidos. Algunos documentos sensibles solo son visibles para roles autorizados.
- **Información / resumen:** datos registrados, decisiones y, cuando aplique, detalles de liquidación o periodos.
- **Finanzas y saldos:** sección disponible solo para los roles autorizados en ese expediente. Puede contener movimientos, conciliación y saldos.
- **Historial:** actuaciones, responsables y fechas. Puede incluir consultas, descargas y controles de acceso al activar **Incluir consultas, descargas y controles de acceso**. En expedientes no terminales también puede registrar una gestión o comunicación de seguimiento.

## 7. Módulo de incapacidades

El funcionario registra la incapacidad y adjunta el certificado. Complete las fechas de inicio y fin, el tipo de licencia y la entidad correspondiente según el formulario. Revise que los datos coincidan con el soporte médico.

El flujo contempla:

1. **Registro de incapacidad:** el solicitante completa la información y adjunta el certificado.
2. **Verificación de requisitos:** Talento Humano revisa el expediente.
3. **Resolución administrativa:** la autoridad competente registra los datos del acto y adjunta el acto firmado.
4. **Pago al funcionario:** Tesorería documenta la actuación de pago cuando corresponda.
5. **Transcripción y radicación ante EPS:** Talento Humano registra entidad, número, fecha y resultado de radicación.
6. **Subir comprobante:** el funcionario o Talento Humano incorpora el comprobante requerido para completar el cierre.

Los datos médicos tienen acceso restringido. Adjunte los documentos únicamente en el expediente correcto. El sistema registra las consultas y descargas de documentos sensibles.

## 8. Módulo de viáticos y viajes

El solicitante crea una **Solicitud de comisión**. Registre fecha de inicio y fin, objeto, destino, categoría y transporte; adjunte el soporte de solicitud. Asegúrese de que los datos coincidan con la comisión autorizada.

El flujo contempla:

1. **Solicitud de comisión:** la persona interesada crea el borrador, adjunta los soportes y lo envía.
2. **Autorización y liquidación:** Talento Humano selecciona una escala que corresponda a la categoría, destino y periodo; registra días con pernoctación, días sin pernoctación y transporte autorizado y adjunta la liquidación.
3. **Resolución de comisión:** la autoridad registra la resolución y se adjunta el acto firmado.
4. **Desembolso de viáticos:** Tesorería registra los movimientos financieros con soportes.
5. **Comprobante de informe:** el solicitante registra el informe de la comisión y completa la etapa que le corresponda.

La duración informativa cuenta días calendario inclusivos. Los días pagables se registran y verifican por separado. No suponga tarifas ni porcentajes: utilice la escala institucional vigente que figure en el sistema y confirme su fuente. El sistema registra movimientos, pero no ejecuta transferencias bancarias.

En **Finanzas y saldos**, Tesorería adjunta primero el soporte del tipo de movimiento y después registra el valor en pesos, fecha efectiva, referencia bancaria o comprobante y el soporte adjuntado. Se admiten pagos parciales. Conciliaciones y reintegros deben registrarse con sus evidencias y según las opciones habilitadas.

En incapacidades y recobros, el resumen financiero distingue valores solicitados, reconocidos, recuperados y pendientes. Talento Humano registra las radicaciones y seguimientos correspondientes; cuando aplique, incorpora el reconocimiento adicional con su soporte actualizado. Contabilidad registra sus controles y soportes de conciliación, gestión de saldos y cierre. Si se registra una recuperación después de conciliar, el expediente vuelve a requerir las evidencias de los controles contables. Los movimientos ya efectuados no se borran para corregir una diferencia: registre el movimiento y la evidencia que correspondan.

## 9. Módulo de vacaciones

El módulo permite solicitar y tramitar vacaciones, consultar los periodos y saldos disponibles y revisar el calendario, de acuerdo con el perfil y permisos del usuario. El cálculo de fechas necesita que estén cargados los festivos del año correspondiente; si faltan, solicite a Talento Humano o al administrador que los registre antes de programar.

### Solicitar vacaciones

1. Entre en **Vacaciones** y seleccione la opción para crear una solicitud.
2. Indique fecha de inicio y cantidad de días hábiles que desea disfrutar. El sistema calcula el último día, fecha de reintegro y periodo de causación aplicable.
3. Guarde el borrador, revise el cálculo y envíe la solicitud.
4. El jefe inmediato revisa y registra el visto bueno; luego Talento Humano valida saldos y posibles cruces.
5. La autoridad competente registra la resolución. Al completarse esta etapa, el sistema descuenta los días del periodo asignado.
6. Talento Humano registra el reintegro y cierra el expediente según la actuación correspondiente.

El sistema asigna primero el saldo del periodo más antiguo disponible. Revisa con cuidado la fecha de inicio y los días solicitados. Se bloquean los cruces con otras vacaciones, incapacidades, comisiones o compensatorios de la misma persona. El jefe inmediato no puede aprobar sus propias vacaciones; en ese caso interviene la autoridad que corresponda.

Durante el disfrute, Talento Humano puede registrar una suspensión; antes de iniciar, puede registrar un aplazamiento. Ambas novedades requieren soporte adjunto y se permiten una sola vez por expediente. Los días no disfrutados retornan al periodo correspondiente conforme al registro de la novedad.

El panel muestra alertas de inicio próximo, reintegro, acumulación de periodos y prescripción estimada. Las alertas no se envían por correo. El cálculo y algunos criterios de vacaciones todavía deben ser confirmados por Talento Humano con las fuentes institucionales antes de usarse como decisión oficial. El calendario requiere los festivos correctos y el perfil debe tener fecha de ingreso y dependencia actualizadas.

### Calendario y saldos de vacaciones

Use la pestaña **Calendario** para consultar programaciones visibles para su usuario. En el panel se muestran saldos y periodos disponibles cuando se cuenta con los datos necesarios. Si un saldo parece incorrecto, no tramite basándose en una estimación: solicite validar fecha de ingreso, historial de disfrute, festivos y periodos cargados.

Las herramientas administrativas para cargar saldos iniciales y editar festivos son funciones sensibles que deben usar únicamente los responsables autorizados y con soporte documental. La carga inicial de saldos debe corresponder a registros institucionales verificables.

## 10. Módulo de compensatorios

El módulo permite registrar tiempo trabajado, someter sus soportes a revisión, tramitar el reconocimiento expreso, solicitar el disfrute y registrar su autorización, programación y cierre. **Crear un registro de tiempo no genera saldo.** El reconocimiento y el disfrute requieren decisiones expresas y responsables autorizados.

El flujo es:

1. **Registro de tiempo trabajado:** el solicitante registra fecha, hora de inicio y fin, pausas, actividad y soporte.
2. **Revisión de soportes:** Talento Humano verifica los documentos y registra el resultado.
3. **Autorización de reconocimiento:** la autoridad competente registra minutos aprobados, referencia de regla y soporte.
4. **Solicitud de compensatorio:** el solicitante registra periodo solicitado, minutos y motivo.
5. **Validación de saldo y condiciones:** Talento Humano revisa saldo y requisitos configurados.
6. **Autorización del compensatorio:** la autoridad competente toma la decisión expresa.
7. **Programación y calendario:** Talento Humano registra la programación autorizada.
8. **Cierre y archivo:** Talento Humano completa el cierre con sus soportes.

La configuración provisional está deshabilitada para acreditar o descontar saldo. Las equivalencias, topes, plazos, requisitos y competencias deben contrastarse con el procedimiento oficial antes de habilitar reglas. Si una etapa indica que el flujo está bloqueado o que las reglas no están confirmadas, no registre el tiempo como saldo reconocido ni prometa una fecha de disfrute. Consulte a Talento Humano.

El **Calendario de compensatorios** presenta programaciones autorizadas y el saldo personal visible según permisos. No muestra registros pendientes como si ya estuvieran aprobados.

## 11. Hojas de vida

La opción **Hojas de vida** está disponible para administración y Talento Humano. Permite buscar personas por nombre o documento y filtrar por dependencia y tipo de vinculación. Al abrir un registro, hay pestañas para **Documentos** y **Ficha**.

En **Ficha**, complete o actualice los datos personales y laborales que correspondan: nombre, documento, dependencia, vinculación, cargo, profesión o nivel educativo, código, grado, fecha de ingreso, teléfono, correo institucional, resumen y condición de jefe inmediato. Revise la información y seleccione **Guardar cambios**.

En **Documentos**, elija la categoría, escriba título o descripción, seleccione el archivo y agregue observaciones si hacen falta. Las categorías incluyen hoja de vida, documento de identidad, títulos, tarjeta profesional, certificaciones laborales, actos de nombramiento y posesión, antecedentes, examen ocupacional, información bancaria y otros soportes. Seleccione **Subir documento** y confirme que aparezca en la lista. Use **Ver** o **Descargar** para consultar. Eliminar un documento solicita confirmación; hágalo solo cuando esté autorizado y el archivo sea incorrecto o duplicado.

Los datos de fecha de ingreso y dependencia se usan en la gestión de vacaciones. Manténgalos correctos y respaldados.

## 12. Usuarios y permisos

Esta sección solo está disponible para el administrador. Desde **Usuarios y permisos** puede consultar el directorio, registrar cuentas, editar perfiles, asignar roles, activar o desactivar usuarios y restablecer contraseñas.

### Registrar una cuenta

1. Complete nombre, usuario, dependencia y vinculación.
2. Registre los datos laborales requeridos para el uso de los módulos: documento, cargo, código, grado y fecha de ingreso. Marque **Es jefe inmediato** únicamente para la persona designada por la institución.
3. Defina una contraseña inicial segura de al menos 12 caracteres y confírmela.
4. Seleccione únicamente los roles necesarios para las funciones de la persona.
5. Guarde y comunique las credenciales de forma segura.

Para cambiar permisos, abra la cuenta, seleccione los roles correspondientes y guarde. Desactive una cuenta cuando ya no deba ingresar; no comparta ni reutilice sus credenciales. Al restablecer contraseña, entregue la nueva de forma segura y solicite a la persona cambiarla al ingresar. El sistema protege que no se desactive al último administrador activo.

La dependencia escrita debe ser consistente entre los perfiles y con la estructura institucional. El jefe de esa dependencia es quien recibe la revisión de vacaciones del equipo.

## 13. Procedimientos y parámetros institucionales

### Procedimientos

La sección **Procedimientos** permite consultar las etapas, responsables, documentos y controles aplicables a los distintos trámites. Úsela para identificar quién tiene la siguiente actuación y qué requiere una etapa. La versión asociada al expediente queda registrada y no cambia retroactivamente cuando se publica otra versión.

### Parámetros y normativa

Esta sección está restringida a los perfiles de administración autorizados. Permite registrar una nueva versión de un procedimiento, su fuente, páginas, referencia de aprobación y configuración; también permite agregar escalas de viáticos con categoría, destino, vigencia, tarifas con y sin pernoctación, fuente y aprobación.

Registre solo valores respaldados por la fuente oficial. El sistema conserva versiones anteriores y agrega nuevas versiones; no use la configuración para cambiar una regla sin la aprobación institucional. Los responsables, transiciones, plazos, documentos adicionales e hitos afectan el enrutamiento y deben revisarse con cuidado. La pantalla de compensatorios tiene protecciones para evitar que una configuración omita controles obligatorios.

Las tarifas no se precargan como valores legales. Confirme categoría, destino, vigencia, fuente y aprobación. Una escala debe cubrir la comisión y coincidir con los datos de la solicitud.

## 14. Auditoría y protección de la información

La opción **Auditoría** está disponible para administración. Muestra fecha y hora, usuario, acción, expediente y resultado. Use la paginación para recorrer los registros. El historial de cada expediente aporta el detalle de sus actuaciones; según permisos puede mostrar consultas, descargas y controles de acceso.

Los documentos se consultan mediante enlaces protegidos y el acceso queda registrado. No comparta enlaces, descargue soportes en dispositivos no autorizados ni reenvíe información sensible por canales personales. Para una necesidad de consulta, use el expediente y su cuenta institucional.

## 15. Mensajes frecuentes y qué hacer

| Mensaje o situación | Qué hacer |
|---|---|
| No se pudo conectar con el servidor | Seleccione **Reintentar conexión**. Si continúa, informe a soporte. |
| Acceso restringido | Verifique que ingresó con su cuenta; solicite al administrador revisar sus roles. |
| Falta un documento o campo | Lea el requisito de la etapa, complete el dato o adjunte el soporte en la categoría indicada y vuelva a intentar. |
| El expediente está en espera del responsable | Consulte el rol indicado en **Gestión de etapa**. No intente actuar con otra cuenta. |
| El expediente fue devuelto | Lea las observaciones del historial, corrija la etapa indicada, guarde y adjunte soportes corregidos antes de reenviar. |
| No se calcula una fecha de vacaciones | Verifique que el año tenga festivos cargados y que la fecha de ingreso y dependencia estén actualizadas. Solicite ayuda a Talento Humano. |
| No aparece saldo o no se permite avanzar en compensatorios | El registro de tiempo no concede saldo por sí mismo. Consulte las reglas confirmadas y la habilitación con Talento Humano. |
| Olvidó su contraseña | Solicite un restablecimiento al administrador. |
| Un expediente, documento o saldo parece incorrecto | No duplique ni altere el registro para corregirlo. Informe al responsable y solicite la actuación de corrección con su soporte. |

## 16. Buenas prácticas de trabajo

- Confirme el nombre del funcionario y el módulo antes de crear una solicitud.
- Registre información completa y verificable; use observaciones para explicar hechos concretos, no para sustituir campos requeridos.
- Adjunte cada soporte en su categoría y compruebe que sea legible, correcto y menor o igual a 8 MB.
- Guarde datos antes de avanzar una etapa. Revise la versión final de fechas, valores y documentos.
- Al devolver, describa qué debe cambiar y por qué; al subsanar, conserve el soporte anterior y añada la versión corregida.
- No use datos ficticios en expedientes reales ni considere los registros de prueba como decisiones institucionales.
- Cierre sesión y proteja los archivos descargados conforme a las reglas de la entidad.

## 17. Alcance de las decisiones y datos

El sistema registra trámites, decisiones, movimientos y soportes. No realiza pagos ni transferencias bancarias, no envía notificaciones por correo o SMS y no sustituye la firma de los actos requeridos. Los documentos y datos deben verificarse y conservarse de acuerdo con el procedimiento institucional.

En particular, el procedimiento de compensatorios y algunos supuestos de vacaciones necesitan validación institucional. Los parámetros provisionales no son una norma. Consulte la sección **Procedimientos** y a Talento Humano o a la autoridad competente antes de tomar una decisión cuando la fuente, el responsable o la regla aplicable no estén confirmados.
