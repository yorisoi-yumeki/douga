#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""相関図に「今話している神を光らせ、他を暗くする」動きを付けた見本動画を作る。

  字幕データ（1枚ずつ） ──→ 話し手を決める ──→ 音声（VOICEVOX・仮） ──→ 時刻表
                                                               │
  相関図のHTML（生成.py が作ったもの） ──→ 動き見本.js ──→ コマ（PNG）
                                                               │
                                        ffmpeg で 絵の場所＋字幕＋相関図 を重ねる → MP4

  $ python3 動き見本.py            # 第1話カット5（結婚の儀式）・強め（決定#94で標準）
  $ python3 動き見本.py --枚数=4   # 最初の4枚（約14秒）だけ
  $ python3 動き見本.py --弱め     # 最初の試作（暗幕40%・黒い枠・細い光）

  前提
    ・python3 生成.py 01 を先に動かしておく（.html/01/ ができる）
    ・cd ../字幕 && python3 字幕画像.py 01 を先に動かしておく
    ・VOICEVOX エンジンが localhost:50021 で動いている
      （sudo dockerd & → docker run -d -p 50021:50021 voicevox/voicevox_engine:cpu-latest）

  「今話している神」の決め方（自動・字幕の1枚ごと）
    ❶ セリフ  → 字幕データの「話し手」
    ❷ 語り    → 「二柱」「夫婦」を含めば両方。そうでなければ文中で最初に出る神
    ❸ どちらでもない → ひとつ前の枚と同じ
"""
import json, os, re, subprocess, sys, urllib.parse, urllib.request

ここ = os.path.dirname(os.path.abspath(__file__))
根 = os.path.abspath(os.path.join(ここ, '..', '..'))

# ── 見本の設定（第1話カット5）──
話 = '01'
ブロック = 5
HTML = os.path.join(ここ, '.html', 話, 'カット03_P2.html')   # 2柱とも強調枠が付いたページ
神 = ['イザナギ', 'イザナミ']        # HTML内の強調枠の並び順
両方の語 = ['二柱', '夫婦']
声 = 31                              # VOICEVOX No.7 読み聞かせ（仮の声）
間 = 0.35                            # 字幕の枚と枚のあいだ（秒）
前後 = 0.6                           # 最初と最後の余白（秒）
FPS = 30

作業 = os.path.join('/tmp', '動き見本')
出力 = os.path.join(ここ, '出力', '_動き見本')


def 話し手を決める(枚々):
    前 = 神[:]
    結果 = []
    for u in 枚々:
        文 = ''.join(''.join(c['字'] for c in l) for l in u['行'])
        if u['種類'] == 'セリフ' and u.get('話し手') in 神:
            今 = [u['話し手']]
        elif any(w in 文 for w in 両方の語):
            今 = 神[:]
        else:
            出 = sorted((文.find(n), n) for n in 神 if n in 文)
            今 = [出[0][1]] if 出 else 前
        結果.append((文, 今))
        前 = 今
    return 結果


def 声を作る(文, 先):
    q = urllib.parse.quote(re.sub('[「」]', '', 文))
    with urllib.request.urlopen(urllib.request.Request(
            f'http://localhost:50021/audio_query?speaker={声}&text={q}', method='POST')) as r:
        問 = r.read()
    with urllib.request.urlopen(urllib.request.Request(
            f'http://localhost:50021/synthesis?speaker={声}', data=問,
            headers={'Content-Type': 'application/json'}, method='POST')) as r:
        open(先, 'wb').write(r.read())
    秒 = float(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', 先]))
    return 秒


強め = '--弱め' not in sys.argv   # 決定#94：強めが標準
枚数 = next((int(a.split('=')[1]) for a in sys.argv if a.startswith('--枚数=')), None)


def main():
    os.makedirs(作業, exist_ok=True); os.makedirs(出力, exist_ok=True)
    データ = json.load(open(os.path.join(根, 'tools', '字幕', 'データ', f'{話}.json'), encoding='utf-8'))
    番号 = [i + 1 for i, u in enumerate(データ['枚']) if u['ブロック'] == ブロック]
    if 枚数:
        番号 = 番号[:枚数]
    割当 = 話し手を決める([データ['枚'][i - 1] for i in 番号])

    # 音声と時刻表
    表 = []; t = 前後; 音 = []
    for n, (文, 今) in zip(番号, 割当):
        wav = os.path.join(作業, f'{n:04d}.wav')
        秒 = 声を作る(文, wav)
        表.append({'枚': n, '文': 文, '神': 今, '始': round(t, 3), '終': round(t + 秒, 3)})
        音.append((wav, t)); t += 秒 + 間
    全長 = round(t - 間 + 前後, 3)
    json.dump({'表': 表, '全長': 全長, 'FPS': FPS, '神': 神, 'html': HTML, '強め': 強め,
               'コマ': os.path.join(作業, 'コマ')},
              open(os.path.join(作業, '時刻表.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for x in 表:
        print(f"  {x['始']:6.2f}–{x['終']:6.2f}  {'・'.join(x['神']):12s} {x['文']}")

    # 音声を1本に
    入 = sum([['-i', w] for w, _ in 音], [])
    遅 = ';'.join(f'[{i}]adelay={int(s*1000)}|{int(s*1000)}[a{i}]' for i, (_, s) in enumerate(音))
    混 = ''.join(f'[a{i}]' for i in range(len(音)))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *入, '-filter_complex',
                    f'{遅};{混}amix=inputs={len(音)}:normalize=0,apad,atrim=0:{全長}[o]',
                    '-map', '[o]', os.path.join(作業, '語り.wav')], check=True)

    # 相関図のコマ
    subprocess.run(['node', os.path.join(ここ, '動き見本.js'), os.path.join(作業, '時刻表.json')], check=True)

    # 重ねる：絵の場所（仮）＋字幕＋相関図
    字幕 = os.path.join(根, 'tools', '字幕', '出力', 話)
    入 = ['-f', 'lavfi', '-i', f'color=c=0x5a5248:s=1248x1080:r={FPS}:d={全長}',
          '-framerate', str(FPS), '-i', os.path.join(作業, 'コマ', '%05d.png'),
          '-i', os.path.join(作業, '語り.wav')]
    フ = ['[0]drawtext=text=（ここに絵が入る）:fontfile=' + 書体() +
          ':fontsize=40:fontcolor=0xffffff@0.35:x=(w-tw)/2:y=(h-th)/2-120[絵]']
    前の = '絵'
    for k, x in enumerate(表):
        入 += ['-i', os.path.join(字幕, f"{x['枚']:04d}.png")]
        フ.append(f"[{前の}][{k+3}]overlay=0:0:enable='between(t,{x['始']},{x['終'] + 間})'[s{k}]")
        前の = f's{k}'
    フ.append(f'[{前の}]pad=1920:1080:0:0[左];[左][1]overlay=1248:0[v]')
    先 = os.path.join(出力, '動き見本_第01話カット5_今話している神' + ('' if 強め else '_弱め') + '.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *入, '-filter_complex', ';'.join(フ),
                    '-map', '[v]', '-map', '2:a', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                    '-crf', '20', '-c:a', 'aac', '-b:a', '160k', '-t', str(全長), 先], check=True)
    print(f'✓ {先}（{全長:.1f}秒）')


def 書体():
    for p in ['/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
              '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc']:
        if os.path.exists(p):
            return p
    return subprocess.check_output(['fc-match', '-f', '%{file}', 'sans:lang=ja']).decode()


if __name__ == '__main__':
    main()
