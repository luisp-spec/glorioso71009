# Roles y permisos

| Módulo | Superadmin | Director | Administrativo | Docente | Apoderado | Evaluador | Visitante |
|---|---|---|---|---|---|---|---|
| Dashboard | ✔ | ✔ | ✔ | ✔ (sus secciones) | → portal familiar | ✔ (lectura) | — |
| Estudiantes (alta/edición/baja) | ✔ total | ✔ | ✔ | ver solo **sus** secciones | — | ver | — |
| Matrículas y **Matrícula rápida** | ✔ | ✔ | ✔ | — | — | ver | — |
| Docentes/personal y asignaciones | ✔ | ver | ✔ | — | — | ver | — |
| Apoderados (alta/vínculo) | ✔ | ✔ | ✔ | — | — | ver | — |
| Años, periodos, secciones, áreas, competencias | ✔ | ver | ver | — | — | ver | — |
| Evaluaciones | ✔ | ver | ver | ✔ **solo** secciones/áreas asignadas | — | ver | — |
| Asistencia | ✔ | ver | ✔ | ✔ solo sus secciones | — | ver | — |
| Horarios / calendario | ✔ | ver (calendario: edita) | edita | ver | — | ver | — |
| Biblioteca | ✔ | ver | ✔ | ver | — | ver | — |
| Reportes, PDF y Excel | ✔ | ✔ | ✔ | — | — | **no exporta** | — |
| Importar desde Excel | ✔ | ✔ | ✔ | — | — | — | — |
| Página web: consultas, pre-inscripciones, anuncios | ✔ | ✔ | ✔ (anuncios y consultas también) | — | — | — | — |
| Portal público: consultas y pre-inscripción propias | — | — | — | — | — | — | ✔ |
| Usuarios, auditoría, configuración, respaldo | ✔ | — | — | — | — | — | — |
| Portal familiar | — | — | — | — | ✔ solo sus estudiantes vinculados y autorizados | — | — |

## Reglas de seguridad
- **Registro público** ⇒ cuenta de **Visitante** (activa pero **sin acceso al sistema académico**). Puede usar el portal público (consultas, pre-inscripción) y *solicitar acceso*; solo el superadministrador aprueba y asigna un rol real. Rechazar esa solicitud no bloquea la cuenta de visitante.
- El rol **Superadministrador** no se puede asignar ni modificar desde la interfaz; se crea por consola (`createsuperuser`) o con
  `ensure_superadmin`. Ningún usuario, ni el propio superadministrador, puede editar esas cuentas desde la web.
- El **evaluador externo** no puede escribir: un *middleware* bloquea cualquier método distinto de GET (salvo cerrar sesión).
- Cada consulta filtra por rol en el servidor (un docente no ve estudiantes de otras secciones, aunque conozca la URL).
- Eliminación definitiva de estudiantes: solo superadministrador y solo si no tiene matrículas; el resto es baja lógica.
- Todo queda en la **auditoría** (usuario, acción, objeto, antes→después, IP).
