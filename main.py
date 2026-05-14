from datetime import datetime
import streamlit as st
import logging
from notion_to_line_app import NotionClient, LineClient, NotionError, LineError, extract_text, final_text, group_by_tag, format_plain_text 


logger = logging.getLogger(__name__)
st.set_page_config(page_title="出面出力マシーン")

st.title ("Notion to Line Notification")
st.markdown("指定した月の出面をNotionからテキストに変換してLineに送信")

st.sidebar.header("取得設定")
target_year = st.sidebar.number_input("年", min_value=2024, max_value=2100, value=datetime.now().year)
target_month = st.sidebar.selectbox("月", range(1, 13), index=datetime.now().month - 1)
def get_secret(key: str) -> str:
    try:
        value = st.secrets.get(key)
        if not value:
            raise KeyError(f" {key} が存在しません")
        return value
    except KeyError as e:
        st.error(e)
        logger.error(e)
        st.stop()

if st.button("スケジュールの取得、確認"):
    try:
        with st.spinner("Notionからデータを取得中..."):
            #Notionから取得
            notion_token = get_secret("NOTION_TOKEN")
            notion_db_id = get_secret("NOTION_DATABASE_ID")
            
            notion = NotionClient.setup(notion_token, notion_db_id)
            results = notion.get_month_schedule(target_year, target_month)

            #データの加工
            text_list = extract_text(results)
            grouped = group_by_tag
            final_text = format_plain_text(grouped)
            

            #プレビュー表示
            st.subheader("プレビュー")
            st.text_area("以下の内容を送信", value=final_text, height=300)

            #セッションに保存
            st.session_state["final_text"] = final_text
    except NotionError as e:
        logger.error(f"Notionエラー: {e}", exc_info=True)
    except KeyError as e:
        logger.error(f"キーエラー: {e}", exc_info=True)
        st.error("キーエラーが発生しました")
    except Exception as e:
        logger.error(f"エラー: {e}", exc_info=True)
        st.error(f"エラーが発生しました")
    finally:
        del notion_token
        del notion_db_id

if "final_text" in st.session_state:
    if st.button("この内容で出力"):
        try:
            with st.spinner("送信中..."):
                line_token = get_secret("LINE_ACCESS_TOKEN")
                line_user_id = get_secret("LINE_USER_ID")
                line = LineClient.setup(line_token, line_user_id)
                line.send_message(st.session_state["final_text"])
                st.success("送信完了！")

        except LineError as e:
            logger.error(f"Lineエラー: {e}", exc_info=True)
            st.error(f"Lineエラー")
        except KeyError as e:
            logger.error(f"キーエラー: {e}", exc_info=True)
            st.error(f"キーエラーが発生しました")
        except Exception as e:
            logger.error(f"エラー: {e}", exc_info=True)
            st.error(f"送信エラー")
        finally:
            st.session_state.pop("final_text", None)
            del line_token
            del line_user_id
 
