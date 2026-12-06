from dataclasses import dataclass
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
    OVERTIME = "残業"
    BILLED = "請"

@dataclass
class ScheduleItem:
    title: str
    tag: str
    is_night_work: bool
    expenses: str | None
    day: int
    count: int
    overtime: float | None = None

    def __post_init__(self):
        if self.title is None or self.tag is None or self.is_night_work is None or self.day is None or self.count is None:
            raise NotionDataError()
    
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

    def get_month_schedule(self, year: int, month: int) -> list[ScheduleItem]:
        #一連の処理を順番に呼び出す
        query = self._build_query(year, month)
        raw = self._fetch_raw(query)
        results = extract_text(raw)
        return results

    def _build_query(self, year: int, month: int) -> dict:
        #クエリの作成
        target_month = datetime(year, month, 1).strftime("%Y-%m-%d")
        end_month = (datetime(year, month, 1) + relativedelta(months=1)).strftime("%Y-%m-%d")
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
        return query

    def _fetch_raw(self, query: dict) -> list[dict]:
        #APIから結果を取得
        results = []
        has_more = True
        next_cursor = None
        page_count = 0
        while has_more and page_count < MAX_PAGE:
            #呼び出し側のqueryを破壊しないようにコピーして使う
            page_query = dict(query)
            if next_cursor:
                page_query["start_cursor"] = next_cursor
            try:
                r = requests.post(self.url, headers=self.headers, json=page_query, timeout=(CONNECT_TIMEOUT, READ_TIMEOUT))
                r = self._handle_response(r).json()
                results += r.get("results", [])
                has_more = r.get("has_more", False)
                next_cursor = r.get("next_cursor")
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
        else:
            raise NotionError(response.status_code)

def extract_text(results: list[dict]) ->list[ScheduleItem]:
    #Jsonから必要な情報をリスト化する
    text_list = []
    for page in results:
        props = page.get("properties", {})
        if not props:
            continue

        title_info = props.get(NotionProperties.SITE_NAME, {}).get("title", None)
        title = title_info[0].get("plain_text") if title_info else None

        tag_info = props.get(NotionProperties.COMPANY, {}).get("multi_select", None)
        tag = tag_info[0].get("name") if tag_info else None

        is_night_work = props.get(NotionProperties.NIGHT_WORK, {}).get("checkbox", None)
        
        expenses_list = props.get(NotionProperties.EXPENSES, {}).get("rich_text", [])
        expenses = expenses_list[0]["plain_text"] if expenses_list else None

        date = props.get(NotionProperties.DATE, {}).get("date", {}).get("start", None)
        if not date: continue
        day = datetime.strptime(date, "%Y-%m-%d").day

        count = props.get(NotionProperties.WORKER_COUNT, {}).get("number", None)

        overtime = props.get(NotionProperties.OVERTIME, {}).get("number", None)
    
        item = ScheduleItem(
        title=title,
        tag=tag,
        is_night_work=is_night_work,
        expenses=expenses,
        day=day,
        count=count,
        overtime=overtime
        )
        text_list.append(item)   
    return text_list

#---例外クラス---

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