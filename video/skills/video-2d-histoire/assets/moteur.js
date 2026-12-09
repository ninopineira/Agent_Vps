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
// Personnage illustré, à partir de la poitrine : bouche calée sur la voix, clignements, gestes par phrase.
// Style : traits fins, t-shirt crème ample à imprimé carré, cheveux ondulés à raie au milieu, tache pêche derrière.
const PEAU = "#F2C3A0", PEAU_OMBRE = "#DFA27F", CHEVEUX = "#3A2418", REFLET = "#6E4732", TSHIRT = "#F7F2E8", PLI = "#E3D9C9", FOND_PRES = "#F3D5C2";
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
POSES.salut = POSES.joie;   // geste « salut » : pose dessinée de la joie
const EPAULE = [178, -252], BRAS = 178, AVANT_BRAS = 165, TRAIT = 3.5;
function presentateur(p) {
  const root = E("g", {}, p), L = {stroke: INK, "stroke-width": TRAIT, "stroke-linejoin": "round"};
  const ligne = (d, couleur, l, g) => E("path", {d, stroke: couleur, "stroke-width": l, fill: "none", "stroke-linecap": "round"}, g);
  E("path", {d: "M-330 100 C-360 -20 -300 -170 -170 -230 C-60 -280 20 -400 170 -430 C320 -460 400 -340 380 -200 C366 -90 350 20 340 100 Z", fill: FOND_PRES}, root);
  // cou, t-shirt ample (épaules tombantes), col côtelé, plis et ombre du côté droit
  E("path", {d: "M-38 -430 L-38 -300 L38 -300 L38 -430 Z", fill: PEAU, ...L}, root);
  E("path", {d: "M-37 -386 Q0 -346 37 -386 L37 -318 L-37 -318 Z", fill: PEAU_OMBRE}, root);
  E("path", {d: "M-228 100 L-222 -168 Q-218 -236 -168 -262 L-74 -310 Q0 -274 74 -310 L168 -262 Q218 -236 222 -168 L228 100 Z", fill: TSHIRT, ...L}, root);
  E("path", {d: "M150 -210 Q176 -60 168 100 L228 100 L222 -168 Q220 -200 204 -224 Z", fill: PLI, opacity: .7}, root);
  ligne("M-150 -120 Q-136 -40 -152 80 M140 -110 Q150 -30 142 80 M-96 40 Q-60 20 -20 50 M30 -10 Q60 10 96 0", PLI, 5, root);
  E("path", {d: "M-74 -310 Q0 -268 74 -310 L64 -322 Q0 -284 -64 -322 Z", fill: TSHIRT, ...L}, root);
  // imprimé carré (formes abstraites) et petite signature
  const im = E("g", {transform: "translate(0 -136)"}, root);
  E("rect", {x: -64, y: -64, width: 128, height: 128, fill: "#2F3A36", ...L}, im);
  E("rect", {x: -58, y: -58, width: 44, height: 56, fill: "#C2412D"}, im);
  E("rect", {x: 26, y: -58, width: 28, height: 50, rx: 8, fill: "#E58FA0"}, im);
  E("path", {d: "M-58 30 Q-40 0 -10 26 Q10 44 -6 58 L-58 58 Z", fill: "#3E8E5A"}, im);
  E("circle", {cx: 8, cy: 10, r: 30, fill: "#F3E9D2", stroke: INK, "stroke-width": 2}, im);
  E("circle", {cx: 40, cy: 40, r: 10, fill: "#E0A526"}, im);
  ligne("M-30 84 q6 -14 10 0 q4 10 8 -6 q6 -10 10 2 l20 -2", INK, 2.5, im);
  // Bras d'un seul trait (épaule, coude, main) devant le t-shirt : contour puis peau, joints arrondis,
  // puis la manche ample par-dessus, avec son ourlet.
  const bras = [1, -1].map((s) => {
    const g = E("g", {}, root), trait = (c, l) => E("path", {stroke: c, "stroke-width": l, fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round"}, g);
    const b = {s, o1: trait(INK, 58), p1: trait(PEAU, 51), m2: E("path", {fill: TSHIRT}, g), m1: trait(INK, TRAIT), ourlet: trait(PLI, 4), main: E("g", {}, g)};
    // deux mains dessinées une fois, l'une ou l'autre visible : paume ouverte, index tendu
    const doigts = (gr, l) => (d) => E("path", {d, stroke: l ? PEAU : INK, "stroke-width": l ? 17 : 24, "stroke-linecap": "round", fill: "none"}, gr);
    b.paume = E("g", {}, b.main); b.index = E("g", {}, b.main);
    [0, 1].forEach((l) => {
      [["M-24 50 L-31 108"], ["M-8 54 L-10 120"], ["M8 54 L10 118"], ["M23 50 L29 104"], ["M30 22 L60 52"]].forEach(([d]) => doigts(b.paume, l)(d));
      E("ellipse", {cy: 34, rx: l ? 37 : 40.5, ry: l ? 39 : 42.5, fill: l ? PEAU : INK}, b.paume);
      // index tendu du côté du pouce, les trois autres doigts repliés sur le poing
      doigts(b.index, l)("M22 48 L24 128");
      E("ellipse", {cy: 34, rx: l ? 35 : 38.5, ry: l ? 35 : 38.5, fill: l ? PEAU : INK}, b.index);
      [[-24, 62], [-8, 68], [8, 68]].forEach(([cx, cy]) => E("circle", {cx, cy, r: l ? 11 : 14.5, fill: l ? PEAU : INK}, b.index));
      doigts(b.index, l)("M34 30 L12 50");
    });
    [b.paume, b.index].forEach((m) => ligne("M-14 20 Q0 28 14 20", PEAU_OMBRE, 4, m));
    return b;
  });
  const tete = E("g", {}, root), Lt = {stroke: INK, "stroke-width": 3, "stroke-linejoin": "round"};
  [-1, 1].forEach((s) => { E("ellipse", {cx: s * 112, cy: 2, rx: 21, ry: 32, fill: PEAU, ...Lt}, tete); ligne(`M${s * 106} -12 Q${s * 120} 2 ${s * 106} 20`, PEAU_OMBRE, 5, tete); });
  E("path", {d: "M-108 -60 C-112 30 -84 126 -26 150 Q0 158 26 150 C84 126 112 30 108 -60 C106 -150 -106 -150 -108 -60 Z", fill: PEAU, ...Lt}, tete);
  // Cheveux ondulés en bataille, raie au milieu : deux rideaux jusqu'aux tempes, mèches rebelles, reflets.
  E("path", {d: "M-30 -122 Q0 -170 30 -122 Z", fill: PEAU}, tete);   // peau visible sous la raie
  E("path", {d: "M0 -150 C-10 -118 -34 -118 -56 -100 C-76 -84 -80 -66 -100 -58 C-110 -50 -108 -30 -112 -2 L-122 -14 L-130 -2 C-150 -56 -152 -120 -128 -166 C-122 -186 -104 -200 -90 -204 C-84 -222 -62 -226 -50 -218 C-40 -238 -14 -242 0 -228 C14 -244 44 -240 56 -220 C72 -228 94 -220 100 -204 C116 -198 128 -184 130 -166 C152 -120 152 -56 132 -2 L122 -14 L112 -2 C108 -30 110 -50 100 -58 C80 -66 76 -84 56 -100 C34 -118 10 -118 0 -150 Z", fill: CHEVEUX, ...Lt}, tete);
  ligne("M0 -152 Q-3 -190 2 -228", INK, 3, tete);
  ligne("M-8 -206 Q-44 -200 -72 -164 Q-92 -136 -110 -114 M-12 -170 Q-38 -156 -60 -120 M-40 -224 Q-80 -206 -112 -160 M8 -206 Q46 -200 74 -164 Q94 -136 112 -114 M12 -170 Q40 -156 62 -120 M40 -226 Q84 -208 116 -160", REFLET, 5, tete);
  ligne("M-14 -140 Q-30 -118 -24 -98 M20 -138 Q36 -116 32 -100", CHEVEUX, 5, tete);   // mèches sur le front
  ligne("M-100 -58 Q-122 -52 -126 -32 M100 -58 Q122 -54 128 -34", CHEVEUX, 7, tete);
  const sourcils = E("g", {}, tete);
  [-1, 1].forEach((s) => E("path", {d: `M${s * 90} -50 Q${s * 62} -76 ${s * 20} -64 Q${s * 20} -54 ${s * 30} -54 Q${s * 60} -62 ${s * 90} -50 Z`, fill: CHEVEUX, stroke: CHEVEUX, "stroke-width": 3, "stroke-linejoin": "round"}, sourcils));
  const yeux = [-1, 1].map((s) => {   // yeux rieurs : paupière basse remontée, pli au-dessus et en dessous
    const g = E("g", {transform: `translate(${s * 50} -18)`}, tete), d = E("g", {}, g);
    const forme = "M-26 2 Q-2 -18 26 -1 Q4 9 -26 2 Z", id = `pres-oeil-${s}`;
    E("path", {d: forme}, E("clipPath", {id}, g));
    E("path", {d: forme, fill: "#fff"}, d);
    const iris = E("g", {"clip-path": `url(#${id})`}, d), pi = E("g", {}, iris);
    E("circle", {r: 11, fill: "#5A3A26"}, pi); E("circle", {r: 5.5, fill: INK}, pi); E("circle", {cx: -4, cy: -4, r: 2.6, fill: "#fff"}, pi);
    E("path", {d: forme, fill: "none", stroke: INK, "stroke-width": 2.5}, d);
    ligne("M-28 2 Q-2 -21 28 -1", INK, 5, d);
    ligne("M-20 -16 Q0 -27 22 -15", PEAU_OMBRE, 3, g);
    ligne("M-16 13 Q0 19 18 11", PEAU_OMBRE, 3, g);
    return {d, pi};
  });
  ligne("M-2 -6 Q-12 28 -8 42", INK, 3.5, tete);
  ligne("M-20 46 Q-8 56 4 50 Q12 46 20 50", INK, 3.5, tete);
  E("path", {d: "M-28 128 Q0 120 28 128 Q20 148 0 166 Q-20 148 -28 128 Z M-7 108 Q0 104 7 108 L2 122 L-2 122 Z", fill: CHEVEUX}, tete);
  const bouche = E("path", {stroke: INK, "stroke-width": 3.5, "stroke-linecap": "round", "stroke-linejoin": "round"}, tete);
  const dents = E("path", {fill: "#fff"}, tete);
  const levre = ligne("M-12 109 Q0 113 12 109", PEAU_OMBRE, 3, tete);
  // moustache fine aux pointes relevées
  E("path", {d: "M-46 76 Q-40 80 -28 75 Q-12 68 0 72 Q12 68 28 75 Q40 80 46 76 Q42 84 28 82 Q12 78 0 80 Q-12 78 -28 82 Q-42 84 -46 76 Z", fill: CHEVEUX, stroke: CHEVEUX, "stroke-width": 2, "stroke-linejoin": "round"}, tete);

  const posBras = (b, a, f, t, parle) => {
    const r = Math.PI / 180, S = [b.s * EPAULE[0], EPAULE[1]];
    const fb = f + parle * 7 * Math.sin(t * 2.6 + b.s);   // l'avant-bras accompagne la parole
    const C = [S[0] + b.s * Math.sin(a * r) * BRAS, S[1] + Math.cos(a * r) * BRAS];
    const dx = b.s * Math.sin(fb * r), dy = Math.cos(fb * r), M = [C[0] + dx * AVANT_BRAS, C[1] + dy * AVANT_BRAS];
    const l = `M${S[0]} ${S[1]} L${C[0]} ${C[1]} L${M[0]} ${M[1]}`;
    b.o1.setAttribute("d", l); b.p1.setAttribute("d", l);
    // manche ample : trapèze arrondi le long du bras, ourlet près du bord
    const u = [b.s * Math.sin(a * r), Math.cos(a * r)], n = [-u[1], u[0]], P = (k, w) => `${S[0] + u[0] * k + n[0] * w} ${S[1] + u[1] * k + n[1] * w}`;
    const manche = `M${P(-40, 0)} Q${P(-40, 52)} ${P(0, 54)} L${P(100, 60)} L${P(100, -60)} L${P(0, -54)} Q${P(-40, -52)} ${P(-40, 0)} Z`;
    b.m2.setAttribute("d", manche); b.m1.setAttribute("d", manche);
    b.ourlet.setAttribute("d", `M${P(88, 57)} L${P(88, -57)}`);
    TR(b.main, `translate(${M[0] - dx * 12} ${M[1] - dy * 12}) rotate(${Math.atan2(dy, dx) * 180 / Math.PI - 90}) scale(${b.s * .8} .8)`);
  };
  return {root, set(e) {
    // e : {x, y, s, t, o (ouverture de la bouche 0..1), pose: {d, g, tete, regard, sourcils}}
    const o = clamp(((e.o || 0) - .1) / .7), q = e.pose, t = e.t;
    TR(root, `translate(${e.x} ${e.y + 3 * Math.sin(t * 1.7)}) scale(${e.s})`);
    bras.forEach((b) => { const [a, f, main] = b.s > 0 ? q.d : q.g; posBras(b, a, f, t, e.parle || 0); b.paume.setAttribute("opacity", main === "paume" ? 1 : 0); b.index.setAttribute("opacity", main === "index" ? 1 : 0); });
    TR(tete, `translate(0 ${-470 - 5 * o}) rotate(${(q.tete || 0) + 1.5 * Math.sin(t * .9)} 0 150) scale(1.2)`);
    TR(sourcils, `translate(0 ${-9 * (q.sourcils || 0) - 4 * o})`);
    const rg = q.regard || [0, 0], f = cligne(t, .4) ? .1 : 1;
    yeux.forEach((y) => { TR(y.d, `scale(1 ${f})`); TR(y.pi, `translate(${rg[0] * 9} ${rg[1] * 4})`); });
    levre.setAttribute("opacity", o < .04 ? 1 : 0);
    if (o < .04) { bouche.setAttribute("d", "M-32 94 Q0 110 32 94"); bouche.setAttribute("fill", "none"); dents.setAttribute("d", ""); }
    else {
      bouche.setAttribute("d", `M-32 92 Q0 100 32 92 Q0 ${98 + 52 * o} -32 92 Z`); bouche.setAttribute("fill", "#6B2626");
      const h = Math.min(9, 16 * o); dents.setAttribute("d", `M-25 95 Q0 101 25 95 L23 ${95 + h} Q0 ${100 + h} -23 ${95 + h} Z`);
    }
  }};
}
// Présentateur à partir d'images (window.PRES_IMG, assemblé par video.py depuis assets/presentateur) :
// une image par pose, fondu enchaîné entre deux poses, bouche fermée / ouverte collée sur le visage selon
// le volume de la voix, clignements dessinés, légère respiration.
const POSE_IMAGE = {neutre: "neutre", ouvert: "ouvert", montre: "index", doigt: "index", explique: "explique", question: "question", joie: "salut", salut: "salut"};
function presentateurImage(p, P) {
  const [lw, lh] = P.taille, S = .86, X0 = 540 - P.centre_visage[0] * S, Y0 = 1920 - lh * S + 14;
  const root = E("g", {}, p), corps = E("g", {}, root), images = {};
  Object.entries(P.poses).forEach(([nom, d]) => {
    images[nom] = E("image", {href: P.images[nom], x: -d.dx, y: -d.dy, width: lw, height: lh, opacity: 0}, corps);
  });
  const B = P.bouche, fermee = E("image", {href: P.images["bouche-fermee"], x: B.x, y: B.y, width: B.l, height: B.h}, corps);
  const ouverte = E("image", {href: P.images["bouche-ouverte"], x: B.x, y: B.y, width: B.l, height: B.h, opacity: 0}, corps);
  const paupieres = P.yeux.map(([x, y]) => {
    const g = E("g", {opacity: 0}, corps);
    E("ellipse", {cx: x, cy: y, rx: P.oeil[0] / 2 + 3, ry: P.oeil[1] / 2 + 4, fill: P.peau}, g);
    E("path", {d: `M${x - P.oeil[0] / 2} ${y} Q${x} ${y + 6} ${x + P.oeil[0] / 2} ${y}`, stroke: INK, "stroke-width": 3, fill: "none", "stroke-linecap": "round"}, g);
    return g;
  });
  let dessus = null;
  return {root, set(e) {
    const t = e.t, avant = POSE_IMAGE[e.avant] || "neutre", apres = POSE_IMAGE[e.geste] || "neutre";
    TR(corps, `translate(${X0} ${Y0 + 3 * Math.sin(t * 1.7)}) scale(${S})`);
    if (dessus !== apres) { corps.insertBefore(images[apres], fermee); dessus = apres; }   // la nouvelle pose passe devant
    Object.entries(images).forEach(([nom, el]) => el.setAttribute("opacity", nom === apres ? clamp(e.p * 1.6) : nom === avant ? clamp((1 - e.p) * 1.6) : 0));
    // pendant le fondu, la pose du dessus est à moitié transparente : on décale la bouche avec elle
    const d = P.poses[e.p < .5 ? avant : apres];
    // chaque pose est décalée de -dx pour que son visage tombe sur celui de la pose 1 ; sa bouche est en
    // B + (bx, by) dans sa propre image, donc en B + (bx - dx, by - dy) à l'écran
    [fermee, ouverte].forEach((el) => { el.setAttribute("x", B.x + d.bx - d.dx); el.setAttribute("y", B.y + d.by - d.dy); });
    const o = clamp(((e.o || 0) - .08) / .55);
    ouverte.setAttribute("opacity", o); fermee.setAttribute("opacity", e.parle ? 1 : 0);
    paupieres.forEach((g) => g.setAttribute("opacity", cligne(t, .4) ? 1 : 0));   // yeux alignés par le décalage du visage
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
  const PRES_IMG = window.PRES_IMG && DEF.presentateur !== false ? window.PRES_IMG : null;
  PHRASES.forEach((c) => { c.geste = c.geste || (c.i === 0 ? (PRES_IMG ? "salut" : "ouvert") : /\?\s*$/.test(c.texte) ? "question" : AUTO[c.i % AUTO.length]); });
  const BOUCHE = VOIX && Array.isArray(window.BOUCHE) && window.BOUCHE.length === nb ? window.BOUCHE : null;
  const pres = DEF.presentateur === false ? null : PRES_IMG ? presentateurImage(svg, PRES_IMG) : presentateur(svg);
  function presentateurA(t) {
    let k = -1; PHRASES.forEach((c, j) => { if (t >= c.s - .25) k = j; });
    const avant = k <= 0 ? "neutre" : PHRASES[k - 1].geste, fondu = k < 0 ? 0 : sm(seg(t, PHRASES[k].s - .25, PHRASES[k].s + .3));
    const pose = k < 0 ? POSES.neutre : melangePose(POSES[avant], POSES[PHRASES[k].geste], fondu);
    let o = 0, parle = 0;
    if (k >= 0) {
      const c = PHRASES[k], d = t - (c.s + DECALAGE_VOIX);
      if (d >= 0 && d < c.v) { parle = 1; o = BOUCHE ? (BOUCHE[c.i][Math.floor(d * 30)] || 0) : .5 + .5 * Math.sin(d * 19) * Math.sin(d * 7); }
    }
    pres.set({x: 540, y: 1985, s: .9, t, o, pose, parle, avant, geste: k < 0 ? "neutre" : PHRASES[k].geste, p: fondu});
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
