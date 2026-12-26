#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1話ぶんの絵の指示文（場面・神の顔・豆知識）を、docs と 場面/<話>.json から組み立てる。

  docs/絵柄仕様.md 1節・1b節 … 画風句（唯一の正）
  docs/キャラ設定表.md        … 固定句（唯一の正）
  場面/<話>.json              … 場面句（何を描くか）
        ↓
  出力/<話>_絵の指示文.md     … 人が読む用（手で編集しない）
  出力/<話>_絵の指示文.json   … 画像AIに送る用（手で編集しない）

  $ python3 場面の組み立て.py 01
"""
import glob
import json
import os
import re
import sys

import 組み立て as 基

ここ = os.path.dirname(os.path.abspath(__file__))
構図句 = 'main subjects centered and in the upper two-thirds, plain lower quarter'
# 人のいない場面に、画風だけの見本として渡す絵（docs/絵柄仕様.md 4節）
画風の見本 = 'アワシマ'
人でないもの = {'カグツチ', 'ヒルコ', 'アワシマ'}
豆知識の構図句 = ('main subject on the right half, left half dark and empty for a title, '
            'no people, no text')


def 置き換え(句, 前, 後):
    """docs の文言が変わって置き換えが空振りしたら、黙って進まず止める"""
    if 前 not in 句:
        sys.exit(f'✗ 画風句に「{前}」がない。docs/絵柄仕様.md の変更を確かめること')
    return 句.replace(前, 後)


def 画風句(型, 本文):
    通常 = 基.共通画風句を取る(本文)
    穏 = 'natural dignified expression, '
    背 = 'indigo to golden-ochre sky with flat stylized clouds, '
    if 型 == '通常':
        return 通常
    if 型 == '感情':
        return 置き換え(通常, 穏, '')
    if 型 == '遠景':
        return 置き換え(通常, 背, 'flat simplified ukiyo-e landscape, few large shapes, ')
    if 型 == '暗い':
        return 置き換え(通常, 背, 'flat dark indigo and black background, '
                               'light shown as flat shapes of color, ')
    if 型 == '戦闘':
        m = re.search(r'### 戦闘の画風句[^\n]*\n+```\n(.*?)\n```', 本文, re.S)
        if not m:
            sys.exit('✗ 絵柄仕様.md から戦闘の画風句を取れなかった')
        return ' '.join(m.group(1).split())
    sys.exit(f'✗ 知らない型：{型}')


def 決まった絵があるか(名):
    return len(glob.glob(os.path.join(基.根, 'episodes', '_anchors', '決定',
                                      f'[0-9][0-9]_{名}_基準.png'))) == 1


def 見本の説明(s, 人々):
    """見本の絵（参照）の何をまねるかを書く。人のいない場面は画風だけを写す"""
    if not s['人']:
        return ['Reference image 1 is for art style only (line, color, paper texture). '
                'Do not copy its island or sea.']
    出 = []
    for i, n in enumerate(s['人'], 1):
        同 = ('same appearance' if n in 人でないもの else 'same face, hair and clothes')
        呼 = 'Subject' if len(s['人']) == 1 else f'Subject {i}'
        出.append(f'{呼} ({同} as reference image {i}): {人々[n]["固定句"]}.')
    if any(n not in 人でないもの for n in s['人']):
        出.append('Use the reference images for the people only; do not copy the circular motif '
                  'behind the head or the frontal portrait pose.')
    return 出


def 主な処理(話):
    本文 = 基.読む(基.絵柄)
    人々 = {p['名']: p for p in 基.キャラを取る(基.読む(基.設定表))}
    元 = json.loads(基.読む(os.path.join(ここ, '場面', f'{話}.json')))
    出 = []

    for c in 元['顔']:
        p = 人々[c['人']]
        構図 = 基.場面句_動物 if p['系統'].startswith('自然') else 基.場面句
        足す = [c['足す']] if c.get('足す') else []
        出.append({'種類': '神の顔', '番': c['番'], '名': c['人'], '日': c['日'], '型': '通常',
                  '比率': '1:1', '大きさ': ['1K'], '参照': [],
                  '指示文': ', '.join([画風句('通常', 本文), p['固定句'], *足す, 構図, p['背景句']])})
    for s in 元['場面']:
        ない = [n for n in s['人'] if not 決まった絵があるか(n)]
        if ない:
            sys.exit(f"✗ {s['番']}：決まった絵が episodes/_anchors/決定/ にない → {ない}")
        出.append({'種類': '場面', '番': s['番'], '名': f"カット{s['カット']}", '日': s['日'],
                  '型': s['型'], '比率': '5:4', '大きさ': s.get('大きさ', ['1K']),
                  '参照': s['人'] or [画風の見本],
                  '指示文': ' '.join([画風句(s['型'], 本文).rstrip('.') + '.',
                                  *見本の説明(s, 人々),
                                  f"Scene: {s['句']}.", 構図句 + '.', 'No text.'])})
    for s in 元['豆知識']:
        出.append({'種類': '豆知識', '番': s['番'], '名': s['今の絵'], '日': s['日'],
                  '型': s['型'], '比率': '3:2', '大きさ': ['1K'], '参照': [画風の見本],
                  '指示文': f"{画風句(s['型'], 本文)}. {見本の説明({'人': []}, 人々)[0]} Scene: {s['句']}. {豆知識の構図句}."})

    行 = [f"# 第{int(話)}話「{元['題']}」絵の指示文", '',
         '⚠ このファイルは自動生成です。直すときは `tools/プロンプト/場面/` か docs を直して作り直します。', '']
    行 += ['## 一覧（何を描くか）', '', '| 番号 | 使う場所 | 描くもの | 画風 | 大きさ | 見本の絵 |', '|---|---|---|---|---|---|']
    for x in 出:
        所 = '相関図・見本' if x['種類'] == '神の顔' else x['名'] if x['種類'] == '場面' else '豆知識'
        物 = f"{x['名']}（{x['日']}）" if x['種類'] == '神の顔' else x['日']
        行.append(f"| {x['番']} | {所} | {物} | {x['型']} | {'と'.join(x['大きさ'])} | {'・'.join(x['参照']) or '—'} |")
    if 元.get('使い回し'):
        行 += ['', '### 新しく作らず、ほかの絵を使う場面', '', '| カット | 場面 | 作り方 |', '|---|---|---|']
        行 += [f"| {u['カット']} | {u['場面']} | {u['作り方']} |" for u in 元['使い回し']]
    行 += ['', 'すべて浮世絵風です。画風の「戦闘」だけ、黒とえんじの荒々しい色と構図にします。人のいない場面は、アワシマの絵を画風だけの見本にします。',
          '', '以下は、画像AIにそのまま送る英語の指示文です。', '']
    for 種 in ('神の顔', '場面', '豆知識'):
        組 = [x for x in 出 if x['種類'] == 種]
        if not 組:
            continue
        行 += [f'## {種}（{len(組)}枚）', '']
        for x in 組:
            行 += [f"### {x['番']}｜{x['名']}｜{x['日']}", '',
                  f"- 画風：{x['型']}　／　比率：{x['比率']}　／　見本の絵：{'・'.join(x['参照']) or 'なし'}",
                  '', '```', x['指示文'], '```', '']
    台 = os.path.join(ここ, '出力', f'{話}_絵の指示文')
    with open(台 + '.md', 'w', encoding='utf-8') as f:
        f.write('\n'.join(行))
    with open(台 + '.json', 'w', encoding='utf-8') as f:
        json.dump(出, f, ensure_ascii=False, indent=1)
    print('✓', {種: sum(x['種類'] == 種 for x in 出) for 種 in ('神の顔', '場面', '豆知識')}, '→', 台)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('使い方：python3 場面の組み立て.py 01')
    主な処理(sys.argv[1])
