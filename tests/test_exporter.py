from io import BytesIO

from openpyxl import load_workbook

from github_scraper_web.exporter import repositories_to_excel
from github_scraper_web.models import Repository


def test_excel_contains_summary_and_hyperlink():
    content = repositories_to_excel(
        [
            Repository(
                full_name="owner/project",
                description="demo",
                summary="这是一个演示项目。",
                language="Python",
                stars=10,
                forks=2,
                url="https://github.com/owner/project",
            )
        ],
        "测试",
    )

    workbook = load_workbook(BytesIO(content))
    sheet = workbook["仓库数据"]
    headers = [cell.value for cell in sheet[2]]

    assert "简要简介" in headers
    assert sheet.cell(row=3, column=headers.index("简要简介") + 1).value == "这是一个演示项目。"
    assert sheet.cell(row=3, column=headers.index("链接") + 1).hyperlink.target == "https://github.com/owner/project"
