# Exportación e importación de Excel

## Exportar
*Reportes y Excel* → elija el reporte → **Descargar Excel**. Archivos: `estudiantes.xlsx`, `docentes.xlsx`, `matriculas.xlsx`,
`asistencias.xlsx`, `evaluaciones.xlsx`, `reportes_academicos.xlsx`, `estadisticas.xlsx`. Incluyen encabezado institucional, filtros
automáticos, anchos ajustados, filas alternadas y panel fijo. Cada descarga se audita. El evaluador externo no puede exportar.

## Importar estudiantes
Rol: superadministrador o administrativo. Menú *Importar estudiantes* (o desde la lista de estudiantes).
1. **Descargue la plantilla.** Columnas obligatorias: `tipo_documento` (DNI/CE/OTRO), `documento`, `nombres`, `apellido_paterno`,
   `apellido_materno`, `fecha_nacimiento` (DD/MM/AAAA), `sexo` (M/F).
2. **Suba el archivo (.xlsx, máx. 5 MB).** Se validan columnas, formatos (DNI de 8 dígitos, fechas), repetidos dentro del archivo y
   duplicados contra la base.
3. **Vista previa:** si hay errores se listan por fila y **no se puede confirmar** (no se guarda nada).
4. **Confirmar:** se guarda todo en una **transacción atómica** (todo o nada) y queda registrado en auditoría.
