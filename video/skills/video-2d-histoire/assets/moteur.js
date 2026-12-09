// Moteur des vidéos 2D (skill video-2d-histoire). Assemblé par scripts/video.py dans page.html, AVANT
// histoire.js. Rendu image par image : rien ne bouge seul, tout est calculé par renderAt(t).
// histoire.js appelle HISTOIRE({...}) ; les outils de dessin (E, TR, seg, visage…) sont globaux.
(function () {
"use strict";
const NS = "http://www.w3.org/2000/svg";
const INK = "#24212B";
const DECALAGE_VOIX = 0.15;   // la voix d'une phrase démarre 0,15 s après son début (video.py, même valeur)
const GAP = 0.4;              // silence entre deux phrases
const ENTREE = 0.35;          // début de scène avant la première phrase
const FONDU = 0.35;           // fondu entre deux scènes

// ------------------------------------------------------------------ outils de base
function E(tag, a, p) { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; }
const TR = (el, s) => el.setAttribute("transform", s);
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const sm = (x) => x * x * (3 - 2 * x);
const lerp = (a, b, p) => a + (b - a) * p;
const back = (x) => { const c = 1.7; x = clamp(x) - 1; return 1 + (c + 1) * x * x * x + c * x * x; };
const wrap = (x, w) => ((x % w) + w) % w;
const cligne = (t, ph = 0) => ((t + ph) % 3.3) < 0.12;
const bosse = (t, a, b) => Math.sin(seg(t, a, b) * Math.PI);   // 0 -> 1 -> 0 entre a et b
function alea(graine = 7) { let s = graine; return () => (s = (s * 16807) % 2147483647) / 2147483647; }

// ------------------------------------------------------------------ visage réutilisable
// Origine = milieu des deux yeux ; taille pensée pour un corps de ~300 px de large (option s).
const HUMEURS = {
  content: {b: ["M-88 -62 Q-58 -82 -28 -64", "M28 -64 Q58 -82 88 -62"], m: "M-44 60 Q0 114 44 60 Z", mf: "#7B2D3A", pr: 16},
  reveur: {b: ["M-88 -72 Q-58 -90 -28 -74", "M28 -74 Q58 -90 88 -72"], m: "M-26 66 Q0 84 26 66", mf: "none", pr: 16},
  decide: {b: ["M-90 -74 L-30 -50", "M30 -50 L90 -74"], m: "M-30 70 L30 70", mf: "none", pr: 14},
  agace: {b: ["M-90 -52 L-28 -52", "M28 -52 L90 -52"], m: "M-30 74 Q0 62 30 74", mf: "none", pr: 14, paupiere: .5},
  fixe: {b: ["M-88 -70 L-30 -70", "M30 -70 L88 -70"], m: "M-20 70 L20 70", mf: "none", pr: 8},
  panique: {b: ["M-88 -52 L-32 -76", "M32 -76 L88 -52"], m: "M-22 70 Q-22 46 0 46 Q22 46 22 70 Q22 94 0 94 Q-22 94 -22 70 Z", mf: "#7B2D3A", pr: 8, sueur: 1},
  triste: {b: ["M-86 -56 L-30 -72", "M30 -72 L86 -56"], m: "M-30 82 Q0 58 30 82", mf: "none", pr: 13},
};
function visage(p, o = {}) {
  const g = E("g", {}, p);
  const ecart = o.ecart || 56;
  if (o.joues !== false) [-1, 1].forEach((sx) => E("circle", {cx: sx * 100, cy: 48, r: 20, fill: "#FF8FA3", opacity: .55}, g));
  const yeux = [-1, 1].map((sx) => {
    const y = E("g", {transform: `translate(${sx * ecart} 0)`}, g);
    const dedans = E("g", {}, y);
    E("ellipse", {rx: 33, ry: 40, fill: "#fff", stroke: INK, "stroke-width": 7}, dedans);
    const pu = E("g", {}, dedans);
    const pc = E("circle", {r: 16, fill: INK}, pu);
    E("circle", {cx: -5, cy: -6, r: 5, fill: "#fff"}, pu);
    return {dedans, pu, pc};
  });
  const sourcils = [0, 1].map(() => E("path", {stroke: INK, "stroke-width": 10, "stroke-linecap": "round", fill: "none"}, g));
  const bouche = E("path", {stroke: INK, "stroke-width": 8, "stroke-linecap": "round", "stroke-linejoin": "round"}, g);
  const sueur = E("path", {d: "M150 -90 Q132 -54 150 -44 Q168 -54 150 -90 Z", fill: "#7FD0FF", stroke: INK, "stroke-width": 5}, g);
  return {g, set(e = {}) {
    // e : {humeur, regard: [-1..1, -1..1], t (pour cligner), x, y, s}
    const h = HUMEURS[e.humeur || "content"] || HUMEURS.content;
    TR(g, `translate(${e.x ?? o.x ?? 0} ${e.y ?? o.y ?? 0}) scale(${e.s ?? o.s ?? 1})`);
    sourcils.forEach((b, k) => b.setAttribute("d", h.b[k]));
    bouche.setAttribute("d", h.m); bouche.setAttribute("fill", h.mf);
    const r = e.regard || [0, 0], f = (e.t !== undefined && cligne(e.t, o.phase || 0)) ? .1 : 1;
    yeux.forEach((y) => { TR(y.dedans, `scale(1 ${f * (h.paupiere || 1)})`); y.pc.setAttribute("r", h.pr); TR(y.pu, `translate(${r[0] * 13} ${r[1] * 15})`); });
    sueur.setAttribute("opacity", h.sueur ? 1 : 0);
  }};
}

// ------------------------------------------------------------------ petits éléments
function nuage(p, x, y, s = 1, fill = "#fff") {
  const g = E("g", {transform: `translate(${x} ${y}) scale(${s})`}, p);
  [[-60, 10, 50], [0, -20, 62], [60, 8, 48], [0, 22, 50]].forEach(([cx, cy, r]) => E("circle", {cx, cy, r, fill}, g));
  return g;
}
// Bulle de dialogue centrée en (0,0), queue vers (qx, qy) sous la bulle. Le contenu s'ajoute dans .g.
function bulle(p, l, h, qx, qy) {
  const g = E("g", {}, p), r = 30, w = l / 2, hh = h / 2;
  const bx = clamp(qx, -w + r + 30, w - r - 30);
  E("path", {d: `M${-w + r} ${-hh} L${w - r} ${-hh} Q${w} ${-hh} ${w} ${-hh + r} L${w} ${hh - r} Q${w} ${hh} ${w - r} ${hh} L${bx + 28} ${hh} L${qx} ${qy} L${bx - 28} ${hh} L${-w + r} ${hh} Q${-w} ${hh} ${-w} ${hh - r} L${-w} ${-hh + r} Q${-w} ${-hh} ${-w + r} ${-hh} Z`,
    fill: "#fff", stroke: INK, "stroke-width": 8, "stroke-linejoin": "round"}, g);
  return g;
}
// Éclat (étincelle, choc) : set(p) avec p de 0 à 1.
function eclat(p, couleur = "#FFC21A") {
  const g = E("g", {}, p);
  for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4; E("path", {d: `M${Math.cos(a) * 30} ${Math.sin(a) * 30} L${Math.cos(a) * 70} ${Math.sin(a) * 70}`, stroke: couleur, "stroke-width": 10, "stroke-linecap": "round"}, g); }
  return {g, set(x, y, pr) { g.setAttribute("opacity", pr > 0 && pr < 1 ? 1 - pr : 0); TR(g, `translate(${x} ${y}) scale(${.5 + pr})`); }};
}
// Texte dans le dessin (panneau, enseigne), police des sous-titres.
function texte(p, x, y, contenu, taille = 50, couleur = "#fff", ancre = "middle") {
  const t = E("text", {x, y, "font-size": taille, "font-family": "Titre, Arial Black, sans-serif", "font-weight": 900, fill: couleur, "text-anchor": ancre}, p);
  t.textContent = contenu;
  return t;
}
// Position d'un élément dans le repère d'un groupe (accrocher un fil, une bulle, un objet tenu).
function position(el, g) { const m = g.getCTM().inverse().multiply(el.getCTM()); return [m.e, m.f]; }

// Outils globaux pour commun.js et histoire.js (aussi rangés dans V).
window.V = {E, TR, clamp, seg, sm, lerp, back, wrap, cligne, bosse, alea, INK, visage, HUMEURS, nuage, bulle, eclat, texte, position};
Object.assign(window, V);

// ------------------------------------------------------------------ histoire, minutage, rendu
let DEF = null;
window.HISTOIRE = (d) => { DEF = d; };

V.demarrer = function () {
  if (!DEF) throw new Error("histoire.js doit appeler HISTOIRE({...})");
  if (!Array.isArray(DEF.scenes) || !DEF.scenes.length) throw new Error("HISTOIRE : scenes vide");
  // Durées de la voix (video.py) ; si elles ne correspondent plus aux phrases : durées estimées.
  const nb = DEF.scenes.reduce((n, sc) => n + (sc.phrases || []).length, 0);
  const VOIX = window.VOIX && window.VOIX.length === nb ? window.VOIX : null;
  const PHRASES = []; let T = 0;
  DEF.scenes.forEach((sc, n) => {
    if (typeof sc.construire !== "function") throw new Error(`scène ${n} : construire(g, sc) manquant`);
    sc.s = T; sc.c = []; sc.v = []; let t = ENTREE;
    (sc.phrases || []).forEach((ph) => {
      const o = typeof ph === "string" ? {texte: ph} : ph;
      if (!o.texte || !o.texte.trim()) throw new Error(`scène ${n} : phrase vide`);
      const i = PHRASES.length;
      const v = VOIX ? VOIX[i] : o.texte.split(/\s+/).length * .36 + .4;
      if (!(v > 0)) throw new Error(`durée de voix absente pour la phrase ${i} : relancer video.py voix`);
      sc.c.push(t); sc.v.push(v);
      PHRASES.push({texte: o.texte, s: sc.s + t, v, i, sc, sous_titre: o.sous_titre !== false});
      t += v + DECALAGE_VOIX + GAP + (o.pause || 0);
    });
    sc.d = t + (sc.fin ?? .5); sc.e = sc.s + sc.d; T = sc.e;
    // Instant (temps de la scène) où la phrase i est dite à la fraction f (0 = premier mot, 1 = fin).
    sc.a = (i, f = 0) => sc.c[i] + DECALAGE_VOIX + sc.v[i] * f;
  });

  // Mots des sous-titres : instant estimé au prorata des lettres, pauses sur la ponctuation ;
  // groupes de 3 mots au plus, coupés à la ponctuation.
  PHRASES.forEach((c) => {
    const ws = c.texte.replace(/\s+([:;!?»])/g, " $1").replace(/([«])\s+/g, "$1 ").split(/\s+/);
    const poids = ws.map((w) => w.length + 1 + (/[,:;]$/.test(w) ? 4 : /[.!?…]$/.test(w) ? 6 : 0));
    const tot = poids.reduce((a, b) => a + b); let acc = 0;
    c.mots = ws.map((w, k) => { const st = c.s + DECALAGE_VOIX + c.v * acc / tot; acc += poids[k]; return {w, st}; });
    const groupes = []; let gr = [];
    ws.forEach((w, k) => {
      gr.push(k);
      if (gr.length === 3 || /[,.:;!?…]$/.test(w) || (gr.length === 2 && (w.length + ws[gr[0]].length) > 15)) { groupes.push(gr); gr = []; }
    });
    if (gr.length) groupes.push(gr);
    c.groupes = groupes;
  });

  const svg = document.getElementById("svg");
  DEF.scenes.forEach((sc) => { sc.g = E("g", {}, svg); sc.maj = sc.construire(sc.g, sc); if (typeof sc.maj !== "function") throw new Error("construire doit renvoyer une fonction (lt, t) => {...}"); });
  const noir = E("rect", {width: 1080, height: 1920, fill: "#000", opacity: 0}, svg);
  const sub = document.getElementById("sub"), bandeau = document.getElementById("bandeau");
  const partie = DEF.partie || 1, parties = DEF.parties || 1;
  let dernier = "";

  function sousTitres(t) {
    let c = null; for (const x of PHRASES) if (t >= x.s + .05) c = x;
    if (!c || !c.sous_titre || t > c.sc.e) { sub.style.opacity = 0; return; }
    let k = 0; c.mots.forEach((w, j) => { if (t >= w.st - .04) k = j; });
    const gr = c.groupes.find((a) => a.includes(k));
    const cle = c.i + ":" + k;
    if (cle !== dernier) { sub.innerHTML = gr.map((j) => `<span class="${j === k ? "on" : ""}">${c.mots[j].w}</span>`).join(" "); dernier = cle; }
    const p = seg(t, c.mots[gr[0]].st - .06, c.mots[gr[0]].st + .1);
    sub.style.opacity = 1; sub.style.transform = `scale(${lerp(.8, 1, back(p))})`;
  }
  // Série : « Partie 1/3 » au début, « Suite : partie 2 » à la fin.
  function bandeauSerie(t) {
    if (parties < 2) return;
    let txt = "", o = 0;
    if (t < 3.2) { txt = `PARTIE <b>${partie}/${parties}</b>`; o = Math.min(seg(t, 0, .3), 1 - seg(t, 2.8, 3.2)); }
    else if (partie < parties && t > T - 3) { txt = `SUITE : PARTIE <b>${partie + 1}</b>`; o = seg(t, T - 3, T - 2.6) * (1 - seg(t, T - .6, T)); }
    if (bandeau.dataset.txt !== txt) { bandeau.innerHTML = txt ? `<span>${txt}</span>` : ""; bandeau.dataset.txt = txt; }
    bandeau.style.opacity = o;
  }

  window.renderAt = function (t) {
    DEF.scenes.forEach((sc, i) => {
      const vis = t >= sc.s && (t < sc.e + FONDU || i === DEF.scenes.length - 1);
      sc.g.style.visibility = vis ? "visible" : "hidden";
      sc.g.style.opacity = vis ? (i === 0 ? 1 : sm(seg(t, sc.s, sc.s + FONDU))) : 0;
      if (vis) sc.maj(t - sc.s, t);
    });
    sousTitres(t);
    bandeauSerie(t);
    noir.setAttribute("opacity", sm(seg(t, T - .7, T)));
  };
  window.TOTAL = T;
  window.DECALAGE_VOIX = DECALAGE_VOIX;
  window.VOIX_UTILISEE = VOIX !== null;
  window.PHRASES = PHRASES.map((c) => ({texte: c.texte, s: c.s, v: c.v}));
  window.CONFIG = {titre: DEF.titre || "", partie, parties, voix: DEF.voix || "fr-FR-RemyMultilingualNeural", debit: DEF.debit || "+0%", dire: DEF.dire || []};

  const q = new URLSearchParams(location.search);
  if (q.has("t")) renderAt(+q.get("t"));
  else if (!q.has("capture")) { const t0 = performance.now(); (function boucle() { renderAt(((performance.now() - t0) / 1000) % T); requestAnimationFrame(boucle); })(); }
};
})();
