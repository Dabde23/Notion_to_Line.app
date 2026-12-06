import requests
import line_client
import pytest
from unittest.mock import patch, MagicMock

@pytest.fixture
def dummy_client():
   client = line_client.LineClient("dummy_token", "dummy_user_id")
   return client

@pytest.fixture
def mock_response():
    mock = MagicMock()
    return mock

def test_文字数が上限以内のとき_正常に送信される(dummy_client, mock_response):
    text = "a" * dummy_client.MAX_TEXT_LENGTH
    mock_response.status_code = 200
    with patch("requests.post", return_value=mock_response):
        dummy_client.send_message(text)

def test_文字数が上限を越えていたとき_LineMessageErrorが発生する(dummy_client):
    text = "a" * (dummy_client.MAX_TEXT_LENGTH + 1)
    with pytest.raises(line_client.LineMessageError):
        dummy_client.send_message(text)

def test_postが失敗したとき_LineTransientErrorが発生する(dummy_client):
    text = "a"
    with patch("requests.post", side_effect=requests.exceptions.RequestException):
        with pytest.raises(line_client.LineTransientError):
            dummy_client.send_message(text)

def test_400のとき_LineConfigErrorが発生する(mock_response):
    mock_response.status_code = 400

    with pytest.raises(line_client.LineConfigError):
        line_client.LineClient._handle_response(mock_response)

def test_401のとき_LineConfigErrorが発生する(mock_response):
    mock_response.status_code = 401

    with pytest.raises(line_client.LineConfigError):
        line_client.LineClient._handle_response(mock_response)

def test_500のとき_LineServerErrorが発生する(mock_response):
    mock_response.status_code = 500

    with pytest.raises(line_client.LineServerError):
        line_client.LineClient._handle_response(mock_response)




def test_400のとき_エラーメッセージが空でない(mock_response):
    mock_response.status_code = 400

    with pytest.raises(line_client.LineConfigError) as e:
        line_client.LineClient._handle_response(mock_response)
    assert str(e.value) != ""

def test_通信エラーのとき_元の例外をつないでLineTransientErrorが発生する(dummy_client):
    original = requests.exceptions.ConnectionError("接続できない")
    with patch("requests.post", side_effect=original):
        with pytest.raises(line_client.LineTransientError) as e:
            dummy_client.send_message("a")
    assert e.value.__cause__ is original
