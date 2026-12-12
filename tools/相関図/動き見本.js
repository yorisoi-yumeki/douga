// 相関図のHTMLに「光る・暗くなる」を重ねて、1コマずつPNGに撮る（動き見本.py から呼ばれる）
//
//   今話している神 … 強調枠を出し、まわりに金色の光（ゆっくり脈打つ）
//   ほかの部分     … 図の範囲に半透明の暗幕をかけ、話している神の所だけ穴をあける
//   切り替え       … 0.3秒かけて、ふわっと移る
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const 表 = JSON.parse(fs.readFileSync(process.argv[2], 'utf-8'));
// 強め（標準・決定#94。--弱め で最初の試作）：暗幕を濃く、枠も金色にし、光を大きく。切り替えの瞬間にぱっと光が広がる
const 強 = !!表.強め;
const 移る秒 = 強 ? 0.2 : 0.3, 暗さ = 強 ? 0.68 : 0.4, 脈の周期 = 1.6;

(async () => {
  fs.mkdirSync(表.コマ, { recursive: true });
  const ブラウザ = await chromium.launch({
    args: ['--font-render-hinting=none', '--disable-lcd-text', '--force-color-profile=srgb'],
  });
  const ページ = await ブラウザ.newPage({ viewport: { width: 672, height: 1080 }, deviceScaleFactor: 1 });
  await ページ.goto('file://' + 表.html);
  await ページ.evaluate(async () => {
    await Promise.all([...document.fonts].map((f) => f.load()));
    await document.fonts.ready;
  });

  // 暗幕（SVGのマスクで、強調枠の場所に穴をあける）を差し込む
  await ページ.evaluate(({ 暗さ }) => {
    const 枠 = [...document.querySelectorAll('.強調')];
    const W = document.body.clientWidth, H = document.body.clientHeight;
    const 穴 = 枠.map((el, i) => {
      const s = el.style;
      return `<rect id="穴${i}" x="${parseFloat(s.left)}" y="${parseFloat(s.top)}"
        width="${parseFloat(s.width)}" height="${parseFloat(s.height)}" rx="30" fill="#fff"/>`;
    }).join('');
    // 暗くするのは図が描いてある範囲だけ（何もない下の余白まで暗くすると画面が重くなる）
    const 箱 = [...document.querySelectorAll('.ノード,.関係囲い,.夫婦囲い,.帯,.帯ラベル,.関係札,.強調')]
      .map((el) => el.getBoundingClientRect());
    const 余白 = 14, 外 = 20;   // 外枠（20px）の上には暗幕をかけない
    const 左 = Math.max(外, Math.min(...箱.map((b) => b.left)) - 余白);
    const 上 = Math.max(外, Math.min(...箱.map((b) => b.top)) - 余白);
    const 右 = Math.min(W - 外, Math.max(...箱.map((b) => b.right)) + 余白);
    const 下 = Math.min(H - 外, Math.max(...箱.map((b) => b.bottom)) + 余白);
    const d = document.createElement('div');
    d.innerHTML = `<svg width="${W}" height="${H}" style="position:absolute;left:0;top:0;z-index:20">
      <defs><mask id="幕"><rect width="${W}" height="${H}" fill="#fff"/>${穴}</mask></defs>
      <rect x="${左}" y="${上}" width="${右 - 左}" height="${下 - 上}" rx="22" fill="#231815" fill-opacity="${暗さ}" mask="url(#幕)"/></svg>`;
    document.body.appendChild(d.firstElementChild);
    枠.forEach((el) => { el.style.zIndex = 21; el.style.opacity = 0; });
  }, { 暗さ });

  const 総コマ = Math.round(表.全長 * 表.FPS);
  const 目標 = (t) => {
    let 今 = 表.表[0].神;
    for (const x of 表.表) if (t >= x.始 - 0.1) 今 = x.神;   // 声より0.1秒だけ先に移す
    return 表.神.map((n) => (今.includes(n) ? 1 : 0));
  };
  let 値 = 目標(0);
  let 光った時 = 値.map(() => -9);
  const なめらか = (a) => a * a * (3 - 2 * a);
  for (let f = 0; f < 総コマ; f++) {
    const t = f / 表.FPS;
    const 目 = 目標(t);
    目.forEach((x, i) => { if (x === 1 && 値[i] === 0) 光った時[i] = t; });
    値 = 値.map((a, i) => {
      const 差 = 目[i] - a, 歩 = 1 / (移る秒 * 表.FPS);
      return Math.abs(差) <= 歩 ? 目[i] : a + Math.sign(差) * 歩;
    });
    const 脈 = 0.5 + 0.5 * Math.sin((2 * Math.PI * t) / 脈の周期);
    const 弾 = 光った時.map((t0) => (強 ? Math.exp(-(t - t0) / 0.3) : 0));
    await ページ.evaluate(({ 値, 脈, 強, 弾 }) => {
      const 枠 = [...document.querySelectorAll('.強調')];
      値.forEach((a0, i) => {
        const a = a0 * a0 * (3 - 2 * a0);
        const v = Math.round(255 * (1 - a));
        document.getElementById('穴' + i).setAttribute('fill', `rgb(${v},${v},${v})`);
        枠[i].style.opacity = a;
        if (強) {
          枠[i].style.borderColor = '#FFC440';
          枠[i].style.boxShadow =
            `0 0 ${34 + 16 * 脈 + 40 * 弾[i]}px ${10 + 6 * 脈 + 20 * 弾[i]}px rgba(255,190,50,${a}),` +
            `inset 0 0 ${14 + 8 * 脈}px rgba(255,220,120,${0.8 * a})`;
        } else {
          枠[i].style.boxShadow =
            `0 0 ${18 + 10 * 脈}px ${4 + 4 * 脈}px rgba(255,196,64,${(0.75 + 0.2 * 脈) * a})`;
        }
      });
    }, { 値, 脈, 強, 弾 });
    await ページ.screenshot({ path: path.join(表.コマ, String(f + 1).padStart(5, '0') + '.png') });
    if ((f + 1) % 300 === 0) console.log(`  ${f + 1} / ${総コマ} コマ`);
  }
  await ブラウザ.close();
  console.log(`  ${総コマ}コマを書き出した`);
})();
