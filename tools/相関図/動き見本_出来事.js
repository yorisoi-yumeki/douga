// 出来事の動き見本を1コマずつ撮る（動き見本_出来事.py から呼ばれる）
// 重ね.html には、場面の「前」(#前) と「後」(#後) の相関図が重なって入っている。
// 最初は前だけを見せ、出来事の時刻 起 から種類ごとの動きで後へ移る。
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const 指 = JSON.parse(fs.readFileSync(process.argv[2], 'utf-8'));
const 起 = 指.起;
const 間 = (t, a, b) => Math.min(1, Math.max(0, (t - a) / (b - a)));
const 滑 = (x) => x * x * (3 - 2 * x);

(async () => {
  fs.mkdirSync(指.コマ, { recursive: true });
  const ブラウザ = await chromium.launch({
    args: ['--font-render-hinting=none', '--disable-lcd-text', '--force-color-profile=srgb'],
  });
  const ページ = await ブラウザ.newPage({ viewport: { width: 672, height: 1080 }, deviceScaleFactor: 1 });
  await ページ.goto('file://' + 指.html);
  await ページ.evaluate(async () => {
    await Promise.all([...document.fonts].map((f) => f.load()));
    await document.fonts.ready;
  });

  // ── 下ごしらえ（ページの中で動く関数を用意する）──
  await ページ.evaluate((指) => {
    const W = 672, H = 1080, 張 = 14, 金 = '#FFC440';
    document.querySelectorAll('.強調').forEach((el) => (el.style.display = 'none'));
    const 箱 = (el) => { const r = el.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; };
    const 部品 = (根) => [...根.querySelectorAll(':scope > *')];

    // 神の名前から、その神の枠に属する部品（枠・名前・漢字・札・顔）を集める
    function 組(根, 名) {
      const 名el = [...根.querySelectorAll('.縦名,.神名')].find((e) => e.textContent.trim() === 名);
      if (!名el) return null;
      const n = 名el.getBoundingClientRect();
      const 枠 = [...根.querySelectorAll('.ノード')].find((e) => {
        const r = e.getBoundingClientRect();
        return n.left >= r.left - 1 && n.right <= r.right + 1 && n.top >= r.top - 1 && n.bottom <= r.bottom + 1;
      });
      const r = 箱(枠);
      const 中 = 部品(根).filter((e) => {
        if (e.matches('.線,.点線,.点線縦,.帯,.帯罫,.帯ラベル,.帯ラベル縦,.関係囲い,.関係札,.夫婦囲い,.強調')) return false;
        const b = e.getBoundingClientRect(), cx = (b.left + b.right) / 2, cy = (b.top + b.bottom) / 2;
        return cx > r.x - 2 && cx < r.x + r.w + 2 && cy > r.y - 24 && cy < r.y + r.h + 2;
      });
      const 線 = 部品(根).filter((e) => {
        if (!e.matches('.線,.点線,.点線縦')) return false;
        const b = e.getBoundingClientRect();
        return b.right >= r.x - 4 && b.left <= r.x + r.w + 4 && (Math.abs(b.bottom - r.y) < 6 || Math.abs(b.top - (r.y + r.h)) < 6);
      });
      const 札 = 中.filter((e) => e.matches('.重ねタグ,.重ねタグ縦,.タグ'));
      return { 枠: r, 中, 線, 札, 名: 中.filter((e) => e.matches('.縦名,.神名')) };
    }
    const 前 = document.getElementById('前'), 後 = document.getElementById('後');
    部品(後).forEach((e) => (e.style.opacity = 0));

    // 光る枠（神ごと・前と後で別々に）と、暗幕
    const 光枠 = (r) => {
      const d = document.createElement('div');
      d.style.cssText = `position:absolute;z-index:21;left:${r.x - 張}px;top:${r.y - 張}px;width:${r.w + 2 * 張}px;
        height:${r.h + 2 * 張}px;border:8px solid ${金};border-radius:30px;opacity:0;pointer-events:none`;
      document.body.appendChild(d); return d;
    };
    const 神 = {};
    for (const 名 of 指.神) {
      const a = 組(前, 名), b = 組(後, 指.後の名 || 名) || a;
      神[名] = { 前: a, 後: b, 光前: 光枠(a.枠), 光後: 光枠(b.枠) };
    }
    const 全 = [...部品(前), ...部品(後)].map((e) => e.getBoundingClientRect()).filter((b) => b.width > 0);
    const 余 = 14, 外 = 20;
    const L = Math.max(外, Math.min(...全.map((b) => b.left)) - 余), T = Math.max(外, Math.min(...全.map((b) => b.top)) - 余);
    const R = Math.min(W - 外, Math.max(...全.map((b) => b.right)) + 余), B = Math.min(H - 外, Math.max(...全.map((b) => b.bottom)) + 余);
    const 穴 = Object.values(神).flatMap((g, i) => [g.光前, g.光後]).map((d, i) =>
      `<rect id="穴${i}" x="${parseFloat(d.style.left)}" y="${parseFloat(d.style.top)}" width="${parseFloat(d.style.width)}"
        height="${parseFloat(d.style.height)}" rx="30" fill="#000"/>`).join('');
    document.body.insertAdjacentHTML('beforeend',
      `<svg width="${W}" height="${H}" style="position:absolute;left:0;top:0;z-index:20;pointer-events:none">
        <defs><mask id="幕"><rect width="${W}" height="${H}" fill="#fff"/>${穴}</mask></defs>
        <rect id="暗幕" x="${L}" y="${T}" width="${R - L}" height="${B - T}" rx="22" fill="#231815" fill-opacity="0" mask="url(#幕)"/>
      </svg>`);

    // 争う：2柱の枠の下を結ぶ赤い弧と「対立」の札
    if (指.種類 === '争う') {
      const [a, b] = 指.神.map((n) => 神[n].前.枠);
      const x1 = a.x + a.w / 2, x2 = b.x + b.w / 2, y = Math.max(a.y + a.h, b.y + b.h) + 22;
      const 深 = 150;
      document.body.insertAdjacentHTML('beforeend',
        `<svg width="${W}" height="${H}" style="position:absolute;left:0;top:0;z-index:22;pointer-events:none">
          <path id="弧" d="M${x1},${y} Q${(x1 + x2) / 2},${y + 2 * 深} ${x2},${y}" fill="none" stroke="#D7003A"
            stroke-width="6" stroke-linecap="round"/>
        </svg>
        <div id="対立" style="position:absolute;z-index:23;left:${(x1 + x2) / 2}px;top:${y + 深}px;
          transform:translate(-50%,-50%) scale(0);background:#D7003A;color:#fff;font-size:28px;font-weight:700;
          padding:8px 18px;border-radius:8px;line-height:1;white-space:nowrap">対立</div>`);
      const 弧 = document.getElementById('弧');
      const 長 = 弧.getTotalLength();
      弧.style.strokeDasharray = 長; 弧.style.strokeDashoffset = 長;
      window.弧の長さ = 長;
    }
    // 死ぬ：枠の上に赤いバツ印（白い縁つき）を、1本ずつ素早く描く
    if (指.種類 === '死ぬ') {
      const r = 神[指.神[0]].前.枠, m = 34;
      const 線 = [[r.x + m, r.y + m, r.x + r.w - m, r.y + r.h - m], [r.x + r.w - m, r.y + m, r.x + m, r.y + r.h - m]];
      const path = (id, [x1, y1, x2, y2], 幅, 色) =>
        `<path id="${id}" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1" d="M${x1},${y1} L${x2},${y2}"
          stroke="${色}" stroke-width="${幅}" stroke-linecap="round" fill="none"/>`;
      document.body.insertAdjacentHTML('beforeend',
        `<svg id="バツ" width="${W}" height="${H}" style="position:absolute;left:0;top:0;z-index:24;pointer-events:none;opacity:0">
          ${path('白1', 線[0], 34, '#FFFFFF')}${path('白2', 線[1], 34, '#FFFFFF')}
          ${path('赤1', 線[0], 20, '#D7003A')}${path('赤2', 線[1], 20, '#D7003A')}
        </svg>`);
    }

    // 名前が変わる：画面全体を朱色の幕が包み、その色が少し残る（神の名が与えられた合図）
    if (指.種類 === '名前が変わる') {
      const 幕 = document.createElement('div');
      幕.id = '朱幕';
      幕.style.cssText = `position:absolute;left:0;top:0;width:${W}px;height:${H}px;z-index:25;
        background:#D7003A;opacity:0;pointer-events:none`;
      document.body.appendChild(幕);
    }

    window.場 = { 神, 前, 後, 部品, 光前後: Object.values(神).flatMap((g) => [g.光前, g.光後]) };
  }, 指);

  const 総コマ = Math.round(指.全長 * 指.FPS);
  for (let f = 0; f < 総コマ; f++) {
    const t = f / 指.FPS;
    await ページ.evaluate(({ t, 起, 指 }) => {
      const 間 = (t, a, b) => Math.min(1, Math.max(0, (t - a) / (b - a)));
      const 滑 = (x) => x * x * (3 - 2 * x);
      const 場 = window.場, 種 = 指.種類;
      const 脈 = 0.5 + 0.5 * Math.sin((2 * Math.PI * t) / 1.6);
      const 光 = (d, a, 弾 = 0) => {
        d.style.opacity = a;
        d.style.boxShadow = `0 0 ${34 + 16 * 脈 + 40 * 弾}px ${10 + 6 * 脈 + 20 * 弾}px rgba(255,190,50,${a}),` +
          `inset 0 0 ${14 + 8 * 脈}px rgba(255,220,120,${0.8 * a})`;
      };
      const 動かす = (els, css) => els.forEach((e) => Object.assign(e.style, css));
      let 幕 = 1;
      const 光値 = {};   // 光枠ごとの明るさ

      // 出来事の前：前の光（今話している神）
      for (const [名, g] of Object.entries(場.神)) {
        光値[名] = { 前: 指.前の光.includes(名) ? 1 : 0, 後: 0, 弾: 0 };
      }

      if (種 === '死ぬ') {
        const g = 場.神[指.神[0]];
        const 十 = (id, a, b) => document.getElementById(id).style.strokeDashoffset = 1 - 滑(間(t, a, b));
        // ① 枠の上にバツ印が、左上→右下、右上→左下の順に素早く描かれる
        const バツ = document.getElementById('バツ');
        バツ.style.opacity = t >= 起 ? 1 : 0;
        for (const id of ['白1', '赤1']) 十(id, 起, 起 + 0.3);
        for (const id of ['白2', '赤2']) 十(id, 起 + 0.3, 起 + 0.6);
        // ② バツが入った瞬間、カードが小さく揺れる
        const 揺 = t > 起 && t < 起 + 0.6 ? 7 * Math.sin(55 * (t - 起)) * (1 - (t - 起) / 0.6) : 0;
        g.前.中.forEach((e) => (e.style.transform = `translateX(${揺}px)`));
        g.光前.style.transform = `translateX(${揺}px)`;
        // ③ バツのあと、光がぱっと消え、色が抜けて輪郭だけになる
        光値[指.神[0]].前 = 1 - 滑(間(t, 起 + 0.6, 起 + 1.1));
        幕 = 1 - 滑(間(t, 起 + 0.6, 起 + 1.2));
        const p抜 = 間(t, 起 + 1.0, 起 + 2.4), p札 = 間(t, 起 + 2.0, 起 + 3.2);
        g.前.中.forEach((e) => {
          e.style.opacity = 1 - 滑(p抜);
          e.style.filter = `grayscale(${滑(p抜)})`;
        });
        g.後.中.forEach((e) => {
          const 札 = g.後.札.includes(e);
          e.style.opacity = 札 ? 滑(p札) : 滑(p抜);
          e.style.filter = 札 ? `blur(${6 * (1 - 滑(p札))}px)` : 'none';
        });
        動かす(g.前.線, { opacity: 1 - 0.55 * 滑(間(t, 起 + 1.2, 起 + 2.6)) });
        // バツは最後まで残す（死んだ、の印）
      }

      if (種 === '流される') {
        const g = 場.神[指.神[0]];
        const p = 滑(間(t, 起, 起 + 4.0)), 揺 = t > 起 ? Math.sin(2 * Math.PI * (t - 起) / 1.3) : 0;
        光値[指.神[0]].前 = 1 - 滑(間(t, 起, 起 + 0.5));
        幕 = 1 - 滑(間(t, 起, 起 + 0.6));
        const 動 = `translate(${28 * p + 6 * 揺 * p}px, ${130 * p + 5 * 揺}px) rotate(${3 * 揺 * Math.min(1, p * 3)}deg)`;
        g.前.中.forEach((e) => {
          const r = g.前.枠;
          e.style.transformOrigin = `${r.x + r.w / 2 - parseFloat(e.style.left)}px ${r.y + r.h / 2 - parseFloat(e.style.top)}px`;
          e.style.transform = 動;
          e.style.opacity = 1 - 0.6 * p;
        });
        動かす(g.前.線, { opacity: 1 - 0.75 * p });
      }

      if (種 === '争う') {
        const [a, b] = 指.神;
        const p線 = 滑(間(t, 起, 起 + 0.7)), p札 = 間(t, 起 + 0.5, 起 + 0.9);
        if (t >= 起) { 光値[a].前 = 1; 光値[b].前 = 滑(間(t, 起, 起 + 0.3)); 光値[b].弾 = Math.exp(-(t - 起) / 0.3); 光値[a].弾 = 光値[b].弾; }
        const 弧 = document.getElementById('弧');
        弧.style.strokeDashoffset = window.弧の長さ * (1 - p線);
        弧.setAttribute('stroke-width', 6 + 4 * 脈 * p線);
        弧.style.filter = `drop-shadow(0 0 ${6 + 8 * 脈}px rgba(215,0,58,.9))`;
        const 弾 = p札 <= 0 ? 0 : (() => { const c = 1.7, x = p札; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); })();
        const 対 = document.getElementById('対立');
        対.style.transform = `translate(-50%,-50%) scale(${弾 * (1 + 0.06 * 脈 * p札)})`;
        対.style.boxShadow = `0 0 ${10 + 10 * 脈}px rgba(215,0,58,${p札})`;
        // 出来事の瞬間に2柱が小刻みに震える
        const 震 = t > 起 && t < 起 + 0.7 ? 4 * Math.sin(60 * (t - 起)) * (1 - (t - 起) / 0.7) : 0;
        for (const n of [a, b]) {
          const g = 場.神[n];
          動かす(g.前.中, { transform: `translateX(${n === a ? 震 : -震}px)` });
          g.光前.style.transform = `translateX(${n === a ? 震 : -震}px)`;
        }
      }

      if (種 === '降りる') {
        const 名 = 指.神[0], g = 場.神[名];
        const p移 = 滑(間(t, 起 + 0.2, 起 + 1.8)), p前消 = 滑(間(t, 起, 起 + 0.6)), p後出 = 滑(間(t, 起 + 0.9, 起 + 1.6));
        const p入替 = 滑(間(t, 起 + 1.5, 起 + 2.0));
        光値[名].前 = 1 - 滑(間(t, 起, 起 + 0.3));
        光値[名].後 = 滑(間(t, 起 + 1.9, 起 + 2.3));
        光値[名].弾 = t > 起 + 1.9 ? Math.exp(-(t - 起 - 1.9) / 0.3) : 0;
        幕 = Math.max(1 - 滑(間(t, 起, 起 + 0.4)), 滑(間(t, 起 + 1.9, 起 + 2.3)));
        場.部品(場.前).forEach((e) => { if (!g.前.中.includes(e)) e.style.opacity = 1 - p前消; });
        場.部品(場.後).forEach((e) => { if (!g.後.中.includes(e)) e.style.opacity = p後出; });
        const a = g.前.枠, b = g.後.枠;
        const dx = b.x - a.x, dy = b.y - a.y;
        g.前.中.forEach((e) => {
          e.style.transform = `translate(${dx * p移}px, ${dy * p移}px)`;
          e.style.opacity = p入替 < 1 ? 1 : 0;
          e.style.filter = p移 > 0 && p移 < 1 ? `drop-shadow(0 0 ${18 * Math.sin(Math.PI * p移)}px rgba(255,190,50,.95))` : 'none';
        });
        g.後.中.forEach((e) => (e.style.opacity = p入替));
      }

      if (種 === '名前が変わる') {
        const 名 = 指.神[0], g = 場.神[名];
        // ① 変わる前のカード（オオナムヂ）が光って出ている
        // ② 「大国主神となれ」の後、新しいカード（オオクニヌシ）が上から重なるように降りてくる。
        //    少し大きく出て、すっと収まる。下のカードは暗くなって後ろに退く
        const 降 = 滑(間(t, 起 + 0.4, 起 + 1.1));
        const 収 = 1 - 0.1 * (1 - 滑(間(t, 起 + 1.1, 起 + 1.6)));
        const 大 = (1 - 降) * 0.12;
        const 弾 = t > 起 + 0.4 ? Math.exp(-(t - 起 - 0.4) / 0.4) : 0;
        光値[名].前 = t < 起 + 0.4 ? 1 : 1 - 降 * 0.8;
        光値[名].後 = 降; 光値[名].弾 = 弾;
        g.前.中.forEach((e) => {
          e.style.opacity = 1 - 0.65 * 降;
          e.style.filter = `brightness(${1 - 0.4 * 降})`;
          e.style.transform = `scale(${1 - 0.02 * 降})`;
        });
        g.後.中.forEach((e) => {
          const 札 = g.後.札.includes(e);
          e.style.opacity = 降;
          e.style.filter = 'none';
          e.style.transformOrigin = '50% 50%';
          e.style.transform = `translateY(${-70 * (1 - 降)}px) scale(${(1 + 大) * 収})`;
          if (札) e.style.boxShadow = `0 0 ${8 + 30 * 弾}px rgba(255,200,60,${Math.min(1, 0.4 + 弾)})`;
        });
        document.getElementById('朱幕').style.opacity = 0.4 * 滑(間(t, 起 + 0.3, 起 + 0.9)) * (1 - 0.45 * 滑(間(t, 起 + 1.1, 起 + 1.9)));
      }

      // 光枠と暗幕を反映
      let i = 0;
      for (const [名, g] of Object.entries(場.神)) {
        const v = 光値[名];
        光(g.光前, v.前, v.弾); 光(g.光後, v.後, v.弾);
        for (const a of [v.前, v.後]) {
          // 穴は黒を不透明度aで重ねる（重なった穴は打ち消し合わず、明るい方が勝つ）
          document.getElementById('穴' + i++).setAttribute('fill-opacity', a);
        }
      }
      document.getElementById('暗幕').setAttribute('fill-opacity', 0.68 * 幕);
    }, { t, 起, 指 });
    await ページ.screenshot({ path: path.join(指.コマ, String(f + 1).padStart(5, '0') + '.png') });
  }
  await ブラウザ.close();
  console.log(`  ${指.種類}：${総コマ}コマを書き出した`);
})();
