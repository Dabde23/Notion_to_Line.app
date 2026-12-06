import notion_client
import processor


def _page(company, site, day, count, night=False, expenses=None, overtime=None):
    # Notion API が返す1行ぶんの JSON の形
    props = {
        "現場": {"title": [{"plain_text": site}]},
        "社名": {"multi_select": [{"name": company}]},
        "夜勤": {"checkbox": night},
        "経費": {"rich_text": [{"plain_text": expenses}] if expenses else []},
        "日付": {"date": {"start": f"2026-12-{day:02d}"}},
        "人数": {"number": count},
        "残業": {"number": overtime},
    }
    return {"properties": props}


def test_NotionのJSONから最終テキストまでの出力全体が変わらない():
    # リファクタリングで出力が1文字も変わらないことを守るための固定テスト
    results = [
        _page("エス企画", "A邸", 3, 4, night=True, overtime=2.0),
        _page("北村工務店", "C団地", 4, 2, expenses="高速代 1200円"),
        _page("エス企画", "B邸", 5, 3, expenses="駐車場"),
        _page("エス企画", "A邸", 6, 2, overtime=1.5),
        _page("北村工務店", "C団地", 7, 3, night=True, expenses="材料", overtime=0.5),
        _page("北村工務店", "D邸 ", 8, 1, overtime=0),
        _page("エス企画", "A邸", 10, 1, overtime=0.1 + 0.2),
    ]
    expected = (
        "■ エス企画\n"
        "3日  A邸  4人（夜勤）  残業:2時間\n"
        "5日  B邸  3人\n"
        "  経費: 駐車場\n"
        "6日  A邸  2人  残業:1.5時間\n"
        "10日  A邸  1人  残業:0.3時間\n"
        "\n"
        "◆合計:10人\n"
        "A邸:7人\n"
        "B邸:3人\n"
        "----------\n"
        "■ 北村工務店\n"
        "4日  C団地  2人\n"
        "  経費: 高速代 1200円\n"
        "7日  C団地  3人（夜勤）  残業:0.5時間\n"
        "  経費: 材料\n"
        "8日  D邸   1人\n"
        "\n"
        "◆合計:6人\n"
        "C団地:5人\n"
        "D邸:1人"
    )
    items = notion_client.extract_text(results)
    assert processor.get_final_text(items) == expected
