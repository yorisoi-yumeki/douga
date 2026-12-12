// 字幕を1枚ずつ透明PNGに撮る（字幕画像.py から呼ばれる）
// あわせて、帯の幅と行数を実測して、はみ出しを _検査.txt に書く
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const 指示 = JSON.parse(fs.readFileSync(process.argv[2], 'utf-8'));
  const ブラウザ = await chromium.launch({
    args: ['--font-render-hinting=none', '--disable-lcd-text', '--force-color-profile=srgb'],
  });
  const ページ = await ブラウザ.newPage({
    viewport: { width: 指示.幅, height: 指示.高さ }, deviceScaleFactor: 1,
  });
  await ページ.goto('file://' + 指示.頁);
  const だめ = [];
  let 書体検査 = false;
  for (const 枚 of 指示.枚) {
    const 測 = await ページ.evaluate(async (h) => {
      document.getElementById('帯').innerHTML = h;
      await Promise.all([...document.fonts].map((f) => f.load()));
      await document.fonts.ready;
      const 帯 = document.getElementById('帯').getBoundingClientRect();
      const 行 = [...document.querySelectorAll('.行')].map((x) => {
        const r = x.getBoundingClientRect();
        return { 幅: r.width, 高: r.height };
      });
      const 書体 = [...document.fonts].map((f) => `${f.family} ${f.status}`);
      return { 帯幅: 帯.width, 左: 帯.left, 右: 帯.right, 行, 書体 };
    }, 枚.html);
    if (!書体検査) {
      if (測.書体.some((x) => !x.endsWith('loaded'))) {
        console.error('✗ 書体が読み込めていない:', JSON.stringify(測.書体));
        process.exit(1);
      }
      書体検査 = true;
    }
    // 1行が折り返されていないか（.行 の高さが1行ぶんを超えていないか）
    const 折れ = 測.行.some((r) => r.高 > (枚.セリフ ? 50 : 46) * 1.75 * 1.5);
    if (測.左 < 指示.幅 / 2 - 指示.上限幅 / 2 - 0.5 || 測.右 > 指示.幅 / 2 + 指示.上限幅 / 2 + 0.5 || 折れ) {
      だめ.push(`${枚.名}\t帯の幅 ${Math.round(測.帯幅)}px（上限 ${指示.上限幅}px）${折れ ? '\t行が折れた' : ''}`);
    }
    await ページ.screenshot({ path: path.join(指示.出力, 枚.名 + '.png'), omitBackground: true });
  }
  fs.writeFileSync(path.join(指示.出力, '_検査.txt'),
    だめ.length ? だめ.join('\n') + '\n' : 'はみ出し 0枚\n');
  console.log(`  ${path.basename(指示.出力)}: ${指示.枚.length}枚  はみ出し ${だめ.length}枚`);
  await ブラウザ.close();
})();
