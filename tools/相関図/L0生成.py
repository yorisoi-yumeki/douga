#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L0（登場人物紹介カット）を書き出す。

  L0 ＝ 冒頭0:30に全画面で約15秒出す「今日の物語に登場する神々」。
  語りに合わせて1柱ずつ現れる（相関図仕様書1節・決定#54）。
  ここが書き出すのは【全部出そろった最後の状態】の1枚。

  ⚠ データは新しく持たない。データ/<話>.json の実ノードから導く。
     ❶ 形（道具・ことば）のノードは出さない（タイトルが「神々」のため）
     ❷ 帯とその並びは、ページに出てくる順にそのまま使う
     ❹ データの「L0に出さない」に書いた神は出さない（語りに出る神だけにする・決定#109）
     ❸ 色の凡例は、その話で実際に使う系統だけ（決定#54）

  $ python3 L0生成.py          # 全話
  $ python3 L0生成.py 01 10    # 話を指定

  ノードの大きさは話ごとに自動で決まる。帯が3段までに収まれば 440×180、
  収まらなければ 440×100（第11・14・15話）。
"""
import json
import os
import subprocess
import sys

ここ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ここ)
import 生成 as L1                       # 配色・書体の取り寄せを借りる

設定 = L1.設定
データ置き場 = os.path.join(ここ, 'データ')
出力 = os.path.join(ここ, '出力', 'L0')
一時 = os.path.join(ここ, '.html', 'L0')

# ── 寸法（相関図仕様書1節「紹介カットの座標」のとおり）──────────
幅, 高さ = 1920, 1080
# ⚠ 仕様書1節は 440×180・帯3段までだが、それだと第10・11・14・15話が入らない
#   （2026年12月10日に全15話で実測）。--小 で L3 と同じ 440×100 にすると
#   帯5段まで置けて、全15話が同じ形に収まる
#   帯3段までに収まる話は 440×180、収まらない話は 440×100 に自動で落とす
#   （ユーザー選択・2026年12月10日。案2＝帯はまとめず、入らない話だけ筐を薄くする）
枠幅 = 440
横すきま = 40
外周横 = 20
# ⚠ 仕様書1節は「題y=70・副題y=112」だが、題は52pxなので下端が122になり
#   副題と重なる（2026年12月10日に実測して判明）。題を50に上げ、副題を108にした
題y, 題字 = 50, 52
副題y, 副題字 = 108, 30
帯上端, 帯下端 = 148, 990     # この間に帯のかたまりを縦中央で置く
帯間 = 20

# 大きい規格（仕様書1節）と、入らないとき用の小さい規格
規格々 = {
    '大': {'枠高': 180, 'ノード上げ': 60, '帯下余白': 14, '行間': 20, '漢字字': 32,
           'あき': 16, '名': '440×180px・仕様書1節の規格'},
    '小': {'枠高': 100, 'ノード上げ': 40, '帯下余白': 12, '行間': 16, '漢字字': 24,
           'あき': 10, '名': '440×100px・帯が入らない話だけの小さい規格'},
}


def 帯の高さ(規, 行数):
    return (規['ノード上げ'] + 規['枠高'] * 行数
            + 規['行間'] * (行数 - 1) + 規['帯下余白'])


def 要る高さ(規, 帯々):
    return (sum(帯の高さ(規, len(行に割る(v))) for v in 帯々.values())
            + 帯間 * (len(帯々) - 1))


def 規格を選ぶ(帯々):
    """入るほうの規格を選ぶ。大きいほうを優先する"""
    for 鍵 in ('大', '小'):
        if 要る高さ(規格々[鍵], 帯々) <= 帯下端 - 帯上端:
            return 鍵, 規格々[鍵]
    return None, None


def 行に割る(名々):
    """横は最大列までなので、超えたぶんは次の行に折る。

      ⚠ 横に5つ以上並べると1枚の幅が足りず、神名が48px（決定#6の読める下限）を
        割る。第10話「天の側」7人を横に並べると26pxまで落ちる。
        幅ではなく【行】で受けるのが、名前の大きさを守る唯一の方法。
    """
    行数 = -(-len(名々) // 最大列)          # 切り上げ
    基 = len(名々) // 行数
    余 = len(名々) % 行数
    出, i = [], 0
    for r in range(行数):
        n = 基 + (1 if r < 余 else 0)
        出.append(名々[i:i + n]); i += n
    return 出
帯左, 帯幅 = 20, 1880
凡例y, 凡例字 = 1004, 40
# ── 凡例の言い方（L0だけの言い換え・2026年12月10日のユーザー指示）────
#   ⚠ 系統の名前（天上・地上…）と色名（露草色・煉瓦色…）は決定#59の正式名で、
#     共通設定.json と仕様書が唯一の正。ここは変えない。
#     ただし L0 は初めて見る人に向けた凡例なので、
#     「露草色＝天上」では色名が難しく、「天上」の意味も伝わらない。
#     そこで L0 の凡例だけ、やさしい言い方に置き換える
凡例の言い方 = {
    '天上': ('青',  '天の神々'),
    '地上': ('茶',  '地上の神々'),
    '王統': ('黄',  '天皇の家系'),
    '怪異': ('紫',  '神話の怪物'),
    '敵対': ('赤',  '対立した勢力'),
    '自然': ('緑',  '島・自然'),
}
見本 = 44
神名字 = 48
最小神名字 = 32
題色, 副題色, 凡例色 = '#4A4336', '#8A7F6E', '#5A5245'
最大列 = 4


def 検算():
    assert 枠幅 * 最大列 + 横すきま * (最大列 - 1) + 外周横 * 2 == 幅, '横が合わない'
    assert 要る高さ(規格々['小'], {str(i): ['x'] for i in range(5)}) \
        <= 帯下端 - 帯上端, '小さい規格でも帯5段が入らない'
    assert 題y + 題字 <= 副題y, '題と副題が重なる'
    assert 副題y + 副題字 <= 帯上端, '副題と帯が重なる'
    assert 帯下端 <= 凡例y, '帯の置き場が凡例に重なる'
    assert 凡例y + 見本 <= 高さ, '凡例が画面からはみ出す'


def 字の大きさ(名):
    使える = 枠幅 - 24 * 2
    return max(最小神名字, min(神名字, 使える // max(1, len(名))))


帯データ = os.path.join(データ置き場, 'L0帯.json')


def ラベルを付け直す(話, 帯々):
    """本編の帯ラベルを、L0用の「関係で示す」言い方に置き換え、並べ直す。

      ⚠ 本編（L1）の帯ラベルは「ホオリの代」「子の代」「天から降りた代」のように、
        その話をすでに知っている人にしか通じない。L0は物語が始まる前に出る画面なので
        「誰の親か」「誰の子か」で書き直す（ユーザー指示・2026年12月10日）。
        言い換えの表は データ/L0帯.json が唯一の正。
    """
    表 = json.load(open(帯データ, encoding='utf-8'))['話'].get(話)
    if not 表:
        return 帯々
    決めた = [元 for 元, _ in 表]
    漏れ = [k for k in 帯々 if k not in 決めた]
    無い = [元 for 元 in 決めた if 元 not in 帯々]
    if 漏れ or 無い:
        sys.exit(f'✗ 第{話}話：L0帯.json と実データが合わない'
                 + (f'／表に無い帯: {漏れ}' if 漏れ else '')
                 + (f'／実データに無い帯: {無い}' if 無い else ''))
    return {新: 帯々[元] for 元, 新 in 表}


# ── 帯をまとめる（A案＝440×180 は帯3段までしか置けないため）──────
#   ⚠ 本編の帯は場面ごとに組み替わるので、L0でそのまま使うと4段になる話がある。
#     神は1人も減らさず、世代の近い帯どうしを1つにまとめて3段に収める。
#     並べる順は、ここに書いた順（世代の古い順）。
帯をまとめる = {
    '11': [(['主役の祖母', '主役の父'], '主役の祖母と父')],
    '14': [(['主役の祖父', '主役の父と母'], '主役の祖父・父・母')],
    '15': [(['天から助ける神', '道を導くもの'], '天からの助け')],
}


def まとめる(話, 帯々):
    # ⚠ ユーザーは案2（帯はまとめず、入らない話だけ筐を薄くする）を選んだので、
    #   既定では【まとめない】。--まとめる を付けたときだけ下の表を使う
    if '--まとめる' not in sys.argv:
        return 帯々
    for 元々, 新ラベル in 帯をまとめる.get(話, []):
        あるもの = [k for k in 元々 if k in 帯々]
        if len(あるもの) < 2:
            continue
        並び = list(帯々)
        置く = min(並び.index(k) for k in あるもの)
        中身 = [名 for k in 元々 if k in 帯々 for 名 in 帯々[k]]
        新 = {}
        for i, k in enumerate(並び):
            if i == 置く:
                新[新ラベル] = 中身
            if k in あるもの:
                continue
            新[k] = 帯々[k]
        帯々 = 新
    return 帯々


def 読む(話):
    """データ/<話>.json から、帯 → ノード名 の並びを導く"""
    d = json.load(open(os.path.join(データ置き場, f'{話}.json'), encoding='utf-8'))
    ノード = d['ノード']
    帯々 = {}                                  # 帯ラベル → [名]
    外す = set(d.get('L0に出さない', []))       # 語りで紹介しない神（決定#109）
    済 = set()                                 # ⚠ 同じ神は1回だけ出す。
    #   本編では場面ごとに帯を組み替えるので、1柱が複数の帯に出てくる
    #   （第14話のホオリが「ホオリの代」と「海に通じた代」の2つに出た）。
    #   L0は登場人物の一覧なので、最初に出てきた帯にだけ置く
    for ページ in d['ページ'].values():
        for 段 in ページ['段']:
            ラベル = 段.get('帯', '')
            for n in 段['ノード']:
                名 = n['名']
                if '形' in ノード.get(名, {}):   # 道具・ことばは出さない
                    continue
                if 名 in 外す or 名 in 済:
                    continue
                済.add(名)
                帯々.setdefault(ラベル, []).append(名)
    整 = ラベルを付け直す(話, {k: v for k, v in 帯々.items() if v})
    return d, ノード, まとめる(話, 整)


def 作る(d, ノード, 帯々, 書体css, 規):
    地 = 設定['地']
    書 = 設定['書体']
    部品 = []

    部品.append(
        f'<div style="position:absolute;left:0;top:{題y}px;width:{幅}px;'
        f'text-align:center;font-family:\'{書["明朝"]}\',serif;font-weight:600;'
        f'font-size:{題字}px;line-height:1;color:{題色}">今日の物語に登場する神々</div>')
    部品.append(
        f'<div style="position:absolute;left:0;top:{副題y}px;width:{幅}px;'
        f'text-align:center;font-family:\'{書["ゴシック"]}\',sans-serif;'
        f'font-weight:{書["サブ太さ"]};font-size:{副題字}px;line-height:1;'
        f'color:{副題色}">色は、その神の立ち位置を表しています</div>')

    # 帯の数だけで高さが決まるので、題と凡例のあいだで縦中央にそろえる
    枠高, 漢字字 = 規['枠高'], 規['漢字字']
    起点y = 帯上端 + (帯下端 - 帯上端 - 要る高さ(規, 帯々)) / 2

    使った系統 = []
    y = 起点y
    for 帯i, (ラベル, 名々) in enumerate(帯々.items()):
        行々 = 行に割る(名々)
        この帯高 = 帯の高さ(規, len(行々))
        部品.append(
            f'<div style="position:absolute;left:{帯左}px;top:{y}px;'
            f'width:{帯幅}px;height:{この帯高}px;border-radius:{地["帯角丸"]}px;'
            f'background:{地["帯塗り"]};border:{地["帯枠太さ"]}px solid {地["帯枠"]};'
            f'box-sizing:border-box;z-index:1"></div>')
        部品.append(
            f'<div style="position:absolute;left:{帯左+地["帯ラベル左"]}px;'
            f'top:{y+地["帯ラベル下端"]-地["帯ラベル字"]}px;z-index:2;'
            f'font-family:\'{書["ゴシック"]}\',sans-serif;'
            f'font-weight:{書["帯ラベル太さ"]};font-size:{地["帯ラベル字"]}px;'
            f'line-height:1;color:{地["帯ラベル色"]}">{ラベル}</div>')

        for 行i, 行 in enumerate(行々):
          合計 = len(行) * 枠幅 + (len(行) - 1) * 横すきま
          起点 = (幅 - 合計) / 2
          for 列i, 名 in enumerate(行):
            nx = 起点 + 列i * (枠幅 + 横すきま)
            ny = y + 規['ノード上げ'] + 行i * (枠高 + 規['行間'])
            系名 = ノード[名]['系統']
            系 = 設定['系統'][系名]
            if 系名 not in 使った系統:
                使った系統.append(系名)
            字 = 字の大きさ(名)
            小 = ノード[名].get('小') or ''
            中身 = 字 + (規['あき'] + 漢字字 if 小 else 0)
            上 = ny + (枠高 - 中身) / 2
            部品.append(
                f'<div style="position:absolute;left:{nx}px;top:{ny}px;'
                f'width:{枠幅}px;height:{枠高}px;border-radius:{設定["ノード"]["角丸"]}px;'
                f'background:{系["塗り"]};'
                f'border:{設定["ノード"]["輪郭線"]}px solid {系["輪郭"]};'
                f'box-sizing:border-box;z-index:2"></div>')
            部品.append(
                f'<div style="position:absolute;left:{nx}px;top:{上}px;'
                f'width:{枠幅}px;text-align:center;z-index:3;'
                f'font-family:\'{書["ゴシック"]}\',sans-serif;'
                f'font-weight:{書["神名太さ"]};font-size:{字}px;line-height:1;'
                f'color:{系["文字"]}">{名}</div>')
            if 小:
                部品.append(
                    f'<div style="position:absolute;left:{nx}px;top:{上+字+16}px;'
                    f'width:{枠幅}px;text-align:center;z-index:3;'
                    f'font-family:\'{書["明朝"]}\',serif;'
                    f'font-weight:{書["漢字太さ"]};font-size:{漢字字}px;line-height:1;'
                    f'color:{系["文字"]}">{小}</div>')
        y += この帯高 + 帯間

    # ── 色の凡例（その話で使う色だけ）────────────────────
    札 = []
    for s in 使った系統:
        色名, 意味 = 凡例の言い方[s]
        札.append((設定['系統'][s]['塗り'], 設定['系統'][s]['輪郭'],
                   f'{色名}＝{意味}'))
    字 = 凡例字
    while True:
        文字幅 = [見本 + 12 + len(t) * 字 for _, _, t in 札]
        合計 = sum(文字幅) + 48 * (len(札) - 1)
        if 合計 <= 幅 - 40 or 字 <= 24:
            break
        字 -= 2                      # 系統が多い話でもはみ出さないよう縮める
    x = (幅 - 合計) / 2
    for (塗, 輪, t), w in zip(札, 文字幅):
        部品.append(
            f'<div style="position:absolute;left:{x}px;top:{凡例y}px;'
            f'width:{見本}px;height:{見本}px;border-radius:8px;background:{塗};'
            f'border:3px solid {輪};box-sizing:border-box;z-index:3"></div>')
        部品.append(
            f'<div style="position:absolute;left:{x+見本+12}px;'
            f'top:{凡例y+(見本-字)/2}px;z-index:3;'
            f'font-family:\'{書["ゴシック"]}\',sans-serif;'
            f'font-weight:{書["サブ太さ"]};font-size:{字}px;line-height:1;'
            f'color:{凡例色}">{t}</div>')
        x += w + 48

    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{書体css}\n'
            f'*{{margin:0;padding:0}}'
            f'body{{width:{幅}px;height:{高さ}px;background:{地["背景"]};'
            f'position:relative;overflow:hidden}}</style></head><body>'
            + ''.join(部品) + '</body></html>')


def 主な処理(選ぶ=None):
    検算()
    選ぶ = [x for x in (選ぶ or []) if not x.startswith('--')]
    話々 = 選ぶ or [f'{i:02d}' for i in range(1, 16)]
    集 = {}
    字 = set()
    for 話 in 話々:
        d, ノード, 帯々 = 読む(話)
        集[話] = (d, ノード, 帯々)
        字 |= set('今日の物語に登場する神々色は、その神立ち位置を表しています＝')
        for ラベル, 名々 in 帯々.items():
            字 |= set(ラベル)
            for 名 in 名々:
                字 |= set(名) | set(ノード[名].get('小') or '')
        for 色名, 意味 in 凡例の言い方.values():
            字 |= set(色名) | set(意味)

    書 = 設定['書体']
    文字 = ''.join(sorted(字))
    欲しい = [(書['ゴシック'], 書['神名太さ']), (書['ゴシック'], 書['サブ太さ']),
              (書['明朝'], 書['漢字太さ']), (書['明朝'], 600)]
    書体css = '\n'.join(
        f"@font-face{{font-family:'{家}';font-style:normal;font-weight:{太さ};"
        f"font-display:block;"
        f"src:url(data:font/woff2;base64,{L1.書体を取り寄せる(家, 太さ, 文字)}) "
        f"format('woff2')}}"
        for 家, 太さ in dict.fromkeys(欲しい))

    os.makedirs(出力, exist_ok=True)
    os.makedirs(一時, exist_ok=True)
    指示 = []
    困った = []
    for 話, (d, ノード, 帯々) in 集.items():
        枠数 = sum(len(v) for v in 帯々.values())
        鍵, 規 = 規格を選ぶ(帯々)
        if 規 is None:
            困った.append(f'✗ 第{話}話 {d["タイトル"]}：小さい規格でも縦が'
                          f'{要る高さ(規格々["小"], 帯々) - (帯下端 - 帯上端):.0f}px足りない')
            continue
        行計 = sum(len(行に割る(v)) for v in 帯々.values())
        h = os.path.join(一時, f'{話}.html')
        open(h, 'w', encoding='utf-8').write(作る(d, ノード, 帯々, 書体css, 規))
        指示.append({'html': h, 'png': os.path.join(出力, f'{話}.png')})
        print(f'✓ 第{話}話 {d["タイトル"]}　{枠数}枠 / 帯{len(帯々)}段 / '
              f'ノード{行計}行　規格{鍵}（{規["枠高"]}px）　検算OK')

    for x in 困った:
        print(x)
    if not 指示:
        sys.exit('✗ 書き出せる話がありません')

    json.dump({'指示': 指示, '幅': 幅, '高さ': 高さ, '倍率': 設定['キャンバス']['倍率']},
              open(os.path.join(一時, '_指示.json'), 'w', encoding='utf-8'),
              ensure_ascii=False)
    subprocess.run(['node', os.path.join(ここ, '撮る.js'),
                    os.path.join(一時, '_指示.json')], check=True)
    print(f'✓ {出力} に {len(指示)}枚')
    if 困った:
        print(f'⚠ {len(困った)}話は帯の上限に入らないため書き出していません')


if __name__ == '__main__':
    主な処理(sys.argv[1:] or None)
