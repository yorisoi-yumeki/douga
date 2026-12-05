const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const 根 = process.argv[2]; const 々 = [];
  for (const d of fs.readdirSync(根)) {
    const p = path.join(根, d);
    if (!fs.statSync(p).isDirectory()) continue;
    for (const f of fs.readdirSync(p)) if (f.endsWith('.html')) 々.push(path.join(p, f));
  }
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 672, height: 1080 } });
  let 悪 = 0, 最悪 = 0, 例 = '';
  for (const f of 々) {
    await pg.goto('file://' + path.resolve(f));
    await pg.evaluate(async () => { await Promise.all([...document.fonts].map(x=>x.load())); });
    const r = await pg.evaluate(() => {
      const 札 = [...document.querySelectorAll('.ノード')].map(n => n.getBoundingClientRect());
      const out = [];
      document.querySelectorAll('.縦名,.縦小').forEach(e => {
        const b = e.getBoundingClientRect();
        const 余 = e.scrollWidth - e.clientWidth;          // 左へあふれる量
        const 左 = b.left - Math.max(0, 余), 右 = b.right;
        const 親 = 札.find(c => b.left >= c.left - 60 && b.right <= c.right + 60
                               && b.top >= c.top - 10 && b.bottom <= c.bottom + 10);
        if (!親) return;
        const 出 = Math.max(親.left - 左, 右 - 親.right);
        if (出 > 1) out.push({ 字: e.textContent.trim().slice(0,12), はみ出し: Math.round(出) });
      });
      return out;
    });
    if (r.length) {
      悪++;
      for (const x of r) if (x.はみ出し > 最悪) { 最悪 = x.はみ出し; 例 = `${path.basename(f)} ${x.字}`; }
    }
  }
  console.log(`HTML ${々.length}枚 ／ 文字がカードからはみ出す枚数 ${悪}`);
  console.log(`いちばん大きいはみ出し ${最悪}px（${例}）`);
  await b.close();
})();
