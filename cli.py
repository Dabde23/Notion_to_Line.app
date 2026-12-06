import sys
import dotenv
import os
import notion_client
import line_client
import processor

dotenv.load_dotenv()


def ask_int(prompt: str, min_value: int, max_value: int) -> int:
    #数字以外や範囲外のときは、理由を表示して聞き直す
    while True:
        text = input(prompt)
        try:
            value = int(text)
        except ValueError:
            print("数字で入力してください")
            continue
        if value < min_value or value > max_value:
            print(f"{min_value}から{max_value}の間で入力してください")
            continue
        return value


if __name__ == "__main__":
    try:
        notion = notion_client.NotionClient(os.getenv("NOTION_TOKEN"), os.getenv("NOTION_DATABASE_ID"))
    except notion_client.NotionError as e:
        print(e)
        sys.exit(1)
    try:
        line = line_client.LineClient(os.getenv("LINE_ACCESS_TOKEN"), os.getenv("LINE_USER_ID"))
    except line_client.LineError as e:
        print(e)
        sys.exit(1)    
    year = ask_int("西暦を入力", 2024, 2100)
    month = ask_int("月を入力", 1, 12)
    try:
        results = notion.get_month_schedule(year, month)
        final_text = processor.get_final_text(results)
    except  notion_client.NotionError as e:
        print(e)
        sys.exit(1)

    print(f"プレビュー \n {final_text}")
    confirm = input("lineに送信? y")
    if confirm == "y":
        try:
            line.send_message(final_text)

        except line_client.LineError as e:
            print(e)
            sys.exit(1)
    