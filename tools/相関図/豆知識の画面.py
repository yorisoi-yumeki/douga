#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""豆知識で相関図を再登場させ、神から矢印を伸ばして絵につなぐ画面を作る（全15話共通）。

    本編で使った相関図が中央に戻る → 右へ寄る → 神が光って矢印が伸びる → 絵が大きく出る → 段に収まる

  $ python3 豆知識の画面.py 03              # 確認用の静止画（場面ごとに「大」と「終」）。時刻は字数からの見積もり
  $ python3 豆知識の画面.py 03 --神社       # 豆知識の直前の、神社紹介のカット
  $ python3 豆知識の画面.py 03 --動画=3     # 3番目の場面を、仮の声（VOICEVOX）つきの動画にする

  どの神から・どの絵へ・どの語りで矢印を出すかは 豆知識の場面.json、絵は 豆知識の絵.js。
  前提：先に 生成.py 03（相関図）と ../字幕/字幕画像.py 03（字幕の画像）を動かしておく。
  作品の公式の絵・ロゴ・キャラクターに似せた絵は使わない（docs/作品の絵の利用ルール.md）。
"""
import base64, importlib.util, json, os, re, subprocess, sys, urllib.parse, urllib.request

ここ = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('動き見本', os.path.join(ここ, '動き見本.py'))
本 = importlib.util.module_from_spec(_s); _s.loader.exec_module(本)
JS = os.path.join(ここ, '豆知識の画面.js')
字幕の所 = os.path.join(本.根, 'tools', '字幕')
FPS, 並列, 毎秒の字 = 本.FPS, 4, 5.5


def 書体を取る(字):
    """使う字だけの書体（Google Fonts）を、HTML に埋め込める形で返す。"""
    出 = ''
    for 族, 太さ in [('Zen Old Mincho', 900), ('Zen Kaku Gothic New', 700)]:
        q = urllib.parse.urlencode({'family': f'{族}:wght@{太さ}', 'text': ''.join(sorted(set(字)))})
        問 = urllib.request.Request('https://fonts.googleapis.com/css2?' + q, headers={'User-Agent': 'Mozilla/5.0 Chrome/120.0'})
        css = urllib.request.urlopen(問).read().decode()
        for url in re.findall(r'url\((https:[^)]+)\)', css):
            中 = base64.b64encode(urllib.request.urlopen(url).read()).decode()
            出 += (f"@font-face{{font-family:'豆{族}';font-weight:{太さ};src:url(data:font/woff2;base64,{中}) format('woff2')}}\n")
    return 出


def 字幕を読む(話, 神社=False):
    """豆知識（または、その直前の神社紹介）のブロックの字幕を [{枚, 文, 読み}] で返す。"""
    枚々 = json.load(open(os.path.join(字幕の所, 'データ', f'{話}.json'), encoding='utf-8'))['枚']
    発音 = json.load(open(os.path.join(本.根, 'tools', '音声', '読みの範囲.json'), encoding='utf-8'))['発音']
    def 読みにする(t):
        for 語, 音 in 発音.items(): t = t.replace(語, 音)
        return t
    文 = lambda u, 読む: ''.join((c.get('ルビ') if 読む else None) or c['字'] for l in u['行'] for c in l)
    頭 = next(i for i, u in enumerate(枚々) if '豆知識の時間' in 文(u, False))
    if 神社:
        頭 -= 1
    return [{'枚': i + 1, '文': 文(u, False), '読み': 読みにする(文(u, True))} for i, u in enumerate(枚々) if u['ブロック'] == 枚々[頭]['ブロック']]


def 場所を探す(語り, 語, 前):
    """語が出る所を (何枚目, その枚の中の割合, 通し位置) で返す。見つからなければ止める。"""
    全 = ''.join(u['文'] for u in 語り); 位 = 全.find(語, 前)
    if 位 < 0:
        sys.exit(f'語りに見つからない：「{語}」（豆知識の場面.json を直す）')
    残 = 位
    for k, u in enumerate(語り):
        if 残 < len(u['文']):
            return k, 残 / len(u['文']), 位
        残 -= len(u['文'])


def 中身を読む(道):
    s = open(道, encoding='utf-8').read()
    return s[s.index('<body>') + 6:s.index('</body>')]


def 重ねる(先, 絵, 字幕, x):
    from PIL import Image
    下 = Image.open(絵).convert('RGBA'); 上 = Image.open(字幕).convert('RGBA')
    下.alpha_composite(上, (x, 0)); 下.convert('RGB').save(先, quality=92)


def main():
    話 = sys.argv[1]
    動画 = next((int(a.split('=')[1]) for a in sys.argv if a.startswith('--動画=')), None)
    定 = json.load(open(os.path.join(ここ, '豆知識の場面.json'), encoding='utf-8'))['話'][話]
    神社 = '--神社' in sys.argv
    語り = 字幕を読む(話, 神社)
    作業 = os.path.join('/tmp', '豆知識の画面', 話 + ('_神社' if 神社 else '')); os.makedirs(作業, exist_ok=True)

    # 語 → 何枚目のどこか
    場面 = []; 前 = 0
    for b in 定['神社' if 神社 else '場面']:
        始 = 場所を探す(語り, b['始'], 前); 前 = 始[2]; 札 = [(場所を探す(語り, 語, 前), 名) for 語, 名 in b['札']]
        絵 = []; p = 前
        for e in b['絵札']:
            c = 場所を探す(語り, e['出'], p); p = c[2]; 絵.append((c, e))
        場面.append({**b, '始': 始, '札': 札, '絵札': 絵, '図': b.get('図', 定['図'])})
    枚の頭 = [b['始'][0] for b in 場面]
    if 動画:
        場面 = [場面[動画 - 1]]; a = 枚の頭[動画 - 1]; z = (枚の頭 + [len(語り)])[動画]
    else:
        a, z = 0, len(語り)

    # 時刻表
    t = 本.前後; 音 = []
    for k in range(a, z):
        u = 語り[k]
        if 動画:
            wav = os.path.join(作業, f"{u['枚']:04d}.wav"); 控 = wav + '.txt'   # 同じ文なら前に作った声を使い回す
            if os.path.exists(控) and open(控, encoding='utf-8').read() == u['読み']:
                秒 = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', wav]))
            else:
                秒 = 本.声を作る(u['読み'], wav); open(控, 'w', encoding='utf-8').write(u['読み'])
            音.append((wav, t))
        else:
            秒 = max(1.0, len(u['文']) / 毎秒の字)
        u['始'], u['終'] = round(t, 3), round(t + 秒, 3); t += 秒 + 本.間
    全長 = round(t + 1.2, 3)
    時 = lambda c: 語り[c[0]]['始'] + (語り[c[0]]['終'] - 語り[c[0]]['始']) * c[1]

    出 = []
    for k, b in enumerate(場面):
        道 = os.path.join(ここ, '.html', 話, b['図'] + '.html')
        始, 終 = 時(b['始']), 時(場面[k + 1]['始']) if k + 1 < len(場面) else 全長
        s = {'html': 道, '中身': 中身を読む(道), '題': b['題'], '始': 始, '終': 終, '中央から': k == 0, '神': b['神'],
             '使う神': sorted(set(b['神'] + [e['神'] for _, e in b['絵札']] + [e['ほかの神']['神'] for _, e in b['絵札'] if 'ほかの神' in e])), '札': [[時(c), 名] for c, 名 in b['札']],
             '絵札': [{**e, '出': 時(c), **({'ほかの神': {**e['ほかの神'], '出': max(時(c) + 0.9, 時(場所を探す(語り, e['ほかの神']['出'], b['始'][2])))}} if 'ほかの神' in e else {})} for c, e in b['絵札']],
             '語り': [{x: u[x] for x in ('始', '終', '文')} for u in 語り[a:z] if 始 - 0.01 <= u['始'] < 終]}
        for x in ('足す', '並び'):
            if x in b: s[x] = b[x]
        if '光る線' in b:
            s['光る線'] = {'番': b['光る線']['番'], '出': 時(場所を探す(語り, b['光る線']['出'], b['始'][2]))}
        # 図に無い神も、語りに名前が出たら光らせられるように、図の神の名前を足す
        s['使う神'] = sorted(set(s['使う神']) | {n for n in (re.sub(r'<[^>]+>|\s', '', m) for m in re.findall(r'<div class="縦名"[^>]*>(.*?)</div>', s['中身']))
                                          if any(n in u['文'] or re.sub('^アメノ', '', n) in u['文'] for u in s['語り'])})
        for 前の, 後の in zip(s['絵札'], s['絵札'][1:]):
            if 後の['出'] - 前の['出'] < 1.0:
                print(f"  ⚠ 第{話}話「{後の['名']}」が前の絵のすぐ後（{後の['出'] - 前の['出']:.1f}秒）")
        出.append(s)

    # 相関図が右へ寄る時刻：最初の絵の約2秒前。近くに字幕の切れ目があれば、そこに合わせる
    早, 遅い = max(0.95, 出[0]['始'] + 0.6), 出[0]['絵札'][0]['出'] - 1.05
    寄る = max(0.95, min(遅い, max(出[0]['始'] + 1.2, 遅い - 1.15)))
    切れ目 = [u['始'] - 0.4 for u in 語り[a:z] if 早 <= u['始'] - 0.4 <= 遅い]
    寄る = round(min(切れ目, key=lambda x: abs(x - 寄る)) if 切れ目 else 寄る, 3)
    出[0]['寄る'] = 寄る

    字 = ''.join(open(os.path.join(ここ, '豆知識の絵.js'), encoding='utf-8').read()) + json.dumps([{k: v for k, v in s.items() if k != '中身'} for s in 出], ensure_ascii=False)
    字 = ''.join(c for c in set(字 + '作品紹介ファンの考察定説有力説諸説思想伝承地ゆかりの社') if ord(c) > 0x20)
    コマ = os.path.join(作業, 'コマ' if 動画 else '静止')
    撮る = [['00_戻る', max(1.2, 出[0]['始'] + 0.2)]]
    for k, s in enumerate(出, 1):
        撮る += [[f'{k:02d}_大', s['絵札'][0]['出'] + 0.9], [f'{k:02d}_終', s['終'] - 0.6]]
    設定 = os.path.join(作業, '設定.json')
    json.dump({'全長': 全長, 'FPS': FPS, 'コマ': コマ, '場面': 出, '撮る': 撮る, '日本地図': json.load(open(os.path.join(ここ, '日本地図.json'), encoding='utf-8')), '書体': 書体を取る(字)}, open(設定, 'w', encoding='utf-8'), ensure_ascii=False)

    字幕の絵 = lambda u: os.path.join(字幕の所, '出力', 話, f"{u['枚']:04d}.png")
    def x位置(u, t=None):
        """相関図が中央にある間の字幕は中央、寄った後は左。寄る途中をまたぐ長い字幕だけは、図と一緒に動く"""
        if u['始'] >= 寄る - 0.05: return 0
        if u['終'] <= 寄る + 1.2: return 336
        if t is None: return f"'336*(1-st(0,clip((t-{寄る})/0.95,0,1))*ld(0)*(3-2*ld(0)))'"
        k = min(1, max(0, (t - 寄る) / 0.95)); return round(336 * (1 - k * k * (3 - 2 * k)))
    if not 動画:
        subprocess.run(['node', JS, 設定, '静止'], check=True)
        先 = os.path.join(本.根, 'tools', '相関図', '出力', '_豆知識', 話); os.makedirs(先, exist_ok=True)
        for 名, t in 撮る:
            u = [u for u in 語り if u['始'] <= t][-1]
            重ねる(os.path.join(先, ('神社_' if 神社 else '') + 名 + '.jpg'), os.path.join(コマ, 名 + '.png'), 字幕の絵(u), x位置(u, t))
        print(f'✓ 第{話}話 {len(出)}場面 → {先}'); return

    走 = [subprocess.Popen(['node', JS, 設定, str(k), str(並列)]) for k in range(並列)]
    if any([p.wait() for p in 走]):
        sys.exit('コマを撮る途中で止まりました')
    入 = sum([['-i', w] for w, _ in 音], [])
    遅 = ';'.join(f'[{i}]adelay={int(s*1000)}|{int(s*1000)}[a{i}]' for i, (_, s) in enumerate(音))
    混 = ''.join(f'[a{i}]' for i in range(len(音))); 声 = os.path.join(作業, '語り.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *入, '-filter_complex',
                    f'{遅};{混}amix=inputs={len(音)}:normalize=0,apad,atrim=0:{全長}[o]', '-map', '[o]', 声], check=True)
    入 = ['-framerate', str(FPS), '-i', os.path.join(コマ, '%05d.jpg'), '-i', 声]; フ = []; 前の = '0'
    for k, u in enumerate(語り[a:z]):
        入 += ['-i', 字幕の絵(u)]
        フ.append(f"[{前の}][{k+2}]overlay={x位置(u)}:0:enable='between(t,{u['始']},{u['終'] + 本.間})'[s{k}]"); 前の = f's{k}'
    os.makedirs(本.出力, exist_ok=True)
    先 = os.path.join(本.出力, f"{'神社' if 神社 else '豆知識'}_第{話}話_場面{動画}.mp4")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *入, '-filter_complex', ';'.join(フ), '-map', f'[{前の}]', '-map', '1:a',
                    '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-crf', '20', '-c:a', 'aac', '-b:a', '160k', '-t', str(全長), 先], check=True)
    print(f'✓ {先}（{全長:.1f}秒）')


if __name__ == '__main__':
    main()
