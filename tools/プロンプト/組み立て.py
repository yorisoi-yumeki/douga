#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""基準画像のプロンプトを、docs から自動で組み立てる。

  docs/キャラ設定表.md   … 固定句・系統・登場（唯一の正）
  docs/絵柄仕様.md       … 共通画風句・カット種別ごとの例外（唯一の正）
  tools/相関図/共通設定.json … 顔を置かないノード（決定#80）
        ↓
  tools/プロンプト/出力/基準画像.md  … コピペできる48人ぶん

⚠ 出力は**手で編集しない**。直すときは docs を直してこれを動かす。
   手で直すと、次に動かしたときに消える（決定#62の自動化方針）。

  $ python3 組み立て.py
"""
import json
import os
import re
import sys

ここ = os.path.dirname(os.path.abspath(__file__))
根 = os.path.abspath(os.path.join(ここ, '..', '..'))   # リポジトリの直下

設定表 = os.path.join(根, 'docs', 'キャラ設定表.md')
絵柄 = os.path.join(根, 'docs', '絵柄仕様.md')
共通設定 = os.path.join(根, 'tools', '相関図', '共通設定.json')
出力先 = os.path.join(ここ, '出力', '基準画像.md')

# ─────────────────────────────────────────────
# キャラ設定表の名前 → 相関図データのノード名
# ⚠ 2つの文書で呼び方が違うものだけを書く。増やすときはここに足す
別名 = {
    '黄泉醜女': 'ヨモツシコメ', '宗像三女神': 'ムナカタサンジョシン',
    'ウズメ': 'アメノウズメ', 'タヂカラオ': 'アメノタヂカラオ',
    '八十神': 'ヤソガミ', '白兎': 'シロウサギ', 'サクヤヒメ': 'コノハナサクヤヒメ',
}

# 基準画像の場面句（docs/ツール検証キット.md 3-3 の1枚目）
場面句 = 'front view, bust-up portrait, facing the viewer, centered composition'
# 人型でないノードは「バストアップ」と言っても意味がないので全身にする
場面句_動物 = 'front view, full body, facing the viewer, centered composition'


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
        系 = 項('系統')
        人々.append({
            '番': 番, '名': 名, 'よみ': よみ, '最重要': '★最重要' in 印,
            '系統': re.sub(r'[*`]', '', 系).split('／')[0].strip(),
            '系統全': re.sub(r'[*`]', '', 系),
            '登場': re.sub(r'[*`]', '', 項('登場')),
            '固定句': ' '.join(固.group(1).split()),
            '注意': re.sub(r'[*]', '', 項('注意'))[:120],
        })
    return 人々


def 顔が要るか(名):
    設 = json.load(open(共通設定, encoding='utf-8'))
    置かない = set(設['ノード']['顔']['置かない']['一覧'])
    ノード名 = 別名.get(名, 名)
    return ノード名 not in 置かない, ノード名


def 優先順(人々):
    """docs/キャラ設定表.md 1節が定める、基準画像を作る順番（決定#83）"""
    先 = ['アマテラス', 'スサノオ', 'オオクニヌシ', 'イザナギ', 'イザナミ',
          'アメノオシホミミ', 'ニニギ', 'ホオリ']
    順 = {n: i for i, n in enumerate(先)}
    return sorted(人々, key=lambda p: (順.get(p['名'], 99), p['番']))


def 主な処理():
    共通 = 共通画風句を取る(読む(絵柄))
    人々 = 優先順(キャラを取る(読む(設定表)))
    if len(人々) != 48:
        sys.exit(f'✗ 48人のはずが {len(人々)}人しか取れなかった')

    行 = []
    行.append('# 基準画像プロンプト集（全48人）')
    行.append('')
    行.append('⚠ **このファイルは自動生成です。手で編集しないでください。**')
    行.append('直すときは元の文書を直して、`python3 tools/プロンプト/組み立て.py` を動かします。')
    行.append('')
    行.append('```')
    行.append('  元データ')
    行.append('    docs/キャラ設定表.md        固定句・系統・登場')
    行.append('    docs/絵柄仕様.md            共通画風句・カット種別ごとの例外')
    行.append('    tools/相関図/共通設定.json  顔を置かないノード（決定#80）')
    行.append('')
    行.append('  組み立て方   共通画風句 ＋ 固定句 ＋ 場面句')
    行.append('```')
    行.append('')
    行.append('## 使い方')
    行.append('')
    行.append('```')
    行.append('  ① 上から順に作る。順番は決定#83（話をまたぐ人ほど先）')
    行.append('  ② できた絵は episodes/_anchors/ に置く')
    行.append('       <番号>_<名前>_基準.png')
    行.append('  ③ 相関図の顔が要る人は、顔を丸く切って（決定#81）')
    行.append('       tools/相関図/顔/<ノード名>.png に置く')
    行.append('  ④ 基準画像は差し替えない（絵柄仕様4節）。納得いくまで作り直してから確定する')
    行.append('```')
    行.append('')
    行.append('⚠ **年齢感は1枚ずつ見て決めない**（決定#82）。')
    行.append('年齢の近い人を横に並べ、順番が狂っていないかで判定します。')
    行.append('')
    行.append('⚠ **これらの句は未検証です**（決定#85）。Canvaの枠が切れて出し直せていません。')
    行.append('最初の数枚で、**帯の色・勾玉の形・背景**を必ず確かめてください。')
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

    要る数 = 0
    for i, p in enumerate(人々, 1):
        顔, ノード名 = 顔が要るか(p['名'])
        要る数 += 1 if 顔 else 0
        動物 = p['系統'].startswith('自然')
        句 = 場面句_動物 if 動物 else 場面句
        印 = '　★話をまたぐ' if p['最重要'] or i <= 8 else ''
        行.append(f"### {i:02d}. {p['名']}（{p['よみ']}）{印}")
        行.append('')
        行.append(f"- 通し番号：{p['番']}　／　系統：{p['系統全']}")
        行.append(f"- 登場：{p['登場']}")
        行.append(f"- 相関図の顔：{'**要る** → `tools/相関図/顔/' + ノード名 + '.png`' if 顔 else '要らない（決定#80）'}")
        if p['注意']:
            行.append(f"- 注意：{p['注意']}")
        行.append('')
        行.append('```')
        行.append(f"{共通}, {p['固定句']}, {句}")
        行.append('```')
        行.append('')

    行.append('---')
    行.append('')
    行.append('## 内訳')
    行.append('')
    行.append('```')
    行.append(f'  全部で             {len(人々)}人')
    行.append(f'  相関図の顔が要る   {要る数}人')
    行.append(f'  顔が要らない       {len(人々) - 要る数}人（道具・島・まとめ・意図的に描かない）')
    行.append('```')
    行.append('')

    os.makedirs(os.path.dirname(出力先), exist_ok=True)
    with open(出力先, 'w', encoding='utf-8') as f:
        f.write('\n'.join(行) + '\n')
    print(f'✓ {len(人々)}人ぶんを書き出した（顔が要るのは{要る数}人）')
    print(f'  → {出力先}')


if __name__ == '__main__':
    主な処理()
