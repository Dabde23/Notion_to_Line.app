from dataclasses import replace
import pytest
import notion_client
import processor
from unittest.mock import patch, MagicMock

@pytest.fixture
def mock_response():
    mock = MagicMock()
    return mock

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