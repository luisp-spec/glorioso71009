# Base de datos

Normalizada, con claves primarias/foráneas, índices y restricciones. Migraciones en `apps/*/migrations/`.
**Importante:** la base PostgreSQL debe estar en codificación **UTF-8** (Neon lo está por defecto).

```mermaid
erDiagram
  USER ||--o{ AUDIT_LOG : genera
  USER ||--o| TEACHER : "perfil"
  USER ||--o| GUARDIAN : "perfil"
  USER ||--o{ NOTIFICATION : recibe
  ACADEMIC_YEAR ||--o{ PERIOD : contiene
  ACADEMIC_YEAR ||--o{ SECTION : abre
  GRADE ||--o{ SECTION : tiene
  STUDENT ||--o{ ENROLLMENT : "se matricula"
  SECTION ||--o{ ENROLLMENT : agrupa
  ACADEMIC_YEAR ||--o{ ENROLLMENT : en
  STUDENT ||--o{ STUDENT_GUARDIAN : tiene
  GUARDIAN ||--o{ STUDENT_GUARDIAN : tiene
  AREA ||--o{ COMPETENCY : tiene
  COMPETENCY ||--o{ CAPACITY : tiene
  COMPETENCY ||--o{ PERFORMANCE : "por grado"
  GRADE ||--o{ PERFORMANCE : de
  TEACHER ||--o{ TEACHING_ASSIGNMENT : dicta
  SECTION ||--o{ TEACHING_ASSIGNMENT : recibe
  AREA ||--o{ TEACHING_ASSIGNMENT : "opcional"
  ENROLLMENT ||--o{ EVALUATION : recibe
  COMPETENCY ||--o{ EVALUATION : evalua
  PERIOD ||--o{ EVALUATION : en
  ENROLLMENT ||--o{ AREA_CONCLUSION : tiene
  ENROLLMENT ||--o{ ATTENDANCE : registra
  SECTION ||--o{ SCHEDULE_SLOT : horario
  BOOK ||--o{ LOAN : prestado
  STUDENT ||--o{ LOAN : solicita
```
(Se visualiza en GitHub o en cualquier visor Mermaid.) Además: `INSTITUTION` (singleton), `EVENT`, `TOUR_POINT`.

## Restricciones relevantes
| Tabla | Restricción |
|---|---|
| Student | única (`doc_type`,`doc_number`); DNI = 8 dígitos; sin fecha futura; control de posible duplicado por nombres+fecha |
| Guardian | única (`doc_type`,`doc_number`) cuando hay documento |
| Teacher | única (`doc_type`,`doc_number`) |
| StudentGuardian | única (`student`,`guardian`) |
| Enrollment | única (`student`,`academic_year`); la sección debe pertenecer al año; capacidad máxima por sección |
| Section | única (`academic_year`,`grade`,`letter`) |
| Period | única (`academic_year`,`order`) |
| Evaluation | única (`enrollment`,`competency`,`period`); nivel ∈ {AD,A,B,C} |
| Attendance | única (`enrollment`,`date`); estados P/T/F/J |
| Book | `inventory_code` único; préstamo solo si hay ejemplares disponibles |
| TeachingAssignment | única (`teacher`,`section`,`area`) |

`on_delete=PROTECT` en relaciones históricas (estudiante→matrícula, competencia→evaluación) para no perder historial.
Índices en apellidos de estudiante, (periodo, nivel), (fecha, estado) y (año, estado de matrícula).

## Catálogo curricular
`seed_curriculum` carga 9 áreas y 28 competencias base de Educación Primaria. **Verifíquelas con el CNEB / Programa Curricular
vigente del MINEDU**; son editables desde *Gestión académica*. Capacidades y desempeños tienen modelo y administración
(`/administracion-django/`) pero no se cargan datos por defecto.
