"""Exportação do relatório para .xlsx (openpyxl) ou .pdf (fpdf2).

Dependências OPCIONAIS — instale só se for exportar:
    pip install -r requirements-export.txt

A escolha do formato é pela extensão do arquivo em --out:
    --out roteiro.md     → Markdown (padrão, sem dependências)
    --out roteiro.xlsx   → planilha (precisa de openpyxl)
    --out roteiro.pdf    → PDF       (precisa de fpdf2)
"""
from __future__ import annotations

import re
import unicodedata

from .data import INTEREST_LABELS
from .models import Plan


class ExportError(RuntimeError):
    """Falha de exportação (dependência ausente ou dado faltando)."""


def export_path_format(out: str) -> str:
    """Detecta o formato pela extensão: 'xlsx', 'pdf' ou 'md'."""
    low = out.lower()
    if low.endswith(".xlsx"):
        return "xlsx"
    if low.endswith(".pdf"):
        return "pdf"
    return "md"


def save_report(report_md: str, out: str, plan: Plan | None = None) -> None:
    """Salva o relatório no formato indicado pela extensão de `out`."""
    fmt = export_path_format(out)
    if fmt == "xlsx":
        if plan is None:
            raise ExportError(
                "Exportar .xlsx exige o roteiro estruturado; use .pdf ou .md "
                "com --ai-full.")
        to_xlsx(plan, out)
    elif fmt == "pdf":
        to_pdf(report_md, out)
    else:
        with open(out, "w", encoding="utf-8") as f:
            f.write(report_md)


# ---------------------------------------------------------------------------
# XLSX (openpyxl)
# ---------------------------------------------------------------------------
def to_xlsx(plan: Plan, out: str) -> None:
    try:
        from openpyxl import Workbook  # type: ignore[import-untyped]
        from openpyxl.styles import (  # type: ignore[import-untyped]
            Alignment, Font, PatternFill)
    except ImportError as e:
        raise ExportError(
            "openpyxl não instalado. Rode: pip install -r requirements-export.txt"
        ) from e

    r, m = plan.request, plan.money
    cur = r.currency
    dest = plan.dest_place.name if plan.dest_place else r.destination.title()

    wb = Workbook()
    head_fill = PatternFill("solid", fgColor="2F5496")
    head_font = Font(bold=True, color="FFFFFF")
    title_font = Font(bold=True, size=14, color="2F5496")

    def _section(ws, row, text):
        c = ws.cell(row=row, column=1, value=text)
        c.font = title_font
        return row + 1

    def _table(ws, row, headers, rows):
        for j, h in enumerate(headers, 1):
            c = ws.cell(row=row, column=j, value=h)
            c.fill, c.font = head_fill, head_font
        for i, data in enumerate(rows, 1):
            for j, val in enumerate(data, 1):
                ws.cell(row=row + i, column=j, value=val)
        return row + len(rows) + 2

    # --- Aba Resumo ---------------------------------------------------------
    ws = wb.active
    ws.title = "Resumo"
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 48
    row = _section(ws, 1, f"✈️ Roteiro {dest}")
    interests = ", ".join(INTEREST_LABELS.get(i, i) for i in r.interests)
    when = r.depart_date + (f" → {r.return_date}" if r.return_date else " (só ida)")
    info = [
        ("Origem", r.origin), ("Destino", dest), ("Período", when),
        ("Dias / Noites", f"{r.days} / {r.nights}"),
        ("Viajantes", r.travelers), ("Estilo", r.style),
        ("Interesses", interests), ("Moeda", cur),
        ("Distância (km)", round(plan.distance_km)),
    ]
    for k, v in info:
        ws.cell(row=row, column=1, value=k).font = Font(bold=True)
        ws.cell(row=row, column=2, value=v)
        row += 1

    # --- Aba Financeiro -----------------------------------------------------
    wf = wb.create_sheet("Financeiro")
    wf.column_dimensions["A"].width = 32
    wf.column_dimensions["B"].width = 22
    finance: list[tuple[str, object]] = []
    if not r.lodging_paid:
        finance += [("Voos (estimado)", round(plan.flight_cost, 2)),
                    ("Hotel (estimado)", round(plan.hotel_cost, 2))]
    else:
        finance.append(("Voos/Hospedagem", "já pagos"))
    finance += [
        (f"Gasto em solo ({r.days}d × {r.travelers}p)", round(plan.onground_cost, 2)),
        ("Reserva de emergência (15%)", round(plan.emergency, 2)),
        ("TOTAL estimado", round(plan.total_cost, 2)),
        ("Orçamento informado", round(r.budget, 2)),
        ("Saldo", round(r.budget - plan.total_cost, 2)),
    ]
    _table(wf, 1, ["Item", f"Valor ({cur})"], finance)

    # --- Aba Roteiro --------------------------------------------------------
    wr = wb.create_sheet("Roteiro")
    for col, w in (("A", 16), ("B", 40), ("C", 18), ("D", 12)):
        wr.column_dimensions[col].width = w
    rows = []
    for day in plan.itinerary:
        if not day["items"]:
            rows.append((day["label"], "Dia livre", "", ""))
            continue
        for it in day["items"]:
            rows.append((day["label"], it["name"], it["kind"],
                         "⭐" * min(it["rating"], 5)))
    _table(wr, 1, ["Dia", "Local", "Categoria", "Relevância"],
           rows or [("—", "Sem atrações", "", "")])
    wr.cell(row=1, column=2).alignment = Alignment(horizontal="left")

    wb.save(out)


# ---------------------------------------------------------------------------
# PDF (fpdf2) — renderiza o Markdown do relatório de forma simples e legível
# ---------------------------------------------------------------------------
_EMOJI_RE = re.compile(
    "[" "\U0001F000-\U0001FAFF" "\U00002600-\U000027BF"
    "\U0001F1E6-\U0001F1FF" "\U00002190-\U000021FF"
    "\U00002B00-\U00002BFF" "\U0000FE0F" "]+")


def _latin1(text: str) -> str:
    """fpdf2 com fonte padrão só aceita latin-1: remove emojis e normaliza."""
    text = _EMOJI_RE.sub("", text)
    text = (text.replace("≈", "~").replace("–", "-").replace("—", "-")
            .replace("“", '"').replace("”", '"').replace("’", "'")
            .replace("•", "-").replace("…", "..."))
    return text.encode("latin-1", "replace").decode("latin-1").rstrip()


def to_pdf(report_md: str, out: str) -> None:
    try:
        from fpdf import FPDF
        from fpdf.enums import XPos, YPos
    except ImportError as e:
        raise ExportError(
            "fpdf2 não instalado. Rode: pip install -r requirements-export.txt"
        ) from e

    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(15, 15, 15)
    pdf.add_page()

    def cell(text: str, size: int, bold: str = "", h: int = 6):
        pdf.set_font("Helvetica", bold, size)
        # new_x=LMARGIN garante que a próxima linha comece na margem esquerda.
        pdf.multi_cell(0, h, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    for raw in report_md.splitlines():
        stripped = _latin1(raw).strip()

        if not stripped:
            pdf.ln(3)
            continue
        if set(stripped) <= {"-", "|", " ", ":"}:   # separadores de tabela/linha
            continue

        if stripped.startswith("### "):
            cell(stripped[4:], 12, "B", 7); pdf.ln(1); continue
        if stripped.startswith("## "):
            pdf.ln(2); cell(stripped[3:], 14, "B", 8); pdf.ln(1); continue
        if stripped.startswith("# "):
            cell(stripped[2:], 18, "B", 10); pdf.ln(2); continue

        # Tabela Markdown → texto com separador
        if stripped.startswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            cell("  -  ".join(c for c in cells if c), 10); continue

        # Bullets / citações / texto normal
        clean = re.sub(r"[*_`>]", "", stripped)
        clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", clean)  # [txt](url) -> txt
        if stripped.startswith(("- ", "* ", "  - ")):
            cell("- " + clean.lstrip("-* ").strip(), 11)
        else:
            cell(clean, 11)

    pdf.output(out)
