#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""台本の語りを、音声合成にそのまま渡せるテキストに変換する。

  なぜ必要か
    ElevenLabs の発音辞書は日本語で当てにならない。
    確実なのは「送る前に読みへ置き換えておく」こと。
    さいわい台本は「漢字（よみ）」の形でルビを持っているので、それを使う。

  変換の規則
    ❶ ルビ 漢字（ひらがな） → ひらがな に置き換える
    ❷ ひらがな以外の丸括弧（演出指示・補足）は丸ごと削る
         ＝ docs/尺の計算ルール.md 1節の字数の数え方と同じ扱い
    ❸ 鍵括弧「」と強調記号 ** は記号だけ取る（中身は読む）
    ❹ 読み表（docs/漢字と読み一覧.md）に載っていて、ルビが付いていない
       名前は、表の読みに置き換える

  ★出力を手で直さないこと（決定#86）。直すなら台本か docs を直して動かす。
"""
import json
import os
import re
import sys

ここ = os.path.dirname(os.path.abspath(__file__))
根 = os.path.abspath(os.path.join(ここ, '..', '..'))
sys.path.insert(0, os.path.join(根, 'tools', '尺'))
import 読み取り as 尺                                    # noqa: E402

出力 = os.path.join(ここ, '出力')
出力v4 = os.path.join(ここ, '出力_v4')   # ElevenLabs v4 用（間のタグ入り）
漢 = '一-龥々〆ヶ'
かな = 'ぁ-ん・ー'


# ── 読み表（ルビが付いていない名前のため）─────────────────
def 読み表():
    道 = os.path.join(根, 'docs', '漢字と読み一覧.md')
    表 = {}
    for 行 in open(道, encoding='utf-8'):
        欄 = [x.strip() for x in 行.split('|')]
        if len(欄) < 6 or not 欄[1].isdigit():
            continue
        名, 読 = 欄[2], 欄[3].replace('✔', '').strip()
        if re.fullmatch(f'[{かな}]+', 読) and re.search(f'[{漢}]', 名):
            表[名] = 読
    return 表


# ── ルビの前を何文字消すか ──────────────────────────
def またぐ表():
    """読みが助詞をまたぐ語の一覧を読む（人が確認したもの）。

    機械で見分けようとすると誤る。
      天の浮橋（あめのうきはし）   読みが「天の」を含む     → またぐ
      腰の十拳剣（とつかのつるぎ） 「の」は十拳剣自身の読み → またがない
    どちらも助詞「の」が読みに現れるので、規則では分けられない。
    """
    道 = os.path.join(ここ, '読みの範囲.json')
    return json.load(open(道, encoding='utf-8'))['またぐ']


def 置き換える範囲(前, 読, またぐ):
    """ルビの直前のどこまでが、その読みの対象かを決める。

    ❶ 「またぐ」表に載っている語が直前にあれば、それを丸ごと置き換える
    ❷ 載っていなければ、直前の漢字の並びだけを置き換える（安全側）
    """
    for 語 in sorted(またぐ, key=len, reverse=True):
        if 前.endswith(語) and またぐ[語] == 読:
            return 語, True
    m = re.search(f'[{漢}]+$', 前)
    return (m.group(), False) if m else ('', False)


def 変換(本文, 表, またぐ, 記録):
    t = 本文.replace('**', '')
    t = re.sub(r'［[^］]*］', '', t)   # ⓪ 話し手の印（字幕用・読まない。docs/字幕仕様.md）

    # ❷ ひらがな以外の丸括弧を削る
    def 括弧(m):
        中 = m.group(1)
        if re.fullmatch(f'[{かな}]+', 中):
            return m.group(0)
        記録['削った括弧'].append(中)
        return ''
    t = re.sub(r'（([^（）]*)）', 括弧, t)

    # ❶ ルビを読みに置き換える（後ろから処理して位置ずれを防ぐ）
    for m in reversed(list(re.finditer(f'（([{かな}]+)）', t))):
        読 = m.group(1)
        語, 伸 = 置き換える範囲(t[:m.start()], 読, またぐ)
        if not 語:
            t = t[:m.start()] + 読 + t[m.end():]
            記録['ルビ'] += 1
            continue
        始 = m.start() - len(語)
        t = t[:始] + 読 + t[m.end():]
        記録['ルビ'] += 1
        if 伸:
            記録['伸ばした'].append((語, 読))

    # ❸ 鍵括弧の記号を取る
    t = t.replace('「', '').replace('」', '')

    # ❹ ルビの無い名前を読み表で置き換える（長い名前から）
    for 名 in sorted(表, key=len, reverse=True):
        if 名 in t:
            記録['表で置換'].append((名, 表[名], t.count(名)))
            t = t.replace(名, 表[名])
    return t


def 間を入れる(文):
    """ElevenLabs v4 用に、空行へ「間」のタグを入れる（2026年12月12日）。

      v4 は SSML の <break> を読まない。代わりに Audio Tag を使う。
        カットの切れ目（ブロックの間）  → [long pause]
        カットの中の段落の切れ目（空行） → [pause]
      秒数は指定できない（モデルが文脈で決める）。
      ⚠ タグも文字数として課金される。
    """
    塊 = 文.split('\n\n\n')
    塊 = [re.sub(r'\n\n+', '\n[pause]\n', x.strip()) for x in 塊]
    return '\n[long pause]\n'.join(塊)


def 流す(話, 表, またぐ):
    道, 塊々 = 尺.読む(話)
    記録 = {'ルビ': 0, '伸ばした': [], '削った括弧': [], '表で置換': []}
    出 = []
    for b in 塊々:
        本文 = '\n'.join(b['語り']).strip()
        if not 本文:
            continue
        出.append(変換(本文, 表, またぐ, 記録).strip())
    出 = [re.sub(r'\n{3,}', '\n\n', x) for x in 出 if x]
    文 = '\n\n\n'.join(出)       # ブロックの間は空行2つ（v4用に区別するため）
    return 道, 文, 記録


def main():
    話々 = sys.argv[1:] or [f'{i:02d}' for i in range(1, 16)]
    表 = 読み表()
    またぐ = またぐ表()
    os.makedirs(出力, exist_ok=True)
    os.makedirs(出力v4, exist_ok=True)
    print(f'読み表 {len(表)}件・助詞をまたぐ語 {len(またぐ)}件を読み込んだ\n')
    総 = {'ルビ': 0, '伸': 0, '括弧': 0, '字': 0, 'v4': 0}
    報告 = []
    for 話 in 話々:
        道, 文, 記 = 流す(話, 表, またぐ)
        普通 = re.sub(r'\n{3,}', '\n\n', 文)
        open(os.path.join(出力, f'{話}.txt'), 'w', encoding='utf-8').write(普通 + '\n')
        v4 = 間を入れる(文)
        open(os.path.join(出力v4, f'{話}.txt'), 'w', encoding='utf-8').write(v4 + '\n')
        総['v4'] += len(v4)
        文 = 普通
        残 = len(re.findall(f'[{漢}]', 文))
        print(f'第{話}話  {len(文):5,}字  ルビ{記["ルビ"]:3d}件'
              f'（うち前へ伸ばした{len(記["伸ばした"]):2d}件）'
              f'  括弧を削った{len(記["削った括弧"]):2d}件  残る漢字{残:4d}字')
        総['ルビ'] += 記['ルビ']; 総['伸'] += len(記['伸ばした'])
        総['括弧'] += len(記['削った括弧']); 総['字'] += len(文)
        報告.append((話, 記))
    print(f'\n合計  {総["字"]:,}字  ルビ{総["ルビ"]}件'
          f'（前へ伸ばした{総["伸"]}件）  削った括弧{総["括弧"]}件')
    print(f'✓ {出力} に書き出した')
    print(f'✓ {出力v4} に間のタグ入りを書き出した  {総["v4"]:,}字（タグのぶん +{総["v4"]-総["字"]:,}字）')
    書く要確認(報告)


def 書く要確認(報告):
    先 = os.path.join(出力, '_要確認.md')
    o = ['# 音声テキストの要確認リスト', '',
         '`カタカナ化.py` が自動で判断した箇所。**耳で確かめること。**',
         '手で直さないこと（決定#86）。直すなら台本か docs を直す。', '']
    o += ['## 1. ルビを前へ伸ばした箇所（読みが助詞をまたいだと判断した）', '',
          'ここを誤ると「天のあめのやすかわ」のような二重読みになる。', '',
          '| 話 | 置き換えた範囲 | 読み |', '|---|---|---|']
    for 話, 記 in 報告:
        for 語, 読 in 記['伸ばした']:
            o.append(f'| {話} | {語} | {読} |')
    o += ['', '## 2. 読ませずに削った丸括弧', '',
          '演出指示や補足。読ませるべきものが混じっていないか確かめる。', '',
          '| 話 | 中身 |', '|---|---|']
    for 話, 記 in 報告:
        for 中 in 記['削った括弧']:
            o.append(f'| {話} | {中} |')
    o += ['', '## 3. 読み表で置き換えた名前（ルビが無かったもの）', '',
          '| 話 | 漢字 | 読み | 回数 |', '|---|---|---|---|']
    for 話, 記 in 報告:
        for 名, 読, n in 記['表で置換']:
            o.append(f'| {話} | {名} | {読} | {n} |')
    open(先, 'w', encoding='utf-8').write('\n'.join(o) + '\n')
    print(f'✓ {先} に要確認リストを書いた')


if __name__ == '__main__':
    main()
