import requests

CONNECT_TIMEOUT = 5
READ_TIMEOUT = 15


class LineError(Exception):
    pass


class LineConfigError(LineError):
    pass


class LineTransientError(LineError):
    def __init__(self, status_code: int | None = None, message: str = "接続エラー"):
        self.status_code = status_code
        super().__init__(message)


class LineMessageError(LineError):
    def __init__(self, length: int, limit: int):
        self.length = length
        self.limit = limit
        super().__init__(f"文字数超過: {length}文字　(上限文字数{limit}文字)")


class LineServerError(LineTransientError):
    def __init__(self, status_code: int) -> None:
        super().__init__(status_code, f"Lineサーバーエラー: {status_code}")


class LineClient:
    MAX_TEXT_LENGTH = 4900

    def __init__(self, token: str, user_id: str) -> None:
        if not token:
            raise LineConfigError("トークンが見つかりません")
        if not user_id:
            raise LineConfigError("ユーザーIDが見つかりません")
        self.token = token
        self.user_id = user_id
        self.url = "https://api.line.me/v2/bot/message/push"
        self.headers = self._make_headers()

    def _make_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

    def send_message(self, text: str) -> None:
        if len(text) > self.MAX_TEXT_LENGTH:
            raise LineMessageError(len(text), self.MAX_TEXT_LENGTH)

        data = {
            "to": self.user_id,
            "messages": [{"type": "text", "text": text}]
        }
        try:
            r = requests.post(
                self.url,
                headers=self.headers,
                json=data,
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT)
            )
            self._handle_response(r)
        except requests.RequestException as e:
            raise LineTransientError() from e

    @staticmethod
    def _handle_response(response) -> None:
        if response.status_code == 200:
            return
        if response.status_code == 400:
            raise LineConfigError(f"リクエストが不正です: {response.status_code}")
        if response.status_code == 401:
            raise LineConfigError(f"APIキーが無効です: {response.status_code}")
        if response.status_code >= 500:
            raise LineServerError(response.status_code)
        #想定外のステータスコードを成功として扱わない
        raise LineError(f"予期しないレスポンス: {response.status_code}")
