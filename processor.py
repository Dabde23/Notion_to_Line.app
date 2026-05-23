from collections import defaultdict

from notion_client import ScheduleItem

def get_final_text(result):
    grouped_data = group_by_tag(result)
    final_text = format_plain_text(grouped_data)
    return final_text
        
def group_by_tag(text_list: list[ScheduleItem]) -> dict[str, list]:
    #グルーピング
    grouped_data = defaultdict(list)

    for item in text_list:
        tag = item.tag
        grouped_data[tag].append(item)

    return grouped_data

def format_plain_text(grouped_data: dict[str, list]) -> str:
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