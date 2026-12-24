// 豆知識の見本を撮る（動き見本_豆知識.py から呼ばれる）
//   node 動き見本_豆知識.js 時刻表.json <担当> <並列>    … 担当ぶんのコマを JPEG で書き出す
//   node 動き見本_豆知識.js 時刻表.json 静止 4.0,9.5     … その秒だけ PNG で書き出す
// 右（x=1248〜）に本編の相関図をそのまま戻し、神から左の絵札へ矢印を伸ばす。
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const 表 = JSON.parse(fs.readFileSync(process.argv[2], 'utf-8'));
const 静止 = process.argv[3] === '静止' ? process.argv[4].split(',').map(Number) : null;

(async () => {
  fs.mkdirSync(表.コマ, { recursive: true });
  const ブラウザ = await chromium.launch({
    args: ['--font-render-hinting=none', '--disable-lcd-text', '--force-color-profile=srgb'],
  });
  const ページ = await ブラウザ.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  await ページ.goto('file://' + 表.html);
  await ページ.addStyleTag({ content: 表.書体 });
  await ページ.evaluate(下ごしらえ, 表);
  await ページ.evaluate(async () => {
    await Promise.all([...document.fonts].map((f) => f.load()));
    await document.fonts.ready;
  });
  if (静止) {
    for (const t of 静止) {
      await ページ.evaluate((x) => window.描く(x), t);
      await ページ.screenshot({ path: path.join(表.コマ, '..', `静止_${t}.png`) });
    }
  } else {
    const [担当, 並列] = process.argv.slice(3).map(Number);
    const 総 = Math.round(表.全長 * 表.FPS);
    for (let f = Math.floor((総 * 担当) / 並列); f < Math.floor((総 * (担当 + 1)) / 並列); f++) {
      await ページ.evaluate((x) => window.描く(x), f / 表.FPS);
      await ページ.screenshot({ path: path.join(表.コマ, String(f).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 93 });
    }
  }
  await ブラウザ.close();
})();

// ── ここから下はブラウザの中で動く ──
function 下ごしらえ(表) {
  const 金 = '#FFC440';
  const X0 = 1248;                                  // 相関図の左端
  const 間 = (t, a, b) => Math.min(1, Math.max(0, (t - a) / (b - a)));
  const 滑 = (x) => x * x * (3 - 2 * x);
  const 混 = (a, b, x) => a + (b - a) * x;
  const 乱 = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };
  const 文 = Object.fromEntries(表.表.map((x) => [x.枚, x]));

  const B = document.body;
  const 図 = document.createElement('div');
  図.style.cssText = `position:absolute;left:${X0}px;top:0;width:672px;height:1080px;overflow:hidden;background:#FAF6EF;z-index:2`;
  [...B.children].forEach((el) => 図.appendChild(el));
  B.style.cssText = 'margin:0;width:1920px;height:1080px;position:relative;overflow:hidden;background:#1d1a24';
  図.querySelectorAll('.強調').forEach((el) => el.remove());

  // 左の地（墨色の空間）
  const 地 = document.createElement('div');
  地.style.cssText = `position:absolute;left:0;top:0;width:1920px;height:1080px;z-index:1;
    background:radial-gradient(ellipse at 45% 40%,#39324a 0%,#221e2c 60%,#16131d 100%)`;
  B.append(地, 図);

  // 神の枠（光る枠と、暗幕の穴）
  const 数 = (el, k) => parseFloat(el.style[k]);
  const ノード = [...図.querySelectorAll('.ノード')];   // 0イザナギ 1イザナミ 2アマテラス 3ツクヨミ 4スサノオ
  const 使う = [0, 2, 3, 4];
  const 枠 = {}, 穴 = {};
  const 穴文 = 使う.map((i) => { const n = ノード[i], m = 10;
    return `<rect data-i="${i}" x="${数(n, 'left') - m}" y="${数(n, 'top') - m - 10}" width="${数(n, 'width') + 2 * m}" height="${数(n, 'height') + 2 * m + 10}" rx="24" fill="#fff"/>`; }).join('');
  図.insertAdjacentHTML('beforeend', `<svg width="672" height="1080" style="position:absolute;left:0;top:0;z-index:20">
    <defs><mask id="幕"><rect width="672" height="1080" fill="#fff"/>${穴文}</mask></defs>
    <rect id="暗幕" width="672" height="1080" mask="url(#幕)" fill="#231815" fill-opacity="0"/></svg>`);
  使う.forEach((i) => {
    const n = ノード[i], d = document.createElement('div');
    d.style.cssText = `position:absolute;z-index:18;left:${数(n, 'left') - 13}px;top:${数(n, 'top') - 13}px;
      width:${数(n, 'width') + 26}px;height:${数(n, 'height') + 26}px;box-sizing:border-box;border:8px solid ${金};border-radius:28px;opacity:0`;
    図.appendChild(d); 枠[i] = d; 穴[i] = 図.querySelector(`rect[data-i="${i}"]`);
  });

  図.querySelectorAll('.重ねタグ').forEach((el) => (el.style.zIndex = 19));   // 名札は光る枠より手前

  // イザナギ → アマテラス・ツクヨミ の親子の線（金色）
  const 線 = [...図.querySelectorAll('.線')];
  const 金線 = [0, 1, 2, 3, 4, 5].map((i) => {
    const e = 線[i], d = document.createElement('div');
    d.style.cssText = `position:absolute;z-index:22;left:${数(e, 'left') - 2}px;top:${数(e, 'top') - 2}px;width:${数(e, 'width') + 4}px;
      height:${数(e, 'height') + 4}px;background:${金};border-radius:3px;box-shadow:0 0 12px ${金}`;
    図.appendChild(d); return d;
  });
  金線[1].style.transformOrigin = '100% 50%'; 金線[4].style.transformOrigin = '0 50%';
  [0, 2, 3, 5].forEach((i) => (金線[i].style.transformOrigin = '50% 0'));

  // 見出しと札
  const 明 = "'豆Zen Old Mincho'", 角 = "'豆Zen Kaku Gothic New'";
  const 題 = document.createElement('div');
  題.textContent = 表.題;
  題.style.cssText = `position:absolute;z-index:5;left:44px;top:22px;font:700 40px/56px ${角};color:#fff;white-space:nowrap;transform-origin:0 0;
    border-left:10px solid ${金};padding-left:18px`;
  const 札 = document.createElement('div');
  札.style.cssText = `position:absolute;z-index:6;right:730px;top:28px;font:700 26px/44px ${角};color:#fff;background:#8a3b1e;
    border-radius:8px;padding:0 16px`;
  B.append(題, 札);

  // 絵札（大きく出てから、決まった段に収まる）
  const 大 = { l: 44, t: 92, w: 1146, h: 744 };
  const 段 = [0, 1, 2].map((i) => ({ l: 44, t: 92 + i * 250, w: 1146, h: 238 }));
  const 絵札 = 表.絵札.map((e, i) => {
    const d = document.createElement('div');
    d.style.cssText = `position:absolute;overflow:hidden;border-radius:18px;box-sizing:border-box;border:5px solid ${金};z-index:${10 + i};background:#000`;
    const c = document.createElement('canvas'); c.width = 1146; c.height = 744;
    c.style.cssText = 'position:absolute;left:-5px;width:1146px;height:744px';
    const 字 = document.createElement('div');
    字.style.cssText = `position:absolute;left:40px;color:#fff;white-space:nowrap;transform-origin:0 100%;
      text-shadow:0 0 14px #000,0 0 6px #000,0 3px 4px #000`;
    字.innerHTML = `<div style="font:700 30px/36px ${角};letter-spacing:.25em">${e.読み}</div>
      <div style="font:900 118px/126px ${明}">${e.名}</div>
      <div style="font:700 34px/46px ${角};margin-top:6px">${e.説明}</div>`;
    d.append(c, 字); B.appendChild(d);
    return { d, c, g: c.getContext('2d'), 字, 種: e.絵 };
  });

  // 矢印：相関図の線と同じ「直角に折れる線」で、神から絵札へ。たがいに交わらない道筋にする
  const 道 = [
    [[1288, 690], [1262, 690], [1262, 211], [1204, 211]],
    [[X0 + 335, 896], [X0 + 335, 926], [1240, 926], [1240, 461], [1204, 461]],
    [[X0 + 545, 896], [X0 + 545, 958], [1218, 958], [1218, 711], [1204, 711]],
  ];
  const 丸角 = (点, r) => 点.map((p, i) => {
    if (!i) return `M${p}`;
    if (i === 点.length - 1) return `L${p}`;
    const [a, c] = [点[i - 1], 点[i + 1]];
    const 寄 = (q) => { const L = Math.hypot(q[0] - p[0], q[1] - p[1]), k = Math.min(r, L / 2) / L; return [p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k]; };
    return `L${寄(a)}Q${p} ${寄(c)}`;
  }).join('');
  B.insertAdjacentHTML('beforeend', `<svg width="1920" height="1080" style="position:absolute;left:0;top:0;z-index:30">
    ${道.map((q, i) => { const e = q[q.length - 1]; return `<g class="矢">
      <path d="${丸角(q, 16)}" fill="none" stroke="#231815" stroke-width="16" pathLength="1"/>
      <path d="${丸角(q, 16)}" fill="none" stroke="${金}" stroke-width="9" pathLength="1"/>
      <path class="先" d="M${e[0] - 26},${e[1]}l30,-20v40z" fill="${金}" stroke="#231815" stroke-width="4" stroke-linejoin="round"/></g>`; }).join('')}</svg>`);
  const 矢 = [...document.querySelectorAll('.矢')];

  // ── 絵（すべて自作の図形。作品の絵には似せない） ──
  const 炎の層 = (g, t, 種, 本数, 高, 色, ぶ, 縁) => {
    g.fillStyle = 色; g.strokeStyle = 縁 || 色; g.lineWidth = 7; g.filter = ぶ ? `blur(${ぶ}px)` : 'none';
    for (let j = 0; j < 本数; j++) {
      const i = (j * 7 + 2) % 本数;                              // 隣どうしの重なり方をばらす
      g.beginPath();
      const x = ((i + 0.5) / 本数) * 1246 - 50, w = (1246 / 本数) * (0.85 + 0.45 * 乱(種 + i));
      const 揺 = Math.sin(t * (2.2 + 2 * 乱(種 + i * 3)) + 9 * 乱(種 + i * 7));
      const h = 高 * (0.55 + 0.6 * 乱(種 + i * 5)) * (1 + 0.13 * 揺), s = 60 * 揺 + 150 * (乱(種 + i * 11) - 0.5);
      g.moveTo(x - w, 760);
      g.bezierCurveTo(x - w * 1.5 - s * 0.5, 760 - h * 0.5, x + s * 0.1, 760 - h * 0.6, x + s, 760 - h);
      g.bezierCurveTo(x + w * 0.5 + s * 0.2, 760 - h * 0.72, x + w * 1.6 - s * 0.6, 760 - h * 0.45, x + w, 760);
      if (縁) g.stroke();                                       // ふちの赤い光。塗りで内側を隠し、炎の外側だけに残す
      g.fill();
    }
    g.filter = 'none';
  };
  const 描き方 = {
    黒い炎(g, t) {
      const 空 = g.createLinearGradient(0, 0, 0, 744);
      空.addColorStop(0, '#2a0d12'); 空.addColorStop(0.55, '#8c1c13'); 空.addColorStop(1, '#f08a24');
      g.fillStyle = 空; g.fillRect(0, 0, 1146, 744);
      炎の層(g, t, 3, 9, 640, '#e2451b', 10);
      炎の層(g, t * 1.1, 21, 10, 560, '#ffb03a', 5);
      炎の層(g, t * 1.15, 43, 13, 610, '#120a10', 0, '#ff7a2a');
      炎の層(g, t * 1.3, 77, 17, 400, '#1c1020', 0, '#c2381c');
      炎の層(g, t * 1.4, 95, 20, 230, '#07050a', 0, '#6d1f2c');
      for (let i = 0; i < 46; i++) {
        const u = (乱(i) + t * (0.10 + 0.14 * 乱(i + 50))) % 1;
        g.globalAlpha = Math.sin(u * Math.PI); g.fillStyle = i % 3 ? '#ffc561' : '#140a10';
        g.beginPath(); g.arc(1146 * 乱(i + 100) + 26 * Math.sin(t * 2 + i), 744 * (1 - u), 2 + 5 * 乱(i + 9), 0, 7); g.fill();
      }
      g.globalAlpha = 1;
    },
    月(g, t) {
      const 空 = g.createLinearGradient(0, 0, 0, 744);
      空.addColorStop(0, '#0a1130'); 空.addColorStop(0.65, '#2c3f80'); 空.addColorStop(1, '#6e78b4');
      g.fillStyle = 空; g.fillRect(0, 0, 1146, 744);
      for (let i = 0; i < 90; i++) {
        g.globalAlpha = 0.35 + 0.6 * Math.abs(Math.sin(t * (0.6 + 乱(i)) + i)); g.fillStyle = '#fff';
        g.beginPath(); g.arc(1146 * 乱(i + 7), 520 * 乱(i + 31), 1 + 1.7 * 乱(i + 3), 0, 7); g.fill();
      }
      g.globalAlpha = 1;
      const x = 800, y = 330;
      for (let k = 0; k < 4; k++) {                 // 幻：月から輪が広がる
        const u = (k / 4 + t * 0.16) % 1;
        g.strokeStyle = `rgba(214,226,255,${0.5 * (1 - u)})`; g.lineWidth = 5;
        g.beginPath(); g.arc(x, y, 215 + 330 * u, 0, 7); g.stroke();
      }
      const 光 = g.createRadialGradient(x, y, 150, x, y, 420);
      光.addColorStop(0, 'rgba(255,246,205,.75)'); 光.addColorStop(1, 'rgba(255,246,205,0)');
      g.fillStyle = 光; g.fillRect(0, 0, 1146, 744);
      const 面 = g.createRadialGradient(x - 60, y - 70, 20, x, y, 215);
      面.addColorStop(0, '#fffdf0'); 面.addColorStop(1, '#f1dc9a');
      g.fillStyle = 面; g.beginPath(); g.arc(x, y, 205, 0, 7); g.fill();
      g.fillStyle = 'rgba(196,168,104,.28)';
      [[-70, -40, 46], [40, -80, 28], [70, 40, 54], [-30, 80, 32], [-110, 50, 20]].forEach(([a, b, r]) => { g.beginPath(); g.arc(x + a, y + b, r, 0, 7); g.fill(); });
      const 雲 = (cy, s, 色, v) => { g.fillStyle = 色; for (let i = 0; i < 9; i++) {
        const cx = ((乱(s + i) * 1700 + t * v) % 1700) - 280;
        [[0, 0, 190, 26], [70, -20, 100, 28], [-60, -14, 80, 22]].forEach(([a, b, rx, ry]) => { g.beginPath(); g.ellipse(cx + a, cy + b + 60 * (乱(s + i * 3) - 0.5), rx, ry, 0, 0, 7); g.fill(); }); } };
      雲(520, 5, 'rgba(160,174,224,.45)', 26); 雲(640, 60, 'rgba(26,34,78,.92)', 44); 雲(730, 90, '#0d1334', 60);
    },
    嵐と剣(g, t) {
      const 空 = g.createLinearGradient(0, 0, 0, 744);
      空.addColorStop(0, '#0d1d2c'); 空.addColorStop(1, '#2f6d7e');
      g.fillStyle = 空; g.fillRect(0, 0, 1146, 744);
      const x = 790, y = 350;
      g.lineCap = 'round';
      for (let i = 0; i < 46; i++) {                // 渦をまく風
        const r = 90 + i * 15, a = t * (1.5 - i * 0.018) + 6.3 * 乱(i), L = 0.7 + 1.5 * 乱(i + 20);
        g.strokeStyle = i % 3 === 0 ? 'rgba(232,248,250,.62)' : i % 3 === 1 ? 'rgba(118,184,196,.5)' : 'rgba(10,28,40,.55)';
        g.lineWidth = 5 + 17 * 乱(i + 40);
        g.beginPath(); g.ellipse(x, y, r * 1.25, r * 0.82, -0.25, a, a + L); g.stroke();
      }
      const 閃 = Math.pow(Math.max(0, Math.sin(t * 2.3)), 14);
      const 稲妻 = (s, x0) => { g.strokeStyle = `rgba(255,244,170,${0.25 + 0.75 * 閃})`; g.lineWidth = 7; g.lineJoin = 'miter'; g.beginPath(); g.moveTo(x0, -10);
        let a = x0; for (let k = 1; k < 8; k++) { a += 90 * (乱(s + k) - 0.5) + (k % 2 ? 34 : -26); g.lineTo(a, k * 78); } g.stroke(); };
      稲妻(11, 470); 稲妻(29, 1070);
      const 光 = g.createRadialGradient(x, y, 10, x, y, 330);
      光.addColorStop(0, `rgba(255,250,214,${0.62 + 0.2 * Math.sin(t * 4)})`); 光.addColorStop(1, 'rgba(255,250,214,0)');
      g.fillStyle = 光; g.fillRect(0, 0, 1146, 744);
      g.save(); g.translate(x, y + 6 * Math.sin(t * 2)); g.rotate(0.32); g.strokeStyle = '#14222c'; g.lineWidth = 6; g.lineJoin = 'round';
      const 形 = (p, 色) => { g.fillStyle = 色; g.beginPath(); p.forEach((q, i) => (i ? g.lineTo(...q) : g.moveTo(...q))); g.closePath(); g.stroke(); g.fill(); };
      形([[0, -330], [27, -280], [25, 130], [-25, 130], [-27, -280]], '#f4f8f7');   // 古代のまっすぐな剣
      形([[0, -330], [27, -280], [25, 130], [0, 130]], '#b5cdd0');
      形([[-74, 130], [74, 130], [60, 162], [-60, 162]], '#e0b13f');
      形([[-17, 162], [17, 162], [17, 272], [-17, 272]], '#7a3026');
      g.fillStyle = '#e0b13f'; g.beginPath(); g.arc(0, 292, 28, 0, 7); g.stroke(); g.fill();
      g.restore();
      g.strokeStyle = 'rgba(220,240,246,.4)'; g.lineWidth = 2.5; g.beginPath();
      for (let i = 0; i < 80; i++) { const u = (乱(i + 3) + t * 1.7) % 1, px = 1300 * 乱(i + 77) - u * 150; g.moveTo(px, 820 * u - 40); g.lineTo(px - 12, 820 * u + 14); }
      g.stroke();
    },
  };

  // ── 時刻の割り当て ──
  const 割 = (u, r) => u.始 + (u.終 - u.始) * r;
  const 呼ぶ = [0.26, 0.55, 0.78].map((r) => 割(文[156], r));          // 「アマテラス、ツクヨミ、スサノオ」
  const 出 = [割(文[158], 0.0), 割(文[158], 0.44), 割(文[158], 0.72)];  // 矢印が伸び始める時刻
  const 収 = [出[1] - 0.1, 出[2] - 0.1, 文[158].終 + 0.25];             // 大きい絵が段に収まる時刻

  window.描く = (t) => {
    const 脈 = 0.5 + 0.5 * Math.sin((2 * Math.PI * t) / 1.6);
    // 相関図は中央に戻ってきて（思い出してもらう）、作品の話に入るところで本編と同じ右へ寄る
    const 寄 = 滑(間(t, 文[157].始 - 0.35, 文[157].始 + 0.6)), 戻 = 滑(間(t, 0.1, 0.9));
    図.style.transform = `translate(${混(-624, 0, 寄)}px,${60 * (1 - 戻)}px) scale(${混(0.88, 1, 寄)})`;
    図.style.transformOrigin = '50% 0';
    図.style.opacity = 戻;
    図.style.boxShadow = `0 0 60px rgba(0,0,0,${0.7 * (1 - 寄)})`;
    題.style.opacity = 滑(間(t, 文[157].始, 文[157].始 + 0.4));
    const 上 = 滑(間(t, 出[0] - 0.5, 出[0]));                             // 題は中央に大きく出て、見出しの位置へ上がる
    題.style.transform = `translate(${混(1248 / 2 - 44 - 題.offsetWidth * 0.85, 0, 上)}px,${混(390, 0, 上)}px) scale(${混(1.7, 1, 上)})`;
    札.textContent = t < 文[161].始 - 0.15 ? 表.札[0] : 表.札[1];
    札.style.background = t < 文[161].始 - 0.15 ? '#8a3b1e' : '#4a4f9a';
    札.style.opacity = 滑(間(t, 文[157].始, 文[157].始 + 0.4));

    // 神の光り方
    const 光 = { 0: 0, 2: 0, 3: 0, 4: 0 };
    [2, 3, 4].forEach((n, k) => {
      const 次 = k < 2 ? 呼ぶ[k + 1] : 文[157].始;
      const 名 = 間(t, 呼ぶ[k] - 0.1, 呼ぶ[k] + 0.15) * (1 - 間(t, 次 - 0.1, 次 + 0.1));
      const 三柱 = 間(t, 文[157].始 - 0.1, 文[157].始 + 0.2) * (1 - 間(t, 出[0] - 0.15, 出[0]));
      const 術 = 間(t, 出[k] - 0.1, 出[k] + 0.1) * (1 - 間(t, (出[k + 1] || 文[159].始 - 0.1) - 0.1, 出[k + 1] || 文[159].始 - 0.1));
      const 目 = 間(t, 文[159].始 - 0.1, 文[159].始 + 0.2) * (n === 4 ? 1 - 間(t, 文[160].始 - 0.2, 文[160].始) : 1);
      const 結 = n === 4 ? 間(t, 文[161].始, 文[161].始 + 0.3) : 0;
      光[n] = Math.max(名, 三柱, 術, 目, 結);
    });
    光[0] = 間(t, 文[160].始 - 0.1, 文[160].始 + 0.2);
    const 幕 = Math.max(...Object.values(光)) * 0.68;
    document.getElementById('暗幕').setAttribute('fill-opacity', 幕);
    使う.forEach((i) => {
      const a = 光[i], v = Math.round(255 * (1 - a));
      枠[i].style.opacity = a;
      枠[i].style.boxShadow = `0 0 ${30 + 16 * 脈}px ${8 + 6 * 脈}px rgba(255,190,50,${a})`;
      穴[i].setAttribute('fill', `rgb(${v},${v},${v})`);
    });
    const 流 = 割(文[160], 0.3);
    金線.forEach((d, i) => {
      const k = i % 3, x = 滑(間(t, 流 + k * 0.3, 流 + k * 0.3 + 0.35));
      d.style.transform = k === 1 ? `scaleX(${x})` : `scaleY(${x})`; d.style.opacity = x > 0 ? 1 : 0;
    });

    // 矢印と絵札
    絵札.forEach((e, k) => {
      const 伸 = 滑(間(t, 出[k], 出[k] + 0.45)), 現 = 間(t, 出[k] + 0.38, 出[k] + 0.75);
      const 縮 = 滑(間(t, 収[k], 収[k] + 0.4)), r = 段[k];
      const 強 = t < 収[k] + 0.4 ? 1 : (t >= 文[159].始 ? 1 : 0.55);
      const [外, 内] = 矢[k].querySelectorAll('path');
      [外, 内].forEach((p) => { p.setAttribute('stroke-dasharray', `${伸} 2`); });
      矢[k].style.display = 伸 > 0 ? '' : 'none';
      矢[k].style.opacity = 強;
      矢[k].querySelector('.先').style.opacity = 伸 > 0.97 ? 1 : 0;
      e.d.style.display = 現 > 0 ? '' : 'none';
      if (現 <= 0) return;
      const b = { l: 混(大.l, r.l, 縮), t: 混(大.t, r.t, 縮), w: 大.w, h: 混(大.h, r.h, 縮) };
      const 弾 = 1 + 2.7 * Math.pow(現 - 1, 3) + 1.7 * Math.pow(現 - 1, 2);
      Object.assign(e.d.style, { left: b.l + 'px', top: b.t + 'px', width: b.w + 'px', height: b.h + 'px', opacity: Math.min(1, 現 * 2),
        zIndex: 縮 < 1 ? 20 : 10, transformOrigin: `100% ${((道[k][道[k].length - 1][1] - b.t) / b.h) * 100}%`, transform: `scale(${混(0.3, 1, 弾)})`,
        boxShadow: `0 0 ${20 + 14 * 脈}px rgba(255,190,50,${0.5 * 強})` });
      e.c.style.top = `${-5 - 混(0, 種ずれ[e.種], 縮)}px`;
      e.字.style.bottom = `${混(34, 16, 縮)}px`;
      e.字.style.transform = `scale(${混(1.12, 0.92, 縮)})`;
      描き方[e.種](e.g, t);
      const 影 = e.g.createLinearGradient(0, 0, 640, 0);           // 文字の下を少し暗くする
      影.addColorStop(0, 'rgba(0,0,0,.62)'); 影.addColorStop(1, 'rgba(0,0,0,0)');
      e.g.fillStyle = 影; e.g.fillRect(0, 0, 640, 744);
    });
  };
  const 種ずれ = { 黒い炎: 330, 月: 215, 嵐と剣: 235 };
}
