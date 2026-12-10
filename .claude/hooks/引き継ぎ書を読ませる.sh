#!/usr/bin/env bash
# セッション開始時に「引き継ぎ書を読め」という一文を差し込む。
#
#   ユーザーが毎回
#     「.claude_session.md を読んで、前回の続きから開発を再開してください」
#   と入力していたのを、自動にするためのもの。
#
# ⚠ ファイルの中身は差し込まない（約28,000文字＝2〜3万トークン）。
#   「読め」という指示だけにして、実際の読み込みは Claude が Read で行う。
#   手で入力していたときと、まったく同じ動き。
#
# ⚠ 発火させるのは【起動時】と【/clear の後】だけ（settings.json の matcher）。
#   compact（会話が長くなって要約が走ったとき）を含めると、
#   そのたびに2〜3万トークンを読み直すことになり無駄。
#
# ⚠ SessionStart は exit 0 の標準出力がそのまま文脈になる。
#   exit 0 以外だと標準エラーがユーザーに出るだけで、文脈には入らない。

HANDOFF=.claude_session.md
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
[ -f "$HANDOFF" ] || exit 0

# ⚠ wc -m はロケール次第でバイト数を数える（日本語だと約2倍に出る）。
#   python3 で数える。無ければ「約」をやめて省略する
CHARS=$(python3 -c "import sys;print(f'{len(open(sys.argv[1],encoding=\"utf-8\").read()):,}')" "$HANDOFF" 2>/dev/null)
UPDATED=$(git log -1 --format='%ad（%h）' --date=format:'%Y年%m月%d日' -- "$HANDOFF" 2>/dev/null)
BASE=$(git log -1 --format=%H -- "$HANDOFF" 2>/dev/null)
STACKED=$(git rev-list --count "${BASE}..HEAD" 2>/dev/null || echo 0)

cat <<MSG
このプロジェクトには引き継ぎ書 ${HANDOFF} があります${CHARS:+（約${CHARS}文字）}。
**開発を再開する前に、まずこのファイルを Read で読んでください。**
docs/ の各文書にあたるのは、そのあとです。

  最終更新: ${UPDATED:-不明}
  それ以降のコミット: ${STACKED}本

⚠ 引き継ぎ書に「課題」と書かれていても、現物を確かめてから扱ってください
  （CLAUDE.md と引き継ぎ書6節の約束。過去に、解決済みの課題を
    課題のまま扱って誤った報告をした事故があります）。
MSG
