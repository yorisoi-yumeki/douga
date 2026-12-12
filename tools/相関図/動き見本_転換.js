// 場面転換の動き見本を1コマずつ撮る（動き見本_転換.py から呼ばれる）
//   ① 今話している神が光る ② 新しい神の登場 ③ 関係の強調 ④ 寄る・引く
// 元にするのは P3（子の段まで描いたページ）。子の段を最初は隠しておき、転換で出す。
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const 表 = JSON.parse(fs.readFileSync(process.argv[2], 'utf-8'));
const [文1, 文2] = 表.表;
const 転 = 文1.終 + 0.3;                    // 転換の始まり
const 金 = '#FFC440', 赤 = '#D7003A', 暗さ = 0.68;

const 間 = (t, a, b) => Math.min(1, Math.max(0, (t - a) / (b - a)));
const 滑 = (x) => x * x * (3 - 2 * x);
const 弾む = (x) => { const c = 1.7; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };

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

  // 下ごしらえ：図を1つの箱に入れ（④で拡大縮小する）、暗幕・光る枠・金の線を足す
  await ページ.evaluate(({ 暗さ, 金 }) => {
    const B = document.body, W = B.clientWidth, H = B.clientHeight;
    const 外枠 = document.querySelector('.外枠');
    外枠.style.zIndex = 40;
    const 図 = document.createElement('div');
    図.id = '図'; 図.style.cssText = `position:absolute;left:0;top:0;width:${W}px;height:${H}px`;
    [...B.children].filter((el) => el !== 外枠).forEach((el) => 図.appendChild(el));
    B.insertBefore(図, 外枠);
    document.querySelectorAll('.強調').forEach((el) => (el.style.display = 'none'));

    const 数 = (el, k) => parseFloat(el.style[k]);
    const ノード = [...document.querySelectorAll('.ノード')];   // 0イザナギ 1イザナミ 2ヒルコ 3アワシマ
    const 張 = 14;
    const 枠 = ノード.slice(0, 3).map((n, i) => {
      const d = document.createElement('div');
      d.className = '光枠';
      d.style.cssText = `position:absolute;z-index:21;left:${数(n, 'left') - 張}px;top:${数(n, 'top') - 張}px;
        width:${数(n, 'width') + 2 * 張}px;height:${数(n, 'height') + 2 * 張}px;border:8px solid ${金};
        border-radius:30px;opacity:0`;
      図.appendChild(d); return d;
    });
    const 囲 = document.querySelector('.関係囲い');
    // 囲いの穴を先に描く（あとの穴が前の穴を上書きするので、光る枠の穴を後ろに）
    const 穴 = [囲, ...枠].map((el, i) => `<rect id="穴${(i + 3) % 4}" x="${数(el, 'left')}" y="${数(el, 'top')}"
        width="${数(el, 'width')}" height="${数(el, 'height')}" rx="28" fill="#000"/>`).join('');
    const svg = `<svg width="${W}" height="${H}" style="position:absolute;left:0;top:0;z-index:20">
      <defs><mask id="幕"><rect width="${W}" height="${H}" fill="#fff"/>${穴}</mask></defs>
      <g mask="url(#幕)" fill="#231815">
        <rect id="幕上" x="20" y="20" width="${W - 40}" height="350" rx="22" fill-opacity="0"/>
        <rect id="幕下" x="20" y="376" width="${W - 40}" height="410" rx="22" fill-opacity="0"/>
      </g></svg>`;
    図.insertAdjacentHTML('beforeend', svg);

    // ③ ヒルコまでの親子の線（金色・太め）を、元の線の上に重ねる
    const 線 = [...document.querySelectorAll('.線')];         // 0縦（親から） 1横 2左の縦 3右の縦
    const 金線 = [
      [数(線[0], 'left') - 2, 数(線[0], 'top'), 7, 数(線[0], 'height')],
      [数(線[2], 'left') - 2, 数(線[1], 'top') - 2, 数(線[0], 'left') - 数(線[2], 'left') + 7, 7],
      [数(線[2], 'left') - 2, 数(線[2], 'top'), 7, 数(線[2], 'height')],
    ].map(([l, t, w, h]) => {
      const d = document.createElement('div');
      d.className = '金線';
      d.style.cssText = `position:absolute;z-index:22;left:${l}px;top:${t}px;width:${w}px;height:${h}px;
        background:${金};border-radius:4px;opacity:0`;
      図.appendChild(d); return d;
    });

    // ② 子の段に属するもの（帯罫・下の帯ラベル・子のノードと文字・タグ）
    const 下 = [...図.querySelectorAll('.帯罫,.帯ラベル,.ノード,.縦名,.縦小,.重ねタグ')]
      .filter((el) => 数(el, 'top') > 360);
    下.forEach((el) => {
      const 左側 = 数(el, 'left') < 336;
      el.dataset.組 = el.classList.contains('帯罫') || el.classList.contains('帯ラベル') ? '地' : (左側 ? '左' : '右');
      const cx = 左側 ? 178 : 494, cy = 636;
      el.style.transformOrigin = `${cx - 数(el, 'left')}px ${cy - 数(el, 'top')}px`;
    });
    線.forEach((el, i) => (el.style.transformOrigin = i === 1 ? '50% 50%' : '50% 0'));
    window.部品 = { 図, 枠, 囲, 札: document.querySelector('.関係札'), 線, 金線, 下 };
  }, { 暗さ, 金 });

  const 総コマ = Math.round(表.全長 * 表.FPS);
  for (let f = 0; f < 総コマ; f++) {
    const t = f / 表.FPS;
    const 脈 = 0.5 + 0.5 * Math.sin((2 * Math.PI * t) / 1.6);
    const 状 = {
      // ④ 夫婦の場面は少し寄っておき（1.08倍）、転換で1.2秒かけて引く
      拡大: 1.08 - 0.08 * 滑(間(t, 転, 転 + 1.2)),
      // ② 登場の順番：地（帯）→ 親からの縦線 → 横線 → 子への縦線 → 子の枠（左・右）
      地: 滑(間(t, 転 + 0.2, 転 + 0.6)),
      線: [間(t, 転 + 0.4, 転 + 0.85), 間(t, 転 + 0.85, 転 + 1.15), 間(t, 転 + 1.15, 転 + 1.35), 間(t, 転 + 1.15, 転 + 1.35)].map(滑),
      左: 間(t, 転 + 1.3, 転 + 1.75), 右: 間(t, 転 + 1.45, 転 + 1.9),
      // ① 光る神：夫婦の場面は2柱、ヒルコの文ではヒルコ。転換のあいだは暗幕を上げて登場を見せる
      光: [
        1 - 滑(間(t, 転 - 0.1, 転 + 0.2)), 1 - 滑(間(t, 転 - 0.1, 転 + 0.2)),
        滑(間(t, 文2.始 - 0.3, 文2.始)),
      ],
      幕: Math.max(1 - 滑(間(t, 転 - 0.1, 転 + 0.2)), 滑(間(t, 文2.始 - 0.3, 文2.始))),
      弾: Math.exp(-Math.max(0, t - (文2.始 - 0.3)) / 0.3) * (t >= 文2.始 - 0.3 ? 1 : 0),
      // ③ 「夫婦」：文の後半から囲いが赤く光る／ヒルコの文：親子の線が金色に
      夫婦: 滑(間(t, 文1.始 + 0.5 * (文1.終 - 文1.始), 文1.始 + 0.5 * (文1.終 - 文1.始) + 0.3)) *
            (1 - 滑(間(t, 転, 転 + 0.3))),
      親子: [間(t, 文2.始 + 0.2, 文2.始 + 0.6), 間(t, 文2.始 + 0.6, 文2.始 + 0.9), 間(t, 文2.始 + 0.9, 文2.始 + 1.1)].map(滑),
      脈, 暗さ, 金, 赤,
    };
    await ページ.evaluate((s) => {
      const p = window.部品;
      p.図.style.transformOrigin = '336px 60px';
      p.図.style.transform = `scale(${s.拡大})`;
      p.下.forEach((el) => {
        const v = el.dataset.組 === '地' ? s.地 : s[el.dataset.組];
        if (el.dataset.組 === '地') { el.style.opacity = v; return; }
        el.style.opacity = Math.min(1, v * 1.6);
        const 弾 = v <= 0 ? 0.75 : (() => { const c = 1.7, x = v; return 0.75 + 0.25 * (1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2)); })();
        el.style.transform = `scale(${弾})`;
      });
      p.線.forEach((el, i) => {
        el.style.transform = i === 1 ? `scaleX(${s.線[i]})` : `scaleY(${s.線[i]})`;
        el.style.opacity = s.線[i] > 0 ? 1 : 0;
      });
      // ① 光る枠と、暗幕の穴
      s.光.forEach((a, i) => {
        p.枠[i].style.opacity = a;
        const b = i === 2 ? s.弾 : 0;
        p.枠[i].style.boxShadow = `0 0 ${34 + 16 * s.脈 + 40 * b}px ${10 + 6 * s.脈 + 20 * b}px rgba(255,190,50,${a}),` +
          `inset 0 0 ${14 + 8 * s.脈}px rgba(255,220,120,${0.8 * a})`;
        const v = Math.round(255 * (1 - a));
        document.getElementById('穴' + i).setAttribute('fill', `rgb(${v},${v},${v})`);
      });
      const v = Math.round(255 * (1 - s.夫婦));
      document.getElementById('穴3').setAttribute('fill', `rgb(${v},${v},${v})`);
      document.getElementById('幕上').setAttribute('fill-opacity', s.暗さ * s.幕);
      document.getElementById('幕下').setAttribute('fill-opacity', s.暗さ * s.幕 * s.右);
      // ③ 夫婦の囲いと札
      p.囲.style.borderWidth = `${4 + 4 * s.夫婦}px`;
      p.囲.style.boxShadow = s.夫婦 > 0 ? `0 0 ${20 + 14 * s.脈}px ${6 + 6 * s.脈}px rgba(215,0,58,${0.75 * s.夫婦})` : 'none';
      p.札.style.zIndex = 23;
      p.札.style.transform = `translate(-50%,-50%) scale(${1 + 0.35 * s.夫婦})`;
      p.札.style.boxShadow = s.夫婦 > 0 ? `0 0 ${12 + 10 * s.脈}px rgba(215,0,58,${s.夫婦})` : 'none';
      // ③ 親子の金線（親 → 横 → ヒルコ の順に流れる）
      p.金線.forEach((el, i) => {
        const x = s.親子[i];
        el.style.opacity = x > 0 ? 1 : 0;
        el.style.transformOrigin = i === 1 ? '100% 50%' : '50% 0';
        el.style.transform = i === 1 ? `scaleX(${x})` : `scaleY(${x})`;
        el.style.boxShadow = `0 0 ${10 + 8 * s.脈}px rgba(255,190,50,.9)`;
      });
    }, 状);
    await ページ.screenshot({ path: path.join(表.コマ, String(f + 1).padStart(5, '0') + '.png') });
  }
  await ブラウザ.close();
  console.log(`  ${総コマ}コマを書き出した`);
})();
