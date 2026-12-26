#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""絵の指示文を Google の画像AI に送り、絵を保存する。使った金額も記録する。

  $ python3 生成.py 01 神の顔 --回数 3              すぐ作る
  $ python3 生成.py 01 場面 --回数 2 --まとめ        まとめ生成（半額・最大24時間）
  $ python3 生成.py 01 受け取り                      まとめ生成の結果を受け取る
  $ python3 生成.py 01 神の顔 --番号 F1 F2           一部だけ作る

鍵は環境の Network secrets が通信に付ける。このプログラムは鍵を読まない・書かない。
見本は episodes/_anchors/決定/<通し番号>_<名前>_基準.png（ユーザーがOKした絵）を使う。無ければ止まる。
"""
import argparse
import base64
import glob
import json
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ここ = os.path.dirname(os.path.abspath(__file__))
根 = os.path.abspath(os.path.join(ここ, '..', '..'))
置き場 = os.environ.get('絵の置き場', '/mnt/project-files/絵の試作/生成')
窓口 = 'https://generativelanguage.googleapis.com/v1beta/'
型番 = 'gemini-nano-banana-3'
# 100万トークンあたりのドル（2026年12月26日・公式料金表）。まとめ生成は半額
単価 = {'入力': 1.5, '文字': 7.5, '画像': 30.0}
上限ドル = 18.0


def 送る(道, 本体=None):
    q = urllib.request.Request(窓口 + 道, data=None if 本体 is None else json.dumps(本体).encode(),
                               headers={'Content-Type': 'application/json'})
    for 回 in range(4):
        try:
            with urllib.request.urlopen(q, timeout=300) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            文 = e.read().decode(errors='replace')[:600]
            if e.code not in (429, 500, 503) or 回 == 3:
                raise RuntimeError(f'HTTP {e.code} {文}')
        time.sleep(5 * 2 ** 回)


def 帳簿を読む(名):
    p = os.path.join(置き場, 名)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else []


def 帳簿に書く(名, 中身):
    os.makedirs(置き場, exist_ok=True)
    with open(os.path.join(置き場, 名), 'w', encoding='utf-8') as f:
        json.dump(中身, f, ensure_ascii=False, indent=1)


def 本体を作る(x, 大きさ):
    部 = []
    for 名 in x['参照']:
        候 = glob.glob(os.path.join(根, 'episodes', '_anchors', '決定', f'[0-9][0-9]_{名}_基準.png'))
        if len(候) != 1:
            sys.exit(f'✗ 見本の顔が1枚に決まらない：{名} {候}')
        p = 候[0]
        部.append({'inlineData': {'mimeType': 'image/png',
                                 'data': base64.b64encode(open(p, 'rb').read()).decode()}})
    部.append({'text': x['指示文']})
    return {'contents': [{'role': 'user', 'parts': 部}],
            'generationConfig': {'responseModalities': ['TEXT', 'IMAGE'],
                                 'imageConfig': {'aspectRatio': x['比率'], 'imageSize': 大きさ}}}


def 受ける(答, 印, 話, まとめ):
    """絵を保存し、帳簿の1行を返す"""
    使 = 答.get('usageMetadata', {})
    画 = sum(d.get('tokenCount', 0) for d in 使.get('candidatesTokensDetails', []) if d.get('modality') == 'IMAGE')
    文 = 使.get('candidatesTokenCount', 0) - 画 + 使.get('thoughtsTokenCount', 0)
    ドル = (使.get('promptTokenCount', 0) * 単価['入力'] + 文 * 単価['文字'] + 画 * 単価['画像']) / 1e6
    行 = {'絵': 印, '話': 話, 'まとめ': まとめ, 'ドル': round(ドル / (2 if まとめ else 1), 5),
         '画像トークン': 画, '文字トークン': 文, '時刻': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    候 = (答.get('candidates') or [{}])[0]
    絵 = [p['inlineData'] for p in 候.get('content', {}).get('parts', [])
         if 'inlineData' in p and not p.get('thought')]
    if 絵:
        拡 = 'png' if 'png' in 絵[-1]['mimeType'] else 'jpg'
        夾 = os.path.join(置き場, 話)
        os.makedirs(夾, exist_ok=True)
        行['ファイル'] = f'{話}/{印}.{拡}'
        with open(os.path.join(置き場, 行['ファイル']), 'wb') as f:
            f.write(base64.b64decode(絵[-1]['data']))
    else:
        行['失敗'] = 候.get('finishReason') or json.dumps(答.get('promptFeedback', {}))
    print(' ', '✓' if 絵 else '✗', 印, f"{行['ドル']:.4f}ドル", 行.get('失敗', ''), flush=True)
    return 行


def 主な処理():
    a = argparse.ArgumentParser()
    a.add_argument('話')
    a.add_argument('種類', choices=['神の顔', '場面', '豆知識', '受け取り'])
    a.add_argument('--番号', nargs='*')
    a.add_argument('--回数', type=int, default=1)
    a.add_argument('--まとめ', action='store_true')
    o = a.parse_args()
    帳 = 帳簿を読む('使った金額.json')

    if o.種類 == '受け取り':
        組 = 帳簿を読む('まとめ生成.json')
        for g in 組:
            if g.get('済') or g['話'] != o.話:
                continue
            r = 送る(g['名前'])
            状 = r.get('metadata', {}).get('state') or r.get('state')
            print(g['名前'], 状, r.get('metadata', {}).get('batchStats', ''))
            if not str(状).endswith('SUCCEEDED'):
                continue
            出 = r.get('response', {}).get('inlinedResponses', {})
            出 = 出.get('inlinedResponses', []) if isinstance(出, dict) else 出
            for 番, e in enumerate(出):
                印 = e.get('metadata', {}).get('key') or g['印'][番]
                if 'response' in e:
                    帳.append(受ける(e['response'], 印, o.話, True))
                else:
                    print('  ✗', 印, e.get('error'))
            g['済'] = True
            帳簿に書く('使った金額.json', 帳)
            帳簿に書く('まとめ生成.json', 組)
    else:
        元 = json.load(open(os.path.join(根, 'tools', 'プロンプト', '出力', f'{o.話}_絵の指示文.json'), encoding='utf-8'))
        仕事 = []
        for x in 元:
            if x['種類'] != o.種類 or (o.番号 and x['番'] not in o.番号):
                continue
            for 大 in x['大きさ']:
                前 = f"{x['番']}_{大}_"
                既 = [int(y['絵'][len(前):]) for y in 帳 if y['話'] == o.話 and y['絵'].startswith(前)]
                始 = max(既, default=0)
                仕事 += [(f'{前}{始 + i + 1}', x, 大) for i in range(o.回数)]
        if not 仕事:
            sys.exit('✗ 作る絵がない')
        見込 = sum({'1K': .042, '2K': .06}[大] for _, _, 大 in 仕事) / (2 if o.まとめ else 1)
        済 = sum(y['ドル'] for y in 帳)
        print(f'{len(仕事)}枚・見込み {見込:.2f}ドル（ここまで {済:.2f}ドル／上限 {上限ドル}ドル）')
        if 済 + 見込 > 上限ドル:
            sys.exit('✗ 上限を超えるので止めた')
        if o.まとめ:
            r = 送る(f'models/{型番}:batchGenerateContent', {'batch': {
                'displayName': f'douga-{o.話}', 'inputConfig': {'requests': {'requests': [
                    {'request': 本体を作る(x, 大), 'metadata': {'key': 印}} for 印, x, 大 in 仕事]}}}})
            組 = 帳簿を読む('まとめ生成.json')
            組.append({'名前': r['name'], '話': o.話, '印': [印 for 印, _, _ in 仕事]})
            帳簿に書く('まとめ生成.json', 組)
            print('✓ まとめ生成に出した', r['name'])
            return

        def 一枚(w):
            try:
                return 受ける(送る(f'models/{型番}:generateContent', 本体を作る(w[1], w[2])), w[0], o.話, False)
            except Exception as e:
                print('  ✗', w[0], e, flush=True)
        with ThreadPoolExecutor(4) as 係:
            for 行 in 係.map(一枚, 仕事):
                if 行:
                    帳.append(行)
                    帳簿に書く('使った金額.json', 帳)
    print(f"合計 {sum(y['ドル'] for y in 帳):.3f}ドル")


if __name__ == '__main__':
    主な処理()
