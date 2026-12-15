# 3D, limitaciones y estado de verificación

## Reconstrucción 3D
Basada en dos fotografías: vista aérea (distribución en "C" alrededor de un patio con cancha, techos rojizos) y fachada (dos niveles,
paramento crema, franja rojiza con rótulo, ventanales de retícula fina, cerco de malla con columnas amarillas sobre muro de piedra,
olivos). **No se conocen** alturas, medidas, número de aulas ni la fachada de los demás lados: son aproximaciones coherentes.
Dirección, biblioteca, sala de profesores, aulas y áreas comunes son **representaciones conceptuales** (así se rotulan en pantalla).
La foto aérea tiene marca y rótulos de un mapa comercial: se usó solo como guía de trazado, no se publica ni se usa como textura.

## Versión 2 del recorrido 3D
Mejoras: ventanas y puertas con geometría real (marcos, travesaños, alféizares, dinteles, vidrio reflectante), galerías con columnas y
barandas en el segundo nivel, corredores techados, techos de teja con cumbrera, canaletas y bajantes, zaguán de acceso con puente,
portón y letrero institucional, cerco de piedra con malla y columnas amarillas, patio con cancha, tableros y aros, mástil con bandera,
bancas, olivos con follaje volumétrico, calle con postes, cables y farolas, nubes y cerros. Además: modo **Caminar** (primera persona
con colisiones) y **interiores conceptuales** (aula, dirección, biblioteca, sala de profesores) a los que se entra desde el panel.

## Qué se verificó y qué no
| Elemento | Estado |
|---|---|
| 58 pruebas automatizadas (usuarios, permisos, matrícula, matrícula rápida, portal, asistencia, evaluación, biblioteca, Excel, PDF, seguridad, páginas públicas) | ✔ pasan en SQLite **y en PostgreSQL 16 (UTF-8)** |
| Migraciones y carga de datos demo en PostgreSQL 16 | ✔ |
| Servidor real: 20 pantallas del panel, 6 descargas PDF/Excel, portada, recorrido, estáticos | ✔ respuestas correctas |
| Configuración de producción (`collectstatic` con manifiesto, `check --deploy`) | ✔ (solo aviso opcional HSTS preload) |
| PDF generado: revisado visualmente | ✔ |
| Escena 3D: la geometría se construye sin errores (probado en Node con Three.js r128) | ✔ |
| Escena 3D **renderizada y revisada visualmente** (Chromium sin pantalla con WebGL por software): exterior, patio, caminar, 4 interiores | ✔ |
| Rendimiento del 3D en celulares/PC modestos | ⚠ no medido: hay modo ligero (sin sombras ni reflejos) pero conviene probarlo en su equipo |
| Despliegue en Render + Neon | ⚠ **No realizado** (requiere sus cuentas). No hay URL pública todavía |
| Cloudinary (fotos persistentes) | ⚠ el backend carga, pero no se probó con una cuenta real |
| Interfaz en celulares/tablets | ⚠ diseñada responsive (Bootstrap), sin prueba en dispositivos |

## Alcance
Implementado: todos los módulos pedidos. Simplificaciones: capacidades y desempeños tienen modelo y admin pero sin carga masiva;
el "portal familiar" muestra asistencia y evaluaciones; la animación de entrada usa un *tween* propio (Three.js) en lugar de GSAP.
Las reglas de promoción/recuperación/permanencia del MINEDU **no están automatizadas**: deben configurarse y validarse con la normativa vigente.
