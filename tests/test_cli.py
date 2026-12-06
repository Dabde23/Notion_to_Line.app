import importlib
from unittest.mock import patch


def _load_cli():
    # import 時に .env を読み込まないようにする
    with patch("dotenv.load_dotenv"):
        import cli
        return importlib.reload(cli)


def test_数字を入力したとき_その数字が返る():
    cli = _load_cli()
    with patch("builtins.input", return_value="5"):
        assert cli.ask_int("月", 1, 12) == 5

def test_数字以外を入力したとき_聞き直して次の入力を使う(capsys):
    cli = _load_cli()
    with patch("builtins.input", side_effect=["abc", "", "3"]):
        assert cli.ask_int("月", 1, 12) == 3
    assert "数字で入力してください" in capsys.readouterr().out

def test_範囲外を入力したとき_聞き直して次の入力を使う(capsys):
    cli = _load_cli()
    with patch("builtins.input", side_effect=["13", "0", "12"]):
        assert cli.ask_int("月", 1, 12) == 12
    assert "1から12の間" in capsys.readouterr().out
