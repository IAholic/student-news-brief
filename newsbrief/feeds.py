"""用标准库解析 RSS 2.0 和 Atom。"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from xml.etree import ElementTree as ET

ATOM = "{http://www.w3.org/2005/Atom}"
TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")


@dataclass
class Item:
    source: str
    title: str
    link: str
    published: datetime | None
    summary: str


def strip_html(text: str) -> str:
    text = html.unescape(text or "")
    text = TAG_RE.sub(" ", text)
    return SPACE_RE.sub(" ", text).strip()


def parse_time(text: str | None) -> datetime | None:
    if not text:
        return None
    text = text.strip()
    try:
        dt = parsedate_to_datetime(text)
    except (TypeError, ValueError, IndexError):
        dt = None
    if dt is None:
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _text(node: ET.Element | None) -> str:
    if node is None or node.text is None:
        return ""
    return node.text.strip()


def _atom_link(entry: ET.Element) -> str:
    fallback = ""
    for link in entry.findall(f"{ATOM}link"):
        href = link.get("href") or ""
        rel = link.get("rel") or "alternate"
        if rel == "alternate" and href:
            return href
        if href and not fallback:
            fallback = href
    return fallback


def parse_feed(path: Path) -> list[Item]:
    root = ET.parse(path).getroot()
    tag = root.tag
    items: list[Item] = []
    if tag == "rss" or tag.endswith("rss"):
        channel = root.find("channel")
        if channel is None:
            return []
        source = _text(channel.find("title")) or path.stem
        for node in channel.findall("item"):
            title = strip_html(_text(node.find("title"))) or "(无标题)"
            link = _text(node.find("link"))
            published = parse_time(_text(node.find("pubDate")))
            summary = strip_html(_text(node.find("description")))
            items.append(Item(source, title, link, published, summary))
        return items
    if tag == f"{ATOM}feed" or tag == "feed":
        source = _text(root.find(f"{ATOM}title")) or _text(root.find("title")) or path.stem
        entries = root.findall(f"{ATOM}entry") or root.findall("entry")
        for node in entries:
            title = strip_html(_text(node.find(f"{ATOM}title")) or _text(node.find("title"))) or "(无标题)"
            link = _atom_link(node)
            published = parse_time(
                _text(node.find(f"{ATOM}published"))
                or _text(node.find(f"{ATOM}updated"))
                or _text(node.find("published"))
                or _text(node.find("updated"))
            )
            summary = strip_html(
                _text(node.find(f"{ATOM}summary"))
                or _text(node.find(f"{ATOM}content"))
                or _text(node.find("summary"))
            )
            items.append(Item(source, title, link, published, summary))
        return items
    raise ValueError(f"不认识的订阅格式: {path.name}")


def load_feeds(folder: Path) -> list[Item]:
    paths = sorted(p for p in folder.iterdir() if p.suffix.lower() in {".xml", ".rss", ".atom"})
    if not paths:
        raise FileNotFoundError(f"目录里没有订阅文件: {folder}")
    items: list[Item] = []
    for path in paths:
        items.extend(parse_feed(path))
    return items
