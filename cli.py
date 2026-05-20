import sys
import dotenv
import os
import notion_client
import line_client
import processor

dotenv.load_dotenv()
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
    year = int(input("西暦を入力"))
    month = int(input("月を入力"))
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
    