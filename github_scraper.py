"""
GitHub 仓库信息爬虫
用法：
  python3 github_scraper.py                     # 爬今日 Trending
  python3 github_scraper.py --user torvalds     # 爬某用户所有仓库
  python3 github_scraper.py --lang python --since weekly
"""

import argparse
import re
import sys
from datetime import datetime
from urllib.parse import quote

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from scrapling.fetchers import Fetcher

HEADER_FILL = PatternFill("solid", start_color="24292E")
HEADER_FONT = Font(bold=True, color="FFFFFF", name="Arial", size=10)
CELL_FONT   = Font(name="Arial", size=10)
ALT_FILL    = PatternFill("solid", start_color="F6F8FA")
LINK_FONT   = Font(name="Arial", size=10, color="0969DA", underline="single")

fetcher = Fetcher()

def fetch(url):
    try:
        page = fetcher.get(url, stealthy_headers=True, follow_redirects=True)
        if page and page.status == 200:
            return page
    except Exception as e:
        print(f"  ⚠ 请求失败：{e}")
    return None

def el(selectors):
    """从 Selectors 列表取第一个 Selector，没有返回 None"""
    return selectors[0] if selectors else None

def txt(selectors):
    """取第一个元素的文本"""
    e = el(selectors)
    return e.get_all_text(strip=True) if e else ""

def attr(selectors, name):
    """取第一个元素的属性"""
    e = el(selectors)
    return e.attrib.get(name, "") if e else ""


def scrape_trending(language="", since="daily"):
    lang_path = f"/{quote(language)}" if language else ""
    url = f"https://github.com/trending{lang_path}?since={since}"
    print(f"📡 抓取 Trending：{url}")
    page = fetch(url)
    if not page:
        return []

    repos = []
    for repo in page.css("article.Box-row"):
        try:
            full_name = attr(repo.css("h2 a"), "href").strip("/")
            description = txt(repo.css("p"))
            lang = txt(repo.css('[itemprop="programmingLanguage"]'))
            stars_text = txt(repo.css("a[href$='/stargazers']")).replace(",", "")
            stars = int(re.sub(r"[^\d]", "", stars_text) or 0)
            forks_text = txt(repo.css("a[href$='/forks']")).replace(",", "")
            forks = int(re.sub(r"[^\d]", "", forks_text) or 0)
            today_raw = txt(repo.css("span.d-inline-block.float-sm-right"))
            today_stars = re.sub(r"[^\d,]", "", today_raw).replace(",", "")
            if full_name:
                repos.append({
                    "仓库":        full_name,
                    "描述":        description,
                    "语言":        lang,
                    "Star 总数":   stars,
                    "Fork 数":     forks,
                    "今日新增 ⭐": int(today_stars) if today_stars else 0,
                    "链接":        f"https://github.com/{full_name}",
                })
        except Exception as e:
            print(f"  ⚠ 解析失败：{e}")
    print(f"  ✅ 共获取 {len(repos)} 个仓库")
    return repos


def scrape_user_repos(username):
    print(f"📡 抓取用户仓库：{username}")
    repos, page_num = [], 1
    while True:
        url = f"https://github.com/{username}?page={page_num}&tab=repositories"
        page = fetch(url)
        if not page:
            break
        items = page.css("li[itemprop='owns']")
        if not items:
            break
        for item in items:
            try:
                name = txt(item.css("a[itemprop='name codeRepository']"))
                desc = txt(item.css("p[itemprop='description']"))
                lang = txt(item.css("span[itemprop='programmingLanguage']"))
                stars = int(re.sub(r"[^\d]", "", txt(item.css("a[href$='/stargazers']")).replace(",", "")) or 0)
                forks = int(re.sub(r"[^\d]", "", txt(item.css("a[href$='/forks']")).replace(",", "")) or 0)
                updated = attr(item.css("relative-time"), "datetime")
                if name:
                    repos.append({
                        "仓库":     f"{username}/{name}",
                        "描述":     desc,
                        "语言":     lang,
                        "Star 总数": stars,
                        "Fork 数":  forks,
                        "最近更新": updated[:10] if updated else "",
                        "链接":     f"https://github.com/{username}/{name}",
                    })
            except Exception as e:
                print(f"  ⚠ 解析失败：{e}")
        print(f"  第 {page_num} 页：{len(items)} 个")
        if not el(page.css("a.next_page")):
            break
        page_num += 1
    print(f"  ✅ 共获取 {len(repos)} 个仓库")
    return repos


def to_excel(data, title, filename):
    if not data:
        print("⚠ 没有数据可写入")
        return

    wb = Workbook()
    ws = wb.active
    ws.title = "仓库数据"
    headers = list(data[0].keys())
    last_col = get_column_letter(len(headers))

    ws.merge_cells(f"A1:{last_col}1")
    ws["A1"] = f"GitHub 数据导出 — {title}   （{datetime.now().strftime('%Y-%m-%d %H:%M')}）"
    ws["A1"].font = Font(bold=True, size=13, name="Arial", color="24292E")
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=2, column=col, value=h)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 22

    for row_idx, record in enumerate(data, 3):
        alt = (row_idx % 2 == 0)
        for col_idx, (key, value) in enumerate(record.items(), 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            if key == "链接" and value:
                cell.hyperlink = value
                cell.font = LINK_FONT
                cell.value = "🔗 打开"
            else:
                cell.font = CELL_FONT
                if alt:
                    cell.fill = ALT_FILL
            cell.alignment = Alignment(vertical="center", wrap_text=(key == "描述"))
        ws.row_dimensions[row_idx].height = 18

    col_widths = {"仓库": 35, "描述": 55, "语言": 14, "Star 总数": 12,
                  "Fork 数": 10, "今日新增 ⭐": 14, "最近更新": 13, "链接": 10}
    for col_idx, h in enumerate(headers, 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = col_widths.get(h, 15)

    ws.freeze_panes = "A3"
    ws.auto_filter.ref = f"A2:{last_col}{len(data) + 2}"

    ws2 = wb.create_sheet("统计")
    ws2["A1"], ws2["B1"] = "指标", "数值"
    ws2["A1"].font = ws2["B1"].font = Font(bold=True, name="Arial")
    star_col = get_column_letter(headers.index("Star 总数") + 1) if "Star 总数" in headers else None
    rows = [("总仓库数", len(data))]
    if star_col:
        sr = f"仓库数据!{star_col}3:{star_col}{len(data)+2}"
        rows += [("总 Star 数", f"=SUM({sr})"),
                 ("平均 Star 数", f"=AVERAGE({sr})"),
                 ("最高 Star 数", f"=MAX({sr})")]
    rows.append(("导出时间", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    for r, (k, v) in enumerate(rows, 2):
        ws2[f"A{r}"], ws2[f"B{r}"] = k, v
        ws2[f"A{r}"].font = ws2[f"B{r}"].font = Font(name="Arial", size=10)
    ws2.column_dimensions["A"].width = 16
    ws2.column_dimensions["B"].width = 22

    wb.save(filename)
    print(f"\n✅ 已保存：{filename}  （{len(data)} 条数据）")


def main():
    parser = argparse.ArgumentParser(description="GitHub 仓库爬虫")
    parser.add_argument("--user",  help="爬某用户所有仓库，例：--user torvalds")
    parser.add_argument("--lang",  help="过滤语言，例：--lang python")
    parser.add_argument("--since", default="daily", choices=["daily","weekly","monthly"])
    parser.add_argument("--output", help="输出文件名")
    args = parser.parse_args()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M")

    if args.user:
        data = scrape_user_repos(args.user)
        title = f"{args.user} 的仓库"
        filename = args.output or f"github_{args.user}_{timestamp}.xlsx"
    else:
        data = scrape_trending(language=args.lang or "", since=args.since)
        title = f"Trending（{args.since}）{' — ' + args.lang if args.lang else ''}"
        filename = args.output or f"github_trending_{timestamp}.xlsx"

    if data:
        to_excel(data, title, filename)
    else:
        print("❌ 未获取到数据")
        sys.exit(1)

if __name__ == "__main__":
    main()
