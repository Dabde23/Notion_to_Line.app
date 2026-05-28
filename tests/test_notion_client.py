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
        expenses="経費",
        day=15,
        count=4
        )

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