#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「漢字のまま音声合成に送る語」を選び、漢字で送る語.json に書く。

  なぜ必要か（2026年12月12日）
    台本のルビを全部ひらがなに置き換えると、「葦（あし）」が「あし」になり、
    ElevenLabs が「足」と取り違えてアクセントが逆になった（あ↑し↓ が正しい）。
    漢字のまま送れば、どの語かが伝わってアクセントが正しくなりやすい。

  選び方
    対象は「色を付けない語.json」の普通の言葉（名前は対象外）。
    標準の辞書（VOICEVOX の中の OpenJTalk）で漢字を読ませ、
    ルビと同じ読みになる語だけを「漢字で送る」にする。
    特別な読み（誓約＝うけい、八百万＝やおよろず など）と、数を含む語はひらがなのまま。

  使い方（VOICEVOX エンジンが localhost:50021 で動いていること）
    $ python3 漢字で送る語を選ぶ.py
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request

ここ = os.path.dirname(os.path.abspath(__file__))
根 = os.path.abspath(os.path.join(ここ, '..', '..'))
sys.path.insert(0, os.path.join(根, 'tools', '尺'))
import 読み取り as 尺  # noqa: E402


読みが割れる = {'依', '年', '奴', '邪', '金山', '梭'}


def 辞書の読み(語):
    u = 'http://localhost:50021/audio_query?speaker=11&text=' + urllib.parse.quote(語)
    q = json.load(urllib.request.urlopen(urllib.request.Request(u, data=b'', method='POST')))
    return re.sub(r"[/'_、]", '', q['kana'])


def そろえる(s):
    s = ''.join(chr(ord(c) + 96) if 'ぁ' <= c <= 'ゖ' else c for c in s).replace('・', '')
    s = s.replace('ヅ', 'ズ').replace('ヂ', 'ジ')
    s = re.sub(r'([オコソトノホモヨロゴゾドボポョ])ウ', r'\1オ', s)   # おう→おお
    s = re.sub(r'([エケセテネヘメレゲゼデベペ])イ', r'\1エ', s)        # えい→ええ
    return s


def main():
    普通 = json.load(open(os.path.join(根, 'tools', '字幕', '色を付けない語.json'), encoding='utf-8'))['語']
    ルビ = {}
    for i in range(1, 16):
        _, 塊々 = 尺.読む(f'{i:02d}')
        t = '\n'.join('\n'.join(b['語り']) for b in 塊々).replace('**', '')
        for m in re.finditer(r'([一-龥々〆ヶ]+)（([ぁ-ん・ー]+)）', t):
            ルビ.setdefault(m.group(1), m.group(2))
    送る, 送らない = [], []
    for 語 in 普通:
        r = ルビ.get(語)
        if not r:
            continue
        # 1字で読みが割れやすい語は、ひらがなのまま（依＝より/い、年＝とし/ねん など）
        if 語 in 読みが割れる:
            送らない.append(語); continue
        # 数を含む語（二柱・八尋 など）は神話特有の数え方が多いので、ひらがなのまま
        if re.search('[一二三四五六七八九十百千]', 語):
            送らない.append(語); continue
        (送る if そろえる(辞書の読み(語)) == そろえる(r) else 送らない).append(語)
    json.dump({'_説明': '音声合成に漢字のまま送る普通の言葉（ルビは捨てる）。漢字で送る語を選ぶ.py が作る。'
                        '手で足してもよい（試聴でアクセント違いが見つかった語など）',
               '語': sorted(送る), '_ひらがなで送る': sorted(送らない)},
              open(os.path.join(ここ, '漢字で送る語.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'漢字で送る {len(送る)}語 ／ ひらがなで送る {len(送らない)}語')
    print('ひらがな:', ' '.join(送らない))


if __name__ == '__main__':
    main()
