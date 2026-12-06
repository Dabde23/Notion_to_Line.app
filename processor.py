from collections import defaultdict
from notion_api import ScheduleItem


def get_final_text(schedules: list[ScheduleItem]) -> str:
    grouped_data = group_by_company(schedules)
    return format_plain_text(grouped_data)


def group_by_company(items: list[ScheduleItem]) -> dict[str, list[ScheduleItem]]:
    grouped: dict[str, list[ScheduleItem]] = defaultdict(list)
    for item in items:
        grouped[item.company].append(item)
    return grouped


def format_hours(hours: float) -> str:
    # 2.0 は「2」、1.5 は「1.5」と表示する
    # 0.1+0.2 のような計算誤差は小数第2位で丸めて短くする
    rounded = round(hours, 2)
    return str(int(rounded)) if rounded == int(rounded) else str(rounded)


def total_by_site(schedules: list[ScheduleItem]) -> dict[str, int]:
    # 現場名の前後の空白は取り除いて集計する。並びは最初に出てきた順
    totals: dict[str, int] = {}
    for item in schedules:
        site = item.site.strip()
        totals[site] = totals.get(site, 0) + item.count
    return totals


def format_plain_text(grouped_data: dict[str, list[ScheduleItem]]) -> str:
    if not grouped_data:
        return "予定はありません"

    blocks = []
    for company, schedules in grouped_data.items():
        lines = [f"■ {company}"]
        for item in schedules:
            line = f"{item.day}日  {item.site}  {item.count}人"
            if item.is_night_work:
                line += "（夜勤）"
            if item.overtime and item.overtime > 0:
                line += f"  残業:{format_hours(item.overtime)}時間"
            if item.expenses:
                line += f"\n  経費: {item.expenses}"
            lines.append(line)
        total = sum(item.count for item in schedules)
        lines.append(f"\n◆合計:{total}人")
        for site, site_total in total_by_site(schedules).items():
            lines.append(f"{site}:{site_total}人")
        blocks.append("\n".join(lines))

    return "\n----------\n".join(blocks)
