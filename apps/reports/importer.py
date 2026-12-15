"""Importación controlada de estudiantes desde Excel: validar → vista previa → confirmar → transacción."""
import re
from datetime import date, datetime

from openpyxl import load_workbook

from apps.students.models import DocType, Student

COLUMNS = ["tipo_documento", "documento", "nombres", "apellido_paterno", "apellido_materno",
           "fecha_nacimiento", "sexo"]


def _parse_date(v):
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, str):
        for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(v.strip(), fmt).date()
            except ValueError:
                pass
    return None


def parse_students(file):
    """Devuelve (filas_válidas, errores, error_global). No escribe nada en la base de datos."""
    try:
        wb = load_workbook(file, read_only=True, data_only=True)
    except Exception:
        return [], [], "El archivo no es un Excel (.xlsx) válido."
    ws = wb.active
    rows_iter = ws.iter_rows(values_only=True)
    header = next(rows_iter, None)
    if not header:
        return [], [], "El archivo está vacío."
    header = [str(h or "").strip().lower() for h in header]
    missing = [c for c in COLUMNS if c not in header]
    if missing:
        return [], [], "Faltan columnas obligatorias: " + ", ".join(missing)
    idx = {c: header.index(c) for c in COLUMNS}
    valid, errors, seen = [], [], set()
    for n, row in enumerate(rows_iter, start=2):
        if row is None or all(v in (None, "") for v in row):
            continue
        g = lambda c: (row[idx[c]] if idx[c] < len(row) else None)  # noqa
        tdoc = str(g("tipo_documento") or "DNI").strip().upper()
        doc = re.sub(r"\.0$", "", str(g("documento") or "").strip().upper())
        data = {"doc_type": tdoc, "doc_number": doc, "first_name": str(g("nombres") or "").strip(),
                "paternal_surname": str(g("apellido_paterno") or "").strip(),
                "maternal_surname": str(g("apellido_materno") or "").strip(),
                "birth_date": _parse_date(g("fecha_nacimiento")),
                "sex": str(g("sexo") or "").strip().upper()[:1]}
        errs = []
        if tdoc not in dict(DocType.choices):
            errs.append("tipo_documento inválido (DNI, CE u OTRO)")
        if tdoc == "DNI" and not re.fullmatch(r"\d{8}", doc):
            errs.append("DNI debe tener 8 dígitos")
        if not doc:
            errs.append("documento vacío")
        if not data["first_name"] or not data["paternal_surname"]:
            errs.append("nombres y apellido paterno son obligatorios")
        if data["birth_date"] is None:
            errs.append("fecha_nacimiento inválida (use DD/MM/AAAA)")
        elif data["birth_date"] > date.today():
            errs.append("fecha_nacimiento futura")
        if data["sex"] not in ("M", "F"):
            errs.append("sexo debe ser M o F")
        key = (tdoc, doc)
        if key in seen:
            errs.append("documento repetido en el archivo")
        elif Student.objects.filter(doc_type=tdoc, doc_number=doc).exists():
            errs.append("ya existe en el sistema (duplicado)")
        seen.add(key)
        if errs:
            errors.append({"row": n, "name": f"{data['paternal_surname']} {data['first_name']}", "errors": errs})
        else:
            valid.append({**data, "birth_date": data["birth_date"].isoformat()})
    return valid, errors, None
