# Despliegue gratuito: GitHub + Neon + Render

> Condiciones verificadas el 13/12/2026 en la documentación oficial. **Pueden cambiar**: revíselas antes de publicar.

## Limitaciones del plan gratuito
**Render (web service Free)**
- Se **duerme tras 15 min sin tráfico**; el primer acceso tarda ~1 minuto.
- 750 horas de instancia gratuitas al mes por workspace; si se agotan, se suspende hasta el mes siguiente.
- Sistema de archivos **efímero**: lo subido al disco se pierde al reiniciar/redeplegar (por eso la base va en Neon y las fotos en Cloudinary).
- Render puede reiniciar el servicio en cualquier momento.

**Neon (Free)**
- 1 GB de almacenamiento por proyecto; si se supera, las escrituras fallan hasta liberar espacio.
- 100 CU-horas de cómputo por proyecto al mes; el cómputo se **suspende tras 5 min** de inactividad (reanuda en milisegundos).
- Historial de restauración corto (~6 horas): **haga respaldos propios** (*Administración → Respaldo*).

## Pasos
1. **GitHub:** cree un repositorio y suba este proyecto (`.gitignore` ya excluye secretos y la base local).
2. **Neon:** cree un proyecto, copie la *connection string* (incluye `sslmode=require`).
3. **Render:** *New → Blueprint* y elija el repositorio (usa `render.yaml`), o *New → Web Service* con:
   - Build: `./build.sh` · Start: `gunicorn config.wsgi:application`
4. En *Environment* de Render defina: `DATABASE_URL` (de Neon), `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`,
   `DJANGO_SUPERUSER_PASSWORD` (12+ caracteres), y opcionalmente `DEMO_PASSWORD` (carga datos ficticios y cuentas demo) y
   `CLOUDINARY_URL`. `SECRET_KEY` se genera sola.
5. Al terminar el despliegue, Render le asigna una URL `https://<nombre>.onrender.com`. **Esa es la URL pública** (no hay dominio propio).
6. Ingrese con el superadministrador, complete *Configuración*, cree año escolar, periodos y secciones.

## Para producción real con datos de menores
El plan gratuito sirve para demostración y pruebas. Para datos reales conviene un plan que no se duerma, respaldos automáticos y
una revisión de seguridad/legal (Ley 29733 y su reglamento). Este proyecto aplica buenas prácticas pero **no afirma cumplimiento legal certificado**.
