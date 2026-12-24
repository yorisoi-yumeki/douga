#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""台本の語りを、字幕の1枚ずつに切り分ける。

  規則は docs/字幕仕様.md が唯一の正。ここはその実装。

  台本.md ──→ 字幕データ.py ──→ データ/<話>.json ──→ 字幕画像.py ──→ PNG

  $ python3 字幕データ.py          # 全15話
  $ python3 字幕データ.py 01 02    # 話を指定

  1枚 ＝ 1つの文（長ければ読点で分ける）。2行まで、1行22字まで。
  ふりがなは台本の「漢字（よみ）」をそのまま使う。
  範囲の決め方は音声テキスト（tools/音声/カタカナ化.py）と同じ関数を使う。
"""
import importlib.util
import json
import os
import re
import sys

ここ = os.path.dirname(os.path.abspath(__file__))
根 = os.path.abspath(os.path.join(ここ, '..', '..'))
sys.path.insert(0, os.path.join(根, 'tools', '尺'))
import 読み取り as 尺  # noqa: E402

_s = importlib.util.spec_from_file_location('カタカナ化', os.path.join(根, 'tools', '音声', 'カタカナ化.py'))
音 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(音)

設定 = json.load(open(os.path.join(ここ, '字幕設定.json'), encoding='utf-8'))
行字数 = 設定['1行の字数']
セリフ字数 = 設定['セリフ1行の字数']
最大行 = 設定['最大行数']
ルビ比 = 設定['ルビの字の大きさ'] / 設定['字の大きさ']
太字 = 音.太字
かな = 'ぁ-ん・ー'
漢 = 音.漢
カナ = 'ァ-ヶー・'


def 名前の一覧():
    """黄色にするカタカナの名前 ＝ 相関図のノード名（全話）"""
    名 = set()
    for p in sorted(os.listdir(os.path.join(根, 'tools', '相関図', 'データ'))):
        if re.fullmatch(r'\d\d\.json', p):
            s = open(os.path.join(根, 'tools', '相関図', 'データ', p), encoding='utf-8').read()
            for n in re.findall(r'"名": "([^"]+)"', s):
                for x in re.split(r'[・\s]', n):
                    if re.fullmatch(f'[{カナ}]{{3,}}', x):
                        名.add(x)
    名 |= set(設定['黄色にする名前_追加'])
    return sorted(名, key=len, reverse=True)


def 漢字の名前(色なし):
    """ルビの無い所でも黄色にする漢字の名前 → {語: 読み or ''}

    全15話でルビが付いている語（2字以上・色を付けない語を除く）と、読み表の語。
    読み表の語だけは読みを持つので、ルビも付ける。
    """
    名 = {}
    for i in range(1, 16):
        _, 塊々 = 尺.読む(f'{i:02d}')
        t = '\n'.join('\n'.join(b['語り']) for b in 塊々).replace('**', '')
        for m in re.finditer(f'([{漢}]+)（[{かな}]+）', t):
            w = m.group(1)
            if len(w) >= 2 and w not in 色なし:
                名.setdefault(w, '')
    for w in 音.またぐ表():               # 天の御柱 など、助詞をまたぐ語
        名.setdefault(w, '')
    for w, r in 音.読み表().items():
        if w not in 色なし:
            名[w] = r
    return dict(sorted(名.items(), key=lambda kv: -len(kv[0])))


# ── 1段落 → 字の列（1字ずつ。ルビは1かたまり）──────────────
def 字に分ける(段落, またぐ, 記録):
    """戻り値：字のリスト。1件 ＝ {字, ルビ?, 名?, 改?}
         改 ＝ 台本で改行していた位置（行を折る候補にする）
         誰 ＝ 話し手の印［名前］の直後の「に付ける
    """
    t = 段落.replace('**', 太字)
    # 演出指示などの丸括弧を削る（音声と同じ）。
    # ただし住所は字幕にだけ残す（音声では読まない。2026年12月13日）
    #   例：住吉大社（大阪市住吉区）
    #   ※くしふる神社（槵触神社）は残さない。「槵」が字幕の書体に無く、細い別の書体で出るため
    def 括弧(m):
        中 = m.group(1)
        # ※で始まる丸括弧＝ほかの説などの補足。字幕にだけ出す（決定#106❽・2026年12月19日）
        if re.fullmatch(f'[{かな}]+', 中) or re.search(r'[県市区町村]$', 中) or 中.startswith('※'):
            return m.group(0)
        return ''
    t = re.sub(r'（([^（）]*)）', 括弧, t)

    字々 = []
    次の誰 = None
    i = 0
    while i < len(t):
        c = t[i]
        if c == '［':
            j = t.index('］', i)
            次の誰 = t[i + 1:j]
            i = j + 1
            continue
        m = re.match(f'（([{かな}]+)）', t[i:])
        if m:
            前 = t[:i]
            語, _ = 音.置き換える範囲(前, m.group(1), またぐ)
            n = len(語.replace(太字, '')) if 語 else 0
            if n == 0:
                # 漢字とルビの間で台本が改行している（第14話の長い神名）。
                # 改行の前の漢字の並びを対象にする
                while n < len(字々) and not 字々[-1 - n].get('ルビ') \
                        and re.fullmatch(f'[{漢}]', 字々[-1 - n]['字']):
                    n += 1
            if n == 0:   # 対象が見つからないルビは、読みをそのまま出す
                字々.append({'字': m.group(1)})
            else:
                # 直前の n 字を1かたまりにまとめる（改行の印は捨てる）
                塊 = 字々[-n:]
                del 字々[-n:]
                字々.append({'字': ''.join(x['字'] for x in 塊), 'ルビ': m.group(1),
                             '後改': 塊[-1].get('後改', False)})
                記録['ルビ'] += 1
            i += m.end()
            continue
        if c == 太字:
            i += 1
            continue
        if c == '\n':
            if 字々:
                字々[-1]['後改'] = True
            i += 1
            continue
        字々.append({'字': c})
        if 次の誰 and c == '「':
            字々[-1]['誰'] = 次の誰
            次の誰 = None
        i += 1
    return 字々


def 幅(字):
    w = len(字['字'])
    if 字.get('ルビ'):
        w = max(w, len(字['ルビ']) * ルビ比)
    return w


def 列の幅(列):
    return sum(幅(x) for x in 列)


# ── 文に分ける ───────────────────────────────
def 文に分ける(字々):
    """。！？（と直後の」）で区切る。セリフの始まりでも区切る。"""
    文々, いま, 始 = [], [], 0
    for k, x in enumerate(字々):
        if x.get('誰') and いま:
            文々.append((始, いま)); いま, 始 = [], k
        if x.get('終') and k + 1 < len(字々):
            いま.append(x)
            文々.append((始, いま)); いま, 始 = [], k + 1
            continue
        いま.append(x)
        # 「（※…）」の補足は、次の語りとつなげず、それだけで1文にする（決定#110）
        if [y['字'] for y in いま[:2]] == ['（', '※']:
            if x['字'] == '）':
                文々.append((始, いま)); いま, 始 = [], k + 1
            continue
        終わり = x['字'] in '。！？'
        if 終わり:
            nx = 字々[k + 1]['字'] if k + 1 < len(字々) else ''
            if nx in '」』':
                continue
        if 終わり or (x['字'] in '」』' and len(いま) > 1 and いま[-2]['字'] in '。！？'):
            文々.append((始, いま)); いま, 始 = [], k + 1
    if いま:
        文々.append((始, いま))
    return 文々


def 折る候補(列):
    """行を折ってよい位置（その字の後ろ）を、よい順の重みつきで返す"""
    候 = {}
    深 = 0
    中 = set()      # 「」の内側の位置
    for k, x in enumerate(列):
        深 += x['字'].count('「') - x['字'].count('」')
        if 深 > 0:
            中.add(k)
    for k, x in enumerate(列[:-1]):
        c = x['字'][-1]
        nx = 列[k + 1]['字'][0]
        if nx in '、。！？」』）':
            continue                       # 行頭に句読点・閉じ括弧を置かない
        if c in '、':
            候[k] = 0
        elif nx in '「『':
            候[k] = 1
        elif c in '」』':
            候[k] = 3 if nx in 'とはがをにのもでや' else 1   # 「」の直後の助詞は前に付ける
        elif x.get('後改'):
            候[k] = 1
        elif re.match(f'[{かな}]', c) and not re.match(f'[{かな}]', nx):
            候[k] = 2                       # ひらがな → 漢字・カタカナ の切れ目（文節の切れ目に近い）
        elif c in 'はがをにでともへ' and re.match(f'[{かな}]', nx):
            候[k] = 3
    for k in 候:
        if k in 中 and 列[k]['字'] not in '、':
            候[k] += 2        # 「」の中では、読点以外で折らない
    return 候


def 二つに割る(列, 上限):
    """列を、左右とも 上限 以内で、なるべく釣り合う位置で割る。割れなければ None"""
    候 = 折る候補(列)
    全 = 列の幅(列)
    最良 = None
    for k, 重 in 候.items():
        左 = 列の幅(列[:k + 1]); 右 = 全 - 左
        if 左 > 上限 or 右 > 上限:
            continue
        点 = 重 * 5 + abs(左 - 右)
        if 最良 is None or 点 < 最良[0]:
            最良 = (点, k)
    return None if 最良 is None else 最良[1] + 1


def 行に組む(列, 上限):
    """1枚ぶんの列を行に分ける。2行に収まらなければ None"""
    if 列の幅(列) <= 上限:
        return [列]
    k = 二つに割る(列, 上限)
    return None if k is None else [列[:k], 列[k:]]


def 枚に分ける(列, 上限):
    """1文を、2行に収まる枚数に分ける（読点・括弧の切れ目で）"""
    行 = 行に組む(列, 上限)
    if 行 is not None:
        return [行]
    k = 二つに割る(列, 上限 * 最大行)
    if k is None:   # どうしても割れない（ふつうは起きない）
        k = len(列) // 2
    return 枚に分ける(列[:k], 上限) + 枚に分ける(列[k:], 上限)


# ── 色と種類 ─────────────────────────────────
def 名前に印(列, 名々, 色なし, 漢名):
    """黄色にする字に 名=True を付ける。名前は字をまとめて1かたまりにする。

      ❶ ルビの付いた語          → 黄色（色を付けない語.json に載っているものを除く）
      ❷ カタカナの名前          → 黄色（相関図のノード名）
      ❸ ルビの無い漢字の名前    → 黄色。読み表に読みがあればルビも付ける
           （台本は2回目以降ルビを省くので、同じ語の色をそろえるため）
    """
    出 = []
    k = 0
    while k < len(列):
        x = 列[k]
        if x.get('ルビ'):
            x = dict(x, 名=x['字'] not in 色なし)
            出.append(x); k += 1; continue
        文 = ''.join(y['字'] if not y.get('ルビ') else '\uFFFF' for y in 列[k:k + 30])
        当 = next((n for n in 漢名 if 文.startswith(n)), None)
        if 当 and not (k and re.match(f'[{漢}]', 列[k - 1]['字'][-1]) and not 列[k - 1].get('ルビ')):
            塊 = 列[k:k + len(当)]
            y = {'字': 当, '名': True, '後改': 塊[-1].get('後改', False)}
            if 漢名[当]:
                y['ルビ'] = 漢名[当]
            出.append(y); k += len(当); continue
        # カタカナの名前（最長一致）
        文 = ''.join(y['字'] if not y.get('ルビ') else '￿' for y in 列[k:k + 20])
        当 = next((n for n in 名々 if 文.startswith(n)), None)
        if 当 and not re.match(f'[{カナ}]', 列[k - 1]['字'][-1] if k else ' '):
            塊 = 列[k:k + len(当)]
            出.append({'字': 当, '名': True, '後改': 塊[-1].get('後改', False)})
            k += len(当); continue
        出.append(x); k += 1
    return 出



def 流す(話, 名々, 色なし, またぐ, 漢名):
    道, 塊々 = 尺.読む(話)
    記録 = {'ルビ': 0}
    枚々 = []
    for b in 塊々:
        段落々 = re.split(r'\n\s*\n', '\n'.join(b['語り']).strip())
        for 段 in 段落々:
            if not 段.strip():
                continue
            字々 = 字に分ける(段, またぐ, 記録)
            字々 = 名前に印(字々, 名々, 色なし, 漢名)
            for 文, 誰 in 文と話し手(字々):
                for 行 in 枚に分ける(文, セリフ字数 if 誰 else 行字数):
                    枚々.append({
                        'ブロック': b['番号'] if b['種類'] == 'カット' else b['種類'],
                        '種類': 'セリフ' if 誰 else '語り',
                        '話し手': 誰,
                        '行': [[{k: v for k, v in x.items() if k in ('字', 'ルビ', '名')} for x in 行_]
                               for 行_ in 行],
                    })
    return 道, 枚々, 記録


def 文と話し手(字々):
    """文に分け、それぞれに話し手を付ける。

    話し手の印が付いた「から、対応する」までがセリフ。
    セリフが複数の文にまたがるときは、その全部に話し手を付ける。
    """
    範囲 = []
    for s, x in enumerate(字々):
        if not x.get('誰'):
            continue
        深, e = 0, len(字々) - 1
        for k in range(s, len(字々)):
            if 字々[k]['字'] == '「':
                深 += 1
            elif 字々[k]['字'] == '」':
                深 -= 1
                if 深 == 0:
                    e = k
                    break
        範囲.append((s, e, x['誰']))
        字々[e]['終'] = True
    出 = []
    for 始, 文 in 文に分ける(字々):
        誰 = next((w for s, e, w in 範囲 if s <= 始 <= e), None)
        出.append((文, 誰))
    return 出


def main():
    話々 = sys.argv[1:] or [f'{i:02d}' for i in range(1, 16)]
    名々 = 名前の一覧()
    色なし = set(json.load(open(os.path.join(ここ, '色を付けない語.json'), encoding='utf-8'))['語'])
    またぐ = 音.またぐ表()
    漢名 = 漢字の名前(色なし)
    os.makedirs(os.path.join(ここ, 'データ'), exist_ok=True)
    総 = 0
    for 話 in 話々:
        道, 枚々, 記 = 流す(話, 名々, 色なし, またぐ, 漢名)
        json.dump({'話': 話, '台本': os.path.relpath(道, 根), '枚': 枚々},
                  open(os.path.join(ここ, 'データ', f'{話}.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
        セ = sum(1 for x in 枚々 if x['種類'] == 'セリフ')
        print(f'第{話}話  {len(枚々):4d}枚（うちセリフ{セ:3d}）  ルビ{記["ルビ"]:3d}件')
        総 += len(枚々)
    print(f'\n合計 {総}枚')


if __name__ == '__main__':
    main()
