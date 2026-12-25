"""命令行入口：python3 -m newsbrief data/feeds --interests data/interests.txt"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from .brief import load_interests, render, select
from .feeds import load_feeds, parse_time


def parse_now(text: str | None) -> datetime:
    if not text:
        return datetime.now(timezone.utc)
    dt = parse_time(text)
    if dt is None:
        raise ValueError(f"看不懂的时间: {text}")
    return dt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="从本地 RSS/Atom 文件生成一份按兴趣筛选的简报")
    parser.add_argument("feeds", help="存放 .xml / .rss / .atom 的目录")
    parser.add_argument("--interests", required=True, help="兴趣词文件，每行：词语 权重")
    parser.add_argument("--hours", type=float, default=72, help="只看最近多少小时，默认 72")
    parser.add_argument("--all-time", action="store_true", help="不按时间过滤")
    parser.add_argument("--now", help="把“现在”固定成这个时间，方便重复得到同样结果")
    parser.add_argument("--threshold", type=int, default=3, help="至少多少分才入选，默认 3")
    parser.add_argument("--limit", type=int, default=None, help="最多列出多少条")
    parser.add_argument("--out", help="把简报写到这个文件；不写则打印到屏幕")
    args = parser.parse_args(argv)

    try:
        items = load_feeds(Path(args.feeds))
        interests = load_interests(Path(args.interests))
        now = parse_now(args.now)
        hours = None if args.all_time else args.hours
        chosen, stats = select(
            items,
            interests,
            now=now,
            hours=hours,
            threshold=args.threshold,
        )
        text = render(
            chosen,
            stats,
            now=now,
            hours=hours,
            threshold=args.threshold,
            limit=args.limit,
        )
    except (OSError, ValueError) as exc:
        print(f"出错：{exc}", file=sys.stderr)
        return 2

    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0 if chosen else 1


if __name__ == "__main__":
    raise SystemExit(main())
