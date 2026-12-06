from dataclasses import replace
import pytest
import requests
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

def test_タグがNoneのとき_NotionMissingPropertyErrorが発生する(base_item):
    with pytest.raises(notion_client.NotionMissingPropertyError):
        replace(base_item, tag=None)

def test_必須項目が空のとき_日付と現場と項目名がエラーメッセージに入る(base_item):
    with pytest.raises(notion_client.NotionMissingPropertyError) as e:
        replace(base_item, count=None)
    assert "15日" in str(e.value)
    assert "タイトル" in str(e.value)
    assert "人数" in str(e.value)

def test_現場名が空のとき_日付と項目名がエラーメッセージに入る(base_item):
    with pytest.raises(notion_client.NotionMissingPropertyError) as e:
        replace(base_item, title=None)
    assert "15日" in str(e.value)
    assert "現場" in str(e.value)

def test_空の項目が複数あるとき_全部がエラーメッセージに入る(base_item):
    with pytest.raises(notion_client.NotionMissingPropertyError) as e:
        replace(base_item, tag=None, count=None)
    assert "社名" in str(e.value)
    assert "人数" in str(e.value)

def test_残業が空でも_エラーにならない(base_item):
    assert replace(base_item, overtime=None).overtime is None

def test_extract_textで必須項目が空の行が複数あるとき_全部の行をまとめて知らせる(base_json):
    row2 = {"properties": {**base_json[0]["properties"],
                           "日付": {"date": {"start": "2026-01-20"}},
                           "人数": {"number": None}}}
    row3 = {"properties": {**base_json[0]["properties"],
                           "日付": {"date": {"start": "2026-01-25"}},
                           "社名": {"multi_select": []}}}
    with pytest.raises(notion_client.NotionMissingPropertyError) as e:
        notion_client.extract_text(base_json + [row2, row3])
    assert "20日" in str(e.value) and "人数" in str(e.value)
    assert "25日" in str(e.value) and "社名" in str(e.value)

def test_200のとき_正常にレスポンスを返す(mock_response):
    mock_response.status_code = 200

    result = notion_client.NotionClient._handle_response(mock_response)

    assert result is mock_response

def test_400のとき_NotionConfigErrorが発生する(mock_response):
    mock_response.status_code = 400

    with pytest.raises(notion_client.NotionConfigError) as e:
        notion_client.NotionClient._handle_response(mock_response)
    assert str(e.value) != ""

def test_401のとき_NotionConfigErrorが発生する(mock_response):
    mock_response.status_code = 401

    with pytest.raises(notion_client.NotionConfigError):
        notion_client.NotionClient._handle_response(mock_response)

def test_404のとき_NotionDatabaseNotFoundErrorが発生する(mock_response):
    mock_response.status_code = 404

    with pytest.raises(notion_client.NotionDatabaseNotFoundError) as e:
        notion_client.NotionClient._handle_response(mock_response)
    assert isinstance(e.value, notion_client.NotionDataError)

def test_429のとき_NotionRateLimitErrorが発生する(mock_response):
    mock_response.status_code = 429

    with pytest.raises(notion_client.NotionRateLimitError):
        notion_client.NotionClient._handle_response(mock_response)

def test_500のとき_NotionServerErrorが発生する(mock_response):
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


def test_通信エラーのとき_元の例外をつないでNotionTransientErrorが発生する(dummy_client):
    original = requests.exceptions.ConnectionError("接続できない")
    with patch("requests.post", side_effect=original):
        with pytest.raises(notion_client.NotionTransientError) as e:
            dummy_client._fetch_raw({})
    assert e.value.__cause__ is original

def test_ページ数の上限に達しても続きがあるとき_NotionPageLimitErrorが発生する(dummy_client, mock_response):
    mock_response.status_code = 200
    mock_response.json.return_value = {"results": [], "has_more": True, "next_cursor": "next"}
    with patch("requests.post", return_value=mock_response) as post:
        with pytest.raises(notion_client.NotionPageLimitError):
            dummy_client._fetch_raw({})
    assert post.call_count == notion_client.MAX_PAGE

def test_ちょうど上限のページ数で終わるとき_エラーにならない(dummy_client, mock_response):
    mock_response.status_code = 200
    pages = [{"results": [{"n": i}], "has_more": i < notion_client.MAX_PAGE - 1, "next_cursor": "c"}
             for i in range(notion_client.MAX_PAGE)]
    mock_response.json.side_effect = pages
    with patch("requests.post", return_value=mock_response):
        result = dummy_client._fetch_raw({})
    assert len(result) == notion_client.MAX_PAGE

def test_トークンが空のとき_NotionConfigErrorが発生する():
    with pytest.raises(notion_client.NotionConfigError):
        notion_client.NotionClient("", "db")

def test_データベースIDが空のとき_NotionConfigErrorが発生する():
    with pytest.raises(notion_client.NotionConfigError):
        notion_client.NotionClient("token", "")
