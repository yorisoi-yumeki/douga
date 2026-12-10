#!/usr/bin/env bash
# セッション開始時に、Claude へ「引き継ぎ書を読んで、次にやることを提案しろ」と伝える。
#
#   ユーザーが毎回
#     「.claude_session.md を読んで、前回の続きから開発を再開してください」
#   と入力していたのを、自動にするためのもの。
#
# ⚠ 二段構えにしてある（2026年12月10日）
#   (1) initialUserMessage … 最初の発言そのものを差し込む。効けば入力ゼロ。
#       ただし公式ドキュメントは -p モードの説明でしか触れておらず、
#       通常の画面で効くかは保証されていない。効かなくても害はない
#   (2) additionalContext … 必ず効く。
#       「ユーザーが何を書いても、まず引き継ぎ書を読んで提案せよ」と伝える。
#       (1)が効かなくても、ユーザーが一言書けば提案が始まる
#
# ⚠ ファイルの中身は差し込まない（約28,000文字＝2〜3万トークン）。
#   「読め」という指示だけにして、実際の読み込みは Claude が Read で行う。
#
# ⚠ 発火させるのは【起動時】と【/clear の後】だけ（settings.json の matcher）。
#   compact を含めると、要約が走るたびに2〜3万トークンを読み直して無駄。
#
# ⚠ JSON を返すときは、標準出力に JSON 以外を出してはいけない（公式ドキュメント）。

HANDOFF=.claude_session.md
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
[ -f "$HANDOFF" ] || exit 0

UPDATED=$(git log -1 --format='%ad（%h）' --date=format:'%Y年%m月%d日' -- "$HANDOFF" 2>/dev/null)
BASE=$(git log -1 --format=%H -- "$HANDOFF" 2>/dev/null)
STACKED=$(git rev-list --count "${BASE}..HEAD" 2>/dev/null || echo 0)
DIRTY=$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')

# ⚠ 日本語と引用符が混ざるので、JSON は python3 に組ませる（シェルで書くと壊れる）
python3 - "$HANDOFF" "$UPDATED" "$STACKED" "$DIRTY" <<'PY'
import json, sys
handoff, updated, stacked, dirty = sys.argv[1:5]
try:
    chars = f'{len(open(handoff, encoding="utf-8").read()):,}文字'
except OSError:
    chars = '不明'

context = f"""【このプロジェクトの決まり】

セッションの最初にやることは、ユーザーの用件を聞くことではありません。
次の順で動いてください。

  (1) {handoff} を Read で読む（約{chars}）
  (2) 読んだ内容から、**次に何をすべきかを自分から提案する**
      ユーザーは用件を書きません。提案を待っています。
  (3) 提案は、費用のかかるもの・かからないもの、所要時間、
      依存関係（先に決めないと手戻りするもの）を分けて示す

  いまの状態
    引き継ぎ書の最終更新: {updated or '不明'}
    それ以降のコミット: {stacked}本
    未コミットの変更: {dirty}件

⚠ 引き継ぎ書に「課題」と書かれていても、現物を確かめてから扱ってください。
  過去に、解決済みの課題を課題のまま扱って誤った報告をした事故があります
  （CLAUDE.md と引き継ぎ書6節の約束）。

⚠ ユーザーが別の用件を書いた場合は、そちらを優先してください。
  この決まりは「用件が書かれなかったとき」のためのものです。"""

print(json.dumps({
    "hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": context,
        "initialUserMessage": f"{handoff} を読んで、次に何をすべきか提案してください。",
    }
}, ensure_ascii=False))
PY
