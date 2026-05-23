import processor
import notion_client
from dataclasses import replace
import pytest

@pytest.fixture
def base_item():
    return notion_client.ScheduleItem(
        title="タイトル",
        tag="タグ",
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
    result = processor.format_plain_text(processor.group_by_tag(night_work))
    assert "（夜勤）" in result

def test_経費がNoneのとき_経費欄が無記(base_item):
    none_expenses = [replace(base_item, expenses=None)]
    result = processor.format_plain_text(processor.group_by_tag(none_expenses))
    assert "経費" not in result

def test_タグがNoneのとき_NotionDataErrorが出る(base_item):
    none_tag = [replace(base_item, tag=None)]
    with pytest.raises(notion_client.NotionDataError):
        processor.group_by_tag(none_tag)