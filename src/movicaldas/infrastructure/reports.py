"""Formatos de exportación para totales agregados de la administración."""

import csv
from io import BytesIO, StringIO
from typing import Literal

from openpyxl import Workbook
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

ReportFormat = Literal["csv", "xlsx", "pdf"]
METRICS = {
    "users": "Usuarios registrados",
    "vehicles": "Vehículos registrados",
    "routes": "Rutas registradas",
    "active_trips": "Recorridos activos",
    "open_incidents": "Incidentes abiertos",
}


def report_bytes(counts: dict[str, int], output_format: ReportFormat) -> tuple[bytes, str]:
    """Genera filas numéricas sin direcciones de correo ni coordenadas."""
    rows = [(METRICS[key], value) for key, value in counts.items()]
    if output_format == "csv":
        csv_buffer = StringIO(newline="")
        writer = csv.writer(csv_buffer)
        writer.writerow(["Indicador", "Total"])
        writer.writerows(rows)
        return csv_buffer.getvalue().encode("utf-8-sig"), "text/csv"

    output = BytesIO()
    if output_format == "xlsx":
        workbook = Workbook()
        sheet = workbook.active
        if sheet is None:
            raise RuntimeError("No se pudo generar la hoja de indicadores.")
        sheet.title = "Indicadores"
        sheet.append(["Indicador", "Total"])
        for label, value in rows:
            sheet.append([label, value])
        sheet.column_dimensions["A"].width = 32
        workbook.save(output)
        return (
            output.getvalue(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    pdf = Canvas(output, pagesize=A4, pageCompression=1)
    pdf.setTitle("Indicadores MOVICALDAS")
    pdf.setFillColor(HexColor("#0F172A"))
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(48, 783, "MOVICALDAS | Indicadores")
    pdf.setFont("Helvetica", 12)
    for index, (label, value) in enumerate(rows):
        y = 730 - 27 * index
        pdf.drawString(48, y, label)
        pdf.drawRightString(A4[0] - 48, y, str(value))
    pdf.save()
    return output.getvalue(), "application/pdf"
