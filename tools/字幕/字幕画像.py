#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""字幕データを、1枚ずつ透明なPNGに書き出す。

  データ/<話>.json ──→ 出力/<話>/<番号>.png（1248×1080・透明）

  絵の領域（左 1248×1080）と同じ大きさで書き出すので、
  動画を組むときは左上 (0, 0) に重ねるだけでよい。

  $ python3 字幕画像.py          # 全15話
  $ python3 字幕画像.py 01       # 話を指定

  書き出しと同時に、帯が字幕の領域からはみ出していないか・3行以上に
  なっていないかを1枚ずつ実測する（はみ出しは 出力/<話>/_検査.txt）。
"""
import html
import importlib.util
import json
import os
import subprocess
import sys

ここ = os.path.dirname(os.path.abspath(__file__))
根 = os.path.abspath(os.path.join(ここ, '..', '..'))
設定 = json.load(open(os.path.join(ここ, '字幕設定.json'), encoding='utf-8'))

_s = importlib.util.spec_from_file_location('相関図生成', os.path.join(根, 'tools', '相関図', '生成.py'))
図 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(図)
図.書体置き場 = os.path.join(ここ, '書体')   # 字幕の書体は字幕の置き場に（git には入れない）


def e(x):
    return html.escape(str(x))


def 字を集める(枚々):
    字 = set('「」、。！？・ ')
    for u in 枚々:
        字 |= set(u.get('話し手') or '')
        for 行 in u['行']:
            for x in 行:
                字 |= set(x['字']) | set(x.get('ルビ') or '')
    return ''.join(sorted(字))


def 書体のCSS(字):
    出 = []
    for 名, (家, 太さ) in {'G7': ('Zen Kaku Gothic New', 700), 'G5': ('Zen Kaku Gothic New', 500),
                          'M6': ('Zen Old Mincho', 600)}.items():
        b = 図.書体を取り寄せる(家, 太さ, 字)
        出.append(f"@font-face{{font-family:{名};src:url(data:font/woff2;base64,{b}) format('woff2')}}")
    return '\n'.join(出)


def 頁(css):
    域, 帯, 色 = 設定['字幕の領域'], 設定['帯'], 設定['色']
    右 = 域['左右の余白']
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{css}
html,body{{margin:0;background:transparent}}
#域{{position:absolute;left:0;top:0;width:{域['幅']}px;height:{設定['画面']['高さ']}px}}
#字幕{{position:absolute;left:{域['左右の余白']}px;right:{右}px;bottom:{域['下端からの余白']}px;text-align:center}}
#帯{{display:inline-block;background:{帯['色']};border-radius:{帯['角丸']}px;
  padding:{帯['上下の余白']}px {帯['左右の余白']}px {帯['上下の余白'] + 2}px;
  font-family:G7;font-size:{設定['字の大きさ']}px;line-height:1.75;color:{色['字']};
  letter-spacing:.02em;max-width:none;white-space:nowrap}}
.行{{display:block}}
ruby rt{{font-family:G5;font-size:{設定['ルビの字の大きさ']}px;color:{色['ルビ']};letter-spacing:.05em}}
.名{{color:{色['名前']}}}
.セリフ{{font-family:M6;font-size:{設定['セリフの字の大きさ']}px}}
.話し手{{display:block;font-family:G5;font-size:{設定['話し手の字の大きさ']}px;color:{色['話し手']};
  line-height:1.2;margin-bottom:4px;letter-spacing:.05em}}
</style></head><body><div id="域"><div id="字幕"><span id="帯"></span></div></div></body></html>"""


def 枚のHTML(u):
    行々 = []
    for 行 in u['行']:
        s = ''
        for x in 行:
            t = e(x['字'])
            if x.get('ルビ'):
                t = f'<ruby>{t}<rt>{e(x["ルビ"])}</rt></ruby>'
            if x.get('名'):
                t = f'<span class="名">{t}</span>'
            s += t
        行々.append(f'<span class="行">{s}</span>')
    中 = ''.join(行々)
    if u['種類'] == 'セリフ':
        中 = f'<span class="話し手">{e(u["話し手"])}</span><span class="セリフ">{中}</span>'
    return 中


def 書き出す(話):
    d = json.load(open(os.path.join(ここ, 'データ', f'{話}.json'), encoding='utf-8'))
    枚々 = d['枚']
    出 = os.path.join(ここ, '出力', 話)
    os.makedirs(出, exist_ok=True)
    作業 = os.path.join(ここ, '出力', '_作業')
    os.makedirs(作業, exist_ok=True)
    頁の道 = os.path.join(作業, f'{話}.html')
    open(頁の道, 'w', encoding='utf-8').write(頁(書体のCSS(字を集める(d['枚']))))
    指示 = {'頁': 頁の道, '出力': 出, '幅': 設定['字幕の領域']['幅'], '高さ': 設定['画面']['高さ'],
            '上限幅': 設定['字幕の領域']['幅'] - 2 * 設定['字幕の領域']['左右の余白'],
            '枚': [{'名': f'{i + 1:04d}', 'html': 枚のHTML(u), '行数': len(u['行']),
                    'セリフ': u['種類'] == 'セリフ'} for i, u in enumerate(枚々)]}
    指示の道 = os.path.join(作業, f'{話}.json')
    json.dump(指示, open(指示の道, 'w', encoding='utf-8'), ensure_ascii=False)
    r = subprocess.run(['node', os.path.join(ここ, '撮る.js'), 指示の道])
    if r.returncode != 0:
        raise SystemExit(f'✗ 第{話}話の書き出しに失敗しました')


if __name__ == '__main__':
    引数 = [a for a in sys.argv[1:] if not a.startswith('--')]
    for 話 in 引数 or [f'{i:02d}' for i in range(1, 16)]:
        書き出す(話)
