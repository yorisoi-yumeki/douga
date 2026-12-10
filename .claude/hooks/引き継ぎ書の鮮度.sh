#!/usr/bin/env bash
# 引き継ぎ書（.claude_session.md）が古くなっていないか見張る。
#
#   CLAUDE.md は「リセットを促すときに引き継ぎ書を更新する」と定めているが、
#   それは Claude への指示であって、忘れれば更新されない。
#   このフックは「忘れたときに気づく」ためのもの。中身を書くのは Claude。
#
# ⚠ 無限ループを避けるための作り
#   (1) 作業途中（未コミットの変更がある）ときは黙る
#       → コミット漏れは別のフックが見ているので、役割が重ならない
#   (2) 引き継ぎ書を更新してコミットすれば、条件が必ず解消する
#   (3) しきい値（何コミット溜まったら言うか）を超えたときだけ言う
#
# ⚠ bash は変数名に日本語を使えないので、変数だけローマ字（2026年12月10日）

THRESHOLD=5
HANDOFF=.claude_session.md

cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
git rev-parse --git-dir >/dev/null 2>&1 || exit 0

# (1) 作業途中なら黙る
[ -n "$(git status --porcelain 2>/dev/null)" ] && exit 0
[ -f "$HANDOFF" ] || exit 0

# 引き継ぎ書を最後に触ったコミット
BASE=$(git log -1 --format=%H -- "$HANDOFF" 2>/dev/null)
[ -z "$BASE" ] && exit 0

# それ以降に積み上がったコミット数
STACKED=$(git rev-list --count "$BASE"..HEAD 2>/dev/null || echo 0)
[ "$STACKED" -lt "$THRESHOLD" ] && exit 0

# 決定ログが増えているかも見ておくと、言うべき中身が具体的になる
DECISIONS=$(git diff --stat "$BASE"..HEAD -- docs/決定ログ.md 2>/dev/null | tail -1)

cat >&2 <<MSG
[引き継ぎ書の鮮度] .claude_session.md が ${STACKED} コミットぶん古くなっています。

  最後に更新したコミット: $(git log -1 --format='%h %s' "$BASE" 2>/dev/null)
  それ以降の決定ログの変化: ${DECISIONS:-（変化なし）}

CLAUDE.md の約束どおり、.claude_session.md を今の状態に更新してください。
書く内容: 現在の進捗 / 次にやるべきこと / 維持すべき仕様 / 未解決の課題
更新してコミットすれば、この警告は消えます。
MSG
exit 2
