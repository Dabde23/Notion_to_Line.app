from dataclasses import replace
import pytest
import notion_client
from unittest.mock import patch, MagicMock

@pytest.fixture
def mock_response():
    mock = MagicMock()
    return mock

@pytest.fixture
def dummy_client():
    client = notion_client.NotionClient("dummy_token", "dummy_db_id")
    return client

@pytest.fixture
def base_item():
    return notion_client.ScheduleItem(
        title="タイトル",
        tag="タグ",
        is_night_work=False,
        expenses=None,
        day=15,
        count=4
        )

@pytest.fixture
def base_json():
    raw_json = [{"properties": {
        "現場": {"title": [{"plain_text": "タイトル"}]},
        "社名": {"multi_select": [{"name": "タグ"}]},
        "夜勤": {"checkbox": False},
        "経費": {"rich_text": []},
        "日付": {"date": {"start": "2026-01-15"}},
        "人数": {"number": 4}
         }
    }]
        
    return raw_json

def test_タグがNoneのとき_NotionDataErrorが発生する(base_item):
    with pytest.raises(notion_client.NotionDataError):
        none_tag = [replace(base_item, tag=None)]

def test_200のとき_正常にレスポンスを返す(mock_response):
    mock_response.status_code = 200

    result = notion_client.NotionClient._handle_response(mock_response)

    assert result is mock_response

def test_400のとき_NotionConfigErrorが発生する(mock_response):
    mock_response.status_code = 400

    with pytest.raises(notion_client.NotionConfigError):
        notion_client.NotionClient._handle_response(mock_response)

def test_401のとき_NotionConfigErrorが発生する(mock_response):
    mock_response.status_code = 401

    with pytest.raises(notion_client.NotionConfigError):
        notion_client.NotionClient._handle_response(mock_response)

def test_404のとき_NotionConfigErrorが発生する(mock_response):
    mock_response.status_code = 404

    with pytest.raises(notion_client.NotionDataError):
        notion_client.NotionClient._handle_response(mock_response)

def test_429のとき_NotionConfigErrorが発生する(mock_response):
    mock_response.status_code = 429

    with pytest.raises(notion_client.NotionRateLimitError):
        notion_client.NotionClient._handle_response(mock_response)

def test_500のとき_NotionConfigErrorが発生する(mock_response):
    mock_response.status_code = 500

    with pytest.raises(notion_client.NotionServerError):
        notion_client.NotionClient._handle_response(mock_response)

def test_結果が0件のとき_空のリストが返る(mock_response, dummy_client):
    mock_response.status_code = 200
    mock_response.json.return_value = {"results": [], "has_more": False}

    with patch("requests.post", return_value=mock_response):
        result = dummy_client.get_month_schedule(2026, 3)

    assert result == []
    
def test__build_queryに202612を渡したとき_end_monthが202701になる(dummy_client):
    query = dummy_client._build_query(2026, 12)
    assert query["filter"]["and"][1]["date"]["before"] == "2027-01-01"

def test__build_queryに202612を渡したとき_on_or_afterが20261201になる(dummy_client):
    query = dummy_client._build_query(2026, 12)
    assert query["filter"]["and"][0]["date"]["on_or_after"] == "2026-12-01"

def test_extract_textにjsonを渡したとき_必要なテキストだけを抽出したリストを作る(base_json):
    text_list = notion_client.extract_text(base_json)
    assert text_list[0].title == "タイトル"
    assert text_list[0].tag == "タグ"
    assert text_list[0].day == 15
    assert text_list[0].is_night_work == False
    assert text_list[0].count == 4

def test_get_month_scheduleを呼び出したとき_渡したjsonから必要な値を抽出したlistを返す(dummy_client, base_json, mock_response, base_item):
    mock_response.status_code = 200
    mock_response.json.return_value = {"results": base_json, "has_more": False}

    with patch("requests.post", return_value=mock_response):
        result = dummy_client.get_month_schedule(2026, 1)

    assert result[0] == base_item


def test_extract_textで残業に値があるとき_残業が取り出される(base_json):
    base_json[0]["properties"]["残業"] = {"number": 1.5}
    assert notion_client.extract_text(base_json)[0].overtime == 1.5

def test_extract_textで残業がnullのとき_Noneになりエラーにならない(base_json):
    base_json[0]["properties"]["残業"] = {"number": None}
    assert notion_client.extract_text(base_json)[0].overtime is None

def test_extract_textで残業のプロパティが無いとき_Noneになりエラーにならない(base_json):
    assert "残業" not in base_json[0]["properties"]
    assert notion_client.extract_text(base_json)[0].overtime is None
