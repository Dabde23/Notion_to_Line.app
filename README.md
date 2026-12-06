# Notion to LINE

NotionのデータベースからスケジュールをLINEに送信するアプリ

## 機能

- 指定した年月のスケジュールをNotionから取得
- 社名ごとにグループ化してLINEに送信
- 夜勤・経費・残業情報も整形して通知
- 社名ごとに合計人数と、現場別の合計人数（同じ現場は日をまたいで合算）を表示
- 必須の項目が空の行や、取得が途中で打ち切られたときは、送信せずにエラーで知らせる

## 使い方

### 必要なもの

- Python 3.11以上
- Notion APIトークン
- LINE Messaging APIトークン

### セットアップ

1. リポジトリをクローン
   git clone https://github.com/Dabde23/Notion_to_Line.app

2. ライブラリをインストール
   pip install -r requirements.txt

3. シークレットを設定
   .streamlit/secrets.toml に以下を記載：
   NOTION_TOKEN = "your_token"
   NOTION_DATABASE_ID = "your_db_id"
   LINE_ACCESS_TOKEN = "your_token"
   LINE_USER_ID = "your_user_id"

4. 実行

- main.pyをStreamLitCloud若しくはローカルホストで実行
  `streamlit run main.py`
  （プレビューは読み取り専用。表示された内容がそのまま送信される）
- ターミナル上でcli.pyを実行
  `python cli.py`
  CLIはプロジェクト直下の `.env` から設定を読む。以下を記載：
  NOTION_TOKEN=your_token
  NOTION_DATABASE_ID=your_db_id
  LINE_ACCESS_TOKEN=your_token
  LINE_USER_ID=your_user_id
  （`.env` と `.streamlit/secrets.toml` はGitに含めない）

## テスト

pip install -r requirements.txt をした環境で、プロジェクト直下から実行：

python -m pytest -q

実際のNotionやLINEには接続しない（偽データとモックで確認）。

## 使用技術

- Python
- Notion API
- LINE Messaging API
- Streamlit
