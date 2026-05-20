from collections import defaultdict
from dataclasses import dataclass
import datetime
from enum import StrEnum
from datetime import datetime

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
        if self.title is None or self.tag is None or self.is_night_work is None or self.day is None or self.count is None:
            raise ValueError()

def get_final_text(result):
    text_list = extract_text(result)
    grouped_data = group_by_tag(text_list)
    final_text = format_plain_text(grouped_data)
    return final_text

def extract_text(results: list[dict]) ->list[ScheduleItem]:
    #Jsonから中身のデータをリスト化する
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
    
        item = ScheduleItem(
        title=title,
        tag=tag,
        is_night_work=is_night_work,
        expenses=expenses,
        day=day,
        count=count
        )
        text_list.append(item)   
    return text_list
        
 
def group_by_tag(text_list: list[ScheduleItem]) -> dict[str, list[ScheduleItem]]:
    #グルーピング
    grouped_data = defaultdict(list)

    for item in text_list:
        tag = item.tag if item.tag else "その他"
        grouped_data[tag].append(item)

    return grouped_data

def format_plain_text(grouped_data: dict[str, list[ScheduleItem]]) -> str:
    #テキストのリストから実際に使う形に整形する
    if not grouped_data:
        return "予定はありません"
    
    blocks = []
    for company, schedules in grouped_data.items():
        current_block = [f"■ {company}"]
        for item in schedules:
            line = f"{item.day}日  {item.title}  {item.count}人"
            if item.is_night_work:
                line += "（夜勤）"
            if item.expenses:
                line += f"\n  経費: {item.expenses}"
            current_block.append(line)
        blocks.append("\n".join(current_block))

    return "\n----------\n".join(blocks)