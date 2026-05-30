from datetime import datetime
import streamlit as st
import logging
import notion_client
import line_client
from processor import get_final_text


logger = logging.getLogger(__name__)
st.set_page_config(page_title="出面出力マシーン")

st.title("Notion to Line Notification")
st.markdown("指定した月の出面をNotionからテキストに変換してLineに送信")

st.sidebar.header("取得設定")
target_year = st.sidebar.number_input("年", min_value=2024, max_value=2100, value=datetime.now().year)
target_month = st.sidebar.selectbox("月", range(1, 13), index=datetime.now().month - 1)


def get_secret(key: str) -> str:
    value = st.secrets.get(key)
    if not value:
        msg = f"{key} が存在しません"
        st.error(msg)
        logger.error(msg)
        st.stop()
    return value


if st.button("スケジュールの取得、確認"):
    try:
        with st.spinner("Notionからデータを取得中..."):
            notion = notion_client.NotionClient(
                get_secret("NOTION_TOKEN"),
                get_secret("NOTION_DATABASE_ID")
            )
            results = notion.get_month_schedule(target_year, target_month)
            final_text = get_final_text(results)

            st.subheader("プレビュー")
            st.text_area("以下の内容を送信", value=final_text, height=300)
            st.session_state["final_text"] = final_text
    except notion_client.NotionError as e:
        logger.error(f"Notionエラー: {e}", exc_info=True)
        st.error("Notionエラーが発生しました")
    except Exception as e:
        logger.error(f"エラー: {e}", exc_info=True)
        st.error("エラーが発生しました")

if "final_text" in st.session_state:
    if st.button("この内容で出力"):
        try:
            with st.spinner("送信中..."):
                line = line_client.LineClient(
                    get_secret("LINE_ACCESS_TOKEN"),
                    get_secret("LINE_USER_ID")
                )
                line.send_message(st.session_state["final_text"])
                st.success("送信完了！")
        except line_client.LineError as e:
            logger.error(f"Lineエラー: {e}", exc_info=True)
            st.error("Lineエラーが発生しました")
        except Exception as e:
            logger.error(f"エラー: {e}", exc_info=True)
            st.error("送信エラーが発生しました")
        finally:
            st.session_state.pop("final_text", None)
