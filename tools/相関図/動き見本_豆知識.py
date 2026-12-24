#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""豆知識で相関図を再登場させ、神から矢印を伸ばして作品の絵につなぐ見本（第3話・NARUTO）。

    本編で使った相関図が戻る → 神が光る → 矢印が伸びる → 絵が大きく出る → 一覧に収まる

  $ python3 動き見本_豆知識.py             # 声・コマ・MP4 をすべて作る
  $ python3 動き見本_豆知識.py --静止=4.0,9.5   # その秒のコマだけを PNG で出す（見た目の確認用）

  前提は 動き見本.py と同じ（.html/03/、字幕の出力、VOICEVOX）。
  作品の公式の絵・ロゴ・キャラクターに似せた絵は使わない。絵は 動き見本_豆知識.js が図形で描く。
"""
import base64, importlib.util, json, os, re, subprocess, sys, urllib.parse, urllib.request

ここ = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('動き見本', os.path.join(ここ, '動き見本.py'))
本 = importlib.util.module_from_spec(_s); _s.loader.exec_module(本)

HTML = os.path.join(ここ, '.html', '03', 'カット12_P7_3.html')
作業 = os.path.join('/tmp', '動き見本_豆知識')
FPS = 本.FPS
並列 = 4
# 字幕の番号 → 声に送る読み（漢字のままだと誤読するものだけ直す）
読み = {
    155: 'ここからは、アニメや漫画の話です。',
    156: '今日生まれた三柱、アマテラス、ツクヨミ、スサノオ。',
    157: '漫画、ナルトでは、うちはいちぞくの術の名前になっています。',
    158: '消えない黒い炎の、アマテラス。幻術の、ツクヨミ。そして、スサノオです。',
    159: 'どれも、特別な目の力で使う術。',
    160: 'アマテラスとツクヨミも、イザナギの目から生まれました。',
    161: 'だから、目の術の名前になったのではないか、というファンの考察があります。',
}
題 = '漫画『NARUTO』の術の名前'
絵札 = [
    {'絵': '黒い炎', '名': '天照', '読み': 'あまてらす', '説明': '消えない黒い炎', '神': 'アマテラス'},
    {'絵': '月', '名': '月読', '読み': 'つくよみ', '説明': '幻を見せる術', '神': 'ツクヨミ'},
    {'絵': '嵐と剣', '名': '須佐能乎', '読み': 'すさのお', '説明': '特別な目の力で使う術', '神': 'スサノオ'},
]
札 = ['作品紹介', 'ファンの考察']


def 書体を取る():
    字 = ''.join(sorted(set(題 + ''.join(札) + ''.join(''.join(e.values()) for e in 絵札))))
    出 = ''
    for 族, 太さ in [('Zen Old Mincho', 900), ('Zen Kaku Gothic New', 700)]:
        q = urllib.parse.urlencode({'family': f'{族}:wght@{太さ}', 'text': 字})
        問 = urllib.request.Request('https://fonts.googleapis.com/css2?' + q,
                                    headers={'User-Agent': 'Mozilla/5.0 Chrome/120.0'})
        css = urllib.request.urlopen(問).read().decode()
        url = re.search(r'url\((https:[^)]+)\)', css).group(1)
        中 = base64.b64encode(urllib.request.urlopen(url).read()).decode()
        出 += (f"@font-face{{font-family:'豆{族}';font-weight:{太さ};"
               f"src:url(data:font/woff2;base64,{中}) format('woff2')}}\n")
    return 出


def main():
    静止 = next((a.split('=')[1] for a in sys.argv if a.startswith('--静止=')), None)
    os.makedirs(作業, exist_ok=True); os.makedirs(本.出力, exist_ok=True)
    表 = []; t = 本.前後; 音 = []
    for n, 文 in 読み.items():
        wav = os.path.join(作業, f'{n:04d}.wav')
        控 = wav + '.txt'                      # 同じ文なら前に作った声を使い回す
        if os.path.exists(控) and open(控, encoding='utf-8').read() == 文:
            秒 = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', wav]))
        else:
            秒 = 本.声を作る(文, wav); open(控, 'w', encoding='utf-8').write(文)
        表.append({'枚': n, '始': round(t, 3), '終': round(t + 秒, 3)})
        音.append((wav, t)); t += 秒 + 本.間
    全長 = round(t + 1.2, 3)
    print(' '.join(f"{x['枚']}:{x['始']:.1f}-{x['終']:.1f}" for x in 表), f'全長{全長:.1f}')

    コマ = os.path.join(作業, 'コマ')
    設定 = os.path.join(作業, '時刻表.json')
    json.dump({'表': 表, '全長': 全長, 'FPS': FPS, 'html': HTML, 'コマ': コマ, '題': 題, '絵札': 絵札,
               '札': 札, '書体': 書体を取る()}, open(設定, 'w', encoding='utf-8'), ensure_ascii=False)
    js = os.path.join(ここ, '動き見本_豆知識.js')
    if 静止:
        subprocess.run(['node', js, 設定, '静止', 静止], check=True)
        return
    走 = [subprocess.Popen(['node', js, 設定, str(k), str(並列)]) for k in range(並列)]
    if any([p.wait() for p in 走]):
        sys.exit('コマを撮る途中で止まりました')

    入 = sum([['-i', w] for w, _ in 音], [])
    遅 = ';'.join(f'[{i}]adelay={int(s*1000)}|{int(s*1000)}[a{i}]' for i, (_, s) in enumerate(音))
    混 = ''.join(f'[a{i}]' for i in range(len(音)))
    語り = os.path.join(作業, '語り.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *入, '-filter_complex',
                    f'{遅};{混}amix=inputs={len(音)}:normalize=0,apad,atrim=0:{全長}[o]', '-map', '[o]', 語り], check=True)

    字幕 = os.path.join(本.根, 'tools', '字幕', '出力', '03')
    入 = ['-framerate', str(FPS), '-i', os.path.join(コマ, '%05d.jpg'), '-i', 語り]
    フ = []; 前の = '0'
    for k, x in enumerate(表):
        入 += ['-i', os.path.join(字幕, f"{x['枚']:04d}.png")]
        フ.append(f"[{前の}][{k+2}]overlay={336 if k < 2 else 0}:0:enable='between(t,{x['始']},{x['終'] + 本.間})'[s{k}]")
        前の = f's{k}'
    先 = os.path.join(本.出力, '動き見本_豆知識_第03話_NARUTO.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *入, '-filter_complex', ';'.join(フ),
                    '-map', f'[{前の}]', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                    '-crf', '20', '-c:a', 'aac', '-b:a', '160k', '-t', str(全長), 先], check=True)
    print(f'✓ {先}（{全長:.1f}秒）')


if __name__ == '__main__':
    main()
