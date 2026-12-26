"""相関図の「オオヤシマグニ（大八島国）」の札に入れる絵を作る。

    python3 大八島国の絵.py      → 顔/オオヤシマグニ.png（640×640）

描くのは古事記の「大八島国」の八つだけ（淡路・四国・隠岐・九州・壱岐・対馬・佐渡・本州）。
北海道・沖縄と、あとから生まれる六つの島（五島など）は描かない。
島の形は 日本地図.json（Natural Earth・パブリックドメイン）。

⚠ 札の絵は小さいので、本物の縮尺では 淡路・隠岐・壱岐・対馬・佐渡 が見えない。
  この5つだけは、その場所を中心に大きくしてある（地図としては正確でない）。
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ここ = os.path.dirname(os.path.abspath(__file__))
大 = 640
細 = 3                      # 3倍で描いて縮める（線のふちをなめらかに）
藍, 波, 墨 = (38, 70, 104), (74, 110, 142), (28, 26, 30)
本土, 小島 = (206, 160, 78), (224, 178, 92)
# 名: (県, 島のおよその中心, 島をさがす半径, 拡大)
小さい島 = {
    '淡路': ('兵庫県', (134.86, 34.40), 0.15, 1.5),
    '隠岐': ('島根県', (133.20, 36.18), 0.35, 2.3),
    '壱岐': ('長崎県', (129.72, 33.78), 0.12, 2.4),
    '対馬': ('長崎県', (129.32, 34.38), 0.25, 1.9),
    '佐渡': ('新潟県', (138.37, 38.03), 0.15, 1.7),
}


def 広さ(輪):
    return abs(sum(a[0] * b[1] - b[0] * a[1]
                   for a, b in zip(輪, 輪[1:] + 輪[:1]))) / 2


def 中心(輪):
    return [sum(p[i] for p in 輪) / len(輪) for i in (0, 1)]


def 形を集める():
    県 = json.load(open(os.path.join(ここ, '日本地図.json')))['県']
    陸 = []
    for 名, 輪たち in 県.items():
        if 名 in ('北海道', '沖縄県'):
            continue
        陸.append(max(輪たち, key=広さ))        # 県のいちばん大きい陸地だけ
    # 熊本の天草は九州の一部に見えるので残す
    陸 += [r for r in 県['熊本県'] if 広さ(r) > 0.015 and r is not max(県['熊本県'], key=広さ)]
    島 = []
    for 名, (け, (cx, cy), 半径, 倍) in 小さい島.items():
        見 = [r for r in 県[け] if 広さ(r) > 0.004
             and abs(中心(r)[0] - cx) < 半径 and abs(中心(r)[1] - cy) < 半径]
        assert 見, f'{名} が地図に見つからない'
        島 += [[[cx + (x - cx) * 倍, cy + (y - cy) * 倍] for x, y in r] for r in 見]
    return 陸, 島


def main():
    陸, 島 = 形を集める()
    W = 大 * 細
    横 = 0.81                                  # 北緯36度での経度1度の縮み
    全 = [p for r in 陸 + 島 for p in r]
    x0, x1 = min(p[0] for p in 全), max(p[0] for p in 全)
    y0, y1 = min(p[1] for p in 全), max(p[1] for p in 全)
    倍 = W * 0.90 / max((x1 - x0) * 横, y1 - y0)
    投 = lambda p: (W / 2 + (p[0] - (x0 + x1) / 2) * 横 * 倍,
                   W / 2 - (p[1] - (y0 + y1) / 2) * 倍)
    絵 = Image.new('RGB', (W, W), 藍)
    g = ImageDraw.Draw(絵)
    # 海：短い横線をまばらに（イザナギの青海波と同じ模様にしない）
    乱 = np.random.default_rng(8)
    for i, y in enumerate(range(60, W, 105)):
        for x in range(-100 + (i % 2) * 190, W, 380):
            a = x + int(乱.integers(-40, 40)); 長 = int(乱.integers(120, 210))
            g.line([(a + t, y + 9 * np.sin(t / 長 * 2 * np.pi)) for t in range(0, 長, 6)],
                   fill=波, width=9)
    面 = Image.new('L', (W, W), 0)
    m = ImageDraw.Draw(面)
    for r in 陸:
        m.polygon([投(p) for p in r], fill=255)
    面 = 面.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(5)).point(
        lambda v: 255 if v > 127 else 0)       # 県ざかいのすきまを埋める
    島面 = Image.new('L', (W, W), 0)
    m = ImageDraw.Draw(島面)
    for r in 島:
        m.polygon([投(p) for p in r], fill=255)
    for 版, 色 in ((面, 本土), (島面, 小島)):
        縁 = 版.filter(ImageFilter.MaxFilter(19))   # 墨の線
        絵.paste(墨, mask=縁)
        絵.paste(色, mask=版)
    絵 = 絵.resize((大, 大), Image.LANCZOS)
    # 和紙のざらつき（ほかの絵とそろえる。ごく弱く）
    粒 = Image.fromarray(乱.integers(0, 256, (大, 大), dtype=np.uint8)).filter(
        ImageFilter.GaussianBlur(0.8))
    粒 = (np.asarray(粒, dtype=np.int16) - 128) // 7
    絵 = np.clip(np.asarray(絵, dtype=np.int16) + 粒[..., None], 0, 255).astype(np.uint8)
    出 = os.path.join(ここ, '顔', 'オオヤシマグニ.png')
    Image.fromarray(絵).save(出)
    print('書き出した:', 出)


if __name__ == '__main__':
    main()
