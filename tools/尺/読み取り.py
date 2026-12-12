#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""台本を読んで、ブロック（カット・L0・導入）と字数を取り出す。

  字数の数え方・尺の計算モデルは docs/尺の計算ルール.md が唯一の正。
  ここはその実装であって、規則そのものではない。
"""
import glob
import os
import re

根 = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
台本置き場 = os.path.join(根, 'episodes')

係数 = 5.5          # 字/秒（330字/分）。実測が出たらここだけ差し替える
L0秒 = 1.5          # 決定#54で約15秒へ差し替える予定
まとめ余白 = 5.0    # まとめカットのL3を読ませる余白
カット間 = 1.0      # カット切り替えの間


def 字数(本文):
    """docs/尺の計算ルール.md 1節のとおりに数える。

    除くのは⓪話し手の印［］（中身ごと）❶ルビの丸括弧（中身ごと）❷鍵括弧❸強調記号❹空白・改行。
    句読点と中点は数える。
    """
    t = re.sub(r'［[^］]*］', '', 本文)    # ⓪ 話し手の印（字幕用・読まない）
    t = re.sub(r'（[^（）]*）', '', t)      # ❶
    t = t.replace('「', '').replace('」', '')  # ❷
    t = t.replace('**', '')                    # ❸
    t = re.sub(r'\s', '', t)                   # ❹
    return len(t)


def 台本の道(話):
    見 = sorted(glob.glob(os.path.join(台本置き場, f'{話}_*', f'{話}_*_台本*.md')))
    見 = [p for p in 見 if 話 != '01' or '_v2' in p]
    if not 見:
        raise SystemExit(f'✗ 第{話}話の台本が見つかりません')
    return 見[0]


def 読む(話):
    """本文側のブロックを、出てくる順に取り出す。

    戻り値の1件 ＝ {種類, 番号, 題, 字数, 行}
      種類は 'カット' / 'L0' / '導入'
    """
    道 = 台本の道(話)
    行々 = open(道, encoding='utf-8').read().split('\n')

    # 「## 1. 全体の時間配分」の表と、本文の見出しを取り違えないよう、
    # 本文は最初の ### 【カット1】 から読み始める
    始 = next((i for i, l in enumerate(行々)
               if re.match(r'^### 【カット1】', l)), None)
    if 始 is None:
        raise SystemExit(f'✗ 第{話}話：本文の始まり（カット1）が見つかりません')

    塊々 = []
    いま = None
    場所節 = False
    for i in range(始, len(行々)):
        l = 行々[i]
        m = re.match(r'^### 【カット(\d+)】\s*([\d:]+)\s*-\s*([\d:]+)｜(.*)$', l)
        if m:
            いま = {'種類': 'カット', '番号': int(m.group(1)), '題': m.group(4).strip(),
                    '旧始': m.group(2), '旧終': m.group(3), '語り': [], '行': i}
            塊々.append(いま); continue
        m = re.match(r'^### 【([\d:]+)】\s*(L0 .*)$', l)
        if m:
            いま = {'種類': 'L0', '番号': None, '題': m.group(2).strip(),
                    '旧始': m.group(1), '旧終': None, '語り': [], '行': i}
            塊々.append(いま); continue
        # 「場所と神社」節の導入。節の見出しの直後、最初の ### より前にある
        m = re.match(r'^## [\d.]+\.?\s*【([\d:]+)\s*-\s*([\d:]+)】\s*場所と神社', l)
        if m:
            場所節 = True
            いま = {'種類': '導入', '番号': None, '題': '場所と神社の導入',
                    '旧始': m.group(1), '旧終': None, '語り': [], '行': i}
            塊々.append(いま); continue
        if l.startswith('> ') or l == '>':
            if いま is not None:
                いま['語り'].append(l[2:] if l.startswith('> ') else '')
        elif l.startswith('## ') and 場所節 is False and いま and いま['種類'] == 'カット':
            pass   # 節の切れ目では何もしない（語りは ### 単位で区切られる）

    for b in 塊々:
        b['字数'] = 字数('\n'.join(b['語り']))
    return 道, 塊々
