# Sistema Integral de Gestión Académica — Glorioso 71009

Aplicación web (Django + PostgreSQL) para la Institución Educativa Primaria **Glorioso 71009**, Santa Lucía, Lampa, Puno.
Incluye gestión de estudiantes, matrículas, docentes, apoderados, evaluación por competencias (AD/A/B/C), asistencia,
horarios, biblioteca, reportes PDF/Excel, importación controlada desde Excel, auditoría, roles y una presentación 3D con
recorrido virtual.

> **Aviso:** sistema académico **independiente**. No es SIAGIE ni plataforma oficial del MINEDU. La reconstrucción 3D es una
> **visualización referencial** hecha a partir de dos fotografías; no es un plano técnico ni una réplica certificada, y los
> ambientes interiores son conceptuales.

## Inicio rápido en su computadora (Windows / Linux / Mac) — sin instalar PostgreSQL

En local el sistema usa **SQLite automáticamente** (no necesita configurar nada). PostgreSQL solo se usa al publicar.

```bash
python -m venv venv
venv\Scripts\activate            # Windows   (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_curriculum                         # áreas y competencias base
python manage.py createsuperuser                         # su cuenta de superadministrador
python manage.py seed_demo --password "UnaClaveDemo#2026"   # (opcional) datos FICTICIOS + cuentas demo
python manage.py runserver
```
Abra http://127.0.0.1:8000/ . Pruebas: `python manage.py test apps --settings=config.settings.test`

### Cuentas de demostración (solo si ejecutó `seed_demo`)
La contraseña es la que usted escribió en `--password` (no hay contraseñas predeterminadas).

| Usuario | Rol | Qué puede hacer |
|---|---|---|
| `visitante_demo` | Visitante (usuario externo) | Portal público: consultas y pre-inscripción; sin acceso al sistema |
| `evaluador` | Evaluador externo | Solo consultar datos ficticios; no modifica ni exporta |
| `director_demo` | Director | Supervisión, reportes y **matrícula** |
| `docente_demo` | Docente | Asistencia y evaluaciones de **su** sección (1° A) |
| `administrativo_demo` | Personal administrativo | Estudiantes, matrículas, importación |
| `apoderado_demo` | Apoderado | Portal familiar: solo su estudiante vinculado |

Todos los estudiantes, docentes y apoderados de la demo son inventados (documentos `DEMO-xxxx`).

## Estructura
```
config/           settings (base, dev, prod, test), urls, wsgi
apps/             accounts, core, audit, configuration, academics, students, guardians, teachers,
                  enrollment, evaluations, attendance, schedules, library, notifications, reports, virtual_tour
templates/        plantillas (base_panel, base_public, public/, módulos)
static/           css/app.css, js/app.js, js/school3d.js, vendor/ (Bootstrap, Chart.js, Three.js), img/
docs/             documentación completa (ver abajo)
build.sh, render.yaml, requirements.txt, .env.example
```
(`core` agrupa lo compartido: permisos, CRUD genérico, tablero, buscador. El resto sigue la lista de módulos pedida.)

## Documentación
1. [Arquitectura](docs/01_ARQUITECTURA.md)
2. [Base de datos y diagrama ER](docs/02_BASE_DE_DATOS.md)
3. [Roles y permisos](docs/03_ROLES_Y_PERMISOS.md)
4. [Manual de usuario](docs/04_MANUAL_USUARIO.md)
5. [Manual técnico](docs/05_MANUAL_TECNICO.md)
6. [Despliegue gratuito (GitHub + Render + Neon)](docs/06_DESPLIEGUE.md)
7. [Exportación e importación de Excel](docs/07_EXCEL.md)
8. [3D, limitaciones y estado de verificación](docs/08_3D_Y_LIMITACIONES.md)
9. [Portal público y matrícula](docs/09_PORTAL_PUBLICO_Y_MATRICULA.md)
