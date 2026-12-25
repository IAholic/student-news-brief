"""按兴趣词打分、去重，并写成 Markdown 简报。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .feeds import Item

PUNCT_RE = re.compile(r"[^0-9a-z\u4e00-\u9fff]+")


@dataclass
class Interest:
    word: str
    weight: int


@dataclass
class Scored:
    item: Item
    score: int
    hits: list[str]


def load_interests(path: Path) -> list[Interest]:
    interests: list[Interest] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        word = parts[0]
        weight = 1
        if len(parts) >= 2:
            weight = int(parts[1])
        if weight < 1:
            raise ValueError(f"权重必须是正整数: {line}")
        interests.append(Interest(word, weight))
    if not interests:
        raise ValueError(f"兴趣词文件是空的: {path}")
    return interests


def contains_word(text: str, word: str) -> bool:
    """英文兴趣词按整词匹配，避免 sql 误中 sqlite。中文仍按包含匹配。"""
    if re.fullmatch(r"[0-9a-z][0-9a-z+.#-]*", word):
        pattern = r"(?<![0-9a-z])" + re.escape(word) + r"(?![0-9a-z])"
        return re.search(pattern, text) is not None
    return word in text


def score_item(item: Item, interests: list[Interest]) -> Scored:
    title = item.title.lower()
    summary = item.summary.lower()
    score = 0
    hits: list[str] = []
    for interest in interests:
        word = interest.word.lower()
        gained = 0
        where: list[str] = []
        if contains_word(title, word):
            gained += interest.weight * 3
            where.append("标题")
        if contains_word(summary, word):
            gained += interest.weight
            where.append("摘要")
        if gained:
            score += gained
            hits.append(f"{interest.word}({'/'.join(where)})")
    return Scored(item, score, hits)


def normalize_title(title: str) -> str:
    return PUNCT_RE.sub("", title.lower())


def in_window(item: Item, now: datetime, hours: float | None) -> bool:
    if hours is None:
        return True
    if item.published is None:
        return False
    start = now - timedelta(hours=hours)
    return start <= item.published <= now + timedelta(minutes=5)


def select(
    items: list[Item],
    interests: list[Interest],
    *,
    now: datetime,
    hours: float | None,
    threshold: int,
) -> tuple[list[Scored], dict[str, int]]:
    stats = {
        "read": len(items),
        "outside_window": 0,
        "below_threshold": 0,
        "duplicates": 0,
    }
    scored: list[Scored] = []
    for item in items:
        if not in_window(item, now, hours):
            stats["outside_window"] += 1
            continue
        row = score_item(item, interests)
        if row.score < threshold:
            stats["below_threshold"] += 1
            continue
        scored.append(row)

    best: dict[str, Scored] = {}
    for row in scored:
        key = normalize_title(row.item.title)
        old = best.get(key)
        if old is None:
            best[key] = row
            continue
        stats["duplicates"] += 1
        if row.score > old.score:
            best[key] = row
        elif row.score == old.score:
            old_time = old.item.published or datetime.min.replace(tzinfo=timezone.utc)
            new_time = row.item.published or datetime.min.replace(tzinfo=timezone.utc)
            if new_time > old_time:
                best[key] = row

    chosen = list(best.values())
    chosen.sort(
        key=lambda row: (
            -row.score,
            -(row.item.published.timestamp() if row.item.published else 0),
            row.item.title,
        )
    )
    return chosen, stats


def format_time(dt: datetime | None) -> str:
    if dt is None:
        return "时间未知"
    local = dt.astimezone(timezone(timedelta(hours=8)))
    return local.strftime("%Y-%m-%d %H:%M") + " 北京时间"


def render(
    chosen: list[Scored],
    stats: dict[str, int],
    *,
    now: datetime,
    hours: float | None,
    threshold: int,
    limit: int | None,
) -> str:
    shown = chosen if limit is None else chosen[:limit]
    window = "不限时间" if hours is None else f"最近 {hours:g} 小时"
    lines = [
        "# 学生新闻简报",
        "",
        f"- 截止时间：{format_time(now)}",
        f"- 时间范围：{window}",
        f"- 入选分数：至少 {threshold} 分",
        f"- 读到 {stats['read']} 条，时间范围外 {stats['outside_window']} 条，分数不够 {stats['below_threshold']} 条，标题重复去掉 {stats['duplicates']} 条，入选 {len(chosen)} 条",
        "",
    ]
    if not shown:
        lines.append("没有符合条件的条目。")
        lines.append("")
        return "\n".join(lines)
    for i, row in enumerate(shown, 1):
        item = row.item
        lines.append(f"## {i}. {item.title}")
        lines.append("")
        lines.append(f"- 来源：{item.source}")
        lines.append(f"- 时间：{format_time(item.published)}")
        lines.append(f"- 分数：{row.score}（{'，'.join(row.hits)}）")
        if item.link:
            lines.append(f"- 链接：{item.link}")
        if item.summary:
            snippet = item.summary if len(item.summary) <= 160 else item.summary[:157] + "..."
            lines.append(f"- 摘要：{snippet}")
        lines.append("")
    if limit is not None and len(chosen) > limit:
        lines.append(f"还有 {len(chosen) - limit} 条入选，但超过了 --limit {limit}，没有列出。")
        lines.append("")
    return "\n".join(lines)
