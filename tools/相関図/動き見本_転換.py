#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""場面転換の動き見本（第1話 カット5の終わり → カット6の始まり）。

  動き見本.py（今話している神が光る）に、残り3つの動きを足して1本にしたもの。

    ① 今話している神が光る（決定#94の「強め」）
    ② 新しい神の登場  … 線が親から下へスッと伸び、子の枠がふわっと出る
    ③ 関係の強調      … 「夫婦」の囲いが赤く光る／親子の線がヒルコまで金色になる
    ④ 寄る・引く      … 夫婦の場面では少し寄っておき、場面が変わると引いて子の段を見せる

  $ python3 動き見本_転換.py

  前提は 動き見本.py と同じ（.html/01/、字幕の出力、VOICEVOX）。
"""
import importlib.util, json, os, subprocess

ここ = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('動き見本', os.path.join(ここ, '動き見本.py'))
本 = importlib.util.module_from_spec(_s); _s.loader.exec_module(本)

枚々 = [51, 52]          # 「二柱は、こうして夫婦になりました。」「しかし、生まれてきた子は…ヒルコでした。」
転換の間 = 2.0           # 2枚のあいだ（ここで ④引く → ②登場 が起きる）
HTML = os.path.join(ここ, '.html', '01', 'カット06_P3.html')
作業 = os.path.join('/tmp', '動き見本_転換')
FPS = 本.FPS


def main():
    os.makedirs(作業, exist_ok=True); os.makedirs(本.出力, exist_ok=True)
    データ = json.load(open(os.path.join(本.根, 'tools', '字幕', 'データ', '01.json'), encoding='utf-8'))
    表 = []; t = 本.前後; 音 = []
    for k, n in enumerate(枚々):
        u = データ['枚'][n - 1]
        文 = ''.join(''.join(c['字'] for c in l) for l in u['行'])
        wav = os.path.join(作業, f'{n:04d}.wav')
        秒 = 本.声を作る(文, wav)
        表.append({'枚': n, '文': 文, '始': round(t, 3), '終': round(t + 秒, 3)})
        音.append((wav, t)); t += 秒 + (転換の間 if k == 0 else 0)
    全長 = round(t + 本.前後 + 0.8, 3)
    for x in 表:
        print(f"  {x['始']:6.2f}–{x['終']:6.2f}  {x['文']}")
    json.dump({'表': 表, '全長': 全長, 'FPS': FPS, 'html': HTML, 'コマ': os.path.join(作業, 'コマ')},
              open(os.path.join(作業, '時刻表.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    入 = sum([['-i', w] for w, _ in 音], [])
    遅 = ';'.join(f'[{i}]adelay={int(s*1000)}|{int(s*1000)}[a{i}]' for i, (_, s) in enumerate(音))
    混 = ''.join(f'[a{i}]' for i in range(len(音)))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *入, '-filter_complex',
                    f'{遅};{混}amix=inputs={len(音)}:normalize=0,apad,atrim=0:{全長}[o]',
                    '-map', '[o]', os.path.join(作業, '語り.wav')], check=True)

    subprocess.run(['node', os.path.join(ここ, '動き見本_転換.js'), os.path.join(作業, '時刻表.json')], check=True)

    字幕 = os.path.join(本.根, 'tools', '字幕', '出力', '01')
    入 = ['-f', 'lavfi', '-i', f'color=c=0x5a5248:s=1248x1080:r={FPS}:d={全長}',
          '-framerate', str(FPS), '-i', os.path.join(作業, 'コマ', '%05d.png'),
          '-i', os.path.join(作業, '語り.wav')]
    フ = ['[0]drawtext=text=（ここに絵が入る）:fontfile=' + 本.書体() +
          ':fontsize=40:fontcolor=0xffffff@0.35:x=(w-tw)/2:y=(h-th)/2-120[絵]']
    前の = '絵'
    for k, x in enumerate(表):
        入 += ['-i', os.path.join(字幕, f"{x['枚']:04d}.png")]
        フ.append(f"[{前の}][{k+3}]overlay=0:0:enable='between(t,{x['始']},{x['終'] + 0.35})'[s{k}]")
        前の = f's{k}'
    フ.append(f'[{前の}]pad=1920:1080:0:0[左];[左][1]overlay=1248:0[v]')
    先 = os.path.join(本.出力, '動き見本_第01話_場面転換_登場・関係・寄り引き.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *入, '-filter_complex', ';'.join(フ),
                    '-map', '[v]', '-map', '2:a', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                    '-crf', '20', '-c:a', 'aac', '-b:a', '160k', '-t', str(全長), 先], check=True)
    print(f'✓ {先}（{全長:.1f}秒）')


if __name__ == '__main__':
    main()
