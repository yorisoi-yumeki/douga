#!/usr/bin/env python3
"""
ElevenLabs（Eleven v4）で、1話ぶんの語り音声を作る（2026年12月18日）。

  出力_v4/<話>.txt ──→ 音声/<話>/段落/<番号>.mp3 ──→ 音声/<話>.mp3
                                                   音声/<話>_時刻.json

  ❶ [pause] と [long pause] で段落に分け、段落をさらに語りとセリフに分けて ElevenLabs へ送る
     （タグはモデルに渡さない。間はこちらで無音を足して秒で揃える）
     セリフは話し手ごとに男女の声で読む（話し手の声.json・2026年12月18日）
  ❷ 段落の音声を、間の無音をはさんでつなぐ
       段落の切れ目 [pause]       → 間.段落 秒
       カットの切れ目 [long pause] → 間.カット 秒
  ❸ 各段落が何秒目に始まり何秒目に終わるかを _時刻.json に書く
     （字幕・相関図の「光る」を合わせるため）

  ★作った段落は捨てない。文が変わっていない段落は二度と送らない（クレジット節約）。
    読み間違いを直すときは、台本か読み表を直して カタカナ化.py を流し、
    このプログラムをもう一度流す。変わった段落だけが作り直される。

使い方：
  $ python3 ElevenLabs生成.py 01 --試算      # 送る字数だけ数える（費用0円・キー不要）
  $ python3 ElevenLabs生成.py 01             # 第1話を作る
  $ python3 ElevenLabs生成.py                # 全15話

必要なもの：環境変数 ELEVENLABS_API_KEY（チャットに貼らないこと）
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

ここ = os.path.dirname(os.path.abspath(__file__))
入力 = os.path.join(ここ, '出力_v4')
置き場 = os.path.join(ここ, '音声')
設定 = json.load(open(os.path.join(ここ, 'ElevenLabs設定.json'), encoding='utf-8'))
API = 'https://api.elevenlabs.io/v1'


def 段落に分ける(文):
    """戻り値：[(段落の文, 次の間の種類)]。最後の段落の間は None"""
    部品 = re.split(r'\n?\[(long pause|pause)\]\n?', 文.strip())
    出 = []
    for i in range(0, len(部品), 2):
        次 = 部品[i + 1] if i + 1 < len(部品) else None
        出.append((部品[i].strip(), {'pause': '段落', 'long pause': 'カット'}.get(次)))
    出 = [(t, 間) for t, 間 in 出 if t]
    # セリフが段落をまたぐとき（長いセリフの途中に空行がある）、
    # 段落の終わりでいったん閉じ、次の段落の頭で同じ話し手として開き直す
    続き = None
    for k, (t, 間) in enumerate(出):
        if 続き:
            t = f'⟦{続き}⟧' + t
        開 = re.findall(r'⟦([^/⟧]*)⟧', t)
        閉 = t.count('⟦/⟧')
        続き = 開[-1] if len(開) > 閉 else None
        if 続き:
            t += '⟦/⟧'
        出[k] = (t, 間)
    return 出


def 送る(キー, 声, 文, 前, 後):
    本文 = {
        'text': 文,
        'model_id': 設定['モデル'],
        'language_code': 'ja',
        'voice_settings': 設定.get('声の設定', {}),
    }
    if 設定.get('前後の文を渡す'):
        本文['previous_text'] = 前
        本文['next_text'] = 後
    要求 = urllib.request.Request(
        f"{API}/text-to-speech/{声}?output_format={設定['形式']}",
        data=json.dumps(本文).encode('utf-8'),
        headers={'xi-api-key': キー, 'Content-Type': 'application/json'},
        method='POST')
    with urllib.request.urlopen(要求, timeout=300) as r:
        return r.read()


def 声を探す(キー, 名):
    """声ID が空なら、自分の声の一覧から名前で探す（試聴で使った Yashiro）"""
    要求 = urllib.request.Request(f'https://api.elevenlabs.io/v2/voices?search={urllib.parse.quote(名)}',
                                headers={'xi-api-key': キー})
    with urllib.request.urlopen(要求, timeout=60) as r:
        声々 = json.load(r).get('voices', [])
    if not 声々:
        sys.exit(f'声「{名}」が見つかりません。ElevenLabs の Voices で ID をコピーし、設定の 声ID に入れてください')
    print(f"声：{声々[0]['name']}（{声々[0]['voice_id']}）")
    return 声々[0]['voice_id']


def 長さ(道):
    return float(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', 道]).strip())


def 無音(秒, 道):
    if not os.path.exists(道):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i',
                        'anullsrc=r=44100:cl=mono', '-t', f'{秒}', '-c:a', 'pcm_s16le', 道], check=True)
    return 道


def WAVに(mp3):
    """mp3は1つずつ前後に詰め物があり、そのままつなぐと時刻がずれる（10分で約3秒）。
    WAVに直してから長さを測り、つなぐ"""
    道 = mp3[:-4] + '.wav'
    if not os.path.exists(道):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mp3, '-ar', '44100', '-ac', '1',
                        '-c:a', 'pcm_s16le', 道], check=True)
    return 道


話し手 = json.load(open(os.path.join(ここ, '話し手の声.json'), encoding='utf-8'))


def 部品に分ける(段):
    """段落を、語りとセリフの部品に分ける。戻り値：[(声の種類, 話し手, 文)]
    セリフは カタカナ化.py が ⟦話し手⟧…⟦/⟧ で囲んでいる（台本の［話し手］印から）"""
    出 = []
    for 片 in re.split(r'(⟦[^/⟧]*⟧.*?⟦/⟧)', 段, flags=re.S):
        m = re.fullmatch(r'⟦([^/⟧]*)⟧(.*?)⟦/⟧', 片, flags=re.S)
        if m:
            名, 文 = m.group(1), m.group(2).strip()
            出.append((話し手.get(名, '語り'), 名, 文))
        elif 片.strip():
            出.append(('語り', None, 片.strip()))
    # 同じ声が続いたら1つにまとめる（「古事記」の引用など）
    束 = []
    for 種, 名, 文 in 出:
        if 束 and 束[-1][0] == 種 and 種 == '語り':
            束[-1] = (種, None, 束[-1][2] + '\n' + 文)
        else:
            束.append((種, 名, 文))
    return 束


def 名札(i, j, 種, 文):
    印 = hashlib.sha1((種 + '|' + 設定['声'][種].get('ID', '') + '|' + 文).encode()).hexdigest()[:8]
    return f'{i + 1:03d}-{j + 1:02d}_{印}.mp3'


def 一話(話, 試算, キー):
    段々 = 段落に分ける(open(os.path.join(入力, f'{話}.txt'), encoding='utf-8').read())
    部々 = [部品に分ける(t) for t, _ in 段々]
    平 = [(i, j, p) for i, 部 in enumerate(部々) for j, p in enumerate(部)]
    先 = os.path.join(置き場, 話, '段落')
    os.makedirs(先, exist_ok=True)
    字 = sum(len(p[2]) for _, _, p in 平)
    新規 = [(k, i, j, p) for k, (i, j, p) in enumerate(平)
            if not os.path.exists(os.path.join(先, 名札(i, j, p[0], p[2])))]
    送字 = sum(len(p[2]) for *_, p in 新規)
    内訳 = {種: sum(len(p[2]) for *_, p in 新規 if p[0] == 種) for 種 in ('語り', '男', '女')}
    print(f'第{話}話  段落{len(段々):3d}・部品{len(平):3d}  全{字:,}字  '
          f'うち今回送る {len(新規)}部品・{送字:,}字（語り{内訳["語り"]:,}・男{内訳["男"]:,}・女{内訳["女"]:,}）')
    if 試算:
        return 送字

    for k, i, j, (種, 名, 文) in 新規:
        前 = 平[k - 1][2][2] if k > 0 else ''
        後 = 平[k + 1][2][2] if k + 1 < len(平) else ''
        道 = os.path.join(先, 名札(i, j, 種, 文))
        open(道, 'wb').write(送る(キー, 設定['声'][種]['ID'], 文, 前, 後))
        print(f'  ✓ {i + 1:03d}-{j + 1:02d} {種} {文[:20]}…')

    # ❷ つなぐ（段落の中のセリフの前後は 間.セリフ 秒）
    間 = {k: 無音(v, os.path.join(置き場, f'_無音_{v}秒.wav')) for k, v in 設定['間'].items()}
    並び, 時刻, 今 = [], [], 0.0
    for i, ((t, 次), 部) in enumerate(zip(段々, 部々)):
        始 = 今
        片々 = []
        for j, (種, 名, 文) in enumerate(部):
            if j:
                並び.append(間['セリフ'])
                今 += 設定['間']['セリフ']
            道 = WAVに(os.path.join(先, 名札(i, j, 種, 文)))
            秒 = 長さ(道)
            片々.append({'声': 種, '話し手': 名, '始': round(今, 3), '終': round(今 + 秒, 3), '文': 文})
            並び.append(道)
            今 += 秒
        時刻.append({'段落': i + 1, '始': round(始, 3), '終': round(今, 3), '次の間': 次, '部品': 片々})
        if 次:
            並び.append(間[次])
            今 += 設定['間'][次]
    表 = os.path.join(置き場, f'_{話}_並び.txt')
    open(表, 'w', encoding='utf-8').write(''.join(f"file '{p}'\n" for p in 並び))
    出 = os.path.join(置き場, f'{話}.mp3')
    WAV = os.path.join(置き場, f'{話}.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', 表,
                    '-c', 'copy', WAV], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', WAV, '-b:a', '192k', 出], check=True)
    json.dump({'話': 話, '長さ秒': round(長さ(WAV), 3), '段落': 時刻},
              open(os.path.join(置き場, f'{話}_時刻.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f'  → {出}（{長さ(出) / 60:.1f}分）')
    return 送字


def main():
    試算 = '--試算' in sys.argv
    話々 = [a for a in sys.argv[1:] if not a.startswith('--')] or [f'{i:02d}' for i in range(1, 16)]
    キー = os.environ.get('ELEVENLABS_API_KEY')
    if not 試算:
        if not キー:
            sys.exit('ELEVENLABS_API_KEY が設定されていません（--試算 なら不要）')
        for 種, 声 in 設定['声'].items():
            if not 声.get('ID'):
                if not 声.get('名前'):
                    sys.exit(f'ElevenLabs設定.json の 声.{種} が決まっていません（名前かIDを入れる）')
                声['ID'] = 声を探す(キー, 声['名前'])
    計 = sum(一話(話, 試算, キー) for 話 in 話々)
    print(f'\n今回送る字数 合計 {計:,}字')


if __name__ == '__main__':
    main()
