from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from dateutil.relativedelta import relativedelta
import requests

CONNECT_TIMEOUT = 5
READ_TIMEOUT = 15
MAX_PAGE = 10


class NotionError(Exception):
    pass


class NotionConfigError(NotionError):
    pass


class NotionDataError(NotionError):
    def __init__(self, status_code: int | None = None):
        self.status_code = status_code
        if status_code is not None:
            super().__init__(f"データベースが存在しないかIDが間違っています: {status_code}")
        else:
            super().__init__("プロパティが存在しません")


class NotionTransientError(NotionError):
    def __init__(self, status_code: int | None = None, message: str = "接続エラー"):
        self.status_code = status_code
        super().__init__(message)


class NotionServerError(NotionTransientError):
    def __init__(self, status_code: int):
        super().__init__(status_code, f"Notionサーバーエラー: {status_code}")


class NotionRateLimitError(NotionTransientError):
    def __init__(self, status_code: int):
        super().__init__(status_code, f"リクエスト過多: {status_code}")


class NotionProperties(StrEnum):
    SITE_NAME = "現場"
    COMPANY = "社名"
    NIGHT_WORK = "夜勤"
    EXPENSES = "経費"
    DATE = "日付"
    WORKER_COUNT = "人数"
    BILLED = "請"


@dataclass
class ScheduleItem:
    title: str
    tag: str
    is_night_work: bool
    expenses: str | None
    day: int
    count: int

    def __post_init__(self):
        if any(v is None for v in (self.title, self.tag, self.is_night_work, self.day, self.count)):
            raise NotionDataError()


class NotionClient:
    def __init__(self, token: str, db_id: str) -> None:
        if not token:
            raise NotionConfigError("トークンが見つかりません")
        if not db_id:
            raise NotionConfigError("データベースIDが見つかりません")
        self.token = token
        self.db_id = db_id
        self.url = f"https://api.notion.com/v1/databases/{db_id}/query"
        self.headers = self._make_headers()

    def _make_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Notion-Version": "2022-06-28"
        }

    def get_month_schedule(self, year: int, month: int) -> list[ScheduleItem]:
        query = self._build_query(year, month)
        raw = self._fetch_raw(query)
        return self._extract_items(raw)

    def _build_query(self, year: int, month: int) -> dict:
        target_month = datetime(year, month, 1).strftime("%Y-%m-%d")
        end_month = (datetime(year, month, 1) + relativedelta(months=1)).strftime("%Y-%m-%d")
        return {
            "filter": {
                "and": [
                    {
                        "property": NotionProperties.DATE,
                        "date": {"on_or_after": target_month}
                    },
                    {
                        "property": NotionProperties.DATE,
                        "date": {"before": end_month}
                    },
                    {
                        "property": NotionProperties.BILLED,
                        "checkbox": {"equals": False}
                    }
                ]
            },
            "sorts": [{"property": NotionProperties.DATE, "direction": "ascending"}]
        }

    def _fetch_raw(self, query: dict) -> list[dict]:
        results = []
        has_more = True
        next_cursor = None
        page_count = 0
        while has_more and page_count < MAX_PAGE:
            if next_cursor:
                query["start_cursor"] = next_cursor
            try:
                r = requests.post(
                    self.url,
                    headers=self.headers,
                    json=query,
                    timeout=(CONNECT_TIMEOUT, READ_TIMEOUT)
                )
                self._handle_response(r)
                data = r.json()
                results += data.get("results", [])
                has_more = data.get("has_more", False)
                next_cursor = data.get("next_cursor")
                page_count += 1
            except requests.exceptions.RequestException:
                raise NotionTransientError()
        return results

    @staticmethod
    def _handle_response(response) -> None:
        if response.status_code == 200:
            return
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
        else:
            raise NotionError(response.status_code)

    @staticmethod
    def _extract_items(results: list[dict]) -> list[ScheduleItem]:
        items = []
        for page in results:
            props = page.get("properties", {})
            if not props:
                continue

            title_info = props.get(NotionProperties.SITE_NAME, {}).get("title")
            title = title_info[0].get("plain_text") if title_info else None

            tag_info = props.get(NotionProperties.COMPANY, {}).get("multi_select")
            tag = tag_info[0].get("name") if tag_info else None

            is_night_work = props.get(NotionProperties.NIGHT_WORK, {}).get("checkbox")

            expenses_list = props.get(NotionProperties.EXPENSES, {}).get("rich_text", [])
            expenses = expenses_list[0]["plain_text"] if expenses_list else None

            date = props.get(NotionProperties.DATE, {}).get("date", {}).get("start")
            if not date:
                continue
            day = datetime.strptime(date, "%Y-%m-%d").day

            count = props.get(NotionProperties.WORKER_COUNT, {}).get("number")

            items.append(ScheduleItem(
                title=title,
                tag=tag,
                is_night_work=is_night_work,
                expenses=expenses,
                day=day,
                count=count
            ))
        return items
