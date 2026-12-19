"""Write a reviewer-ready Excel workpaper: cover, sample, results matrix, exceptions and conclusion."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

DARK = "163300"
GREEN = "9FE870"
FAIL = "F8D7DA"


def _sheet(wb, title: str, df: pd.DataFrame, highlight_col: str | None = None, bad_values=("Fail",)):
    ws = wb.create_sheet(title)
    ws.append(list(df.columns))
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=DARK)
    for row in df.itertuples(index=False):
        ws.append([v.isoformat() if hasattr(v, "isoformat") else v for v in row])
    if highlight_col:
        col = list(df.columns).index(highlight_col) + 1
        for r in range(2, ws.max_row + 1):
            v = ws.cell(r, col).value
            if v in bad_values or (isinstance(v, str) and v.startswith("Not ")):
                for c in ws[r]:
                    c.fill = PatternFill("solid", fgColor=FAIL)
    for i, col in enumerate(df.columns, 1):
        width = max(len(str(col)), *(len(str(v)) for v in df[col].head(200))) if len(df) else len(col)
        ws.column_dimensions[get_column_letter(i)].width = min(60, width + 2)
    ws.freeze_panes = "A2"
    return ws


def write(path: str | Path, *, objective: str, plan, fingerprint: str, population_size: int,
          sample: pd.DataFrame, results: pd.DataFrame, conclusions: pd.DataFrame, attributes) -> Path:
    wb = Workbook()
    ws = wb.active; ws.title = "Cover"
    cover = [
        ("Control test workpaper", ""),
        ("Objective", objective),
        ("Prepared", datetime.now().strftime("%Y-%m-%d %H:%M")),
        ("Population size", population_size),
        ("Population SHA-256", fingerprint),
        ("Confidence", f"{plan.confidence:.0%}"),
        ("Tolerable deviation rate", f"{plan.tolerable_rate:.0%}"),
        ("Expected deviations", plan.expected_deviations),
        ("Sample size (statistical)", plan.size),
        ("Stratified by", plan.strata or "None (simple random)"),
        ("Random seed", plan.seed),
        ("Method", "Binomial attribute sampling; one-sided Clopper-Pearson upper deviation limit."),
    ]
    for k, v in cover:
        ws.append([k, v])
    ws["A1"].font = Font(bold=True, size=14, color=DARK)
    for r in range(2, ws.max_row + 1):
        ws.cell(r, 1).font = Font(bold=True)
    ws.column_dimensions["A"].width = 28; ws.column_dimensions["B"].width = 90
    for row in ws.iter_rows():
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")

    design = pd.DataFrame([{"attribute": a.code, "name": a.name, "description": a.description} for a in attributes])
    _sheet(wb, "Test design", design)
    _sheet(wb, "Sample", sample)
    matrix = results.pivot(index="case_id", columns="attribute", values="result").reset_index()
    ws_m = _sheet(wb, "Results matrix", matrix)
    for r in ws_m.iter_rows(min_row=2):
        for c in r[1:]:
            if c.value == "Fail":
                c.fill = PatternFill("solid", fgColor=FAIL)
    exc = results[results.result == "Fail"].merge(sample, on="case_id", how="left")
    _sheet(wb, "Exceptions", exc if len(exc) else pd.DataFrame({"note": ["No exceptions found"]}))
    concl = conclusions.copy()
    for c in ("sample_rate", "upper_limit", "tolerable_rate"):
        concl[c] = concl[c].map(lambda x: f"{x:.1%}" if pd.notna(x) else "")
    ws_c = _sheet(wb, "Conclusion", concl, highlight_col="conclusion")
    for r in range(2, ws_c.max_row + 1):
        if ws_c.cell(r, ws_c.max_column).value == "Operating effectively":
            ws_c.cell(r, ws_c.max_column).fill = PatternFill("solid", fgColor=GREEN)
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path
