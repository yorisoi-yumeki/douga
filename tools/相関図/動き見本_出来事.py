#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""物語の出来事に合わせた相関図の動き見本（5種）を作る。

  死ぬ        … 光が消え、色が抜けて輪郭だけになり、「死亡」の札がにじんで出る
  流される    … 枠が波に揺られながら下へ流れ、薄くなる
  争う        … 2柱を結ぶ赤い弧が引かれ、脈打つ。「対立」の札が出る
  降りる      … 枠が前の場面の位置から次の場面の位置へ移る
  名前が変わる … 札の文字が入れ替わり、金色の光がはじける

  場面の「前」と「後」の相関図HTML（生成.py が作ったもの）を1枚に重ね、
  前から後へ動かす。字幕と仮の音声（VOICEVOX）を付けてMP4にする。

  $ python3 動き見本_出来事.py            # 5種すべて
  $ python3 動き見本_出来事.py 死ぬ        # 1種だけ

  前提：python3 生成.py 01 04 08 11、../字幕 で python3 字幕画像.py 01 04 08 11、VOICEVOX
"""
import importlib.util, json, os, re, subprocess, sys

ここ = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('動き見本', os.path.join(ここ, '動き見本.py'))
本 = importlib.util.module_from_spec(_s); _s.loader.exec_module(本)
FPS = 本.FPS

# 種類・話・前の図・後の図・字幕の枚・出来事を起こす枚（何枚目の始まりか）・光らせる神
見本 = [
    dict(種類='死ぬ', 話='01', 前='カット12_P7', 後='カット13_P8', 枚=[110, 111], 起=1,
         神=['イザナミ'], 前の光=['イザナミ']),
    dict(種類='流される', 話='01', 前='カット06_P3', 後='カット06_P3', 枚=[53], 起=0, 遅れ=1.2,
         神=['ヒルコ'], 前の光=['ヒルコ']),
    dict(種類='争う', 話='04', 前='カット04_P3', 後='カット04_P3', 枚=[27, 28], 起=1,
         神=['アマテラス', 'スサノオ'], 前の光=['アマテラス']),
    dict(種類='降りる', 話='11', 前='カット05_P5', 後='カット06_P6', 枚=[45, 46, 47], 起=1,
         神=['ニニギ'], 前の光=['ニニギ']),
    dict(種類='名前が変わる', 話='08', 前='カット10_P9', 後='カット11_P10', 枚=[86, 87], 起=0, 遅れ=2.0,   # 「名が与えられました」の少し手前
         神=['オオナムヂ'], 前の光=['オオナムヂ'], 後の名='オオクニヌシ'),
]


def 重ねたHTML(話, 前, 後, 先):
    a = open(os.path.join(ここ, '.html', 話, 前 + '.html'), encoding='utf-8').read()
    b = open(os.path.join(ここ, '.html', 話, 後 + '.html'), encoding='utf-8').read()
    中 = lambda h: re.search(r'<body>(.*)</body>', h, re.S).group(1).replace('<div class="外枠"></div>', '')
    h = re.sub(r'<body>.*</body>',
               lambda m: '<body><div class="外枠" style="z-index:40"></div>'
                         f'<div id="前">{中(a)}</div><div id="後">{中(b)}</div></body>', a, flags=re.S)
    open(先, 'w', encoding='utf-8').write(h)


def 作る(m):
    作業 = os.path.join('/tmp', '動き見本_出来事', m['種類'])
    os.makedirs(作業, exist_ok=True); os.makedirs(本.出力, exist_ok=True)
    データ = json.load(open(os.path.join(本.根, 'tools', '字幕', 'データ', f"{m['話']}.json"), encoding='utf-8'))
    表 = []; t = 本.前後; 音 = []
    for n in m['枚']:
        u = データ['枚'][n - 1]
        文 = ''.join(''.join(c['字'] for c in l) for l in u['行'])
        wav = os.path.join(作業, f'{n:04d}.wav')
        秒 = 本.声を作る(文, wav)
        表.append({'枚': n, '文': 文, '始': round(t, 3), '終': round(t + 秒, 3)})
        音.append((wav, t)); t += 秒 + 0.5
    全長 = round(t - 0.5 + 2.5, 3)        # 最後の文のあと、動きの余韻を2.5秒見せる
    起 = 表[m['起']]['始'] + m.get('遅れ', 0)
    html = os.path.join(作業, '重ね.html')
    重ねたHTML(m['話'], m['前'], m['後'], html)
    json.dump({'種類': m['種類'], 'html': html, '全長': 全長, 'FPS': FPS, '起': 起,
               '神': m['神'], '前の光': m['前の光'], '後の名': m.get('後の名', m['神'][0]), 'コマ': os.path.join(作業, 'コマ')},
              open(os.path.join(作業, '指示.json'), 'w', encoding='utf-8'), ensure_ascii=False)

    入 = sum([['-i', w] for w, _ in 音], [])
    遅 = ';'.join(f'[{i}]adelay={int(s*1000)}|{int(s*1000)}[a{i}]' for i, (_, s) in enumerate(音))
    混 = ''.join(f'[a{i}]' for i in range(len(音)))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *入, '-filter_complex',
                    f'{遅};{混}amix=inputs={len(音)}:normalize=0,apad,atrim=0:{全長}[o]',
                    '-map', '[o]', os.path.join(作業, '語り.wav')], check=True)
    subprocess.run(['node', os.path.join(ここ, '動き見本_出来事.js'), os.path.join(作業, '指示.json')], check=True)

    字幕 = os.path.join(本.根, 'tools', '字幕', '出力', m['話'])
    入 = ['-f', 'lavfi', '-i', f'color=c=0x5a5248:s=1248x1080:r={FPS}:d={全長}',
          '-framerate', str(FPS), '-i', os.path.join(作業, 'コマ', '%05d.png'),
          '-i', os.path.join(作業, '語り.wav')]
    フ = ['[0]drawtext=text=（ここに絵が入る）:fontfile=' + 本.書体() +
          ':fontsize=40:fontcolor=0xffffff@0.35:x=(w-tw)/2:y=(h-th)/2-120[絵]']
    前の = '絵'
    for k, x in enumerate(表):
        入 += ['-i', os.path.join(字幕, f"{x['枚']:04d}.png")]
        フ.append(f"[{前の}][{k+3}]overlay=0:0:enable='between(t,{x['始']},{x['終'] + 0.5})'[s{k}]")
        前の = f's{k}'
    フ.append(f'[{前の}]pad=1920:1080:0:0[左];[左][1]overlay=1248:0[v]')
    先 = os.path.join(本.出力, f"動き見本_{m['種類']}_第{m['話']}話.mp4")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *入, '-filter_complex', ';'.join(フ),
                    '-map', '[v]', '-map', '2:a', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                    '-crf', '20', '-c:a', 'aac', '-b:a', '160k', '-t', str(全長), 先], check=True)
    print(f"✓ {m['種類']}：{先}（{全長:.1f}秒・出来事 {起:.2f}秒）")
    return 先


if __name__ == '__main__':
    指定 = [a for a in sys.argv[1:] if not a.startswith('--')]
    for m in 見本:
        if not 指定 or m['種類'] in 指定:
            作る(m)
