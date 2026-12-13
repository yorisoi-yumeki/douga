#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L3（全体系譜図）を書き出す。

  L3 ＝ まとめパート（9:00台）に全画面で出す「シリーズ全体の家系図」。
  毎回これを出して「今日の話は全体のここでした」と示す（相関図仕様書1節）。

  ⚠ L1（本編中の右半分の図）とは寸法も書字方向も違うので、生成.py とは分けた。
     共通なのは 配色・書体・撮る.js だけ。

  $ python3 L3生成.py          # 2案とも書き出す
  $ python3 L3生成.py 強        # 案を指定
  $ python3 L3生成.py 話        # 各話のまとめ用 15枚（出力/L3/話/NN.png）
"""
import json
import os
import subprocess
import sys

ここ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ここ)
import 生成 as L1                       # 配色・書体の取り寄せを借りる

設定 = L1.設定
データ = os.path.join(ここ, 'データ', 'L3.json')
出力 = os.path.join(ここ, '出力', 'L3')
一時 = os.path.join(ここ, '.html', 'L3')

# ── 寸法（相関図仕様書3節の検算どおり）────────────────────
幅, 高さ = 1920, 1080
外周横, 外周縦 = 20, 14
枠幅, 枠高 = 440, 100
横すきま, 縦すきま = 40, 19
# 440×4 ＋ 40×3 ＋ 20×2 = 1920 ✓ ／ 100×9 ＋ 19×8 ＋ 14×2 = 1080 ✓
# ⚠ 仕様書3節は「外周上下10px・縦すきま20px」だが、それだと
#   いちばん上といちばん下の行で【強調枠】がはみ出して切れる。
#   強調枠はノードの外に すきま6 ＋ 太さ8 ＝ 14px ぶん広がるため。
#   縦すきまを1px削って外周に回し、合計1080pxは変えずに収めた（2026年12月8日）
神名字, 漢字字 = 48, 24
最小神名字 = 32          # 長い名はここまで縮める（L3だけの例外）


def 検算():
    assert 枠幅 * 4 + 横すきま * 3 + 外周横 * 2 == 幅, '横が合わない'
    assert 枠高 * 9 + 縦すきま * 8 + 外周縦 * 2 == 高さ, '縦が合わない'
    強 = 設定['強調枠']
    assert 外周縦 >= 強['すきま'] + 強['太さ'], '強調枠が上下ではみ出す'
    assert 縦すきま >= 0 and 横すきま >= 0, 'すきまが負'


def 字の大きさ(名):
    """440pxに収まるよう神名を縮める。48pxなら9字が上限"""
    使える = 枠幅 - 24 * 2
    return max(最小神名字, min(神名字, 使える // max(1, len(名))))


def 位置(行i, 列i, 列数):
    """その行のノードを中央にそろえて置く"""
    合計 = 列数 * 枠幅 + (列数 - 1) * 横すきま
    x = (幅 - 合計) / 2 + 列i * (枠幅 + 横すきま)
    y = 外周縦 + 行i * (枠高 + 縦すきま)
    return x, y


def 作る(案, 強調, 書体css, 出す=None):
    """出す：図に出すノード名の集合。None なら全部。出さないノードは名前の無い薄い枠にする"""
    地 = 設定['地']
    書 = 設定['書体']
    箱 = {}                                   # 名 → (x, y)
    部品 = []

    for 行i, 行 in enumerate(案['行']):
        for 列i, nd in enumerate(行):
            x, y = 位置(行i, 列i, len(行))
            箱[nd['名']] = (x, y)

    # ── 線を先に描く（ノードの下に来るように）──────────────
    for 親, 子 in 案.get('親子', []):
        if 親 not in 箱 or 子 not in 箱:
            sys.exit(f'✗ 親子線の相手がいない: {親} → {子}')
        if 出す is not None and not (親 in 出す and 子 in 出す):
            continue
        px, py = 箱[親]; cx, cy = 箱[子]
        p = px + 枠幅 / 2; c = cx + 枠幅 / 2
        中 = py + 枠高 + 縦すきま / 2
        for s in (f'left:{p-1.5}px;top:{py+枠高}px;width:3px;height:{中-py-枠高}px',
                  f'left:{min(p,c)-1.5}px;top:{中-1.5}px;width:{abs(c-p)+3}px;height:3px',
                  f'left:{c-1.5}px;top:{中}px;width:3px;height:{cy-中}px'):
            部品.append(f'<div style="position:absolute;{s};background:{地["線"]};z-index:1"></div>')

    for a, b in 案.get('夫婦', []):
        if 出す is not None and not (a in 出す and b in 出す):
            continue
        ax, ay = 箱[a]; bx, _ = 箱[b]
        左 = min(ax, bx) + 枠幅; 右 = max(ax, bx)
        for d in (-3, 3):
            部品.append(f'<div style="position:absolute;left:{左}px;'
                        f'top:{ay+枠高/2+d-1}px;width:{右-左}px;height:2px;'
                        f'background:{地["線"]};z-index:1"></div>')

    # ── ノード ──────────────────────────────────────
    for 行 in 案['行']:
        for nd in 行:
            x, y = 箱[nd['名']]
            if 出す is not None and nd['名'] not in 出す:
                # まだ出ていないノード：名前の無い薄い枠（これから埋まる場所）
                部品.append(
                    f'<div style="position:absolute;left:{x}px;top:{y}px;'
                    f'width:{枠幅}px;height:{枠高}px;border-radius:14px;'
                    f'border:3px dashed {地["線"]};opacity:.35;'
                    f'box-sizing:border-box;z-index:2"></div>')
                continue
            系 = 設定['系統'][nd['系統']]
            表名 = nd.get('表示名', nd['名']); 表小 = nd.get('表示小', nd.get('小'))
            字 = 字の大きさ(表名)
            破線 = ';border-style:dashed' if nd.get('まとめ') else ''
            部品.append(
                f'<div style="position:absolute;left:{x}px;top:{y}px;'
                f'width:{枠幅}px;height:{枠高}px;border-radius:14px;'
                f'background:{系["塗り"]};border:3px solid {系["輪郭"]}{破線};'
                f'box-sizing:border-box;z-index:2"></div>')
            部品.append(
                f'<div style="position:absolute;left:{x}px;top:{y+14}px;'
                f'width:{枠幅}px;text-align:center;z-index:3;'
                f'font-family:\'{書["ゴシック"]}\',sans-serif;'
                f'font-weight:{書["神名太さ"]};font-size:{字}px;line-height:1;'
                f'color:{系["文字"]}">{表名}</div>')
            if 表小:
                部品.append(
                    f'<div style="position:absolute;left:{x}px;top:{y+14+字+10}px;'
                    f'width:{枠幅}px;text-align:center;z-index:3;'
                    f'font-family:\'{書["明朝"]}\',serif;'
                    f'font-weight:{書["漢字太さ"]};font-size:{漢字字}px;line-height:1;'
                    f'color:{系["文字"]}">{表小}</div>')

    # ── 強調枠（今日の話はここ）────────────────────────
    強 = 設定['強調枠']
    for 名 in 強調:
        if 名 not in 箱:
            continue
        x, y = 箱[名]
        す = 強['すきま']
        部品.append(
            f'<div style="position:absolute;left:{x-す-強["太さ"]}px;top:{y-す-強["太さ"]}px;'
            f'width:{枠幅+(す+強["太さ"])*2}px;height:{枠高+(す+強["太さ"])*2}px;'
            f'border:{強["太さ"]}px solid {強["色"]};border-radius:22px;'
            f'box-sizing:border-box;z-index:8"></div>')

    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{書体css}\n'
            f'*{{margin:0;padding:0}}'
            f'body{{width:{幅}px;height:{高さ}px;background:{地["背景"]};'
            f'position:relative;overflow:hidden}}</style></head><body>'
            + ''.join(部品) + '</body></html>')


def 主な処理(選ぶ=None, 話ごと=False):
    検算()
    d = json.load(open(データ, encoding='utf-8'))
    強調 = d.get('強調', [])
    案々 = {k: v for k, v in d['案'].items() if not 選ぶ or k in 選ぶ}
    if not 案々:
        sys.exit(f'✗ そんな案はありません: {選ぶ}')

    字 = set()
    for 案 in d['案'].values():
        for 行 in 案['行']:
            for nd in 行:
                字 |= set(nd['名']) | set(nd.get('小', ''))
    # ⚠ 生成.py の 書体のCSS() は L1 のデータ構造を前提にしているので使えない。
    #   必要な字を自分で集めて、取り寄せだけ借りる
    書 = 設定['書体']
    文字 = ''.join(sorted(字))
    欲しい = [(書['ゴシック'], 書['神名太さ']), (書['明朝'], 書['漢字太さ'])]
    書体css = '\n'.join(
        f"@font-face{{font-family:'{家}';font-style:normal;font-weight:{太さ};"
        f"font-display:block;"
        f"src:url(data:font/woff2;base64,{L1.書体を取り寄せる(家, 太さ, 文字)}) "
        f"format('woff2')}}"
        for 家, 太さ in dict.fromkeys(欲しい))

    os.makedirs(出力, exist_ok=True)
    os.makedirs(一時, exist_ok=True)
    指示 = []
    if 話ごと:
        # 各話のまとめ用（強く畳む案・決定#87）。それまでの話で加わったノードを積み上げる
        案 = d['案']['強']
        出す = set()
        os.makedirs(os.path.join(出力, '話'), exist_ok=True)
        表示 = {}
        for 話 in sorted(d['話ごと']):
            v = d['話ごと'][話]
            出す |= set(v['加わる'])
            表示.update(v.get('表示', {}))   # その回から名前が変わる人物（同じ人として描く）
            案表 = json.loads(json.dumps(案))
            for 行 in 案表['行']:
                for nd in 行:
                    if nd['名'] in 表示:
                        nd['表示名'] = 表示[nd['名']]['名']; nd['表示小'] = 表示[nd['名']].get('小')
            h = os.path.join(一時, f'話{話}.html')
            open(h, 'w', encoding='utf-8').write(作る(案表, v['強調'], 書体css, set(出す)))
            指示.append({'html': h, 'png': os.path.join(出力, '話', f'{話}.png')})
            print(f'✓ 第{話}話　出す{len(出す):2d}枠　強調 {"・".join(v["強調"])}')
        案々 = {}
    for 鍵, 案 in 案々.items():
        枠数 = sum(len(r) for r in 案['行'])
        assert all(len(r) <= 4 for r in 案['行']), f'✗ {鍵}：1行5個以上の行がある'
        assert len(案['行']) <= 9, f'✗ {鍵}：10行以上ある'
        h = os.path.join(一時, f'{鍵}.html')
        open(h, 'w', encoding='utf-8').write(作る(案, 強調, 書体css))
        指示.append({'html': h, 'png': os.path.join(出力, f'{鍵}_{案["名"]}.png')})
        print(f'✓ {案["名"]}　{枠数}枠 / {len(案["行"])}行　検算OK')

    json.dump({'指示': 指示, '幅': 幅, '高さ': 高さ, '倍率': 設定['キャンバス']['倍率']},
              open(os.path.join(一時, '_指示.json'), 'w', encoding='utf-8'),
              ensure_ascii=False)
    subprocess.run(['node', os.path.join(ここ, '撮る.js'),
                    os.path.join(一時, '_指示.json')], check=True)
    print(f'✓ {出力} に出力')


if __name__ == '__main__':
    if sys.argv[1:] == ['話']:
        主な処理(話ごと=True)
    else:
        主な処理(sys.argv[1:] or None)
