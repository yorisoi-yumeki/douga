#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""基準画像のプロンプトを、docs から自動で組み立てる。

  docs/キャラ設定表.md   … 固定句・系統・登場（唯一の正）
  docs/絵柄仕様.md       … 共通画風句・カット種別ごとの例外（唯一の正）
        ↓
  tools/プロンプト/出力/基準画像.md  … コピペできる58件ぶん

⚠ 出力は**手で編集しない**。直すときは docs を直してこれを動かす。
   手で直すと、次に動かしたときに消える（決定#62の自動化方針）。

  $ python3 組み立て.py
"""
import glob
import os
import re
import sys

ここ = os.path.dirname(os.path.abspath(__file__))
根 = os.path.abspath(os.path.join(ここ, '..', '..'))   # リポジトリの直下

設定表 = os.path.join(根, 'docs', 'キャラ設定表.md')
絵柄 = os.path.join(根, 'docs', '絵柄仕様.md')
出力先 = os.path.join(ここ, '出力', '基準画像.md')

# ─────────────────────────────────────────────
# キャラ設定表の名前 → 相関図データのノード名
# ⚠ 2つの文書で呼び方が違うものだけを書く。増やすときはここに足す
別名 = {
    '黄泉醜女': 'ヨモツシコメ', '八雷神': 'ヤクサノイカヅチガミ', '八百万の神': 'ヤオヨロズノカミ', '宗像三女神': 'ムナカタサンジョシン',
    'ウズメ': 'アメノウズメ', 'タヂカラオ': 'アメノタヂカラオ',
    'ワタツミ三神': 'ワタツミサンジン', 'スミヨシ三神': 'スミヨシサンジン',
    '八十神': 'ヤソガミ', '白兎': 'シロウサギ', 'サクヤヒメ': 'コノハナサクヤヒメ',
}

# 基準画像の場面句（docs/ツール検証キット.md 3-3 の1枚目）
場面句 = 'front view, bust-up portrait, facing the viewer, centered composition'
# 人型でないノードは「バストアップ」と言っても意味がないので全身にする
場面句_動物 = 'front view, full body, facing the viewer, centered composition'
# 顔を見せない・人の姿でないもの（黄泉醜女・八雷神）は、正面やバストアップと言わない
場面句_顔なし = 'centered composition'
顔なし = {'04', '55', '56', '57', '58'}


def 読む(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def 共通画風句を取る(本文):
    """絵柄仕様1節の見出しの直後にある、最初のコードブロックを取る"""
    m = re.search(r'### 共通画風句[^\n]*\n+```\n(.*?)\n```', 本文, re.S)
    if not m:
        sys.exit('✗ 絵柄仕様.md から共通画風句を取れなかった')
    return ' '.join(x.strip() for x in m.group(1).split('\n') if x.strip())


def キャラを取る(本文):
    """2節の `### 01 名（よみ）` ごとに、固定句・系統・登場を取り出す"""
    塊 = re.split(r'\n(?=### \d\d )', 本文)
    人々 = []
    for b in 塊:
        m = re.match(r'### (\d\d) ([^（]+)（([^）]*)）(.*)', b)
        if not m:
            continue
        番, 名, よみ, 印 = m.group(1), m.group(2).strip(), m.group(3), m.group(4)

        def 項(キー):
            mm = re.search(r'- \*\*' + キー + r'\*\*：(.*)', b)
            return mm.group(1).strip() if mm else ''

        固 = re.search(r'- \*\*固定句\*\*：`(.+?)`', b, re.S)
        if not 固:
            sys.exit(f'✗ {番} {名} に固定句がない')
        背 = re.search(r'- \*\*背景句\*\*：`(.+?)`', b)
        if not 背:
            sys.exit(f'✗ {番} {名} に背景句がない')
        系 = 項('系統')
        人々.append({
            '番': 番, '名': 名, 'よみ': よみ, '最重要': '★最重要' in 印,
            '系統': re.sub(r'[*`]', '', 系).split('／')[0].strip(),
            '系統全': re.sub(r'[*`]', '', 系),
            '登場': re.sub(r'[*`]', '', 項('登場')),
            '固定句': ' '.join(固.group(1).split()),
            '背景句': 背.group(1),
            '注意': re.sub(r'[*]', '', 項('注意'))[:120],
        })
    return 人々


def ノード名を引く(名):
    """相関図データでの呼び名。相関図に出る神は全員、顔/<ノード名>.png に絵を置く"""
    return 別名.get(名, 名)


def 優先順(人々):
    """話の順に並べる（docs/キャラ設定表.md 1節・2026年12月26日）"""
    def 初登場(p):
        m = re.search(r'\d+', p['登場'])
        return int(m.group()) if m else 99
    return sorted(人々, key=lambda p: (初登場(p), p['番']))


def 主な処理():
    共通 = 共通画風句を取る(読む(絵柄))
    人々 = 優先順(キャラを取る(読む(設定表)))
    if len(人々) != 58:
        sys.exit(f'✗ 58件のはずが {len(人々)}人しか取れなかった')

    行 = []
    行.append('# 基準画像プロンプト集（全58件）')
    行.append('')
    行.append('⚠ **このファイルは自動生成です。手で編集しないでください。**')
    行.append('直すときは元の文書を直して、`python3 tools/プロンプト/組み立て.py` を動かします。')
    行.append('')
    行.append('```')
    行.append('  元データ')
    行.append('    docs/キャラ設定表.md        固定句・背景句・系統・登場')
    行.append('    docs/絵柄仕様.md            共通画風句')
    行.append('')
    行.append('  組み立て方   共通画風句 ＋ 固定句 ＋ 場面句 ＋ 背景句')
    行.append('```')
    行.append('')
    行.append('## 使い方')
    行.append('')
    行.append('```')
    行.append('  ① 上から順に作る。話の順。決定済みの絵は作り直さない')
    行.append('  ② ユーザーがOKした絵は episodes/_anchors/決定/ に置く')
    行.append('       <番号>_<名前>_基準.png')
    行.append('  ③ 相関図の顔が要る人は、顔の部分を四角く切り抜いて')
    行.append('       tools/相関図/顔/<ノード名>.png に置く')
    行.append('  ④ 基準画像は差し替えない（絵柄仕様4節）。納得いくまで作り直してから確定する')
    行.append('```')
    行.append('')
    行.append('⚠ **年齢感は1枚ずつ見て決めない**（決定#82）。')
    行.append('年齢の近い人を横に並べ、順番が狂っていないかで判定します。')
    行.append('')
    行.append('⚠ **英語の句は未検証です**。決定済みの絵は、日本語の指示文と見本の絵で作りました。')
    行.append('最初の数枚で、**決定済みの絵と同じ画風か・勾玉の形・背景**を必ず確かめてください。')
    行.append('')
    行.append('---')
    行.append('')
    行.append('## 共通画風句（全員に入る。先頭に置く）')
    行.append('')
    行.append('```')
    行.append(共通)
    行.append('```')
    行.append('')
    行.append('---')
    行.append('')

    済数 = 0
    for i, p in enumerate(人々, 1):
        ノード名 = ノード名を引く(p['名'])
        済 = bool(glob.glob(os.path.join(根, 'episodes', '_anchors', '決定', f"{p['番']}_*_基準.png")))
        済数 += 済
        動物 = p['系統'].startswith('自然')
        句 = 場面句_顔なし if p['番'] in 顔なし else 場面句_動物 if 動物 else 場面句
        印 = '　★話をまたぐ' if p['最重要'] else ''
        行.append(f"### {i:02d}. {p['名']}（{p['よみ']}）{印}")
        行.append('')
        行.append(f"- 通し番号：{p['番']}　／　系統：{p['系統全']}")
        行.append(f"- 登場：{p['登場']}")
        行.append(f"- 絵：{'**決定済み（作り直さない）**' if 済 else 'まだ'}　／　相関図での置き場：`tools/相関図/顔/{ノード名}.png`")
        if p['注意']:
            行.append(f"- 注意：{p['注意']}")
        行.append('')
        行.append('```')
        行.append(f"{共通}, {p['固定句']}, {句}, {p['背景句']}")
        行.append('```')
        行.append('')

    行.append('---')
    行.append('')
    行.append('## 内訳')
    行.append('')
    行.append('```')
    行.append(f'  全部で     {len(人々)}件')
    行.append(f'  決定済み   {済数}件')
    行.append(f'  まだ       {len(人々) - 済数}件')
    行.append('```')
    行.append('')

    os.makedirs(os.path.dirname(出力先), exist_ok=True)
    with open(出力先, 'w', encoding='utf-8') as f:
        f.write('\n'.join(行) + '\n')
    print(f'✓ {len(人々)}件ぶんを書き出した（決定済み{済数}件）')
    print(f'  → {出力先}')


if __name__ == '__main__':
    主な処理()
