from dataclasses import dataclass


@dataclass
class Repository:
    full_name: str
    description: str = ""
    language: str = ""
    stars: int = 0
    forks: int = 0
    today_stars: int | None = None
    updated: str = ""
    url: str = ""
    readme_text: str = ""
    summary: str = ""

    def to_row(self) -> dict[str, object]:
        row: dict[str, object] = {
            "仓库": self.full_name,
            "描述": self.description,
            "简要简介": self.summary,
            "语言": self.language,
            "Star 总数": self.stars,
            "Fork 数": self.forks,
        }
        if self.today_stars is not None:
            row["今日新增 Star"] = self.today_stars
        if self.updated:
            row["最近更新"] = self.updated
        row["链接"] = self.url or f"https://github.com/{self.full_name}"
        return row
