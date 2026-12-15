# Portal público y matrícula (versión 2)

## Portal para usuarios externos
Páginas **sin iniciar sesión**: portada con animación 3D, **Anuncios**, **Plano y ubicación** (plano referencial interactivo + mapa
si la institución configura latitud/longitud), **Recorrido 3D**.
Con **cuenta de visitante** (cualquiera puede crearla en *Crear cuenta*): **Consultas** (el personal responde y el visitante ve la
respuesta), **Pre-inscripción** (solicitud de vacante) y **Solicitar acceso al sistema** (para docentes, personal o apoderados reales).

El visitante **no** ve estudiantes, docentes, matrículas ni reportes: el servidor responde 403 y el dashboard lo envía a su cuenta.

## Flujo de pre-inscripción → matrícula
1. El visitante envía la solicitud (datos del estudiante y del apoderado, grado deseado). **No es una matrícula.**
2. Personal autorizado (superadmin, director, administrativo) la ve en *Página web → Pre-inscripciones*.
3. Pulsa **Matricular**: se abre la *Matrícula rápida* con los datos precargados; los revisa y confirma.
4. Todo se guarda en una sola transacción (estudiante + apoderado + matrícula). La solicitud pasa a *Atendida* y el visitante recibe un aviso.

## Matrícula: quién puede hacerla
Superadministrador, Director y Personal administrativo: matrícula rápida (estudiante nuevo), matrícula de estudiante existente,
alta/edición de estudiantes y apoderados, importación desde Excel. Docentes, apoderados, evaluador externo y visitantes no.

## Contenido y límites
Los anuncios los redacta la institución (el sistema no inventa noticias). Las consultas tienen límite de 5 por hora y usuario.
No incluya datos sensibles de menores en consultas.
