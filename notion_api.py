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
    site: str
    company: str
    is_night_work: bool
    expenses: str | None
    day: int
    count: int
    overtime: float | None = None

    def __post_init__(self):
        # 必須の項目のうち空のものを集め、どの行の何が空かが分かるメッセージにする
        required = {
            NotionProperties.SITE_NAME: self.site,
            NotionProperties.COMPANY: self.company,
            NotionProperties.NIGHT_WORK: self.is_night_work,
            NotionProperties.DATE: self.day,
            NotionProperties.WORKER_COUNT: self.count,
        }
        empty = [name for name, value in required.items() if value is None]
        if empty:
            raise NotionMissingPropertyError(self._describe_row(empty))

    def _describe_row(self, empty: list[str]) -> str:
        # 日付が空なら日付の部分は省く。現場名が空なら現場の部分を省く
        where = []
        if self.day is not None:
            where.append(f"{self.day}日")
        if self.site is not None:
            where.append(f"現場「{self.site}」")
        if self.company is not None:
            where.append(f"社名「{self.company}」")
        names = "・".join(f"「{name}」" for name in empty)
        if where:
            return f"{' '.join(where)} の{names}が空です"
        else:
            return f"{names}が空です"
    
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
        results = parse_schedules(raw)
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
                response = requests.post(self.url, headers=self.headers, json=page_query, timeout=(CONNECT_TIMEOUT, READ_TIMEOUT))
                data = self._handle_response(response).json()
                results += data.get("results", [])
                has_more = data.get("has_more", False)
                next_cursor = data.get("next_cursor")
                page_count += 1
            except requests.exceptions.RequestException as e:
                raise NotionTransientError() from e
        #上限に達しても続きがあるなら、一部だけの結果を正常として返さない
        if has_more:
            raise NotionPageLimitError(MAX_PAGE)
        return results


    @staticmethod
    def _handle_response(response):
        if response.status_code == 200:
            return response
        elif response.status_code == 400:
            raise NotionConfigError(f"リクエストが不正です: {response.status_code}")
        elif response.status_code == 401:
            raise NotionConfigError(f"無効なAPIキー: {response.status_code}")
        elif response.status_code == 404:
            raise NotionDatabaseNotFoundError(response.status_code)
        elif response.status_code == 429:
            raise NotionRateLimitError(response.status_code)
        elif response.status_code >= 500:
            raise NotionServerError(response.status_code)
        else:
            raise NotionError(response.status_code)

def parse_schedules(results: list[dict]) ->list[ScheduleItem]:
    #Jsonから必要な情報をリスト化する
    schedules = []
    row_errors = []
    for page in results:
        props = page.get("properties", {})
        if not props:
            continue

        site_info = props.get(NotionProperties.SITE_NAME, {}).get("title", None)
        site = site_info[0].get("plain_text") if site_info else None

        company_info = props.get(NotionProperties.COMPANY, {}).get("multi_select", None)
        company = company_info[0].get("name") if company_info else None

        is_night_work = props.get(NotionProperties.NIGHT_WORK, {}).get("checkbox", None)
        
        expenses_list = props.get(NotionProperties.EXPENSES, {}).get("rich_text", [])
        expenses = expenses_list[0]["plain_text"] if expenses_list else None

        date = props.get(NotionProperties.DATE, {}).get("date", {}).get("start", None)
        if not date: continue
        day = datetime.strptime(date, "%Y-%m-%d").day

        count = props.get(NotionProperties.WORKER_COUNT, {}).get("number", None)

        overtime = props.get(NotionProperties.OVERTIME, {}).get("number", None)
    
        try:
            item = ScheduleItem(
            site=site,
            company=company,
            is_night_work=is_night_work,
            expenses=expenses,
            day=day,
            count=count,
            overtime=overtime
            )
        except NotionMissingPropertyError as e:
            #1件で止めず、空の行を全部集めてまとめて知らせる
            row_errors.append(str(e))
            continue
        schedules.append(item)
    if row_errors:
        raise NotionMissingPropertyError("\n".join(row_errors))
    return schedules

#---例外クラス---

class NotionError(Exception):
    pass

class NotionConfigError(NotionError):
    pass

class NotionDataError(NotionError):
    """Notion側のデータの問題。意味ごとに下の子クラスに分ける"""
    pass

class NotionDatabaseNotFoundError(NotionDataError):
    def __init__(self, status_code: int):
        self.status_code = status_code
        super().__init__(f"データベースが存在しないかIDが間違っています: {status_code}")

class NotionMissingPropertyError(NotionDataError):
    """必須のプロパティが空の行がある（メッセージに行と項目を入れる）"""
    pass

class NotionPageLimitError(NotionDataError):
    def __init__(self, max_page: int):
        super().__init__(f"データが多すぎて全件を取得できませんでした（{max_page}ページで打ち切り）")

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