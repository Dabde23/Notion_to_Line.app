from collections import defaultdict
from notion_client import ScheduleItem


def get_final_text(result: list[ScheduleItem]) -> str:
    grouped_data = group_by_tag(result)
    return format_plain_text(grouped_data)


def group_by_tag(items: list[ScheduleItem]) -> dict[str, list[ScheduleItem]]:
    grouped: dict[str, list[ScheduleItem]] = defaultdict(list)
    for item in items:
        grouped[item.tag].append(item)
    return grouped


def format_plain_text(grouped_data: dict[str, list[ScheduleItem]]) -> str:
    if not grouped_data:
        return "予定はありません"

    blocks = []
    for company, schedules in grouped_data.items():
        lines = [f"■ {company}"]
        for item in schedules:
            line = f"{item.day}日  {item.title}  {item.count}人"
            if item.is_night_work:
                line += "（夜勤）"
            if item.expenses:
                line += f"\n  経費: {item.expenses}"
            lines.append(line)
        total = sum(item.count for item in schedules)
        lines.append(f"\n◆合計:{total}人")
        blocks.append("\n".join(lines))

    return "\n----------\n".join(blocks)
