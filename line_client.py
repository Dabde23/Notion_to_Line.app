import requests

CONNECT_TIMEOUT = 5
READ_TIMEOUT = 15
class LineClient:
    MAX_TEXT_LENGTH = 4900

    def __init__(self, token: str, user_id: str) -> None:
        self.token = token
        if not token:
            raise LineConfigError("トークンが見つかりません")
        self.user_id = user_id
        if not user_id:
            raise LineConfigError("ユーザーIDが見つかりません")
        self.url = "https://api.line.me/v2/bot/message/push"
        self.headers = self._make_headers()
    
    def _make_headers(self) -> dict[str, str]:
        headers = {
        "Authorization": f"Bearer {self.token}",
        "Content-Type": "application/json"
        }
        return headers

    def send_message(self, final_text: str) -> None:
        
        if len(final_text) <= self.MAX_TEXT_LENGTH:
            data = {
                "to": self.user_id,
                "messages": [
                    {
                        "type": "text",
                        "text": final_text
                    }
                ]
            }
        else:
            raise LineMessageError(len(final_text), self.MAX_TEXT_LENGTH)

        try:
            r = requests.post(self.url, headers=self.headers, json=data, timeout=(CONNECT_TIMEOUT, READ_TIMEOUT))
            self._handle_response(r)

        except requests.RequestException:
            raise LineTransientError()

    @staticmethod
    def _handle_response(response):
        if response.status_code == 400:
            raise LineConfigError()
        if response.status_code == 401:
            raise LineConfigError(f"APIキーが無効です: {response.status_code}")
        if response.status_code >= 500:
            raise LineServerError(response.status_code)

#---例外クラス---

class LineError(Exception):
    pass

class LineConfigError(LineError):
    pass

class LineTransientError(LineError):
    def __init__(self, status_code: int | None = None, message: str | None = "接続エラー"):
        self.status_code = status_code
        self.message = message
        super().__init__(message)

class LineMessageError(LineError):
    def __init__(self, length: int, limit: int):
        self.length = length
        self.limit = limit
        super().__init__(f"文字数超過: {length}文字　(上限文字数{limit}文字)")

class LineServerError(LineTransientError):
    def __init__(self, status_code: int) -> None:
        self.status_code = status_code
        super().__init__(status_code, f"Lineサーバーエラー: {status_code}")