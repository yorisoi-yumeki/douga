// 豆知識の画面を撮る（豆知識の画面.py から呼ばれる）
//   node 豆知識の画面.js 設定.json <担当> <並列>     … 担当ぶんのコマを JPEG で書き出す
//   node 豆知識の画面.js 設定.json 静止              … 設定の「撮る」に並んだ秒だけ PNG で書き出す
// 右（x=1248〜）に本編の相関図をそのまま戻し、神から左の絵札へ矢印を伸ばす。
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const 設定 = JSON.parse(fs.readFileSync(process.argv[2], 'utf-8'));
const 静止 = process.argv[3] === '静止';

(async () => {
  fs.mkdirSync(設定.コマ, { recursive: true });
  const ブラウザ = await chromium.launch({
    args: ['--font-render-hinting=none', '--disable-lcd-text', '--force-color-profile=srgb'],
  });
  const ページ = await ブラウザ.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  ページ.on('pageerror', (e) => { console.error(e.stack); process.exitCode = 1; });
  await ページ.goto('file://' + 設定.場面[0].html);
  await ページ.addStyleTag({ content: 設定.書体 });
  await ページ.addScriptTag({ path: path.join(__dirname, '豆知識の絵.js') });
  await ページ.evaluate(async () => {
    await Promise.all([...document.fonts].map((f) => f.load()));
    await document.fonts.ready;
  });
  await ページ.evaluate(下ごしらえ, 設定);
  if (静止) {
    for (const [名, t] of 設定.撮る) {
      await ページ.evaluate((x) => window.描く(x), t);
      await ページ.screenshot({ path: path.join(設定.コマ, 名 + '.png') });
    }
  } else {
    const [担当, 並列] = process.argv.slice(3).map(Number);
    const 総 = Math.round(設定.全長 * 設定.FPS);
    for (let f = Math.floor((総 * 担当) / 並列); f < Math.floor((総 * (担当 + 1)) / 並列); f++) {
      await ページ.evaluate((x) => window.描く(x), f / 設定.FPS);
      await ページ.screenshot({ path: path.join(設定.コマ, String(f).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 93 });
    }
  }
  await ブラウザ.close();
})();

// ── ここから下はブラウザの中で動く ──
function 下ごしらえ(設定) {
  const 金 = '#FFC440', X0 = 1248;                    // X0 … 相関図の左端
  const 間 = (t, a, b) => Math.min(1, Math.max(0, (t - a) / (b - a)));
  const 滑 = (x) => x * x * (3 - 2 * x);
  const 混 = (a, b, x) => a + (b - a) * x;
  const 数 = (el, k) => parseFloat(el.style[k]);
  const 明 = "'豆Zen Old Mincho'", 角 = "'豆Zen Kaku Gothic New'";
  const 札の色 = { 作品紹介: '#8a3b1e', ファンの考察: '#4a4f9a', 定説: '#1f6b4f', 有力説: '#22628a', 諸説: '#75601c', 思想: '#6f3a7d', 伝承: '#7a4326', 伝承地: '#7a4326', ゆかりの社: '#2f6b4a' };
  const 系統 = { 天上: ['#38A1DB', '#001425', '#005E91'], 地上: ['#9C5424', '#FFFFFF', '#5E3217'], 自然: ['#3EB370', '#001907', '#006B31'] };
  const 絵 = window.絵をつくる(設定.日本地図);
  const B = document.body;
  B.innerHTML = '';
  B.style.cssText = 'margin:0;width:1920px;height:1080px;position:relative;overflow:hidden;background:#1d1a24';
  const 作る = (css, 親 = B) => { const d = document.createElement('div'); d.style.cssText = css; 親.appendChild(d); return d; };
  作る(`position:absolute;left:0;top:0;width:1920px;height:1080px;z-index:0;
    background:radial-gradient(ellipse at 45% 40%,#39324a 0%,#221e2c 60%,#16131d 100%)`);

  // ── 矢印の道筋：直角に折れる線で、ほかの枠をよけて神から絵札へ ──
  const 升 = 8, 列 = 90, 行 = 134;                     // x=1196〜1908、y=4〜1068
  const X = (c) => 1196 + c * 升, Y = (r) => 4 + r * 升;
  const 上にある = (a, b, p) => (Math.abs(a[0] - b[0]) < 1 ? Math.abs(p[0] - a[0]) < 6 && p[1] >= Math.min(a[1], b[1]) - 6 && p[1] <= Math.max(a[1], b[1]) + 6
    : Math.abs(p[1] - a[1]) < 6 && p[0] >= Math.min(a[0], b[0]) - 6 && p[0] <= Math.max(a[0], b[0]) + 6);
  const 道を探す = (元, 先y, 枠々, 既) => {
    const 費 = new Float32Array(列 * 行).fill(1);
    const 塗る = (l, t, r, b, v) => { for (let y = 0; y < 行; y++) for (let x = 0; x < 列; x++) if (X(x) > l && X(x) < r && Y(y) > t && Y(y) < b) 費[y * 列 + x] = Math.max(費[y * 列 + x], v); };
    for (let x = 0; X(x) <= 1268; x++) for (let y = 0; y < 行; y++) 費[y * 列 + x] = X(x) < 1210 ? 1e6 : 1 + (1268 - X(x)) * 0.004;   // 神に近い列から使い、絵札ぎわを後の矢印に残す
    塗る(1268, 0, 1880, 1080, 1.35);                    // 図の中より、図と絵札のあいだを通るほうを選ぶ
    塗る(1880, 0, 1930, 1080, 1e6);
    枠々.forEach((k) => 塗る(k.l - 15, k.t - (k === 元 ? 15 : 27), k.r + 15, k.b + 15, k === 元 ? 1e6 : 400));
    既.forEach((q) => { if (q.神 !== 元.神) for (let i = 1; i < q.点.length; i++) { const [a, b] = [q.点[i - 1], q.点[i]];
      塗る(Math.min(a[0], b[0]) - 17, Math.min(a[1], b[1]) - 17, Math.max(a[0], b[0]) + 17, Math.max(a[1], b[1]) + 17, 90); } });
    // 出発：神の枠のまわり。同じ神の前の矢印があれば、その途中からも枝分かれできる
    const 始 = [];
    for (let y = 0; y < 行; y++) for (let x = 0; x < 列; x++) {
      const px = X(x), py = Y(y), 横 = px > 元.l + 30 && px < 元.r - 30, 縦 = py > 元.t + 30 && py < 元.b - 30;
      const 左右 = 縦 && ((px <= 元.l - 15 && px > 元.l - 15 - 升) || (px >= 元.r + 15 && px < 元.r + 15 + 升));
      const 上下 = 横 && py >= 元.b + 15 && py < 元.b + 15 + 升;
      if ((左右 || 上下) && 費[y * 列 + x] < 1e5) 始.push([y * 列 + x, 左右 ? 0 : 1, 左右 ? Math.abs(py - (元.t + 元.b) / 2) / 升 * 0.3 : 2 + Math.abs(px - (元.l + 元.r) / 2) / 升 * 0.3]);
    }
    既.filter((q) => q.神 === 元.神).forEach((q) => { for (let i = 1; i < q.点.length; i++) { const [a, b] = [q.点[i - 1], q.点[i]];
      const n = Math.max(1, Math.round((Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1])) / 升));
      for (let j = 0; j <= n; j++) { const c = Math.round((混(a[0], b[0], j / n) - 1196) / 升), r = Math.round((混(a[1], b[1], j / n) - 4) / 升);
        if (c >= 3 && c < 列 && r >= 0 && r < 行) 始.push([r * 列 + c, 0, 0.5], [r * 列 + c, 1, 0.5]); } } });
    // 最短の道（折れるほど高くつく）
    const 終 = Math.round((先y - 4) / 升) * 列 + 2, 着 = new Float64Array(列 * 行 * 2).fill(1e12), 前 = new Int32Array(列 * 行 * 2).fill(-1);
    const 桶 = []; const 入 = (v, d) => { const k = Math.floor(d * 2); (桶[k] = 桶[k] || []).push([v, d]); };
    始.forEach(([v, 向, d]) => { if (d < 着[v * 2 + 向]) { 着[v * 2 + 向] = d; 入(v * 2 + 向, d); } });
    for (let k = 0; k < 桶.length && k < 4e5; k++) for (let i = 0; 桶[k] && i < 桶[k].length; i++) {
      const [s, d] = 桶[k][i]; if (d > 着[s]) continue;
      const v = s >> 1, 向 = s & 1, x = v % 列, y = (v / 列) | 0;
      if (s === 終 * 2) { k = 1e9; break; }
      [[x - 1, y, 0], [x + 1, y, 0], [x, y - 1, 1], [x, y + 1, 1]].forEach(([a, b, n]) => {
        if (a < 0 || b < 0 || a >= 列 || b >= 行) return;
        const w = b * 列 + a, e = d + 費[w] + (n !== 向 ? 16 : 0);
        if (費[w] < 1e5 && e < 着[w * 2 + n]) { 着[w * 2 + n] = e; 前[w * 2 + n] = s; 入(w * 2 + n, e); }
      });
    }
    const 点 = []; for (let s = 終 * 2; s >= 0; s = 前[s]) 点.unshift([X((s >> 1) % 列), Y(((s >> 1) / 列) | 0)]);
    const p = 点[0], 親 = 既.find((q) => q.神 === 元.神 && q.点.some((b, i) => i && 上にある(q.点[i - 1], b, p)));
    if (親) {                                          // 枝分かれなら、神から枝分かれの所までの道を頭に足す（必ず神から伸びる）
      const i = 親.点.findIndex((b, j) => j && 上にある(親.点[j - 1], b, p)); 点.unshift(...親.点.slice(0, i));
    } else if (p[1] > 元.b) 点.unshift([p[0], 元.b]);   // 枠のふちから出す
    else 点.unshift([p[0] < 元.l ? 元.l : 元.r, p[1]]);
    点.push([1204, 点[点.length - 1][1]]);
    const 角々 = 点.filter((q, i) => !i || i === 点.length - 1 || !((点[i - 1][0] === q[0] && q[0] === 点[i + 1][0]) || (点[i - 1][1] === q[1] && q[1] === 点[i + 1][1])));
    return { 点: 角々, 費: 着[終 * 2], 神: 元.神 };
  };
  const 順列 = (a) => (a.length < 2 ? [a] : a.flatMap((x, i) => 順列([...a.slice(0, i), ...a.slice(i + 1)]).map((p) => [x, ...p])));
  const 丸角 = (点, r) => 点.map((p, i) => {
    if (!i) return `M${p}`;
    if (i === 点.length - 1) return `L${p}`;
    const 寄 = (q) => { const L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, k = Math.min(r, L / 2) / L; return [p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k]; };
    return `L${寄(点[i - 1])}Q${p} ${寄(点[i + 1])}`;
  }).join('');

  // ── 場面ごとに、相関図・題・札・絵札・矢印を組み立てる ──
  const 組む = (場, 番) => {
    const 図 = 作る(`position:absolute;left:${X0}px;top:0;width:672px;height:1080px;overflow:hidden;background:#FAF6EF;z-index:${2 + 番};transform-origin:50% 0`);
    図.innerHTML = 場.中身;
    図.querySelectorAll('.強調').forEach((el) => el.remove());
    const 名々 = [...図.querySelectorAll('.縦名')], 枠々 = [];
    [...図.querySelectorAll('.ノード')].forEach((n) => {
      const k = { l: 数(n, 'left'), t: 数(n, 'top') }; k.r = k.l + 数(n, 'width'); k.b = k.t + 数(n, 'height');
      const 名 = 名々.find((e) => 数(e, 'left') >= k.l && 数(e, 'left') < k.r && 数(e, 'top') >= k.t && 数(e, 'top') < k.b);
      k.神 = 名 ? 名.textContent.replace(/\s/g, '') : ''; 枠々.push(k);
    });
    // 本編の図に無い神や物は、空いている所に小さな枠で足す
    (場.足す || []).forEach((s) => {
      const [名, 小, 系] = s.split('/'), w = 名.length * 36 + 44, h = 92, [塗, 文, 輪] = 系統[系];
      const 邪 = [...枠々, ...[...図.querySelectorAll('.関係札,.帯ラベル,.帯ラベル縦')].map((e) => { const r = e.getBoundingClientRect(), o = 図.getBoundingClientRect(); return { l: r.left - o.left, t: r.top - o.top, r: r.right - o.left, b: r.bottom - o.top }; })];
      let 良 = null;
      for (const 下端 of [910, 1040]) if (!良) for (let y = 40; y + h <= 下端; y += 6) for (let x = 60; x + w <= 636; x += 6) {
        if (邪.some((k) => x < k.r + 26 && x + w > k.l - 26 && y < k.b + 34 && y + h > k.t - 40)) continue;
        const 点 = -y + Math.abs(x + w / 2 - 345) * 0.3; if (!良 || 点 < 良[0]) 良 = [点, x, y];
      }
      if (!良) throw new Error('足す枠の場所がない：' + 名);
      const [, x, y] = 良;
      const d = 作る(`position:absolute;z-index:2;left:${x}px;top:${y}px;width:${w}px;height:${h}px;background:${塗};border:3px solid ${輪};border-radius:16px;color:${文};text-align:center`, 図);
      d.innerHTML = `<div style="font:700 36px/48px ${角};margin-top:4px">${名}</div><div style="font:700 22px/28px ${角}">${小}</div>`;
      枠々.push({ l: x, t: y, r: x + w, b: y + h, 神: 名 });
    });
    const 使う = 枠々.filter((k) => 場.使う神.includes(k.神));
    図.insertAdjacentHTML('beforeend', `<svg width="672" height="1080" style="position:absolute;left:0;top:0;z-index:20">
      <defs><mask id="幕${番}"><rect width="672" height="1080" fill="#fff"/>${使う.map((k) => `<rect class="穴" x="${k.l - 10}" y="${k.t - 20}" width="${k.r - k.l + 20}" height="${k.b - k.t + 30}" rx="24" fill="#fff"/>`).join('')}</mask></defs>
      <rect class="暗幕" width="672" height="1080" mask="url(#幕${番})" fill="#231815" fill-opacity="0"/></svg>`);
    const 穴 = [...図.querySelectorAll('.穴')];
    const 枠 = 使う.map((k) => 作る(`position:absolute;z-index:18;left:${k.l - 13}px;top:${k.t - 13}px;width:${k.r - k.l + 26}px;height:${k.b - k.t + 26}px;
      box-sizing:border-box;border:8px solid ${金};border-radius:28px;opacity:0`, 図));
    図.querySelectorAll('.重ねタグ').forEach((el) => (el.style.zIndex = 19));   // 名札は光る枠より手前
    // 親子などの線を金色に光らせる（指定のある場面だけ）
    const 線 = [...図.querySelectorAll('.線')];
    const 金線 = 場.光る線 ? 場.光る線.番.map((i) => {
      const e = 線[i], 横 = 数(e, 'width') > 数(e, 'height');
      const d = 作る(`position:absolute;z-index:22;left:${数(e, 'left') - 2}px;top:${数(e, 'top') - 2}px;width:${数(e, 'width') + 4}px;height:${数(e, 'height') + 4}px;
        background:${金};border-radius:3px;box-shadow:0 0 12px ${金};transform-origin:${横 ? '50% 50%' : '50% 0'}`, 図);
      return { d, 横, 段: i % 3 };
    }) : [];

    const 面 = 作る('position:absolute;left:0;top:0;width:1920px;height:1080px;z-index:40;pointer-events:none');
    const 題 = 作る(`position:absolute;z-index:5;left:44px;top:22px;font:700 40px/56px ${角};color:#fff;white-space:nowrap;transform-origin:0 0;
      border-left:10px solid ${金};padding-left:18px`, 面);
    題.textContent = 場.題;
    const 札 = 作る(`position:absolute;z-index:6;right:730px;top:28px;font:700 26px/44px ${角};color:#fff;border-radius:8px;padding:0 16px`, 面);

    // 絵から絵へつなぐ（新嘗祭 → 勤労感謝の日 など）ときは、矢印と言葉を置くすき間を空ける
    const つなぐ = 場.絵札.some((e) => e.から);
    const n = 場.絵札.length, 高 = (つなぐ ? [744, 338, 208] : [744, 365, 238])[n - 1], 隔 = (つなぐ ? [0, 406, 268] : [0, 379, 253])[n - 1];
    const 親番 = 場.絵札.map((e) => 場.絵札.findIndex((v) => v.名 === e.から)), 後親 = 親番.map((p, i) => p > i);
    const 絵札 = 場.絵札.map((e, i) => {
      const d = 作る(`position:absolute;overflow:hidden;border-radius:18px;box-sizing:border-box;border:5px solid ${金};z-index:${10 + i};background:#000`, 面);
      const c = document.createElement('canvas'); c.width = 1146; c.height = 744;
      c.style.cssText = 'position:absolute;left:-5px;top:-5px;width:1146px;height:744px';
      const 字 = document.createElement('div');
      字.style.cssText = `position:absolute;left:36px;color:#fff;white-space:nowrap;transform-origin:0 100%;text-shadow:0 0 14px #000,0 0 6px #000,0 3px 4px #000`;
      const 大 = Math.min(118, Math.floor(640 / e.名.length));
      字.innerHTML = `<div style="font:700 30px/36px ${角};letter-spacing:.2em">${e.読み}</div>
        <div style="font:900 ${大}px/${Math.round(大 * 1.08)}px ${明}">${e.名}</div><div style="font:700 34px/46px ${角};margin-top:6px">${e.説明}</div>`;
      d.append(c, 字);
      const 位 = 場.並び ? 場.並び.indexOf(e.名) : i, 段 = { t: 92 + 位 * 隔, h: 高 };
      // 前に出た絵からつながる絵は、元の絵とつなぎの矢印を隠さない大きさで出す
      const p = 親番[i], 親位 = p < 0 ? -1 : 場.並び ? 場.並び.indexOf(場.絵札[p].名) : p;
      const 大枠 = p < 0 || p > i ? { t: 92, h: 744 } : 位 > 親位 && !場.絵札.some((_, k) => k < i && (場.並び ? 場.並び.indexOf(場.絵札[k].名) : k) > 位) ? { t: 段.t, h: 836 - 段.t } : 段;
      return { d, g: c.getContext('2d'), 字, e, 段, 大: 大枠 };
    });

    // 矢印：順番をすべて試して、いちばん交わらない道筋を選ぶ
    const 元 = 場.絵札.map((e) => { const k = 枠々.find((v) => v.神 === e.神); return k; });
    const 画面枠 = 枠々.map((k) => ({ ...k, l: k.l + X0, r: k.r + X0 }));
    let 良 = null;
    順列(場.絵札.map((_, i) => i).filter((i) => !場.絵札[i].神なし && (親番[i] < 0 || 後親[i]))).forEach((順) => {
      const 出 = [], 既 = []; let 計 = 0;
      順.forEach((i) => { const q = 道を探す(画面枠[枠々.indexOf(元[i])], 絵札[i].段.t + 高 / 2, 画面枠, 既); 既.push(q); 出[i] = q; 計 += q.費 ** 2; });
      if (!良 || 計 < 良.計) 良 = { 計, 出 };
    });
    // 1枚の絵に、二柱の神からつなぐとき（ニニギとウガヤフキアエズの同じ名前 など）の2本目
    const 二本目 = 場.絵札.map((e, i) => {
      if (!e.ほかの神) return null;
      const k = 画面枠.find((v) => v.神 === e.ほかの神.神); if (!k) throw new Error('図にいない神：' + e.ほかの神.神);
      return 道を探す(k, 絵札[i].段.t + 高 * (k.t > 画面枠.find((v) => v.神 === e.神).t ? 0.72 : 0.28), 画面枠, 良.出.filter(Boolean));
    });
    面.insertAdjacentHTML('beforeend', `<svg width="1920" height="1080" style="position:absolute;left:0;top:0;z-index:30">
      ${[...場.絵札.map((_, i) => 良.出[i]), ...二本目].map((道) => { if (!道) return '<g class="矢"></g>'; const { 点 } = 道; const y = 点[点.length - 1][1], d = 丸角(点, 16); return `<g class="矢">
        <path d="${d}" fill="none" stroke="#231815" stroke-width="16" pathLength="1"/><path d="${d}" fill="none" stroke="${金}" stroke-width="9" pathLength="1"/>
        <path class="先" d="M1178,${y}l30,-20v40z" fill="${金}" stroke="#231815" stroke-width="4" stroke-linejoin="round"/></g>`; }).join('')}</svg>`);
    const 矢 = [...面.querySelectorAll('.矢')];
    // つなぎの矢印：元の絵のふちから次の絵のふちへ、まっすぐ伸びる
    const つなぎ = 絵札.map((c, i) => {
      if (親番[i] < 0) return null;
      const 親 = 絵札[親番[i]], 下へ = c.段.t > 親.段.t, 上端 = (下へ ? 親 : c).段.t + 高, 間隔 = 隔 - 高;
      const d = 作る(`position:absolute;z-index:15;left:300px;top:${上端 - 14}px;height:${間隔 + 28}px;white-space:nowrap`, 面), H = 間隔 + 28;
      d.innerHTML = `<svg width="60" height="${H}" style="position:absolute;left:0;top:0;overflow:visible;${下へ ? '' : 'transform:scaleY(-1)'}">
        <path d="M20,0V${H - 32}H4L30,${H}L56,${H - 32}H40V0Z" fill="${金}" stroke="#231815" stroke-width="5" stroke-linejoin="round"/></svg>
        <div style="position:absolute;left:72px;top:${H / 2 - 23}px;font:700 32px/46px ${角};color:#231815;background:${金};border-radius:23px;padding:0 22px">${c.e.つなぎ || ''}</div>`;
      return { d, 下へ, 出: 後親[i] ? null : c.e.出 };
    });

    // 時刻：最初の場面だけ相関図が中央に戻り、最初の絵が出る前に右へ寄る
    const 出 = 場.絵札.map((e) => e.出);
    const 収 = 出.map((_, k) => (k < n - 1 ? 出[k + 1] - 0.1 : Math.min(出[k] + 3.6, 場.終 - 1)));
    const 寄 = 場.中央から ? 場.寄る : -9;
    つなぎ.forEach((v, i) => { if (v && v.出 === null) v.出 = 収[親番[i]] + 0.45; });
    // 光らせる神：場面の神 → 絵札の神。語りに名前が出たら、その神
    const 光 = [{ t: 場.始 - 0.1, 神: 場.神 }];
    // 絵が出たあとは、矢印の出どころの神だけを光らせる（語りに出ただけの神が光ると、絵とのつながりを誤解させる）。
    // 親子の線で種明かしをする場面（光る線）だけは、語りに出た神も光らせる
    const 元の神 = 場.絵札.flatMap((e) => [e.神, ...(e.ほかの神 ? [e.ほかの神.神] : [])]), 呼び名 = (名) => [名, 名.replace(/^アメノ/, '')];
    場.語り.forEach((u) => {
      if (場.絵札.some((e) => e.出 > u.始 - 0.05 && e.出 < u.終)) return;
      if (n === 1 && 場.絵札[0].ほかの神 && u.終 > 場.絵札[0].ほかの神.出) return;   // 二柱からつないだ絵は、最後まで二柱とも光らせる
      const 後 = u.始 >= 出[0] && !場.光る線;
      const 出た = 使う.map((k) => k.神).filter((s) => 呼び名(s).some((n) => u.文.includes(n)) && (!後 || 元の神.includes(s)));
      if (出た.length) 光.push({ t: u.始, 神: 出た });
    });
    場.絵札.forEach((e) => e.神なし || 光.push({ t: e.出 - 0.05, 神: [e.神] }));
    場.絵札.forEach((e) => e.ほかの神 && 光.push({ t: e.ほかの神.出 - 0.05, 神: [e.神, e.ほかの神.神] }));
    光.sort((a, b) => a.t - b.t);
    return { 場, 図, 面, 題, 札, 絵札, 矢, つなぎ, 親番, 後親, 使う, 穴, 枠, 金線, 出, 収, 寄, 光, 幕: 図.querySelector('.暗幕'), n };
  };
  const 組 = 設定.場面.map(組む);
  const 絵を描く = (c, t, h, 縮) => {
    const { g, e } = c, 種 = 絵[e.絵], 残 = 744 - h, 芯 = 種.芯 || 372;
    const ず = Math.min(残, Math.max(0, 芯 - h / 2));
    c.d.firstChild.style.top = `${-5 - ず}px`;
    const 影 = () => { const a = g.createLinearGradient(0, 0, 660, 0); a.addColorStop(0, 'rgba(0,0,0,.72)'); a.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = a; g.fillRect(0, 0, 660, 744); };
    const 裾 = () => { const a = g.createLinearGradient(0, 470, 0, 744); a.addColorStop(0, 'rgba(0,0,0,0)'); a.addColorStop(0.7, 'rgba(0,0,0,.72)'); g.globalAlpha = 1 - 縮; g.fillStyle = a; g.fillRect(0, 470, 1146, 274); g.globalAlpha = 1; };
    g.save();
    if (種.全) { 種.全(g, t); 影(); } else {
      種.地(g, t); if (!種.影後) 影();
      const 倍 = 混(0.84, (h - 6) / 690, 縮);
      g.translate(混(770, 900, 縮), 混(292, ず + h / 2, 縮)); g.scale(倍, 倍); 種.物(g, t, e, 倍);
      if (種.影後) { g.restore(); g.save(); 影(); }
    }
    g.restore(); 裾();
  };

  window.描く = (t) => {
    const 脈 = 0.5 + 0.5 * Math.sin((2 * Math.PI * t) / 1.6);
    組.forEach((s, 番) => {
      const 次 = 組[番 + 1], 同 = 番 && 組[番 - 1].場.html === s.場.html && !s.場.足す && !組[番 - 1].場.足す;
      const 見 = (番 === 0 || t >= s.場.始 - 0.4) && (!次 || t < 次.場.始 + 0.05);
      s.図.style.display = s.面.style.display = 見 ? '' : 'none';
      if (!見) return;
      const 戻 = 番 === 0 ? 滑(間(t, 0.1, 0.9)) : 1, 寄 = 滑(間(t, s.寄, s.寄 + 0.95));
      s.図.style.transform = `translate(${混(-624, 0, 寄)}px,${60 * (1 - 戻)}px) scale(${混(0.88, 1, 寄)})`;
      s.図.style.opacity = 番 === 0 ? 戻 : 同 ? (t >= s.場.始 - 0.1 ? 1 : 0) : 間(t, s.場.始 - 0.4, s.場.始);
      s.図.style.boxShadow = `0 0 60px rgba(0,0,0,${0.7 * (1 - 寄)})`;
      s.面.style.opacity = 次 ? 1 - 間(t, 次.場.始 - 0.4, 次.場.始 - 0.1) : 1;

      // 題は中央に大きく出て、見出しの位置へ上がる
      const 題始 = 番 === 0 ? s.寄 + 0.35 : s.場.始, 上 = 滑(間(t, s.出[0] - 0.5, s.出[0]));
      const 幅 = s.題.offsetWidth, 小倍 = Math.min(1, 930 / 幅), 大倍 = Math.min(1.7, 1090 / 幅);
      s.題.style.opacity = 滑(間(t, 題始, 題始 + 0.35));
      s.題.style.transform = `translate(${混(1248 / 2 - 44 - (幅 * 大倍) / 2, 0, 上)}px,${混(390, 0, 上)}px) scale(${混(大倍, 小倍, 上)})`;
      const 今札 = s.場.札.filter(([c]) => c - 0.15 <= t).pop() || s.場.札[0];
      s.札.textContent = 今札[1]; s.札.style.background = 札の色[今札[1]]; s.札.style.opacity = 滑(間(t, 題始, 題始 + 0.35));

      // 神の光り方
      const 値 = (名) => { let v = 0; s.光.forEach((o) => { v = 混(v, o.神.includes(名) ? 1 : 0, 間(t, o.t, o.t + 0.25)); }); return v; };
      const 光 = s.使う.map((k) => 値(k.神));
      s.幕.setAttribute('fill-opacity', Math.max(0, ...光) * 0.62);
      s.使う.forEach((k, i) => {
        const a = 光[i], v = Math.round(255 * (1 - a));
        s.枠[i].style.opacity = a;
        s.枠[i].style.boxShadow = `0 0 ${30 + 16 * 脈}px ${8 + 6 * 脈}px rgba(255,190,50,${a})`;
        s.穴[i].setAttribute('fill', `rgb(${v},${v},${v})`);
      });
      s.金線.forEach(({ d, 横, 段 }) => { const c = s.場.光る線.出 + 段 * 0.3, x = 滑(間(t, c, c + 0.35)); d.style.transform = 横 ? `scaleX(${x})` : `scaleY(${x})`; d.style.opacity = x > 0 ? 1 : 0; });

      // 矢印と絵札（絵が1枚だけなら、大きいまま残す）
      s.絵札.forEach((c, k) => {
        const 伸 = 滑(間(t, s.出[k], s.出[k] + 0.45)), 現 = 間(t, s.出[k] + 0.38, s.出[k] + 0.75);
        const 縮 = c.大.h === c.段.h ? 1 : s.n > 1 ? 滑(間(t, s.収[k], s.収[k] + 0.4)) : 0, h = 混(c.大.h, c.段.h, 縮);
        const 線 = s.矢[k].querySelectorAll('path'), つ = s.つなぎ[k];
        if (つ) {
          const x = 滑(間(t, つ.出, つ.出 + 0.4));
          つ.d.style.opacity = x > 0 ? 1 : 0; つ.d.style.clipPath = つ.下へ ? `inset(-10px -900px ${(1 - x) * 100}% -10px)` : `inset(${(1 - x) * 100}% -900px -10px -10px)`;
        }
        if (線.length) {
        [線[0], 線[1]].forEach((p) => p.setAttribute('stroke-dasharray', `${伸} 2`));
        s.矢[k].style.display = 伸 > 0 ? '' : 'none';
        線[2].style.opacity = 伸 > 0.97 ? 1 : 0;
        if (s.後親[k] && !s.場.絵札[s.親番[k]].神なし) s.矢[k].style.opacity = 1 - 間(t, s.出[s.親番[k]] - 0.05, s.出[s.親番[k]] + 0.25);   // 元の絵が出たら、神からの矢印は元の絵へゆずる
        }
        if (c.e.ほかの神) {
          const x = 滑(間(t, c.e.ほかの神.出, c.e.ほかの神.出 + 0.45)), g = s.矢[s.n + k], 二 = g.querySelectorAll('path');
          [二[0], 二[1]].forEach((p) => p.setAttribute('stroke-dasharray', `${x} 2`)); 二[2].style.opacity = x > 0.97 ? 1 : 0; g.style.display = x > 0 ? '' : 'none';
        }
        c.d.style.display = 現 > 0 ? '' : 'none';
        if (現 <= 0) return;
        const 弾 = 1 + 2.7 * Math.pow(現 - 1, 3) + 1.7 * Math.pow(現 - 1, 2), y = 混(c.大.t, c.段.t, 縮);
        Object.assign(c.d.style, { left: '44px', top: y + 'px', width: '1146px', height: h + 'px', opacity: Math.min(1, 現 * 2), zIndex: 縮 < 1 ? 20 : 10,
          transformOrigin: `100% ${((c.段.t + c.段.h / 2 - y) / h) * 100}%`, transform: `scale(${混(0.3, 1, 弾)})`,
          boxShadow: `0 0 ${20 + 14 * 脈}px rgba(255,190,50,.5)` });
        const 小 = s.n === 2 ? 1 : s.つなぎ.some(Boolean) ? 0.82 : 0.92;
        c.字.style.bottom = `${混(26, 12, 縮)}px`; c.字.style.transform = `scale(${混(1.12, 小, 縮)})`;
        絵を描く(c, t, h, 縮);
      });
    });
  };
}
