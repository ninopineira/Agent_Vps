// Moteur des vidéos 2D (skill video-2d-histoire). Assemblé par scripts/video.py dans page.html, AVANT
// histoire.js. Rendu image par image : rien ne bouge seul, tout est calculé par renderAt(t).
// histoire.js appelle HISTOIRE({...}) ; les outils de dessin (E, TR, seg, visage…) sont globaux.
(function () {
"use strict";
const NS = "http://www.w3.org/2000/svg";
const INK = "#1F1A17";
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
// Texte dans le dessin (étiquette, titre), en Fira Sans ; Montserrat (« Titre ») pour les symboles absents.
function texte(p, x, y, contenu, taille = 50, couleur = INK, ancre = "middle", poids = 700) {
  const t = E("text", {x, y, "font-size": taille, "font-family": "Fira Sans, Titre, sans-serif", "font-weight": poids, fill: couleur, "text-anchor": ancre}, p);
  t.textContent = contenu;
  return t;
}
// Position d'un élément dans le repère d'un groupe (accrocher un fil, une bulle, un objet tenu).
function position(el, g) { const m = g.getCTM().inverse().multiply(el.getCTM()); return [m.e, m.f]; }

// ------------------------------------------------------------------ style « motion design »
// Palette : fond clair, encre foncée, un accent ; chaque couleur garde le même sens dans toute la vidéo.
const PAL = {fond: "#FAF9F7", surface: "#FFFFFF", gris: "#F4F1ED", encre: INK, doux: "#5B524B", bord: "#E7E2DC",
  accent: "#B5441B", accentPale: "#FBEDE6", ocre: "#E0A526", ocrePale: "#FDF3DC", vert: "#1E7A43", vertPale: "#EFF8F1",
  bleu: "#2F6FB5", bleuPale: "#E8F0FA", rouge: "#C2412D", violet: "#6D4AA8"};
// Cadre : rectangle blanc à bord foncé et ombre décalée (carte, encadré, graphique).
function cadre(p, x, y, l, h, o = {}) {
  const g = E("g", {}, p), r = o.r ?? 20;
  E("rect", {x, y: y + 7, width: l, height: h, rx: r, fill: "rgba(31,26,23,.08)"}, g);
  E("rect", {x, y, width: l, height: h, rx: r, fill: o.fond || PAL.surface, stroke: INK, "stroke-width": 3}, g);
  return g;
}
// Pastille (étiquette arrondie) centrée en (x, y) ; o : {fond, bord, couleur, taille}.
function pastille(p, x, y, contenu, o = {}) {
  const s = o.taille || 30, l = contenu.length * s * .55 + s * 1.6, g = E("g", {transform: `translate(${x} ${y})`}, p);
  E("rect", {x: -l / 2, y: -s * .95, width: l, height: s * 1.9, rx: s * .95, fill: o.fond || PAL.surface, stroke: o.bord || INK, "stroke-width": 3}, g);
  texte(g, 0, s * .35, contenu, s, o.couleur || INK, "middle", 500);
  return g;
}

// ------------------------------------------------------------------ présentateur (en bas de l'image)
// Personnage plat, à partir de la poitrine : bouche calée sur la voix, clignements, gestes par phrase.
const PEAU = "#F1C7A5", PEAU_OMBRE = "#DDA582", CHEVEUX = "#2A1D16", REFLET = "#4D372A", TSHIRT = "#FFFFFF", PLI = "#E4DED6";
// Bras : [angle du bras, angle de l'avant-bras] en degrés depuis la verticale basse, positifs vers l'extérieur.
const POSES = {
  neutre: {d: [12, -20, "paume"], g: [12, -20, "paume"]},
  explique: {d: [24, -105, "paume"], g: [24, -105, "paume"]},
  ouvert: {d: [44, 118, "paume"], g: [44, 118, "paume"]},
  montre: {d: [140, 165, "index"], g: [16, -70, "paume"], tete: -4, regard: [.7, -.9]},
  doigt: {d: [22, 172, "index"], g: [14, -50, "paume"], tete: 2},
  question: {d: [30, 82, "paume"], g: [30, 82, "paume"], tete: 7, sourcils: 1},
  joie: {d: [150, 176, "paume"], g: [150, 176, "paume"], sourcils: 1},
};
const EPAULE = [180, -262], BRAS = 178, AVANT_BRAS = 165;
function presentateur(p) {
  const root = E("g", {}, p);
  E("path", {d: "M-40 -430 L-40 -300 L40 -300 L40 -430 Z", fill: PEAU, stroke: INK, "stroke-width": 5}, root);
  E("path", {d: "M-38 -372 Q0 -342 38 -372 L38 -318 L-38 -318 Z", fill: PEAU_OMBRE}, root);
  E("path", {d: "M-232 80 L-224 -190 Q-220 -256 -174 -280 L-72 -318 Q0 -280 72 -318 L174 -280 Q220 -256 224 -190 L232 80 Z", fill: TSHIRT, stroke: INK, "stroke-width": 5, "stroke-linejoin": "round"}, root);
  E("path", {d: "M-150 -130 Q-140 -50 -156 60 M144 -120 Q154 -40 146 60 M-36 -200 Q-20 -130 -42 -30 M54 -150 Q64 -80 50 0", stroke: PLI, "stroke-width": 7, fill: "none", "stroke-linecap": "round"}, root);
  E("path", {d: "M-66 -308 Q0 -268 66 -308", stroke: PLI, "stroke-width": 9, fill: "none", "stroke-linecap": "round"}, root);
  E("path", {d: "M-72 -318 Q0 -280 72 -318", stroke: INK, "stroke-width": 5, fill: "none", "stroke-linecap": "round"}, root);
  // Bras d'un seul trait (épaule, coude, main) devant le t-shirt : contour puis peau, joints arrondis,
  // puis la manche courte par-dessus.
  const bras = [1, -1].map((s) => {
    const g = E("g", {}, root), trait = (c, l) => E("path", {stroke: c, "stroke-width": l, fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round"}, g);
    const b = {s, o1: trait(INK, 72), p1: trait(PEAU, 62), m2: E("path", {fill: TSHIRT}, g), m1: trait(INK, 5), main: E("g", {}, g)};
    // deux mains dessinées une fois, l'une ou l'autre visible : paume ouverte, index tendu
    const doigts = (gr, l) => (d) => E("path", {d, stroke: l ? PEAU : INK, "stroke-width": l ? 18 : 28, "stroke-linecap": "round", fill: "none"}, gr);
    b.paume = E("g", {}, b.main); b.index = E("g", {}, b.main);
    [0, 1].forEach((l) => {
      [["M-24 50 L-31 108"], ["M-8 54 L-10 120"], ["M8 54 L10 118"], ["M23 50 L29 104"], ["M30 22 L60 52"]].forEach(([d]) => doigts(b.paume, l)(d));
      E("ellipse", {cy: 34, rx: l ? 37 : 42, ry: l ? 39 : 44, fill: l ? PEAU : INK}, b.paume);
      // index tendu du côté du pouce, les trois autres doigts repliés sur le poing
      doigts(b.index, l)("M22 48 L24 128");
      E("ellipse", {cy: 34, rx: l ? 35 : 40, ry: l ? 35 : 40, fill: l ? PEAU : INK}, b.index);
      [[-24, 62], [-8, 68], [8, 68]].forEach(([cx, cy]) => E("circle", {cx, cy, r: l ? 11 : 15, fill: l ? PEAU : INK}, b.index));
      doigts(b.index, l)("M34 30 L12 50");
    });
    return b;
  });
  const tete = E("g", {}, root);
  [-1, 1].forEach((s) => { E("ellipse", {cx: s * 116, cy: 4, rx: 22, ry: 34, fill: PEAU, stroke: INK, "stroke-width": 5}, tete); E("path", {d: `M${s * 110} -12 Q${s * 124} 4 ${s * 110} 22`, stroke: PEAU_OMBRE, "stroke-width": 6, fill: "none"}, tete); });
  E("path", {d: "M-112 -60 C-116 40 -76 138 0 150 C76 138 116 40 112 -60 C110 -150 -110 -150 -112 -60 Z", fill: PEAU, stroke: INK, "stroke-width": 5}, tete);
  // Cheveux bruns, raie au milieu : deux rideaux ondulés qui s'écartent sur le front jusqu'aux tempes,
  // volume moyen sur le dessus, côtés jusqu'en haut des oreilles, quelques mèches rebelles.
  E("path", {d: "M-30 -122 Q0 -170 30 -122 Z", fill: PEAU}, tete);   // peau visible sous la raie
  E("path", {d: "M0 -150 C-10 -118 -34 -118 -56 -100 C-76 -84 -80 -66 -100 -58 C-110 -50 -108 -30 -112 -2 L-130 -8 C-150 -56 -150 -124 -124 -170 C-108 -200 -80 -214 -56 -214 C-40 -234 -16 -238 0 -226 C16 -238 44 -236 58 -216 C84 -216 110 -200 124 -170 C150 -124 150 -56 130 -8 L112 -2 C108 -30 110 -50 100 -58 C80 -66 76 -84 56 -100 C34 -118 10 -118 0 -150 Z", fill: CHEVEUX, stroke: INK, "stroke-width": 5, "stroke-linejoin": "round"}, tete);
  E("path", {d: "M0 -152 Q-3 -190 2 -226", stroke: INK, "stroke-width": 4, fill: "none", "stroke-linecap": "round"}, tete);
  E("path", {d: "M-8 -204 Q-44 -198 -72 -162 Q-92 -134 -110 -112 M-10 -166 Q-38 -152 -62 -118 M8 -204 Q46 -198 74 -162 Q94 -134 112 -112 M10 -166 Q40 -152 64 -118", stroke: REFLET, "stroke-width": 7, fill: "none", "stroke-linecap": "round"}, tete);
  E("path", {d: "M-100 -58 Q-122 -52 -124 -34 M100 -58 Q122 -54 126 -36", stroke: CHEVEUX, "stroke-width": 8, fill: "none", "stroke-linecap": "round"}, tete);
  const sourcils = E("g", {}, tete);
  [-1, 1].forEach((s) => E("path", {d: `M${s * 86} -52 Q${s * 58} -72 ${s * 24} -60`, stroke: CHEVEUX, "stroke-width": 13, fill: "none", "stroke-linecap": "round"}, sourcils));
  const yeux = [-1, 1].map((s) => {
    const g = E("g", {transform: `translate(${s * 52} -18)`}, tete), d = E("g", {}, g);
    const forme = "M-27 1 Q0 -21 27 1 Q0 17 -27 1 Z", id = `pres-oeil-${s}`;
    E("path", {d: forme}, E("clipPath", {id}, g));
    E("path", {d: forme, fill: "#fff"}, d);
    const iris = E("g", {"clip-path": `url(#${id})`}, d), pi = E("g", {}, iris);
    E("circle", {r: 12, fill: "#5A3A26"}, pi); E("circle", {r: 6, fill: INK}, pi); E("circle", {cx: -4, cy: -4, r: 3, fill: "#fff"}, pi);
    E("path", {d: forme, fill: "none", stroke: INK, "stroke-width": 4}, d);
    E("path", {d: "M-29 0 Q0 -23 29 0", stroke: INK, "stroke-width": 7, fill: "none", "stroke-linecap": "round"}, d);
    return {d, pi};
  });
  E("path", {d: "M-4 -6 Q-16 36 -6 48 Q6 56 20 46", stroke: INK, "stroke-width": 5, fill: "none", "stroke-linecap": "round"}, tete);
  E("path", {d: "M-26 126 Q0 116 26 126 Q22 150 0 157 Q-22 150 -26 126 Z M-8 110 Q0 106 8 110 L3 120 L-3 120 Z", fill: CHEVEUX}, tete);
  const bouche = E("path", {stroke: INK, "stroke-width": 5, "stroke-linecap": "round", "stroke-linejoin": "round"}, tete);
  const dents = E("path", {fill: "#fff"}, tete);
  E("path", {d: "M-46 82 Q-22 66 0 73 Q22 66 46 82 Q22 77 0 81 Q-22 77 -46 82 Z", fill: CHEVEUX, stroke: CHEVEUX, "stroke-width": 3, "stroke-linejoin": "round"}, tete);

  const posBras = (b, a, f, t, parle) => {
    const r = Math.PI / 180, S = [b.s * EPAULE[0], EPAULE[1]];
    const fb = f + parle * 7 * Math.sin(t * 2.6 + b.s);   // l'avant-bras accompagne la parole
    const C = [S[0] + b.s * Math.sin(a * r) * BRAS, S[1] + Math.cos(a * r) * BRAS];
    const dx = b.s * Math.sin(fb * r), dy = Math.cos(fb * r), M = [C[0] + dx * AVANT_BRAS, C[1] + dy * AVANT_BRAS];
    const l = `M${S[0]} ${S[1]} L${C[0]} ${C[1]} L${M[0]} ${M[1]}`;
    b.o1.setAttribute("d", l); b.p1.setAttribute("d", l);
    // manche courte : trapèze le long du bras, contour sur les côtés et l'ourlet seulement
    const u = [b.s * Math.sin(a * r), Math.cos(a * r)], n = [-u[1], u[0]], P = (k, w) => `${S[0] + u[0] * k + n[0] * w} ${S[1] + u[1] * k + n[1] * w}`;
    const manche = `M${P(-34, 0)} Q${P(-34, 44)} ${P(0, 45)} L${P(92, 48)} L${P(92, -48)} L${P(0, -45)} Q${P(-34, -44)} ${P(-34, 0)} Z`;
    b.m2.setAttribute("d", manche); b.m1.setAttribute("d", manche);
    TR(b.main, `translate(${M[0] - dx * 12} ${M[1] - dy * 12}) rotate(${Math.atan2(dy, dx) * 180 / Math.PI - 90}) scale(${b.s * .82} .82)`);
  };
  return {root, set(e) {
    // e : {x, y, s, t, o (ouverture de la bouche 0..1), pose: {d, g, tete, regard, sourcils}}
    const o = clamp(((e.o || 0) - .1) / .7), q = e.pose, t = e.t;
    TR(root, `translate(${e.x} ${e.y + 3 * Math.sin(t * 1.7)}) scale(${e.s})`);
    bras.forEach((b) => { const [a, f, main] = b.s > 0 ? q.d : q.g; posBras(b, a, f, t, e.parle || 0); b.paume.setAttribute("opacity", main === "paume" ? 1 : 0); b.index.setAttribute("opacity", main === "index" ? 1 : 0); });
    TR(tete, `translate(0 ${-470 - 5 * o}) rotate(${(q.tete || 0) + 1.5 * Math.sin(t * .9)} 0 150) scale(1.2)`);
    TR(sourcils, `translate(0 ${-9 * (q.sourcils || 0) - 4 * o})`);
    const rg = q.regard || [0, 0], f = cligne(t, .4) ? .1 : 1;
    yeux.forEach((y) => { TR(y.d, `scale(1 ${f})`); TR(y.pi, `translate(${rg[0] * 9} ${rg[1] * 5})`); });
    if (o < .04) { bouche.setAttribute("d", "M-34 94 Q0 110 34 94"); bouche.setAttribute("fill", "none"); dents.setAttribute("d", ""); }
    else {
      bouche.setAttribute("d", `M-34 92 Q0 100 34 92 Q0 ${98 + 56 * o} -34 92 Z`); bouche.setAttribute("fill", "#6B2626");
      const h = Math.min(9, 16 * o); dents.setAttribute("d", `M-27 95 Q0 101 27 95 L25 ${95 + h} Q0 ${100 + h} -25 ${95 + h} Z`);
    }
  }};
}
// Mélange de deux poses (p de 0 à 1) ; la forme de la main bascule à mi-chemin.
function melangePose(A, B, p) {
  const m = (u, v) => [lerp(u[0], v[0], p), lerp(u[1], v[1], p), p < .5 ? u[2] : v[2]], n = (u, v) => lerp(u || 0, v || 0, p);
  const ra = A.regard || [0, 0], rb = B.regard || [0, 0];
  return {d: m(A.d, B.d), g: m(A.g, B.g), tete: n(A.tete, B.tete), sourcils: n(A.sourcils, B.sourcils), regard: [n(ra[0], rb[0]), n(ra[1], rb[1])]};
}

// Outils globaux pour commun.js et histoire.js (aussi rangés dans V).
window.V = {E, TR, clamp, seg, sm, lerp, back, wrap, cligne, bosse, alea, INK, PAL, cadre, pastille, POSES, visage, HUMEURS, nuage, bulle, eclat, texte, position};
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
      if (o.geste && !POSES[o.geste]) throw new Error(`geste inconnu : ${o.geste} (${Object.keys(POSES).join(", ")})`);
      PHRASES.push({texte: o.texte, s: sc.s + t, v, i, sc, sous_titre: o.sous_titre !== false, geste: o.geste});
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
  // Présentateur : au-dessus des scènes, toute la vidéo ; un geste par phrase (choisi ou automatique).
  const AUTO = ["explique", "montre", "doigt", "explique", "ouvert", "montre"];
  PHRASES.forEach((c) => { c.geste = c.geste || (c.i === 0 ? "ouvert" : /\?\s*$/.test(c.texte) ? "question" : AUTO[c.i % AUTO.length]); });
  const BOUCHE = VOIX && Array.isArray(window.BOUCHE) && window.BOUCHE.length === nb ? window.BOUCHE : null;
  const pres = DEF.presentateur === false ? null : presentateur(svg);
  function presentateurA(t) {
    let k = -1; PHRASES.forEach((c, j) => { if (t >= c.s - .25) k = j; });
    const avant = k <= 0 ? "neutre" : PHRASES[k - 1].geste, pose = k < 0 ? POSES.neutre : melangePose(POSES[avant], POSES[PHRASES[k].geste], sm(seg(t, PHRASES[k].s - .25, PHRASES[k].s + .3)));
    let o = 0, parle = 0;
    if (k >= 0) {
      const c = PHRASES[k], d = t - (c.s + DECALAGE_VOIX);
      if (d >= 0 && d < c.v) { parle = 1; o = BOUCHE ? (BOUCHE[c.i][Math.floor(d * 30)] || 0) : .5 + .5 * Math.sin(d * 19) * Math.sin(d * 7); }
    }
    pres.set({x: 540, y: 1985, s: .9, t, o, pose, parle});
  }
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
    if (pres) presentateurA(t);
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
