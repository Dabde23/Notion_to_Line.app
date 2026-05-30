import sys
import dotenv
import os
import notion_client
import line_client
import processor


def get_year_month() -> tuple[int, int]:
    try:
        year = int(input("西暦を入力: "))
        month = int(input("月を入力: "))
        return year, month
    except ValueError:
        print("数値を入力してください")
        sys.exit(1)


def main():
    dotenv.load_dotenv()

    try:
        notion = notion_client.NotionClient(
            os.getenv("NOTION_TOKEN"),
            os.getenv("NOTION_DATABASE_ID")
        )
        line = line_client.LineClient(
            os.getenv("LINE_ACCESS_TOKEN"),
            os.getenv("LINE_USER_ID")
        )
    except (notion_client.NotionConfigError, line_client.LineConfigError) as e:
        print(e)
        sys.exit(1)

    year, month = get_year_month()

    try:
        results = notion.get_month_schedule(year, month)
        final_text = processor.get_final_text(results)
    except notion_client.NotionError as e:
        print(e)
        sys.exit(1)

    print(f"プレビュー\n{final_text}")
    confirm = input("lineに送信? (y で送信): ")
    if confirm == "y":
        try:
            line.send_message(final_text)
            print("送信完了")
        except line_client.LineError as e:
            print(e)
            sys.exit(1)


if __name__ == "__main__":
    main()
