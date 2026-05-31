from datetime import datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .models import Repository


HEADER_FILL = PatternFill("solid", start_color="24292E")
HEADER_FONT = Font(bold=True, color="FFFFFF", name="Arial", size=10)
CELL_FONT = Font(name="Arial", size=10)
ALT_FILL = PatternFill("solid", start_color="F6F8FA")
LINK_FONT = Font(name="Arial", size=10, color="0969DA", underline="single")


def repositories_to_excel(repos: list[Repository], title: str) -> bytes:
    if not repos:
        raise ValueError("没有数据可写入")

    rows = [repo.to_row() for repo in repos]
    wb = Workbook()
    ws = wb.active
    ws.title = "仓库数据"
    headers = list(rows[0].keys())
    last_col = get_column_letter(len(headers))

    ws.merge_cells(f"A1:{last_col}1")
    ws["A1"] = f"GitHub 数据导出 - {title} ({datetime.now().strftime('%Y-%m-%d %H:%M')})"
    ws["A1"].font = Font(bold=True, size=13, name="Arial", color="24292E")
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=2, column=col, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 22

    for row_idx, record in enumerate(rows, 3):
        is_alt = row_idx % 2 == 0
        for col_idx, (key, value) in enumerate(record.items(), 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            if key == "链接" and value:
                cell.hyperlink = str(value)
                cell.font = LINK_FONT
                cell.value = "打开"
            else:
                cell.font = CELL_FONT
                if is_alt:
                    cell.fill = ALT_FILL
            cell.alignment = Alignment(vertical="center", wrap_text=key in {"描述", "简要简介"})
        ws.row_dimensions[row_idx].height = 24

    col_widths = {
        "仓库": 35,
        "描述": 55,
        "简要简介": 55,
        "语言": 14,
        "Star 总数": 12,
        "Fork 数": 10,
        "今日新增 Star": 14,
        "最近更新": 13,
        "链接": 10,
    }
    for col_idx, header in enumerate(headers, 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = col_widths.get(header, 15)

    ws.freeze_panes = "A3"
    ws.auto_filter.ref = f"A2:{last_col}{len(rows) + 2}"
    add_stats_sheet(wb, headers, len(rows))

    output = BytesIO()
    wb.save(output)
    return output.getvalue()


def add_stats_sheet(wb: Workbook, headers: list[str], count: int) -> None:
    ws = wb.create_sheet("统计")
    ws["A1"], ws["B1"] = "指标", "数值"
    ws["A1"].font = ws["B1"].font = Font(bold=True, name="Arial")
    rows: list[tuple[str, object]] = [("总仓库数", count)]
    if "Star 总数" in headers:
        star_col = get_column_letter(headers.index("Star 总数") + 1)
        star_range = f"仓库数据!{star_col}3:{star_col}{count + 2}"
        rows.extend(
            [
                ("总 Star 数", f"=SUM({star_range})"),
                ("平均 Star 数", f"=AVERAGE({star_range})"),
                ("最高 Star 数", f"=MAX({star_range})"),
            ]
        )
    rows.append(("导出时间", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    for row_idx, (key, value) in enumerate(rows, 2):
        ws[f"A{row_idx}"], ws[f"B{row_idx}"] = key, value
        ws[f"A{row_idx}"].font = ws[f"B{row_idx}"].font = Font(name="Arial", size=10)
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 22
