import processor
import notion_api
from dataclasses import replace
import pytest

@pytest.fixture
def base_item():
    return notion_api.ScheduleItem(
        site="タイトル",
        company="タグ",
        is_night_work=False,
        expenses="経費",
        day=15,
        count=4
        )

def test_空のとき_予定はありませんが返る():
    grouped_data = {}
    result = processor.format_plain_text(grouped_data)
    assert result == "予定はありません"

def test_夜勤のとき_出力に夜勤が追記される(base_item):
    night_work = [replace(base_item, is_night_work=True)]
    result = processor.format_plain_text(processor.group_by_company(night_work))
    assert "（夜勤）" in result

def test_経費がNoneのとき_経費欄が無記(base_item):
    none_expenses = [replace(base_item, expenses=None)]
    result = processor.format_plain_text(processor.group_by_company(none_expenses))
    assert "経費" not in result

def test_残業が整数のとき_小数点なしで表示される(base_item):
    items = [replace(base_item, expenses=None, overtime=2.0)]
    result = processor.format_plain_text(processor.group_by_company(items))
    assert "15日  タイトル  4人  残業:2時間" in result

def test_残業が小数のとき_そのまま表示される(base_item):
    items = [replace(base_item, expenses=None, overtime=1.5)]
    result = processor.format_plain_text(processor.group_by_company(items))
    assert "残業:1.5時間" in result

def test_残業がNoneまたは0のとき_表示されない(base_item):
    for value in (None, 0, 0.0, -1):
        items = [replace(base_item, overtime=value)]
        result = processor.format_plain_text(processor.group_by_company(items))
        assert "残業" not in result

def test_夜勤と残業があるとき_夜勤の後ろに残業が付き経費は次の行(base_item):
    items = [replace(base_item, is_night_work=True, overtime=2.0)]
    result = processor.format_plain_text(processor.group_by_company(items))
    assert "15日  タイトル  4人（夜勤）  残業:2時間\n  経費: 経費" in result

def test_現場別の合計_同じ現場は日をまたいで合算し出現順に並ぶ(base_item):
    items = [
        replace(base_item, site="A邸", day=3, count=4),
        replace(base_item, site="B邸", day=5, count=3),
        replace(base_item, site="A邸", day=6, count=2),
    ]
    result = processor.format_plain_text(processor.group_by_company(items))
    assert "◆合計:9人\nA邸:6人\nB邸:3人" in result

def test_現場別の合計_別の会社の同じ現場名は別に数える(base_item):
    items = [
        replace(base_item, company="X社", site="A邸", count=4),
        replace(base_item, company="Y社", site="A邸", count=2),
    ]
    result = processor.format_plain_text(processor.group_by_company(items))
    assert "◆合計:4人\nA邸:4人" in result
    assert "◆合計:2人\nA邸:2人" in result

def test_現場別の合計_現場名の前後の空白は同じ現場として数える(base_item):
    items = [
        replace(base_item, site="A邸 ", count=4),
        replace(base_item, site=" A邸", count=2),
    ]
    result = processor.format_plain_text(processor.group_by_company(items))
    assert "◆合計:6人\nA邸:6人" in result
    assert "15日  A邸   4人" in result

def test_指示書の出力例と完全に一致する(base_item):
    items = [
        replace(base_item, company="エス企画", site="A邸", day=3, count=4, is_night_work=True, expenses=None, overtime=2.0),
        replace(base_item, company="エス企画", site="B邸", day=5, count=3, expenses="駐車場", overtime=None),
        replace(base_item, company="エス企画", site="A邸", day=6, count=2, expenses=None, overtime=1.5),
    ]
    expected = (
        "■ エス企画\n"
        "3日  A邸  4人（夜勤）  残業:2時間\n"
        "5日  B邸  3人\n"
        "  経費: 駐車場\n"
        "6日  A邸  2人  残業:1.5時間\n"
        "\n"
        "◆合計:9人\n"
        "A邸:6人\n"
        "B邸:3人"
    )
    assert processor.get_final_text(items) == expected

def test_残業が計算誤差のある値のとき_短く表示される(base_item):
    items = [replace(base_item, expenses=None, overtime=0.1 + 0.2)]
    result = processor.format_plain_text(processor.group_by_company(items))
    assert "残業:0.3時間" in result
