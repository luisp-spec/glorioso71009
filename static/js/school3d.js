/* Visualización 3D REFERENCIAL de la I.E.P. Glorioso 71009 (v2).
 * Modelado procedural (sin modelos externos) a partir de dos fotografías de referencia.
 * Las medidas son aproximaciones: NO es un plano técnico ni una réplica certificada.
 * Los ambientes interiores (aula, dirección, biblioteca, sala de profesores) son CONCEPTUALES. */
(function (global) {
  'use strict';

  /* ======================= utilidades ======================= */
  function rand(seed) { let s = seed % 2147483647; if (s <= 0) s += 2147483646; return function () { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; }; }

  function tex(T, mk, w, h, draw, o) {
    o = o || {};
    const c = mk(w, h); c.width = w; c.height = h;
    draw(c.getContext('2d'), w, h);
    const t = new T.CanvasTexture(c);
    if (o.srgb !== false) t.encoding = T.sRGBEncoding;
    t.anisotropy = o.aniso || 4;
    if (o.repeat) t.wrapS = t.wrapT = T.RepeatWrapping;
    return t;
  }

  function speckle(g, w, h, n, r, a) {
    for (let i = 0; i < n; i++) {
      const v = r() > 0.5 ? 255 : 0;
      g.fillStyle = 'rgba(' + v + ',' + v + ',' + v + ',' + (a * r()) + ')';
      g.fillRect(r() * w, r() * h, 1 + r() * 3, 1 + r() * 3);
    }
  }

  function mergeGeos(T, geos) {
    let n = 0;
    const list = geos.map(function (g) { return g.index ? g.toNonIndexed() : g; });
    list.forEach(function (g) { n += g.attributes.position.count; });
    const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), uv = new Float32Array(n * 2);
    let o3 = 0, o2 = 0;
    list.forEach(function (g) {
      pos.set(g.attributes.position.array, o3); nor.set(g.attributes.normal.array, o3);
      if (g.attributes.uv) uv.set(g.attributes.uv.array, o2);
      o3 += g.attributes.position.count * 3; o2 += g.attributes.position.count * 2;
    });
    const m = new T.BufferGeometry();
    m.setAttribute('position', new T.BufferAttribute(pos, 3));
    m.setAttribute('normal', new T.BufferAttribute(nor, 3));
    m.setAttribute('uv', new T.BufferAttribute(uv, 2));
    return m;
  }
  function bx(T, w, h, d, x, y, z) { const g = new T.BoxGeometry(w, h, d); g.translate(x, y, z); return g; }

  /* ======================= texturas procedurales ======================= */
  function makeTextures(T, mk, aniso) {
    const A = { aniso: aniso || 4 }, R = { aniso: aniso || 4, repeat: true };
    const t = {};
    t.plaster = function (hex, seed) {
      return tex(T, mk, 512, 512, function (g, w, h) {
        const r = rand(seed || 3);
        g.fillStyle = hex; g.fillRect(0, 0, w, h);
        speckle(g, w, h, 5000, r, 0.07);
        for (let i = 0; i < 26; i++) { // manchas de humedad
          const x = r() * w, gr = g.createLinearGradient(x, 0, x + 6 + r() * 12, 0);
          gr.addColorStop(0, 'rgba(70,50,30,0)'); gr.addColorStop(0.5, 'rgba(70,50,30,' + (0.03 + r() * 0.05) + ')'); gr.addColorStop(1, 'rgba(70,50,30,0)');
          g.fillStyle = gr; g.fillRect(x, r() * h * 0.3, 18, h);
        }
      }, R);
    };
    t.roof = tex(T, mk, 256, 256, function (g, w, h) {
      const r = rand(11); g.fillStyle = '#8f3b28'; g.fillRect(0, 0, w, h);
      for (let x = 0; x < w; x += 16) {
        const gr = g.createLinearGradient(x, 0, x + 16, 0);
        gr.addColorStop(0, 'rgba(0,0,0,.35)'); gr.addColorStop(0.35, 'rgba(255,190,150,.18)'); gr.addColorStop(1, 'rgba(0,0,0,.3)');
        g.fillStyle = gr; g.fillRect(x, 0, 16, h);
      }
      for (let y = 0; y < h; y += 32) for (let x = 0; x < w; x += 16) {
        g.fillStyle = 'rgba(' + (r() > 0.5 ? '220,120,80' : '40,15,10') + ',' + (0.06 + r() * 0.14) + ')'; g.fillRect(x, y, 16, 32);
        g.fillStyle = 'rgba(0,0,0,.28)'; g.fillRect(x, y + 30, 16, 2);
      }
      speckle(g, w, h, 900, r, 0.12);
    }, R);
    t.stone = tex(T, mk, 512, 256, function (g, w, h) {
      const r = rand(7); g.fillStyle = '#6d6252'; g.fillRect(0, 0, w, h);
      for (let i = 0; i < 230; i++) {
        const x = r() * w, y = r() * h, rx = 16 + r() * 14, ry = 12 + r() * 9, l = 46 + r() * 26;
        const gr = g.createRadialGradient(x - rx * 0.3, y - ry * 0.3, 2, x, y, rx);
        gr.addColorStop(0, 'hsl(' + (28 + r() * 14) + ',' + (14 + r() * 12) + '%,' + (l + 10) + '%)'); gr.addColorStop(1, 'hsl(' + (28 + r() * 14) + ',12%,' + (l - 12) + '%)');
        g.fillStyle = gr; g.beginPath(); g.ellipse(x, y, rx, ry, r() * 0.6, 0, 7); g.fill();
        g.strokeStyle = 'rgba(30,22,15,.6)'; g.lineWidth = 2.2; g.stroke();
      }
    }, R);
    t.concrete = tex(T, mk, 512, 512, function (g, w, h) {
      const r = rand(5); g.fillStyle = '#a7a39b'; g.fillRect(0, 0, w, h); speckle(g, w, h, 6000, r, 0.1);
      g.strokeStyle = 'rgba(40,40,40,.35)'; g.lineWidth = 2; g.strokeRect(0, 0, w, h);
    }, R);
    t.earth = tex(T, mk, 512, 512, function (g, w, h) {
      const r = rand(17); g.fillStyle = '#8c8453'; g.fillRect(0, 0, w, h);
      for (let i = 0; i < 2600; i++) { g.fillStyle = 'hsla(' + (40 + r() * 30) + ',' + (20 + r() * 25) + '%,' + (28 + r() * 22) + '%,' + (0.18 + r() * 0.3) + ')'; g.fillRect(r() * w, r() * h, 3 + r() * 9, 2 + r() * 5); }
    }, R);
    t.asphalt = tex(T, mk, 256, 256, function (g, w, h) { const r = rand(13); g.fillStyle = '#3a3b3f'; g.fillRect(0, 0, w, h); speckle(g, w, h, 4500, r, 0.22); }, R);
    t.court = tex(T, mk, 1024, 1024, function (g, w, h) {
      const r = rand(5); g.fillStyle = '#9d9a93'; g.fillRect(0, 0, w, h); speckle(g, w, h, 9000, r, 0.09);
      g.strokeStyle = 'rgba(50,50,50,.35)'; g.lineWidth = 2;
      for (let i = 0; i <= 12; i++) { g.beginPath(); g.moveTo(i * w / 12, 0); g.lineTo(i * w / 12, h); g.stroke(); g.beginPath(); g.moveTo(0, i * h / 12); g.lineTo(w, i * h / 12); g.stroke(); }
      const ppm = w / 36, cx = w / 2, cy = h / 2, cw = 26 * ppm, ch = 14 * ppm, keyW = 5.8 * ppm, keyH = 4.9 * ppm;
      g.fillStyle = '#4f6e9b'; g.fillRect(cx - cw / 2, cy - ch / 2, cw, ch);
      g.fillStyle = '#c9632f'; g.fillRect(cx - cw / 2, cy - keyH / 2, keyW, keyH); g.fillRect(cx + cw / 2 - keyW, cy - keyH / 2, keyW, keyH);
      speckle(g, w, h, 5000, r, 0.07);
      g.strokeStyle = '#f2f2f2'; g.lineWidth = 5; g.strokeRect(cx - cw / 2, cy - ch / 2, cw, ch);
      g.beginPath(); g.moveTo(cx, cy - ch / 2); g.lineTo(cx, cy + ch / 2); g.stroke();
      g.beginPath(); g.arc(cx, cy, 1.8 * ppm, 0, 7); g.stroke();
      g.strokeRect(cx - cw / 2, cy - keyH / 2, keyW, keyH); g.strokeRect(cx + cw / 2 - keyW, cy - keyH / 2, keyW, keyH);
      g.beginPath(); g.arc(cx - cw / 2 + 1.6 * ppm, cy, 6.75 * ppm, -1.2, 1.2); g.stroke();
      g.beginPath(); g.arc(cx + cw / 2 - 1.6 * ppm, cy, 6.75 * ppm, Math.PI - 1.2, Math.PI + 1.2); g.stroke();
    }, A);
    t.mesh = tex(T, mk, 128, 128, function (g, w, h) {
      g.clearRect(0, 0, w, h); g.strokeStyle = 'rgba(95,60,40,.95)'; g.lineWidth = 3;
      for (let i = -h; i < w + h; i += 16) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i + h, h); g.stroke(); g.beginPath(); g.moveTo(i + h, 0); g.lineTo(i, h); g.stroke(); }
    }, R);
    t.bars = tex(T, mk, 128, 128, function (g, w, h) {
      g.clearRect(0, 0, w, h); g.fillStyle = '#2a2a2e';
      for (let x = 6; x < w; x += 16) g.fillRect(x, 0, 5, h);
      g.fillRect(0, 10, w, 6); g.fillRect(0, h - 16, w, 6); g.fillRect(0, h / 2 - 3, w, 5);
    }, { aniso: 4 });
    t.netTex = tex(T, mk, 64, 64, function (g, w, h) {
      g.clearRect(0, 0, w, h); g.strokeStyle = 'rgba(255,255,255,.9)'; g.lineWidth = 2;
      for (let i = 0; i < w; i += 10) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i + 10, h); g.stroke(); g.beginPath(); g.moveTo(i + 10, 0); g.lineTo(i, h); g.stroke(); }
    }, R);
    t.sign = function (lines, bg, fg, w, h) {
      return tex(T, mk, w || 1024, h || 256, function (g, W, H) {
        g.fillStyle = bg; g.fillRect(0, 0, W, H); g.strokeStyle = 'rgba(255,255,255,.55)'; g.lineWidth = 6; g.strokeRect(10, 10, W - 20, H - 20);
        g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle';
        lines.forEach(function (l) { g.font = l.font; g.fillText(l.text, W / 2, l.y * H); });
      }, A);
    };
    t.sky = tex(T, mk, 512, 256, function (g, w, h) {
      const gr = g.createLinearGradient(0, 0, 0, h);
      gr.addColorStop(0, '#2a68b0'); gr.addColorStop(0.5, '#6fb0e6'); gr.addColorStop(0.85, '#cfe3f0'); gr.addColorStop(1, '#eef0ec');
      g.fillStyle = gr; g.fillRect(0, 0, w, h);
    }, { aniso: 1 });
    t.cloud = tex(T, mk, 256, 128, function (g, w, h) {
      g.clearRect(0, 0, w, h);
      for (let i = 0; i < 14; i++) {
        const x = 40 + Math.random() * 176, y = 50 + Math.random() * 30, r = 18 + Math.random() * 26, gr = g.createRadialGradient(x, y, 2, x, y, r);
        gr.addColorStop(0, 'rgba(255,255,255,.85)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(x - r, y - r, r * 2, r * 2);
      }
    }, { aniso: 1 });
    t.flag = tex(T, mk, 192, 128, function (g, w, h) {
      g.fillStyle = '#d91023'; g.fillRect(0, 0, w, h); g.fillStyle = '#ffffff'; g.fillRect(w / 3, 0, w / 3, h);
      g.fillStyle = '#b08a3a'; g.beginPath(); g.arc(w / 2, h / 2, 12, 0, 7); g.fill();
    }, A);
    t.wood = tex(T, mk, 256, 256, function (g, w, h) {
      const r = rand(31); g.fillStyle = '#a77b4f'; g.fillRect(0, 0, w, h);
      for (let y = 0; y < h; y += 32) { g.fillStyle = 'hsl(28,' + (30 + r() * 12) + '%,' + (36 + r() * 12) + '%)'; g.fillRect(0, y, w, 31); g.fillStyle = 'rgba(0,0,0,.35)'; g.fillRect(0, y + 31, w, 1.5); }
      speckle(g, w, h, 700, r, 0.1);
    }, R);
    t.tiles = tex(T, mk, 256, 256, function (g, w, h) {
      for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) { g.fillStyle = (x + y) % 2 ? '#cfc9bd' : '#bdb6a8'; g.fillRect(x * 32, y * 32, 32, 32); }
      g.strokeStyle = 'rgba(0,0,0,.2)'; g.lineWidth = 1; for (let i = 0; i <= 8; i++) { g.beginPath(); g.moveTo(i * 32, 0); g.lineTo(i * 32, h); g.stroke(); g.beginPath(); g.moveTo(0, i * 32); g.lineTo(w, i * 32); g.stroke(); }
    }, R);
    t.board = tex(T, mk, 512, 192, function (g, w, h) {
      g.fillStyle = '#2f4a3f'; g.fillRect(0, 0, w, h); speckle(g, w, h, 1500, rand(2), 0.05);
      g.fillStyle = 'rgba(255,255,255,.88)'; g.font = '34px "Comic Sans MS", cursive'; g.textAlign = 'center'; g.fillText('¡Bienvenidos!', w / 2, 70);
      g.font = '24px "Comic Sans MS", cursive'; g.fillText('2 + 3 = 5      Aa  Bb  Cc', w / 2, 120);
    }, A);
    return t;
  }

  /* ======================= EXTERIOR ======================= */
  const WINGS = [
    { id: 'W1', x0: -30, x1: -18, z0: -28, z1: 12, floors: 2 },
    { id: 'W2', x0: -30, x1: -18, z0: 16, z1: 24, floors: 2 },
    { id: 'N',  x0: -18, x1: 8,   z0: -28, z1: -18, floors: 1 },
    { id: 'E',  x0: 18,  x1: 28,  z0: -6,  z1: 28,  floors: 1 },
    { id: 'SA', x0: -18, x1: -4,  z0: 18,  z1: 28,  floors: 1 },
    { id: 'SB', x0: -4,  x1: 10,  z0: 18,  z1: 28,  floors: 2 },
    { id: 'SC', x0: 10,  x1: 18,  z0: 20,  z1: 28,  floors: 1 },
  ];
  const FH = 4.2;
  // Fachadas: o=origen [x,z], d=dirección a lo largo del muro, n=normal hacia afuera
  const FACES = [
    { o: [-30, -28], d: [0, 1], n: [-1, 0], len: 40, floors: 2, doors: false },      // fachada principal (calle) tramo norte
    { o: [-30, 16],  d: [0, 1], n: [-1, 0], len: 8,  floors: 2, doors: false },      // fachada principal tramo sur
    { o: [-18, -18], d: [0, 1], n: [1, 0],  len: 30, floors: 2, doors: true, gallery: true }, // ala oeste hacia el patio
    { o: [-18, -28], d: [1, 0], n: [0, -1], len: 26, floors: 1, doors: false },
    { o: [-18, -18], d: [1, 0], n: [0, 1],  len: 26, floors: 1, doors: true, canopy: true },
    { o: [28, -6],   d: [0, 1], n: [1, 0],  len: 34, floors: 1, doors: false },
    { o: [18, -6],   d: [0, 1], n: [-1, 0], len: 26, floors: 1, doors: true, canopy: true },
    { o: [-18, 28],  d: [1, 0], n: [0, 1],  len: 14, floors: 1, doors: false },
    { o: [-4, 28],   d: [1, 0], n: [0, 1],  len: 14, floors: 2, doors: false },
    { o: [10, 28],   d: [1, 0], n: [0, 1],  len: 8,  floors: 1, doors: false },
    { o: [-18, 18],  d: [1, 0], n: [0, -1], len: 14, floors: 1, doors: true, canopy: true },
    { o: [-4, 18],   d: [1, 0], n: [0, -1], len: 14, floors: 2, doors: true, canopy: true },
    { o: [10, 20],   d: [1, 0], n: [0, -1], len: 8,  floors: 1, doors: true, canopy: true },
    { o: [-30, 24],  d: [1, 0], n: [0, 1],  len: 12, floors: 2, doors: false },
  ];

  function build(T, mk, opts) {
    opts = opts || {};
    const low = !!opts.low, env = opts.envMap || null;
    const TX = makeTextures(T, mk, opts.aniso);
    const root = new T.Group(), live = { flag: null, clouds: [] };
    const shadow = !low;
    const M = function (c, rough, extra) { return new T.MeshStandardMaterial(Object.assign({ color: c, roughness: rough == null ? 0.9 : rough, metalness: 0 }, extra || {})); };
    const rep = function (t, rx, ry) { t = t.clone(); t.needsUpdate = true; t.repeat.set(rx, ry); return t; };
    const plas = function (hex, seed, rx, ry, bump) { const t = rep(TX.plaster(hex, seed), rx, ry); return M(0xffffff, 0.95, { map: t, bumpMap: t, bumpScale: bump == null ? 0.6 : bump }); };

    const mat = {
      cream: plas('#e3cd93', 3, 6, 2), creamIn: plas('#e8d8a8', 8, 6, 2), brick: plas('#8f3f2c', 9, 4, 1, 0.9),
      yellow: M(0xd8a41c, 0.65), dark: M(0x2a2622, 0.7), concrete: M(0xffffff, 0.95, { map: rep(TX.concrete, 4, 4) }),
      roof: M(0xffffff, 0.8, { map: TX.roof, bumpMap: TX.roof, bumpScale: 0.7 }),
      metal: M(0x2b2d33, 0.45, { metalness: 0.6, envMap: env }),
      glass: new T.MeshStandardMaterial({ color: 0x86a3b8, roughness: 0.06, metalness: 0.75, envMap: env, transparent: true, opacity: 0.82, side: T.DoubleSide }),
      stone: M(0xffffff, 1, { map: TX.stone, bumpMap: TX.stone, bumpScale: 3 }),
      door: M(0x5b3a28, 0.55), white: M(0xf0efe9, 0.8), bark: M(0x4b3b2b, 1), orange: M(0xc8662e, 0.6),
      leaf: M(0x56693a, 0.95), leaf2: M(0x6b7d47, 0.95), leaf3: M(0x465a31, 0.95),
      mesh: new T.MeshBasicMaterial({ map: TX.mesh, transparent: true, side: T.DoubleSide, alphaTest: 0.3 }),
    };
    function box(w, h, d, m, x, y, z, parent, cast) {
      const o = new T.Mesh(new T.BoxGeometry(w, h, d), m); o.position.set(x, y, z);
      o.castShadow = shadow && cast !== false; o.receiveShadow = shadow; (parent || root).add(o); return o;
    }
    function inst(geo, m, items, cast) { // items: [{x,y,z,ry,sx,sy,sz,color}]
      const im = new T.InstancedMesh(geo, m, Math.max(1, items.length)), d = new T.Object3D(), c = new T.Color();
      items.forEach(function (it, i) {
        d.position.set(it.x, it.y, it.z); d.rotation.set(0, it.ry || 0, 0); d.scale.set(it.sx || 1, it.sy || 1, it.sz || 1); d.updateMatrix(); im.setMatrixAt(i, d.matrix);
        if (it.color !== undefined) im.setColorAt(i, c.setHex(it.color));
      });
      im.count = items.length; im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true;
      im.castShadow = shadow && cast !== false; im.receiveShadow = shadow; root.add(im); return im;
    }

    /* ---- terreno, calle, cielo ---- */
    const ground = new T.Mesh(new T.PlaneGeometry(900, 900), M(0xffffff, 1, { map: rep(TX.earth, 140, 140) }));
    ground.rotation.x = -Math.PI / 2; ground.position.y = -0.02; ground.receiveShadow = shadow; root.add(ground);
    const road = new T.Mesh(new T.PlaneGeometry(10, 300), M(0xffffff, 0.95, { map: rep(TX.asphalt, 3, 60), bumpMap: rep(TX.asphalt, 3, 60), bumpScale: 0.5 }));
    road.rotation.x = -Math.PI / 2; road.position.set(-46, 0.02, 0); road.receiveShadow = shadow; root.add(road);
    const dashes = []; for (let z = -140; z < 140; z += 6) dashes.push({ x: -46, y: 0.04, z: z });
    inst(new T.BoxGeometry(0.18, 0.02, 2.6), M(0xe0b92a, 0.7), dashes, false);
    box(0.5, 0.2, 300, mat.concrete, -41, 0.1, 0, null, false);     // bordillo
    box(4.4, 0.16, 300, mat.concrete, -38.7, 0.08, 0, null, false); // vereda
    box(0.5, 0.2, 300, mat.concrete, -51, 0.1, 0, null, false);
    const sky = new T.Mesh(new T.SphereGeometry(520, 24, 16), new T.MeshBasicMaterial({ map: TX.sky, side: T.BackSide, fog: false }));
    root.add(sky);
    if (!low) for (let i = 0; i < 7; i++) {
      const c = new T.Mesh(new T.PlaneGeometry(220, 110), new T.MeshBasicMaterial({ map: TX.cloud, transparent: true, depthWrite: false, fog: false, opacity: 0.85 }));
      c.position.set(-260 + i * 90, 190 + (i % 3) * 25, -260 + (i * 61) % 400); c.lookAt(0, 20, 0); root.add(c); live.clouds.push(c);
    }

    /* ---- cuerpos de los edificios, techos, canaletas ---- */
    function gable(x0, x1, z0, z1, h, rise, alongZ, o) {
      const len = alongZ ? z1 - z0 : x1 - x0, wid = alongZ ? x1 - x0 : z1 - z0, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2;
      const s = new T.Shape(); s.moveTo(-wid / 2 - 0.7, 0); s.lineTo(wid / 2 + 0.7, 0); s.lineTo(0, rise); s.closePath();
      const geo = new T.ExtrudeGeometry(s, { depth: len + 1.2, bevelEnabled: false }); geo.translate(0, 0, -(len + 1.2) / 2);
      const uv = geo.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 0.5, uv.getY(i) * 0.5);
      const r = new T.Mesh(geo, mat.roof); r.position.set(cx, h, cz); if (!alongZ) r.rotation.y = Math.PI / 2; r.castShadow = shadow; r.receiveShadow = shadow; root.add(r);
      // cumbrera, fascia y canaleta
      const ridge = alongZ ? box(0.35, 0.28, len + 1.2, mat.brick, cx, h + rise + 0.05, cz) : box(len + 1.2, 0.28, 0.35, mat.brick, cx, h + rise + 0.05, cz);
      [-1, 1].forEach(function (sd) {
        if (alongZ) { box(0.1, 0.3, len + 1.2, mat.dark, cx + sd * (wid / 2 + 0.72), h + 0.1, cz, null, false); box(0.14, 0.14, len + 1.0, mat.metal, cx + sd * (wid / 2 + 0.8), h - 0.05, cz, null, false); }
        else { box(len + 1.2, 0.3, 0.1, mat.dark, cx, h + 0.1, cz + sd * (wid / 2 + 0.72), null, false); box(len + 1.0, 0.14, 0.14, mat.metal, cx, h - 0.05, cz + sd * (wid / 2 + 0.8), null, false); }
      });
      return { len: len, wid: wid, cx: cx, cz: cz };
    }
    const bodies = [];
    WINGS.forEach(function (w) {
      const wd = w.x1 - w.x0, dp = w.z1 - w.z0, h = w.floors * FH, cx = (w.x0 + w.x1) / 2, cz = (w.z0 + w.z1) / 2;
      box(wd, h, dp, w.id === 'W1' || w.id === 'W2' ? mat.cream : mat.cream, cx, h / 2, cz);
      box(wd + 0.14, 1.15, dp + 0.14, mat.brick, cx, 0.575, cz, null, false);  // zócalo rojizo
      if (w.floors === 2) box(wd + 0.2, 0.35, dp + 0.2, mat.creamIn, cx, FH, cz, null, false); // cornisa de entrepiso
      bodies.push([w.x0, w.x1, w.z0, w.z1]);
    });
    // puente sobre el zaguán (paso de la calle al patio)
    box(12, FH, 4.0, mat.cream, -24, FH * 1.5, 14); box(12.14, 0.35, 4.14, mat.creamIn, -24, FH, 14, null, false);
    box(11.8, 0.1, 4, mat.concrete, -24, 0.06, 14, null, false);
    // techos
    gable(-30, -18, -28, 24, 2 * FH, 2.5, true);
    gable(-18, 8, -28, -18, FH, 2.0, false);
    gable(18, 28, -6, 28, FH, 2.2, true);
    gable(-18, -4, 18, 28, FH, 2.0, false);
    gable(-4, 10, 18, 28, 2 * FH, 2.4, false);
    gable(10, 18, 20, 28, FH, 1.8, false);
    // bajantes pluviales
    const pipes = [[-31.0, -27.5], [-31.0, 23.5], [29.0, -5.5], [29.0, 27.5], [-17.3, -17.5], [9.0, -29.0]];
    pipes.forEach(function (p) { box(0.16, 2 * FH - 0.2, 0.16, mat.metal, p[0], FH - 0.1, p[1], null, false); });

    /* ---- ventanas y puertas con geometría real (instanciadas) ---- */
    const WIN = { w: 2.5, h: 1.75 };
    (function () {
      const parts = [], t = 0.09, d = 0.16;
      parts.push(bx(T, WIN.w + 0.2, t, d, 0, WIN.h / 2, 0), bx(T, WIN.w + 0.2, t, d, 0, -WIN.h / 2, 0), bx(T, t, WIN.h, d, -WIN.w / 2 - 0.05, 0, 0), bx(T, t, WIN.h, d, WIN.w / 2 + 0.05, 0, 0));
      for (let i = 1; i < 5; i++) parts.push(bx(T, 0.045, WIN.h, 0.08, -WIN.w / 2 + i * WIN.w / 5, 0, 0));
      for (let j = 1; j < 3; j++) parts.push(bx(T, WIN.w, 0.05, 0.08, 0, -WIN.h / 2 + j * WIN.h / 3, 0));
      parts.push(bx(T, WIN.w + 0.45, 0.1, 0.34, 0, -WIN.h / 2 - 0.12, 0.1));           // alféizar
      parts.push(bx(T, WIN.w + 0.35, 0.14, 0.22, 0, WIN.h / 2 + 0.14, 0.04));          // dintel
      const frameGeo = mergeGeos(T, parts), glassGeo = new T.PlaneGeometry(WIN.w, WIN.h);
      const dparts = [bx(T, 1.7, 0.12, 0.2, 0, 2.17, 0), bx(T, 0.12, 2.2, 0.2, -0.86, 1.1, 0), bx(T, 0.12, 2.2, 0.2, 0.86, 1.1, 0),
        bx(T, 0.8, 2.05, 0.08, -0.4, 1.02, -0.03), bx(T, 0.8, 2.05, 0.08, 0.4, 1.02, -0.03),
        bx(T, 0.04, 0.3, 0.16, -0.06, 1.0, 0.06), bx(T, 0.04, 0.3, 0.16, 0.06, 1.0, 0.06)];
      const doorGeo = mergeGeos(T, dparts), dGlass = new T.PlaneGeometry(1.4, 0.6);
      const wins = [], doors = [], dglass = [], gals = [], cols = [], steps = [], canop = [];
      const DC = [0x5b3a28, 0x6b2f27, 0x41362d, 0x4a5a3f];
      FACES.forEach(function (f) {
        const ry = Math.atan2(f.n[0], f.n[1]), pitch = 3.3, n = Math.floor(f.len / pitch), off = (f.len - n * pitch) / 2;
        for (let fl = 0; fl < f.floors; fl++) for (let i = 0; i < n; i++) {
          const a = off + (i + 0.5) * pitch, x = f.o[0] + f.d[0] * a + f.n[0] * 0.02, z = f.o[1] + f.d[1] * a + f.n[1] * 0.02;
          if (f.doors && fl === 0 && i % 2 === 0) {
            doors.push({ x: x, y: 0.1, z: z, ry: ry, color: DC[(i / 2 | 0) % DC.length] }); dglass.push({ x: x, y: 1.55, z: z + f.n[1] * 0.03, ry: ry });
            for (let k = 0; k < 2; k++) steps.push({ x: x + f.n[0] * (0.3 + k * 0.1), y: 0.05 + 0.05 * (1 - k), z: z + f.n[1] * (0.3 + k * 0.1), ry: ry, sx: 2.0, sz: 0.4 - k * 0.1 });
          } else wins.push({ x: x, y: fl * FH + 2.45, z: z, ry: ry });
        }
        if (f.gallery) { // galería del segundo nivel + columnas
          const gx = f.o[0] + 2.1;
          canop.push([gx - 1.05, FH - 0.15, f.o[1] + f.len / 2, 2.1, 0.3, f.len]);
          for (let a = 1; a < f.len; a += 5) cols.push({ x: gx, y: FH / 2, z: f.o[1] + a, sy: FH });
          for (let a = 0; a <= f.len; a += 1.5) gals.push({ x: gx, y: FH + 0.55, z: f.o[1] + a });
          canop.push([gx, FH + 1.05, f.o[1] + f.len / 2, 0.08, 0.09, f.len]);
        } else if (f.canopy) {
          const alongX = f.d[0] !== 0, ox = f.o[0] + f.n[0] * 2.1, oz = f.o[1] + f.n[1] * 2.1;
          if (alongX) { canop.push([f.o[0] + f.len / 2, 3.65, f.o[1] + f.n[1] * 1.05, f.len, 0.25, 2.1]); for (let a = 0; a <= f.len; a += 5) cols.push({ x: f.o[0] + a, y: 1.75, z: oz, sy: 3.5 }); }
          else { canop.push([f.o[0] + f.n[0] * 1.05, 3.65, f.o[1] + f.len / 2, 2.1, 0.25, f.len]); for (let a = 0; a <= f.len; a += 5) cols.push({ x: ox, y: 1.75, z: f.o[1] + a, sy: 3.5 }); }
        }
      });
      const wi = inst(frameGeo, M(0x2b2823, 0.6), wins), gi = inst(glassGeo, mat.glass, wins, false);
      gi.position.z = 0; // vidrio en el mismo plano que el marco (matrices ya incluyen z)
      const dorI = inst(doorGeo, mat.door, doors), dgI = inst(dGlass, mat.glass, dglass, false);
      inst(new T.BoxGeometry(1, 0.12, 1), mat.concrete, steps, false);
      inst(new T.BoxGeometry(0.38, 1, 0.38), mat.yellow, cols);
      inst(new T.BoxGeometry(0.06, 1.0, 0.06), mat.metal, gals, false);
      canop.forEach(function (c) { box(c[3], c[4], c[5], c[4] > 0.2 ? mat.creamIn : mat.metal, c[0], c[1], c[2]); });
      // ajuste: escala de columnas en Y
      root.children.forEach(function (ch) { if (ch.isInstancedMesh && ch.geometry.parameters && ch.geometry.parameters.width === 0.38) { const d = new T.Object3D(); cols.forEach(function (c, i) { d.position.set(c.x, c.y, c.z); d.scale.set(1, c.sy, 1); d.updateMatrix(); ch.setMatrixAt(i, d.matrix); }); ch.instanceMatrix.needsUpdate = true; } });
      // vidrio de ventanas: rótulo de lado correcto ya incluido en ry
    })();

    // portal de acceso principal (zaguán) con letrero
    box(4, 0.2, 4, mat.concrete, -33.4, 0.1, 14, null, false);
    box(0.7, 6, 0.9, mat.cream, -30.4, 3, 11.6); box(0.7, 6, 0.9, mat.cream, -30.4, 3, 16.4); box(1.0, 0.5, 5.6, mat.brick, -30.4, 6.15, 14);
    const sgn = TX.sign([{ text: 'INSTITUCIÓN EDUCATIVA PRIMARIA', font: 'bold 54px Georgia, serif', y: 0.3 }, { text: 'GLORIOSO 71009', font: 'bold 110px Georgia, serif', y: 0.62 }, { text: 'SANTA LUCÍA — PUNO', font: '48px Georgia, serif', y: 0.88 }], '#7F1D2D', '#f6efe9', 1024, 256);
    const board = new T.Mesh(new T.PlaneGeometry(6.4, 1.6), M(0xffffff, 0.7, { map: sgn })); board.position.set(-31.03, 7.6, 14); board.rotation.y = -Math.PI / 2; root.add(board);
    box(0.2, 1.8, 6.6, mat.dark, -30.86, 7.6, 14, null, false);
    // letrero "GLORIOSO 71009" sobre la franja rojiza de la fachada (como en la fotografía)
    const band = TX.sign([{ text: 'GLORIOSO 71009', font: 'bold 150px Georgia, serif', y: 0.55 }], '#8a3526', '#f7f1ea', 2048, 256);
    const facade = new T.Mesh(new T.PlaneGeometry(15, 1.15), M(0xffffff, 0.8, { map: band })); facade.position.set(-30.1, 3.95, -14); facade.rotation.y = -Math.PI / 2; root.add(facade);
    box(0.12, 1.15, 40, mat.brick, -30.06, 3.95, -8, null, false);

    /* ---- cerco, portón, vereda interior ---- */
    const fenceZ = [[-34, 12.4], [16.6, 34]];
    fenceZ.forEach(function (r) {
      const len = r[1] - r[0], c = (r[0] + r[1]) / 2;
      (function(){ const sm = mat.stone.clone(); sm.map = rep(TX.stone, len / 2.6, 1); sm.bumpMap = sm.map; box(0.62, 1.05, len, sm, -36, 0.52, c); })();
      const mp = new T.Mesh(new T.PlaneGeometry(len, 1.7), mat.mesh); mp.material = mat.mesh.clone(); mp.material.map = rep(TX.mesh, len / 1.7 * 0.32, 0.6); mp.position.set(-36, 1.95, c); mp.rotation.y = Math.PI / 2; root.add(mp);
      box(0.1, 0.12, len, mat.orange, -36, 2.78, c, null, false); box(0.1, 0.1, len, mat.orange, -36, 1.12, c, null, false);
      const posts = []; for (let z = r[0]; z <= r[1] + 0.01; z += 5) posts.push({ x: -36, y: 1.5, z: z });
      inst(new T.BoxGeometry(0.46, 3.0, 0.46), mat.yellow, posts); inst(new T.BoxGeometry(0.58, 0.16, 0.58), mat.dark, posts.map(function (p) { return { x: p.x, y: 3.06, z: p.z }; }), false);
    });
    box(66, 1.8, 0.4, mat.concrete, -2, 0.9, -34); box(66, 1.8, 0.4, mat.concrete, -2, 0.9, 34); box(0.4, 1.8, 68, mat.concrete, 34, 0.9, 0);
    [12.4, 16.6].forEach(function (z) { const pm = mat.stone.clone(); pm.map = rep(TX.stone, 0.5, 1.3); pm.bumpMap = pm.map; box(0.9, 3.3, 0.9, pm, -36, 1.65, z); box(1.1, 0.25, 1.1, mat.dark, -36, 3.4, z); });
    [[-1, 1], [1, -1]].forEach(function (s, i) { // portón abierto (dos hojas con barrotes)
      const leaf = new T.Mesh(new T.PlaneGeometry(2.0, 2.6), new T.MeshBasicMaterial({ map: TX.bars, transparent: true, alphaTest: 0.4, side: T.DoubleSide }));
      leaf.position.set(-36 + (i ? 0.9 : 0.9), 1.4, i ? 17.5 : 11.5); leaf.rotation.y = 0.15; root.add(leaf);
    });
    box(0.5, 0.45, 6.4, mat.dark, -36, 3.62, 14.5);
    box(3.0, 0.1, 6.0, mat.concrete, -33.2, 0.06, 14.4, null, false);

    /* ---- patio central: losa, cancha, aros, bandera, mobiliario ---- */
    const patioMat = M(0xffffff, 0.92, { map: TX.court });
    const patio = new T.Mesh(new T.PlaneGeometry(36, 36), patioMat); patio.rotation.x = -Math.PI / 2; patio.position.set(0, 0.05, 0); patio.receiveShadow = shadow; root.add(patio);
    box(14, 0.08, 10, mat.concrete, 11, 0.05, -23, null, false);
    box(36, 0.08, 6, mat.concrete, 0, 0.05, 31, null, false);
    [-1, 1].forEach(function (s) { // tableros y aros
      const x = s * 12.4;
      box(0.16, 3.1, 0.16, mat.metal, x + s * 0.5, 1.55, 0); box(0.2, 0.2, 1.4, mat.metal, x + s * 0.28, 3.0, 0, null, false);
      box(0.06, 1.05, 1.8, M(0xe9eef2, 0.2, { metalness: 0.1 }), x, 3.35, 0, null, false);
      const rim = new T.Mesh(new T.TorusGeometry(0.23, 0.02, 8, 18), mat.orange); rim.rotation.x = Math.PI / 2; rim.position.set(x - s * 0.3, 3.05, 0); root.add(rim);
      const net = new T.Mesh(new T.CylinderGeometry(0.23, 0.14, 0.4, 14, 1, true), new T.MeshBasicMaterial({ map: TX.netTex, transparent: true, side: T.DoubleSide, alphaTest: 0.3 })); net.position.set(x - s * 0.3, 2.84, 0); root.add(net);
    });
    box(0.14, 11, 0.14, mat.metal, 13.5, 5.5, -11.5); // asta de bandera
    const flagGeo = new T.PlaneGeometry(2.4, 1.6, 14, 1); const flag = new T.Mesh(flagGeo, new T.MeshStandardMaterial({ map: TX.flag, side: T.DoubleSide, roughness: 0.9 }));
    flag.position.set(14.7, 9.6, -11.5); flag.rotation.y = Math.PI / 2 * 0; root.add(flag); live.flag = { mesh: flag, base: flagGeo.attributes.position.array.slice() };
    box(1.6, 0.25, 1.6, mat.concrete, 13.5, 0.15, -11.5, null, false);
    const benches = []; [[-8, -15], [0, -15], [8, -15], [-9, 15.2], [9, 15.2]].forEach(function (p) { benches.push({ x: p[0], y: 0.45, z: p[1] }); });
    inst(new T.BoxGeometry(2.0, 0.1, 0.5), M(0x7a5232, 0.7), benches); inst(new T.BoxGeometry(2.0, 0.5, 0.08), M(0x7a5232, 0.7), benches.map(function (b) { return { x: b.x, y: 0.8, z: b.z - 0.22 }; }));
    inst(new T.BoxGeometry(0.1, 0.45, 0.4), mat.metal, benches.map(function (b) { return { x: b.x - 0.9, y: 0.22, z: b.z }; }).concat(benches.map(function (b) { return { x: b.x + 0.9, y: 0.22, z: b.z }; })), false);
    inst(new T.CylinderGeometry(0.28, 0.24, 0.8, 10), M(0x2f6b4f, 0.6), [{ x: -12, y: 0.4, z: -15.3 }, { x: 12, y: 0.4, z: 15.3 }, { x: 15.4, y: 0.4, z: 4 }]); // tachos

    /* ---- vegetación: olivos de la vereda (hojas instanciadas) ---- */
    const rr = rand(41), leaves = [], trunks = [];
    const treeAt = [[-34.2, -24], [-34.2, -14], [-34.2, -4], [-34.2, 6], [-34.2, 22], [-34.2, 30], [-33.4, -30]];
    if (!low) treeAt.push([-16, 27], [26, -18], [30, 14]);
    treeAt.forEach(function (p) {
      const s = 0.95 + rr() * 0.5; trunks.push({ x: p[0], y: 1.3 * s, z: p[1], sx: s, sy: s, sz: s });
      const n = low ? 10 : 22;
      for (let i = 0; i < n; i++) { const a = rr() * 6.28, r = rr() * 1.6 * s, hh = (2.6 + rr() * 2.4) * s; leaves.push({ x: p[0] + Math.cos(a) * r, y: hh, z: p[1] + Math.sin(a) * r, ry: rr() * 6, sx: (0.8 + rr() * 0.7) * s, sy: (0.6 + rr() * 0.5) * s, sz: (0.8 + rr() * 0.7) * s, color: [0x3f5230, 0x4d6038, 0x34472a, 0x5a6b3e][i % 4] }); }
    });
    inst(new T.CylinderGeometry(0.2, 0.34, 2.6, 7), mat.bark, trunks);
    inst(new T.IcosahedronGeometry(1, 1), M(0xffffff, 0.95, { flatShading: false }), leaves);

    /* ---- postes, cables y farolas ---- */
    const poles = []; for (let z = -114; z <= 126; z += 30) poles.push({ x: -40.2, y: 4.8, z: z });
    inst(new T.CylinderGeometry(0.14, 0.2, 9.6, 8), M(0x6d6558, 1), poles);
    inst(new T.BoxGeometry(0.2, 0.2, 2.6), M(0x5a4a37, 1), poles.map(function (p) { return { x: p.x, y: 9.1, z: p.z }; }), false);
    const wireM = new T.LineBasicMaterial({ color: 0x151515 });
    for (let k = 0; k < poles.length - 1; k++) [-1.1, 0, 1.1].forEach(function (o) {
      const a = new T.Vector3(poles[k].x, 9.15, poles[k].z + o), b = new T.Vector3(poles[k + 1].x, 9.15, poles[k + 1].z + o), m = a.clone().lerp(b, 0.5); m.y -= 1.1;
      const c = new T.QuadraticBezierCurve3(a, m, b); root.add(new T.Line(new T.BufferGeometry().setFromPoints(c.getPoints(10)), wireM));
    });
    const lamps = []; for (let z = -100; z <= 100; z += 25) lamps.push({ x: -37.4, y: 3.2, z: z + 10 });
    inst(new T.CylinderGeometry(0.06, 0.08, 6.4, 8), mat.metal, lamps, false);
    inst(new T.BoxGeometry(0.9, 0.12, 0.35), M(0xfff3c0, 0.4, { emissive: 0xffe9a0, emissiveIntensity: 0.4 }), lamps.map(function (l) { return { x: l.x + 0.4, y: 6.4, z: l.z }; }), false);

    /* ---- colindancias y cerros ---- */
    const rn = rand(23), wallCols = ['#b8a58c', '#9d8f7d', '#c4b59b', '#8e8274', '#b9806a', '#a8a48f'];
    for (let i = 0; i < 34; i++) {
      const ang = rn() * 6.283, rad = 48 + rn() * 85; let x = Math.cos(ang) * rad, z = Math.sin(ang) * rad;
      if (x > -60 && x < 38 && Math.abs(z) < 38) continue;
      if (x < -42 && x > -75) x -= 40;
      const bw = 6 + rn() * 9, bd = 6 + rn() * 9, bh = 3 + rn() * 4.5, m = plas(wallCols[i % 6], 20 + i, 2, 1, 0.5);
      box(bw, bh, bd, m, x, bh / 2, z);
      if (rn() > 0.4) { const r = new T.Mesh(new T.ConeGeometry(Math.max(bw, bd) * 0.78, 2.2, 4), mat.roof); r.rotation.y = Math.PI / 4; r.scale.set(1, 1, bd / bw); r.position.set(x, bh + 1.1, z); r.castShadow = shadow; root.add(r); }
      else box(bw + 0.3, 0.3, bd + 0.3, mat.concrete, x, bh + 0.15, z);
    }
    const hillGeo = new T.SphereGeometry(1, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2);
    const hp = hillGeo.attributes.position, rh = rand(77);
    for (let i = 0; i < hp.count; i++) { const k = 1 + (Math.sin(hp.getX(i) * 7) * Math.cos(hp.getZ(i) * 6)) * 0.06 + (rh() - 0.5) * 0.03; hp.setXYZ(i, hp.getX(i) * k, hp.getY(i) * k, hp.getZ(i) * k); }
    hillGeo.computeVertexNormals();
    [[330, -60, 150, 90], [280, 170, 130, 70], [250, -260, 170, 100], [-80, -330, 160, 80], [60, 320, 150, 75], [400, 60, 190, 120]].forEach(function (h, i) {
      const m = new T.Mesh(hillGeo, M(i % 2 ? 0x6e6144 : 0x625f46, 1, { flatShading: true })); m.scale.set(h[2], h[3], h[2]); m.position.set(h[0], -2, h[1]); root.add(m);
    });

    /* ---- luces ---- */
    const hemi = new T.HemisphereLight(0xcfe4ff, 0x8a7a55, 0.42); root.add(hemi);
    const sun = new T.DirectionalLight(0xffefd2, 1.25); sun.position.set(-70, 85, 60);
    if (!low) { sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); const c = sun.shadow.camera; c.left = -75; c.right = 75; c.top = 75; c.bottom = -75; c.near = 10; c.far = 300; sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.05; }
    root.add(sun);
    root.userData.live = live; root.userData.bodies = bodies; root.userData.sunDir = sun.position.clone();
    return root;
  }

  /* ======================= INTERIORES CONCEPTUALES ======================= */
  function buildRoom(T, mk, type, opts) {
    opts = opts || {};
    const TX = makeTextures(T, mk, 4), g = new T.Group();
    const M = function (c, r, e) { return new T.MeshStandardMaterial(Object.assign({ color: c, roughness: r == null ? 0.85 : r, metalness: 0 }, e || {})); };
    const W = type === 'library' ? 12 : 10, D = type === 'library' ? 9 : 7.5, H = 3.3;
    const rep = function (t, a, b) { t = t.clone(); t.needsUpdate = true; t.repeat.set(a, b); return t; };
    const box = function (w, h, d, m, x, y, z) { const o = new T.Mesh(new T.BoxGeometry(w, h, d), m); o.position.set(x, y, z); o.castShadow = false; o.receiveShadow = false; g.add(o); return o; };
    const colors = { classroom: '#e6d9a8', direction: '#d9cfc0', library: '#e8dccb', staff: '#dfd5bd' };
    const wallM = M(0xffffff, 0.95, { map: rep(TX.plaster(colors[type] || '#e6d9a8', 5), 3, 1) });
    const floorM = M(0xffffff, 0.6, { map: rep(type === 'classroom' ? TX.tiles : TX.wood, W / 2, D / 2) });
    const fl = new T.Mesh(new T.PlaneGeometry(W, D), floorM); fl.rotation.x = -Math.PI / 2; g.add(fl);
    const ce = new T.Mesh(new T.PlaneGeometry(W, D), M(0xf1ede4, 1)); ce.rotation.x = Math.PI / 2; ce.position.y = H; g.add(ce);
    box(W, H, 0.2, wallM, 0, H / 2, -D / 2); box(W, H, 0.2, wallM, 0, H / 2, D / 2); box(0.2, H, D, wallM, -W / 2, H / 2, 0); box(0.2, H, D, wallM, W / 2, H / 2, 0);
    box(W, 0.9, 0.22, M(0x6b3a2a, 0.8), 0, 0.45, -D / 2 + 0.01); box(0.22, 0.9, D, M(0x6b3a2a, 0.8), -W / 2 + 0.01, 0.45, 0); box(0.22, 0.9, D, M(0x6b3a2a, 0.8), W / 2 - 0.01, 0.45, 0);
    // ventanas con luz (pared derecha)
    for (let i = 0; i < 3; i++) {
      const z = -D / 2 + (i + 0.5) * D / 3, win = new T.Mesh(new T.PlaneGeometry(D / 3 - 0.8, 1.6), new T.MeshBasicMaterial({ color: 0xcfe6ff })); win.rotation.y = -Math.PI / 2; win.position.set(W / 2 - 0.12, 1.9, z); g.add(win);
      box(0.1, 1.7, 0.08, M(0x2b2823), W / 2 - 0.1, 1.9, z - (D / 6 - 0.4)); box(0.1, 1.7, 0.08, M(0x2b2823), W / 2 - 0.1, 1.9, z + (D / 6 - 0.4));
      box(0.1, 0.08, D / 3 - 0.7, M(0x2b2823), W / 2 - 0.1, 2.7, z); box(0.1, 0.08, D / 3 - 0.7, M(0x2b2823), W / 2 - 0.1, 1.1, z); box(0.1, 0.08, D / 3 - 0.7, M(0x2b2823), W / 2 - 0.1, 1.9, z);
    }
    // puerta (pared frontal)
    box(1.2, 2.2, 0.12, M(0x5b3a28, 0.55), -W / 2 + 1.6, 1.1, D / 2 - 0.12); box(1.4, 0.1, 0.16, M(0x2b2823), -W / 2 + 1.6, 2.25, D / 2 - 0.12);
    const clock = new T.Mesh(new T.CircleGeometry(0.22, 24), M(0xf5f2ea, 0.6)); clock.position.set(-1.8, 2.7, -D / 2 + 0.12); g.add(clock);
    const flagM = new T.Mesh(new T.PlaneGeometry(1.0, 0.66), new T.MeshStandardMaterial({ map: TX.flag, side: T.DoubleSide })); flagM.position.set(2.8, 2.45, -D / 2 + 0.13); g.add(flagM);
    const rr = rand(9);
    function many(geo, m, items) { const im = new T.InstancedMesh(geo, m, items.length), d = new T.Object3D(), c = new T.Color(); items.forEach(function (it, i) { d.position.set(it.x, it.y, it.z); d.rotation.set(0, it.ry || 0, 0); d.scale.set(it.sx || 1, it.sy || 1, it.sz || 1); d.updateMatrix(); im.setMatrixAt(i, d.matrix); if (it.c !== undefined) im.setColorAt(i, c.setHex(it.c)); }); g.add(im); return im; }
    const deskGeo = function () { return mergeGeos(T, [bx(T, 0.9, 0.05, 0.55, 0, 0.72, 0), bx(T, 0.04, 0.7, 0.04, -0.4, 0.35, -0.22), bx(T, 0.04, 0.7, 0.04, 0.4, 0.35, -0.22), bx(T, 0.04, 0.7, 0.04, -0.4, 0.35, 0.22), bx(T, 0.04, 0.7, 0.04, 0.4, 0.35, 0.22)]); };
    const chairGeo = function () { return mergeGeos(T, [bx(T, 0.4, 0.04, 0.4, 0, 0.44, 0.45), bx(T, 0.4, 0.4, 0.04, 0, 0.7, 0.63), bx(T, 0.04, 0.44, 0.04, -0.18, 0.22, 0.3), bx(T, 0.04, 0.44, 0.04, 0.18, 0.22, 0.3), bx(T, 0.04, 0.44, 0.04, -0.18, 0.22, 0.6), bx(T, 0.04, 0.44, 0.04, 0.18, 0.22, 0.6)]); };
    if (type === 'classroom') {
      const bd = new T.Mesh(new T.PlaneGeometry(4.4, 1.4), new T.MeshStandardMaterial({ map: TX.board, roughness: 0.9 })); bd.position.set(-0.2, 1.7, -D / 2 + 0.12); g.add(bd);
      box(4.6, 0.08, 0.1, M(0x6b4a2a), -0.2, 1.0, -D / 2 + 0.14); box(4.6, 0.1, 0.1, M(0x6b4a2a), -0.2, 2.42, -D / 2 + 0.14);
      const ds = [], cs = []; for (let r = 0; r < 4; r++) for (let c = 0; c < 6; c++) { const x = -3.4 + c * 1.35, z = -0.7 + r * 1.2; ds.push({ x: x, y: 0, z: z, c: 0xb8895a }); cs.push({ x: x, y: 0, z: z + 0.05, c: 0x3f6aa0 }); }
      many(deskGeo(), M(0xffffff, 0.7), ds); many(chairGeo(), M(0xffffff, 0.7), cs);
      box(1.5, 0.75, 0.7, M(0x7a5232, 0.7), -0.2, 0.38, -D / 2 + 1.0); box(0.5, 0.05, 0.4, M(0xeeeeee), -0.2, 0.78, -D / 2 + 1.0);
      for (let i = 0; i < 5; i++) { const p = new T.Mesh(new T.PlaneGeometry(0.7, 0.5), new T.MeshBasicMaterial({ color: [0xe4572e, 0x29a19c, 0xf3a712, 0x4a7ab5, 0x8a5aa8][i] })); p.rotation.y = Math.PI / 2; p.position.set(-W / 2 + 0.12, 1.9, -2.6 + i * 1.15); g.add(p); }
      box(0.5, 1.8, 2.2, M(0x6f6a62, 0.7), -W / 2 + 0.4, 0.9, 2.2);
    } else if (type === 'library') {
      const books = [], cols = [0x8a2a2a, 0x2a4f8a, 0x2f6b4f, 0xc9a227, 0x6a3a8a, 0x3a3a3a, 0xb5651d];
      for (let s = 0; s < 3; s++) { const z = -D / 2 + 1.0 + s * 2.6; if (s === 0) continue; }
      [[-W / 2 + 0.45, 0, Math.PI / 2, D - 1.2]].forEach(function (p) { box(0.5, 2.6, p[3], M(0x7a5232, 0.7), p[0], 1.3, 0); for (let lv = 0; lv < 5; lv++) for (let i = 0; i < 46; i++) books.push({ x: p[0] + 0.05, y: 0.35 + lv * 0.48, z: -p[3] / 2 + 0.2 + i * (p[3] - 0.4) / 46, sx: 1, sy: 0.7 + rr() * 0.3, sz: 0.5 + rr() * 0.4, c: cols[(rr() * 7) | 0] }); });
      for (let k = 0; k < 3; k++) { const x = -3 + k * 2.6; box(0.5, 2.0, 5, M(0x7a5232, 0.7), x, 1.0, -0.6); for (let lv = 0; lv < 4; lv++) for (let i = 0; i < 36; i++) { books.push({ x: x + 0.27, y: 0.3 + lv * 0.45, z: -3 + i * 0.136, sy: 0.7 + rr() * 0.3, sz: 0.5 + rr() * 0.4, c: cols[(rr() * 7) | 0] }); books.push({ x: x - 0.27, y: 0.3 + lv * 0.45, z: -3 + i * 0.136, sy: 0.7 + rr() * 0.3, sz: 0.5 + rr() * 0.4, c: cols[(rr() * 7) | 0] }); } }
      many(new T.BoxGeometry(0.2, 0.34, 0.1), M(0xffffff, 0.8), books);
      [[3.6, 2.6], [3.6, -1.2]].forEach(function (p) { box(2.2, 0.06, 1.1, M(0xb8895a, 0.6), p[0], 0.75, p[1]); box(0.08, 0.72, 0.08, M(0x6b4a2a), p[0] - 0.95, 0.36, p[1] - 0.45); box(0.08, 0.72, 0.08, M(0x6b4a2a), p[0] + 0.95, 0.36, p[1] + 0.45); });
      const ch = []; [[3.6, 2.6], [3.6, -1.2]].forEach(function (p) { for (let i = 0; i < 3; i++) { ch.push({ x: p[0] - 0.7 + i * 0.7, y: 0, z: p[1] + 0.2 + 0.1, ry: Math.PI, c: 0x2f6b4f }); } }); many(chairGeo(), M(0xffffff, 0.7), ch);
      box(2.4, 1.0, 0.7, M(0x6b4a2a, 0.6), -1.5, 0.5, D / 2 - 1.2);
      const sg = new T.Mesh(new T.PlaneGeometry(3, 0.7), new T.MeshBasicMaterial({ map: TX.sign([{ text: 'BIBLIOTECA', font: 'bold 120px Georgia, serif', y: 0.55 }], '#7F1D2D', '#f6efe9', 1024, 256) })); sg.position.set(0, 2.7, -D / 2 + 0.12); g.add(sg);
    } else if (type === 'direction') {
      box(2.0, 0.08, 0.95, M(0x5b3a28, 0.5), 0, 0.76, -1.2); box(0.1, 0.72, 0.8, M(0x5b3a28), -0.9, 0.38, -1.2); box(0.1, 0.72, 0.8, M(0x5b3a28), 0.9, 0.38, -1.2); box(1.7, 0.72, 0.06, M(0x5b3a28), 0, 0.38, -1.58);
      box(0.6, 0.5, 0.6, M(0x222222, 0.6), 0, 0.3, -2.2); box(0.65, 0.9, 0.12, M(0x222222, 0.6), 0, 0.85, -2.5);
      [[-0.6, -0.1], [0.6, -0.1]].forEach(function (p) { box(0.5, 0.06, 0.5, M(0x2a4a7a), p[0], 0.46, p[1]); box(0.5, 0.5, 0.06, M(0x2a4a7a), p[0], 0.75, p[1] + 0.25); });
      box(1.2, 1.9, 0.5, M(0x6f6a62, 0.7), -3.6, 0.95, -D / 2 + 0.5); box(1.2, 1.9, 0.5, M(0x6f6a62, 0.7), -2.3, 0.95, -D / 2 + 0.5);
      box(2.6, 2.2, 0.45, M(0x7a5232, 0.7), 3.2, 1.1, -D / 2 + 0.45);
      for (let i = 0; i < 4; i++) { const fr = new T.Mesh(new T.PlaneGeometry(0.5, 0.38), new T.MeshBasicMaterial({ color: 0xf2eee3 })); fr.position.set(-W / 2 + 0.12, 1.9, -2 + i * 1.0); fr.rotation.y = Math.PI / 2; g.add(fr); box(0.04, 0.46, 0.58, M(0x3a2a1a), -W / 2 + 0.11, 1.9, -2 + i * 1.0); }
    } else {
      box(4.4, 0.07, 1.4, M(0xb8895a, 0.6), 0, 0.76, 0); [[-1.9, -0.55], [1.9, -0.55], [-1.9, 0.55], [1.9, 0.55]].forEach(function (p) { box(0.08, 0.74, 0.08, M(0x6b4a2a), p[0], 0.37, p[1]); });
      const ch = []; for (let i = 0; i < 5; i++) { ch.push({ x: -1.8 + i * 0.9, y: 0, z: 0.55, ry: Math.PI, c: 0x4a4f7a }); ch.push({ x: -1.8 + i * 0.9, y: 0, z: -0.55, c: 0x4a4f7a }); } many(chairGeo(), M(0xffffff, 0.7), ch);
      const lk = []; for (let i = 0; i < 10; i++) lk.push({ x: -W / 2 + 0.4, y: 0.95, z: -D / 2 + 0.6 + i * 0.62, c: i % 2 ? 0x5a6e8a : 0x4c5d75 }); many(new T.BoxGeometry(0.5, 1.9, 0.58), M(0xffffff, 0.5, { metalness: 0.3 }), lk);
      const wb = new T.Mesh(new T.PlaneGeometry(3, 1.2), M(0xf4f4f0, 0.3)); wb.position.set(0, 1.8, -D / 2 + 0.12); g.add(wb);
      const nb = new T.Mesh(new T.PlaneGeometry(2, 1.1), M(0xb8895a, 0.9)); nb.position.set(-3.5, 1.7, -D / 2 + 0.12); g.add(nb);
      box(1.2, 0.8, 0.5, M(0xe8e4dc, 0.5), 3.8, 0.4, -D / 2 + 0.5);
    }
    g.add(new T.HemisphereLight(0xfff6e0, 0x8a7d64, 0.9));
    const p1 = new T.PointLight(0xfff0d0, 0.7, 14); p1.position.set(-1.5, H - 0.3, 0); g.add(p1);
    const p2 = new T.PointLight(0xcfe3ff, 0.8, 12); p2.position.set(W / 2 - 1.5, 2.4, 0); g.add(p2);
    g.userData.size = { W: W, D: D, H: H };
    return g;
  }

  /* ======================= puntos de interés ======================= */
  const SPOTS = {
    fachada:         { m: [-30.4, 8.9, -14], cam: [-62, 10, 8],  tgt: [-30, 4.5, -8] },
    acceso:          { m: [-36, 4.6, 14.5],  cam: [-50, 4, 24],  tgt: [-34, 2, 14] },
    patio:           { m: [10, 2.2, -8],     cam: [4, 36, 46],   tgt: [2, 0, 0] },
    cancha:          { m: [0, 4.4, 0],       cam: [0, 30, 36],   tgt: [0, 0, 0] },
    aulas:           { m: [-18, 10.2, -8],   cam: [6, 9, -4],    tgt: [-18, 4.5, -8], room: 'classroom' },
    direccion:       { m: [-8, 6.4, -18],    cam: [-6, 8, 8],    tgt: [-8, 2.2, -18], room: 'direction' },
    biblioteca:      { m: [3, 10.4, 18],     cam: [4, 11, -8],   tgt: [3, 5, 18], room: 'library' },
    sala_profesores: { m: [18, 5.4, 10],     cam: [-2, 8, 10],   tgt: [18, 2.2, 10], room: 'staff' },
    areas_comunes:   { m: [-16, 3.0, 8],     cam: [-2, 5, 12],   tgt: [-16, 2, 4] },
  };
  const AERIAL = { cam: [56, 88, 80], tgt: [0, 0, 0] };

  /* ======================= motor (render + cámara) ======================= */
  function hasWebGL() { try { const c = document.createElement('canvas'); return !!(global.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl'))); } catch (e) { return false; } }
  function isLowEnd() { const mem = navigator.deviceMemory || 4, cores = navigator.hardwareConcurrency || 4; return mem <= 2 || cores <= 4 || /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent); }
  const ease = function (t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };

  function start(cfg) {
    const T = global.THREE;
    if (!T || !hasWebGL()) { if (cfg.onFallback) cfg.onFallback(); return null; }
    const canvas = cfg.canvas, low = isLowEnd(), mode = cfg.mode || 'tour', mkc = function (w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
    const renderer = new T.WebGLRenderer({ canvas: canvas, antialias: !low, powerPreference: 'default' });
    renderer.setPixelRatio(Math.min(global.devicePixelRatio || 1, low ? 1.25 : 1.75));
    renderer.outputEncoding = T.sRGBEncoding; renderer.toneMapping = T.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.82;
    if (!low) { renderer.shadowMap.enabled = true; renderer.shadowMap.type = T.PCFSoftShadowMap; }
    const aniso = Math.min(low ? 2 : 8, renderer.capabilities.getMaxAnisotropy());
    let envMap = null;
    if (!low) { try { const es = new T.Scene(), tx = makeTextures(T, mkc, 1); es.add(new T.Mesh(new T.SphereGeometry(100, 16, 12), new T.MeshBasicMaterial({ map: tx.sky, side: T.BackSide }))); const pm = new T.PMREMGenerator(renderer); envMap = pm.fromScene(es, 0.02).texture; } catch (e) { envMap = null; } }
    const scene = new T.Scene(); scene.fog = new T.Fog(0xc4d3de, 230, 900);
    const world = build(T, mkc, { low: low, envMap: envMap, aniso: aniso }); scene.add(world);
    const live = world.userData.live, bodies = world.userData.bodies;
    const camera = new T.PerspectiveCamera(48, 1, 0.3, 1400);

    /* --- estados: orbital / caminar / interior --- */
    const cur = { pos: new T.Vector3(), tgt: new T.Vector3() }, want = { pos: new T.Vector3(), tgt: new T.Vector3() };
    const sph = new T.Spherical(), tmp = new T.Vector3();
    let cinematic = false, idle = false, lastInput = 0, paused = false, visible = true, view = 'orbit', cinematicStep = null;
    const walk = { x: -44, z: 14.5, yaw: -Math.PI / 2, pitch: 0 };
    const room = { scene: null, cam: new T.PerspectiveCamera(70, 1, 0.1, 60), yaw: 0, pitch: 0, x: 0, z: 0, size: null, type: null };
    function set(p, t, snap) { want.pos.set(p[0], p[1], p[2]); want.tgt.set(t[0], t[1], t[2]); if (snap) { cur.pos.copy(want.pos); cur.tgt.copy(want.tgt); } }
    function resize() { const w = canvas.clientWidth || canvas.parentElement.clientWidth, h = canvas.clientHeight || canvas.parentElement.clientHeight; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); room.cam.aspect = w / h; room.cam.updateProjectionMatrix(); }
    global.addEventListener('resize', resize); resize();

    const pts = new Map(); let pinch = 0;
    function orbit(dx, dy) { tmp.copy(want.pos).sub(want.tgt); sph.setFromVector3(tmp); sph.theta -= dx * 0.005; sph.phi = Math.min(1.5, Math.max(0.1, sph.phi - dy * 0.005)); want.pos.copy(tmp.setFromSpherical(sph).add(want.tgt)); }
    function zoom(f) { tmp.copy(want.pos).sub(want.tgt); const d = Math.min(170, Math.max(6, tmp.length() * f)); want.pos.copy(tmp.setLength(d).add(want.tgt)); }
    function touched() { lastInput = performance.now(); idle = false; }
    function look(dx, dy, o) { o.yaw -= dx * 0.004; o.pitch = Math.max(-1.2, Math.min(1.2, o.pitch - dy * 0.004)); }
    canvas.style.touchAction = 'none';
    canvas.addEventListener('pointerdown', function (e) { if (cinematic) return; canvas.setPointerCapture(e.pointerId); pts.set(e.pointerId, e); touched(); });
    canvas.addEventListener('pointerup', function (e) { pts.delete(e.pointerId); pinch = 0; });
    canvas.addEventListener('pointercancel', function (e) { pts.delete(e.pointerId); pinch = 0; });
    canvas.addEventListener('pointermove', function (e) {
      if (cinematic || !pts.has(e.pointerId)) return;
      const prev = pts.get(e.pointerId); pts.set(e.pointerId, e); touched();
      const dx = e.clientX - prev.clientX, dy = e.clientY - prev.clientY;
      if (pts.size === 1) { if (view === 'orbit') orbit(dx, dy); else if (view === 'walk') look(dx, dy, walk); else look(dx, dy, room); }
      else if (pts.size === 2 && view === 'orbit') { const a = Array.from(pts.values()), d = Math.hypot(a[0].clientX - a[1].clientX, a[0].clientY - a[1].clientY); if (pinch) zoom(pinch / d); pinch = d; }
    });
    canvas.addEventListener('wheel', function (e) { if (cinematic) return; e.preventDefault(); touched(); if (view === 'orbit') zoom(e.deltaY > 0 ? 1.1 : 0.9); else if (view === 'room') { room.cam.fov = Math.max(40, Math.min(95, room.cam.fov + (e.deltaY > 0 ? 3 : -3))); room.cam.updateProjectionMatrix(); } }, { passive: false });
    const keys = {};
    global.addEventListener('keydown', function (e) { if (!/INPUT|TEXTAREA|SELECT/.test((e.target.tagName || ''))) keys[e.key.toLowerCase()] = true; });
    global.addEventListener('keyup', function (e) { keys[e.key.toLowerCase()] = false; });
    function blocked(x, z) { for (let i = 0; i < bodies.length; i++) { const b = bodies[i]; if (x > b[0] - 0.5 && x < b[1] + 0.5 && z > b[2] - 0.5 && z < b[3] + 0.5) return true; }
      if (Math.abs(x + 36) < 0.5 && !(z > 12.9 && z < 16.1)) return true; if (Math.abs(x) > 80 || Math.abs(z) > 90) return true; if ((Math.abs(z + 34) < 0.5 || Math.abs(z - 34) < 0.5) && x > -36 && x < 34) return true; if (Math.abs(x - 34) < 0.5 && Math.abs(z) < 34) return true; return false; }
    function keyboard(dt) {
      if (cinematic) return; const k = keys; let any = false;
      if (view === 'orbit') { const s = 90 * dt; if (k['arrowleft'] || k['a']) { orbit(-s, 0); any = true; } if (k['arrowright'] || k['d']) { orbit(s, 0); any = true; } if (k['arrowup'] || k['w']) { orbit(0, s * 0.6); any = true; } if (k['arrowdown'] || k['s']) { orbit(0, -s * 0.6); any = true; } if (k['+'] || k['=']) { zoom(0.985); any = true; } if (k['-'] || k['_']) { zoom(1.015); any = true; } }
      else {
        const o = view === 'walk' ? walk : room, sp = (view === 'walk' ? 6.5 : 2.6) * dt * (k['shift'] ? 1.8 : 1);
        let f = 0, s = 0; if (k['w'] || k['arrowup']) f += 1; if (k['s'] || k['arrowdown']) f -= 1; if (k['d']) s += 1; if (k['a']) s -= 1;
        if (k['arrowleft']) o.yaw += 1.6 * dt; if (k['arrowright']) o.yaw -= 1.6 * dt;
        if (f || s) { const nx = o.x + (-Math.sin(o.yaw) * f + Math.cos(o.yaw) * s) * sp, nz = o.z + (-Math.cos(o.yaw) * f - Math.sin(o.yaw) * s) * sp;
          if (view === 'walk') { if (!blocked(nx, o.z)) o.x = nx; if (!blocked(o.x, nz)) o.z = nz; }
          else { const hw = room.size.W / 2 - 0.6, hd = room.size.D / 2 - 0.6; o.x = Math.max(-hw, Math.min(hw, nx)); o.z = Math.max(-hd, Math.min(hd, nz)); } any = true; }
      } if (any) touched();
    }
    function flyTo(p, t) { if (view !== 'orbit') setView('orbit'); set(p, t, false); touched(); }
    function playIntro(done, onProgress) {
      const P = [AERIAL.cam, [10, 60, 62], [-46, 24, 50], [-64, 11, 22], [-58, 8, 8]].map(function (a) { return new T.Vector3(a[0], a[1], a[2]); });
      const Q = [AERIAL.tgt, [-8, 0, 0], [-26, 3, 4], [-30, 4.5, -2], [-30, 4.8, -8]].map(function (a) { return new T.Vector3(a[0], a[1], a[2]); });
      const cp = new T.CatmullRomCurve3(P, false, 'catmullrom', 0.5), ct = new T.CatmullRomCurve3(Q, false, 'catmullrom', 0.5), dur = low ? 7500 : 10000; let t0 = null; cinematic = true;
      cinematicStep = function (now) { if (t0 === null) t0 = now; const u = Math.min(1, (now - t0) / dur), e = ease(u); cp.getPoint(e, cur.pos); ct.getPoint(e, cur.tgt); want.pos.copy(cur.pos); want.tgt.copy(cur.tgt); if (onProgress) onProgress(u); if (u >= 1) { cinematic = false; cinematicStep = null; idle = true; lastInput = performance.now(); if (done) done(); } };
    }
    function skip() { if (cinematic) { cinematic = false; cinematicStep = null; } set([-58, 8, 8], [-30, 4.8, -8], true); idle = true; lastInput = performance.now(); if (cfg.onSkip) cfg.onSkip(); }

    /* --- cambio de vista --- */
    function setView(v) {
      view = v; touched();
      if (cfg.onView) cfg.onView(v);
      if (v === 'walk') { camera.fov = 70; camera.updateProjectionMatrix(); } else { camera.fov = 48; camera.updateProjectionMatrix(); }
    }
    function walkMode(on) { if (on) { walk.x = -44; walk.z = 14.5; walk.yaw = -Math.PI / 2; walk.pitch = 0; setView('walk'); } else { setView('orbit'); set([-58, 8, 8], [-30, 4.8, -8], true); } }
    function enterRoom(type) {
      if (!room.scene || room.type !== type) { if (room.scene) { room.scene.traverse(function (o) { if (o.geometry) o.geometry.dispose(); }); } room.scene = new T.Scene(); room.scene.background = new T.Color(0x20252e); const g = buildRoom(T, mkc, type); room.scene.add(g); room.size = g.userData.size; room.type = type; }
      room.x = -room.size.W / 2 + 1.3; room.z = room.size.D / 2 - 1.0; room.yaw = -0.5; room.pitch = -0.04; room.cam.fov = 70; room.cam.updateProjectionMatrix(); setView('room');
    }
    function exitRoom() { setView('orbit'); }

    /* --- marcadores --- */
    const markers = [];
    function buildMarkers(points, host, onPick) {
      points.forEach(function (p) {
        const s = SPOTS[p.key]; if (!s) return;
        const el = document.createElement('button'); el.type = 'button'; el.className = 'tour-marker'; el.setAttribute('aria-label', p.title); el.innerHTML = '<span>' + (p.order || '') + '</span><em>' + p.title + '</em>';
        el.addEventListener('click', function () { flyTo(s.cam, s.tgt); onPick(p); }); host.appendChild(el); markers.push({ el: el, v: new T.Vector3(s.m[0], s.m[1], s.m[2]) });
      });
    }
    function placeMarkers() {
      if (!markers.length) return; const hide = view !== 'orbit', w = canvas.clientWidth, h = canvas.clientHeight;
      markers.forEach(function (m) { if (hide) { m.el.style.display = 'none'; return; } tmp.copy(m.v).project(camera); const vis = tmp.z < 1 && tmp.z > -1 && Math.abs(tmp.x) < 1.05 && Math.abs(tmp.y) < 1.05; m.el.style.display = vis ? '' : 'none'; if (vis) m.el.style.transform = 'translate(' + ((tmp.x * 0.5 + 0.5) * w) + 'px,' + ((-tmp.y * 0.5 + 0.5) * h) + 'px) translate(-50%,-100%)'; });
    }

    /* --- bucle --- */
    let last = performance.now(), tt = 0;
    function frame(now) {
      if (paused || !visible || document.hidden) { last = now; global.requestAnimationFrame(frame); return; }
      const dt = Math.min(0.05, (now - last) / 1000); last = now; tt += dt;
      if (live.flag) { const f = live.flag, p = f.mesh.geometry.attributes.position; for (let i = 0; i < p.count; i++) { const x = f.base[i * 3] + 1.2; p.setZ(i, Math.sin(x * 2.6 - tt * 3.2) * 0.12 * (x / 2.4)); } p.needsUpdate = true; }
      live.clouds.forEach(function (c, i) { c.position.x += dt * (1.2 + i * 0.15); if (c.position.x > 380) c.position.x = -380; });
      if (cinematic && cinematicStep) cinematicStep(now);
      else {
        keyboard(dt);
        if (view === 'orbit') {
          if (idle && mode === 'intro' && now - lastInput > 2500) { tmp.copy(want.pos).sub(want.tgt); sph.setFromVector3(tmp); sph.theta += dt * 0.04; want.pos.copy(tmp.setFromSpherical(sph).add(want.tgt)); }
          cur.pos.lerp(want.pos, 0.07); cur.tgt.lerp(want.tgt, 0.07);
        }
      }
      if (view === 'orbit') { camera.position.copy(cur.pos); camera.lookAt(cur.tgt); renderer.render(scene, camera); }
      else if (view === 'walk') { camera.position.set(walk.x, 1.7, walk.z); camera.rotation.order = 'YXZ'; camera.rotation.set(walk.pitch, walk.yaw, 0); renderer.render(scene, camera); }
      else if (room.scene) { room.cam.position.set(room.x, 1.55, room.z); room.cam.rotation.order = 'YXZ'; room.cam.rotation.set(room.pitch, room.yaw, 0); renderer.render(room.scene, room.cam); }
      placeMarkers(); global.requestAnimationFrame(frame);
    }
    if ('IntersectionObserver' in global) new IntersectionObserver(function (en) { visible = en[0].isIntersecting; }).observe(canvas);
    set(AERIAL.cam, AERIAL.tgt, true); global.requestAnimationFrame(frame);
    return {
      playIntro: playIntro, skip: skip, flyTo: flyTo, buildMarkers: buildMarkers, low: low, spots: SPOTS, resize: resize,
      aerial: function () { flyTo(AERIAL.cam, AERIAL.tgt); }, snapTo: function (p, t) { if (view !== 'orbit') setView('orbit'); set(p, t, true); },
      walk: walkMode, enterRoom: enterRoom, exitRoom: exitRoom, view: function () { return view; },
      pause: function () { paused = true; }, resume: function () { paused = false; },
      debugWalk: function (x, z, yaw) { walk.x = x; walk.z = z; walk.yaw = yaw; walk.pitch = 0; setView('walk'); },
    };
  }

  const api = { build: build, buildRoom: buildRoom, start: start, SPOTS: SPOTS, hasWebGL: hasWebGL };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else global.GloriosoScene = api;
})(typeof window !== 'undefined' ? window : globalThis);
