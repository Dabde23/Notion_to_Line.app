from datetime import datetime
from enum import StrEnum
from dateutil.relativedelta import relativedelta
import requests

CONNECT_TIMEOUT = 5
READ_TIMEOUT = 15
MAX_PAGE = 10

class NotionProperties(StrEnum):
    SITE_NAME = "現場"
    COMPANY = "社名"
    NIGHT_WORK = "夜勤"
    EXPENSES = "経費"
    DATE = "日付"
    WORKER_COUNT = "人数"
    BILLED = "請"
    
class NotionClient:
    def __init__(self, token: str, db_id: str) -> None:
        self.token = token
        if not token:
            raise NotionConfigError("トークンが見つかりません")
        self.db_id = db_id
        if not db_id:
            raise NotionConfigError("データベースIDが見つかりません")
        self.url = f"https://api.notion.com/v1/databases/{db_id}/query"
        self.headers = self._make_headers()
    
    def _make_headers(self) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Notion-Version": "2022-06-28"  # Notion APIのバージョン指定
        }
        return headers

    def get_month_schedule(self, year: int, month: int) -> list[dict]:
        #NotionからJsonを抽出する
        target_month = datetime(year, month, 1).strftime("%Y-%m-%d")
        end_month = (datetime(year, month, 1) + relativedelta(months=1)).strftime("%Y-%m-%d")
        results = []
        query = {
            "filter": {
                "and": [
                    {
                        "property": NotionProperties.DATE,
                        "date": {
                            "on_or_after": target_month
                        }
                    },
                    {                        
                        "property": NotionProperties.DATE,
                        "date": {
                            "before": end_month
                        }
                    },
                    {
                        "property": NotionProperties.BILLED,
                        "checkbox": {
                            "equals": False
                        }
                    }
                ]
            },
            "sorts": [{"property": NotionProperties.DATE, "direction": "ascending"}]
        }
        has_more = True
        next_cursor = None
        page_count = 0
        while has_more and page_count < MAX_PAGE:
            if next_cursor:
                query["start_cursor"] = next_cursor
            try:
                response = requests.post(self.url, headers=self.headers, json=query, timeout=(CONNECT_TIMEOUT, READ_TIMEOUT))
                r = self._handle_response(response).json()
                results += r.get("results", [])
                has_more = r.get("has_more", False)
                page_count += 1
            except requests.exceptions.RequestException:
                raise NotionTransientError()

        return results
    @staticmethod
    def _handle_response(response):
        if response.status_code == 200:
            return response
        elif response.status_code == 400:
            raise NotionConfigError()
        elif response.status_code == 401:
            raise NotionConfigError(f"無効なAPIキー: {response.status_code}")
        elif response.status_code == 404:
            raise NotionDataError(response.status_code)
        elif response.status_code == 429:
            raise NotionRateLimitError(response.status_code)
        elif response.status_code >= 500:
            raise NotionServerError(response.status_code)

class NotionError(Exception):
    pass

class NotionConfigError(NotionError):
    pass

class NotionDataError(NotionError):
    def __init__(self, status_code: int | None = None):
        self.status_code = status_code
        if self.status_code is not None:
            super().__init__(f"データベースが存在しないかIDが間違っています: {status_code}")
        else:
            super().__init__("プロパティが存在しません")

class NotionTransientError(NotionError):
    def __init__(self,status_code: int | None = None, message: str | None = "接続エラー"):
        self.status_code = status_code
        super().__init__(message)

class NotionServerError(NotionTransientError):
    def __init__(self,status_code: int):
        self.status_code = status_code
        super().__init__(status_code, f"Notionサーバーエラー: {status_code}")

class NotionRateLimitError(NotionTransientError):
    def __init__(self, status_code: int):
        self.status_code = status_code
        super().__init__(status_code, f"リクエスト過多: {status_code}")