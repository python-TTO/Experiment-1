# Data parsing from Word tables
from __future__ import annotations

from typing import Dict, List, Sequence

import pandas as pd
from docx import Document


# Column names used in the output DataFrame
COL_ADD = "添加剂组合"
COL_DIAM = "长磨磨斑直径（mm）"
COL_PB = "PB"
COL_PD = "PD"


def _normalize(text: str) -> str:
    """Normalize header text for robust matching."""
    if text is None:
        return ""
    text = text.strip().lower()
    # Remove common separators/punctuations to tolerate multi-line or styled headers.
    for ch in [" ", "\t", "\n", "\r", "-", "_", "—", "–", "/", "\\", "：", ":", "（", "）", "(", ")", "[", "]"]:
        text = text.replace(ch, "")
    return text


def _match_col(header: str) -> str | None:
    """Map a normalized header to a standard column name."""
    if not header:
        return None
    if "添加剂组合" in header or "添加剂组合名称" in header:
        return COL_ADD
    if "长磨磨斑直径" in header or "磨斑直径" in header:
        return COL_DIAM
    if "pb" in header:
        return COL_PB
    if "pd" in header:
        return COL_PD
    return None


def _build_header_map(headers: Sequence[str]) -> Dict[str, int]:
    mapped: Dict[str, int] = {}
    for j, h in enumerate(headers):
        col = _match_col(_normalize(h))
        if col and col not in mapped:
            mapped[col] = j
    return mapped


def _extract_from_table(table) -> List[Dict[str, str]]:
    records: List[Dict[str, str]] = []

    header_row_idx = None
    col_map: Dict[str, int] = {}

    for i, row in enumerate(table.rows):
        headers = [cell.text for cell in row.cells]
        mapped = _build_header_map(headers)
        # If the header is split across two rows, try combining row i and i+1.
        if not (COL_ADD in mapped and COL_DIAM in mapped) and i + 1 < len(table.rows):
            next_row = table.rows[i + 1]
            combined = []
            for c1, c2 in zip(row.cells, next_row.cells):
                combined.append(f"{c1.text} {c2.text}")
            mapped = _build_header_map(combined)
        if COL_ADD in mapped and COL_DIAM in mapped:
            header_row_idx = i
            col_map = mapped
            break

    if header_row_idx is None:
        # Try layout where first row is additive names and first column is property names.
        grid = [[cell.text.strip() for cell in row.cells] for row in table.rows]
        if not grid:
            return records
        header_row = grid[0]
        if header_row and "添加剂" in header_row[0]:
            # Map additive name by column.
            add_names = {}
            for j in range(1, len(header_row)):
                name = header_row[j].strip()
                if name:
                    add_names[j] = name

            # Find property rows for diameter / PB / PD.
            diam_row = None
            pb_row = None
            pd_row = None
            for i in range(1, len(grid)):
                label = _normalize(grid[i][0])
                if not label:
                    continue
                if "长磨磨斑" in label or "磨斑直径" in label:
                    diam_row = grid[i]
                elif "pb" in label:
                    pb_row = grid[i]
                elif "pd" in label:
                    pd_row = grid[i]

            if diam_row is None:
                return records

            for j, add_name in add_names.items():
                def safe_cell(row, idx):
                    if row is None or idx >= len(row):
                        return ""
                    return row[idx].strip()

                record = {
                    COL_ADD: add_name,
                    COL_DIAM: safe_cell(diam_row, j),
                    COL_PB: safe_cell(pb_row, j),
                    COL_PD: safe_cell(pd_row, j),
                }
                records.append(record)

        return records

    for row in table.rows[header_row_idx + 1 :]:
        cells = [cell.text.strip() for cell in row.cells]
        if not cells:
            continue

        def get_val(col_name: str) -> str:
            idx = col_map.get(col_name)
            if idx is None or idx >= len(cells):
                return ""
            return cells[idx].strip()

        add_name = get_val(COL_ADD)
        if not add_name:
            continue

        record = {
            COL_ADD: add_name,
            COL_DIAM: get_val(COL_DIAM),
            COL_PB: get_val(COL_PB),
            COL_PD: get_val(COL_PD),
        }
        records.append(record)

    return records


def read_docx_tables(docx_path: str) -> pd.DataFrame:
    """Read all tables from a Word file (path or file-like) and extract target columns."""
    doc = Document(docx_path)
    all_records: List[Dict[str, str]] = []
    for table in doc.tables:
        all_records.extend(_extract_from_table(table))

    df = pd.DataFrame(all_records, columns=[COL_ADD, COL_DIAM, COL_PB, COL_PD])
    if df.empty:
        return df

    df[COL_DIAM] = pd.to_numeric(df[COL_DIAM], errors="coerce")
    return df
