import unittest
from datetime import datetime, timezone
from pathlib import Path

from newsbrief.brief import contains_word, load_interests, normalize_title, score_item, select
from newsbrief.feeds import load_feeds, parse_feed, strip_html

FIXTURES = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 25, 4, 19, 39, tzinfo=timezone.utc)


class FeedTests(unittest.TestCase):
    def test_strip_html(self):
        self.assertEqual(strip_html("<p>用 <b>SQLite</b> 保存</p>"), "用 SQLite 保存")

    def test_parse_rss(self):
        items = parse_feed(FIXTURES / "sample-rss.xml")
        self.assertEqual(len(items), 3)
        self.assertEqual(items[0].source, "示例 RSS")
        self.assertEqual(items[0].title, "Python 课程笔记")
        self.assertEqual(items[0].published, datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc))

    def test_parse_atom_and_unescape(self):
        items = parse_feed(FIXTURES / "sample-atom.xml")
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].link, "https://example.test/sqlite")
        self.assertEqual(items[0].summary, "用 SQLite 保存课堂数据。")

    def test_load_folder(self):
        items = load_feeds(FIXTURES)
        self.assertEqual(len(items), 5)


class BriefTests(unittest.TestCase):
    def setUp(self):
        self.items = load_feeds(FIXTURES)
        self.interests = load_interests(FIXTURES / "interests.txt")

    def test_title_scores_more_than_summary(self):
        item = next(i for i in self.items if i.title == "Python 课程笔记" and i.source == "示例 RSS")
        row = score_item(item, self.interests)
        # 标题 python：3*3=9；摘要 python：3
        self.assertEqual(row.score, 12)

    def test_window_threshold_and_dedup(self):
        chosen, stats = select(
            self.items,
            self.interests,
            now=NOW,
            hours=72,
            threshold=3,
        )
        titles = [row.item.title for row in chosen]
        self.assertEqual(titles, ["Python 课程笔记", "SQLite 入门"])
        self.assertEqual(stats["read"], 5)
        self.assertEqual(stats["outside_window"], 1)
        self.assertEqual(stats["below_threshold"], 1)
        self.assertEqual(stats["duplicates"], 1)
        kept = chosen[0].item
        self.assertEqual(kept.source, "示例 Atom")

    def test_sql_does_not_match_sqlite(self):
        self.assertTrue(contains_word("learn sqlite today", "sqlite"))
        self.assertFalse(contains_word("learn sqlite today", "sql"))
        self.assertTrue(contains_word("fix slow sql today", "sql"))

    def test_normalize_title(self):
        self.assertEqual(normalize_title("Python 课程笔记!"), normalize_title("python课程笔记"))

    def test_below_threshold_excluded(self):
        chosen, stats = select(
            self.items,
            self.interests,
            now=NOW,
            hours=72,
            threshold=20,
        )
        self.assertEqual(chosen, [])
        self.assertGreaterEqual(stats["below_threshold"], 1)


if __name__ == "__main__":
    unittest.main()
