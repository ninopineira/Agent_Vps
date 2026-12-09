// Exemple de la skill video-2d-histoire : « Gérard veut voir la mer » (une partie, 3 scènes, 11 phrases).
// Il fait 44 s : il montre la syntaxe et le style, mais il est trop court pour un rendu (60 s au moins).
// Les outils du moteur (E, TR, seg, sm, lerp, back, visage, nuage, bulle…) sont globaux.
const rnd = alea(7);

// ---------- Personnages : fonctions qui dessinent une fois, puis set(...) à chaque image ----------
function grillePain(p) {
  const root = E("g", {}, p);
  const jambes = E("g", {}, root);
  const L = [0, 1].map(() => ({jambe: E("path", {stroke: INK, "stroke-width": 13, "stroke-linecap": "round", fill: "none"}, jambes), pied: E("ellipse", {rx: 32, ry: 15, fill: INK}, jambes)}));
  const corps = E("g", {}, root);
  const tranches = E("g", {}, corps);                       // derrière le corps : sortent par les fentes
  [-112, 22].forEach((x) => { E("rect", {x, y: -300, width: 90, height: 110, rx: 30, fill: "#E2A050", stroke: INK, "stroke-width": 8}, tranches); E("rect", {x: x + 14, y: -287, width: 62, height: 92, rx: 22, fill: "#F7D9A2"}, tranches); });
  E("rect", {x: 140, y: -205, width: 44, height: 74, rx: 12, fill: INK}, corps);
  E("rect", {x: -150, y: -262, width: 300, height: 226, rx: 60, fill: "#D6E0E9", stroke: INK, "stroke-width": 9}, corps);
  E("path", {d: "M-118 -215 Q-124 -140 -112 -80", stroke: "#fff", "stroke-width": 20, "stroke-linecap": "round", fill: "none", opacity: .85}, corps);
  E("rect", {x: -112, y: -273, width: 90, height: 24, rx: 12, fill: INK}, corps);
  E("rect", {x: 22, y: -273, width: 90, height: 24, rx: 12, fill: INK}, corps);
  E("rect", {x: -166, y: -62, width: 332, height: 38, rx: 17, fill: "#8E9BAA", stroke: INK, "stroke-width": 8}, corps);
  const tete = visage(corps, {y: -160, phase: .4});
  const prise = E("g", {transform: "translate(150 -48)"}, corps);   // point d'attache du fil
  return {root, prise, set(o) {
    const s = o.s || 1, sx = o.sx || 1, sy = o.sy || 1;
    const x = o.x + (o.tremble ? Math.sin(o.t * 70) * o.tremble * 8 : 0);
    TR(root, `translate(${x} ${o.y}) rotate(${o.rot || 0}) scale(${s * sx} ${s * sy})`);
    const ph = o.marche || 0, amp = o.amp || 0;
    TR(corps, `translate(0 ${-40 - Math.abs(Math.sin(ph)) * 14 * amp})`);
    L.forEach((l, k) => {
      const q = ph + k * Math.PI, hx = k ? 62 : -62;
      const fx = hx + 24 * Math.sin(q) * amp, fy = -Math.max(0, Math.cos(q)) * 22 * amp;
      l.jambe.setAttribute("d", `M${hx} -66 L${fx} ${fy - 6}`);
      l.pied.setAttribute("cx", fx + (k ? 10 : -10)); l.pied.setAttribute("cy", fy - 4);
    });
    tete.set({humeur: o.humeur, regard: o.regard, t: o.t});
    TR(tranches, `translate(0 ${55 - 150 * (o.tartine || 0)})`);
  }};
}

function mouette(p) {
  const root = E("g", {}, p), bod = E("g", {}, root);
  const pattes = E("path", {d: "M-18 -38 L-22 0 M12 -38 L16 0 M-40 0 L-6 0 M0 0 L34 0", stroke: "#F29E1F", "stroke-width": 8, "stroke-linecap": "round"}, bod);
  E("path", {d: "M-70 -70 L-130 -94 L-112 -50 Z", fill: "#fff", stroke: INK, "stroke-width": 7, "stroke-linejoin": "round"}, bod);
  E("ellipse", {cx: -8, cy: -74, rx: 74, ry: 44, fill: "#fff", stroke: INK, "stroke-width": 7}, bod);
  const aileP = E("path", {d: "M-74 -84 Q-12 -106 34 -80 Q-14 -48 -78 -66 Z", fill: "#B9C4CF", stroke: INK, "stroke-width": 6, "stroke-linejoin": "round"}, bod);
  const aileV = E("g", {}, bod);
  E("path", {d: "M0 0 Q-50 -80 -140 -84 Q-90 -40 -40 18 Z", fill: "#B9C4CF", stroke: INK, "stroke-width": 6, "stroke-linejoin": "round"}, aileV);
  E("circle", {cx: 50, cy: -122, r: 38, fill: "#fff", stroke: INK, "stroke-width": 7}, bod);
  E("path", {d: "M82 -126 L132 -112 L82 -100 Z", fill: "#FFB21E", stroke: INK, "stroke-width": 6, "stroke-linejoin": "round"}, bod);
  E("circle", {cx: 64, cy: -132, r: 7, fill: INK}, bod);
  E("path", {d: "M46 -152 L80 -146", stroke: INK, "stroke-width": 6, "stroke-linecap": "round"}, bod);
  return {root, set(o) {
    TR(root, `translate(${o.x} ${o.y}) scale(${(o.s || 1) * (o.sens || 1)} ${o.s || 1})`);
    TR(bod, `translate(0 ${-(o.saut || 0)})`);
    root.setAttribute("opacity", o.cache ? 0 : 1);
    aileP.setAttribute("opacity", o.vole ? 0 : 1);
    aileV.setAttribute("opacity", o.vole ? 1 : 0);
    TR(aileV, `translate(-10 -90) rotate(${-38 * Math.sin(o.t * 17)})`);
    pattes.setAttribute("opacity", o.vole ? 0 : 1);
  }};
}

function tartineVolante(p) {
  const g = E("g", {}, p);
  E("rect", {x: -34, y: -40, width: 68, height: 80, rx: 22, fill: "#E2A050", stroke: INK, "stroke-width": 7}, g);
  E("rect", {x: -22, y: -29, width: 44, height: 58, rx: 15, fill: "#F7D9A2"}, g);
  return g;
}

HISTOIRE({
  titre: "Gérard veut voir la mer",
  partie: 1, parties: 1,
  voix: "fr-FR-RemyMultilingualNeural", debit: "+0%",
  dire: [],
  scenes: [
    // ---------- Scène 1 : la cuisine ----------
    {phrases: [
      "Voici Gérard.",
      "Gérard est un grille-pain, et depuis toujours, il rêve d'une seule chose : voir la mer.",
      "Un matin, il prend son courage à deux fils, et se débranche.",
      "Puis il saute du plan de travail."],
    construire(g, sc) {
      E("rect", {width: 1080, height: 1920, fill: "#FFE4BA"}, g);
      for (let x = 45; x < 1080; x += 120) E("rect", {x, y: 0, width: 50, height: 1700, fill: "#FFDCA8"}, g);
      E("rect", {x: 100, y: 240, width: 420, height: 420, rx: 26, fill: "#9ED9F8", stroke: INK, "stroke-width": 10}, g);
      E("circle", {cx: 418, cy: 345, r: 52, fill: "#FFD447"}, g);
      nuage(g, 210, 520, .8);
      E("path", {d: "M310 240 L310 660 M100 450 L520 450", stroke: INK, "stroke-width": 10}, g);
      E("rect", {x: 80, y: 650, width: 460, height: 34, rx: 10, fill: "#C9834F", stroke: INK, "stroke-width": 8}, g);
      E("ellipse", {cx: 425, cy: 570, rx: 22, ry: 40, fill: "#5DB067", stroke: INK, "stroke-width": 6, transform: "rotate(-25 425 570)"}, g);
      E("ellipse", {cx: 462, cy: 565, rx: 22, ry: 42, fill: "#5DB067", stroke: INK, "stroke-width": 6, transform: "rotate(25 462 565)"}, g);
      E("path", {d: "M408 650 L398 596 L488 596 L478 650 Z", fill: "#E0704A", stroke: INK, "stroke-width": 7, "stroke-linejoin": "round"}, g);
      E("rect", {x: 640, y: 600, width: 370, height: 24, rx: 8, fill: "#C9834F", stroke: INK, "stroke-width": 7}, g);
      [[690, "#7CC6A6"], [800, "#F28B82"], [910, "#8AB4F8"]].forEach(([x, c]) => {
        E("path", {d: `M${x + 60} 540 q28 0 28 22 q0 22 -28 22`, stroke: INK, "stroke-width": 7, fill: "none"}, g);
        E("rect", {x, y: 522, width: 66, height: 78, rx: 12, fill: c, stroke: INK, "stroke-width": 7}, g);
      });
      E("rect", {x: 890, y: 930, width: 100, height: 120, rx: 18, fill: "#fff", stroke: INK, "stroke-width": 8}, g);
      E("circle", {cx: 925, cy: 990, r: 7, fill: INK}, g); E("circle", {cx: 955, cy: 990, r: 7, fill: INK}, g);
      E("rect", {x: 0, y: 1700, width: 1080, height: 220, fill: "#B8804F"}, g);
      for (let x = -40; x < 1080; x += 180) E("path", {d: `M${x} 1760 L${x + 140} 1760 M${x + 90} 1840 L${x + 230} 1840`, stroke: "#9C6A3F", "stroke-width": 6}, g);
      E("rect", {x: 0, y: 1680, width: 1080, height: 22, fill: "#E9C9A0"}, g);
      E("rect", {x: 350, y: 1120, width: 760, height: 590, fill: "#F09D68", stroke: INK, "stroke-width": 9}, g);
      [385, 715].forEach((x) => { E("rect", {x, y: 1170, width: 300, height: 490, rx: 14, fill: "#F4B183", stroke: INK, "stroke-width": 7}, g); E("rect", {x: x + (x < 500 ? 250 : 26), y: 1380, width: 22, height: 80, rx: 10, fill: INK}, g); });
      E("rect", {x: 320, y: 1090, width: 800, height: 46, rx: 10, fill: "#A8683F", stroke: INK, "stroke-width": 9}, g);

      // Bulle de rêve : la mer
      const reve = E("g", {}, g);
      const points = [[612, 815, 14], [580, 770, 22]].map(([cx, cy, r]) => E("circle", {cx, cy, r, fill: "#fff", stroke: INK, "stroke-width": 6}, reve));
      const bul = E("g", {}, reve);
      const ronds = [[-150, 20, 110], [-60, -70, 120], [60, -80, 125], [160, 0, 110], [70, 70, 110], [-60, 75, 110], [0, 0, 140]];
      ronds.forEach(([cx, cy, r]) => E("circle", {cx, cy, r: r + 8, fill: INK}, bul));
      ronds.forEach(([cx, cy, r]) => E("circle", {cx, cy, r, fill: "#fff"}, bul));
      const clip = E("clipPath", {id: "reve"}, bul); E("ellipse", {rx: 215, ry: 145}, clip);
      const mer = E("g", {"clip-path": "url(#reve)"}, bul);
      E("rect", {x: -220, y: -150, width: 440, height: 300, fill: "#A5E1FF"}, mer);
      E("circle", {cx: 95, cy: -55, r: 48, fill: "#FFD447"}, mer);
      E("path", {d: "M-120 -70 q15 -15 30 0 q15 -15 30 0 M-40 -100 q12 -12 24 0 q12 -12 24 0", stroke: INK, "stroke-width": 6, fill: "none", "stroke-linecap": "round"}, mer);
      E("rect", {x: -220, y: 5, width: 440, height: 150, fill: "#2F8FD0"}, mer);
      const vagues = [0, 1, 2].map(() => E("path", {stroke: "#fff", "stroke-width": 7, fill: "none", "stroke-linecap": "round", opacity: .7}, mer));
      E("ellipse", {rx: 215, ry: 145, fill: "none", stroke: INK, "stroke-width": 6}, bul);

      const fil = E("path", {stroke: INK, "stroke-width": 10, fill: "none", "stroke-linecap": "round"}, g);
      const fiche = E("g", {}, g);
      E("path", {d: "M0 -10 L26 -10 M0 10 L26 10", stroke: "#9AA4AE", "stroke-width": 8, "stroke-linecap": "round"}, fiche);
      E("rect", {x: -52, y: -24, width: 54, height: 48, rx: 12, fill: "#3A3744", stroke: INK, "stroke-width": 6}, fiche);
      const etincelle = eclat(g);
      const gerard = grillePain(g);
      const PRISE = [925, 990];

      return (lt, t) => {
        let x = 650, y = 1092, s = .8, sx = 1, sy = 1, rot = 0, humeur = "content", regard = [0, 0];
        const bonjour = bosse(lt, sc.c[0] + .1, sc.c[0] + .7); sy = 1 + .18 * bonjour; sx = 1 - .08 * bonjour;
        if (lt > sc.c[1]) { humeur = "reveur"; regard = [-.6, -.9]; }
        const bT = sc.a(1, .45), bIn = seg(lt, bT, bT + .5), bOut = sm(seg(lt, sc.c[2] + .1, sc.c[2] + .45));
        reve.setAttribute("opacity", bIn > 0 ? 1 - bOut : 0);
        TR(bul, `translate(520 560) scale(${Math.max(.001, back(bIn) * (1 - bOut))})`);
        points.forEach((d, k) => d.setAttribute("opacity", seg(lt, bT - .2 + k * .12, bT + k * .12) * (1 - bOut)));
        vagues.forEach((w, k) => { let d = ""; for (let xx = -220; xx <= 220; xx += 20) d += (xx === -220 ? "M" : "L") + xx + " " + (40 + k * 38 + 7 * Math.sin(xx / 40 + t * 3 + k)); w.setAttribute("d", d); });
        if (lt > sc.c[2]) { humeur = "decide"; regard = [1, .2]; }
        const dbr = sc.a(2, .8), dp = sm(seg(lt, dbr, dbr + .45));      // « se débranche »
        if (lt > sc.c[3]) regard = [-1, .6];
        const j0 = sc.c[3] + .55, j1 = j0 + .85;
        if (lt > sc.c[3] + .2 && lt < j0) { const q = sm(seg(lt, sc.c[3] + .2, j0)); sy *= 1 - .2 * q; sx *= 1 + .1 * q; }
        if (lt >= j0) { const p = seg(lt, j0, j1); x = lerp(650, 175, p); y = lerp(1092, 1730, p) - 520 * 4 * p * (1 - p); rot = -14 * Math.sin(p * Math.PI); sy = 1.06; }
        if (lt >= j1) { const d = lt - j1, k = Math.exp(-6 * d) * Math.cos(16 * d); sy = 1 - .3 * k; sx = 1 + .18 * k; rot = 0; humeur = "content"; regard = [.3, -.2]; }
        gerard.set({x, y, s, sx, sy, rot, humeur, regard, t});
        const cible = [x + 240 * s, y - 14];
        const px = lerp(PRISE[0], cible[0], dp), py = lerp(PRISE[1], cible[1], dp) - 140 * Math.sin(dp * Math.PI);
        TR(fiche, `translate(${px} ${py}) rotate(${dp > 0 && dp < 1 ? 360 * dp : 0})`);
        const A = position(gerard.prise, g), B = [px - 52, py];
        fil.setAttribute("d", `M${A[0]} ${A[1]} Q${(A[0] + B[0]) / 2} ${Math.max(A[1], B[1]) + 60} ${B[0]} ${B[1]}`);
        etincelle.set(PRISE[0] + 20, PRISE[1], seg(lt, dbr, dbr + .4));
      };
    }},

    // ---------- Scène 2 : la route (décor qui défile) ----------
    {phrases: [
      "En chemin, une mouette lui demande s'il fait aussi les croque-monsieur.",
      "Gérard ne répond pas. Il a un rêve, lui."],
    construire(g, sc) {
      const VIT = 420, A = sc.c[0] + .3, B = sc.c[0] + 1.2, CR = sc.a(1, .5), D = CR + .6;
      const vitesse = (lt) => lt < A ? 1 : lt < B ? 1 - sm(seg(lt, A, B)) : lt < CR ? 0 : sm(seg(lt, CR, D));
      // Distance parcourue = intégrale de la vitesse, précalculée (le défilement s'arrête et repart).
      const dt = 1 / 120, N = Math.ceil((sc.d + 2) / dt), OFF = new Float64Array(N + 1);
      for (let k = 1; k <= N; k++) OFF[k] = OFF[k - 1] + vitesse((k - .5) * dt) * VIT * dt;
      const off = (lt) => { const k = clamp(lt / dt, 0, N - 1), i = Math.floor(k); return OFF[i] + (OFF[i + 1] - OFF[i]) * (k - i); };
      const offB = off(B);

      E("rect", {width: 1080, height: 1320, fill: "#A7DDF9"}, g);
      E("circle", {cx: 860, cy: 300, r: 85, fill: "#FFD447"}, g);
      const nuages = [[150, 380, 1], [650, 230, .8], [1100, 470, .9]].map(([x, y, s]) => ({x, y, s, el: nuage(g, x, y, s)}));
      const loin = [[0, 1240, 330, 170], [520, 1260, 300, 150], [1000, 1230, 340, 180]].map(([x, cy, rx, ry]) => ({x, el: E("ellipse", {cy, rx, ry, fill: "#A3D69A"}, g)}));
      const pres = [[200, 1330, 290, 135], [720, 1320, 300, 145], [1230, 1335, 280, 125]].map(([x, cy, rx, ry]) => ({x, el: E("ellipse", {cy, rx, ry, fill: "#74BE6E"}, g)}));
      const arbres = [[120, 1235], [770, 1215], [1240, 1245]].map(([x, y]) => { const a = E("g", {}, g); E("rect", {x: -10, y: -10, width: 20, height: 60, fill: "#8B5A2B"}, a); E("circle", {cy: -40, r: 46, fill: "#3E9B4F", stroke: INK, "stroke-width": 6}, a); return {x, y, el: a}; });
      E("rect", {y: 1300, width: 1080, height: 620, fill: "#F3D58C"}, g);
      const fleurs = []; for (let k = 0; k < 9; k++) fleurs.push({x: k * 170 + rnd() * 80, y: 1330 + rnd() * 120, el: E("circle", {r: 11, fill: ["#FF8FA3", "#fff", "#FFB21E"][k % 3], stroke: INK, "stroke-width": 4}, g)});
      E("rect", {y: 1480, width: 1080, height: 240, fill: "#70737F"}, g);
      E("rect", {y: 1480, width: 1080, height: 12, fill: "#fff"}, g);
      E("rect", {y: 1708, width: 1080, height: 12, fill: "#fff"}, g);
      const tirets = []; for (let k = 0; k < 9; k++) tirets.push(E("rect", {y: 1593, width: 100, height: 14, rx: 7, fill: "#FFE27A"}, g));
      const touffes = []; for (let k = 0; k < 8; k++) touffes.push({x: k * 150 + rnd() * 60, y: 1790 + rnd() * 90, el: E("path", {d: "M-20 0 L-10 -26 L0 0 L10 -32 L20 0", stroke: "#5DA35A", "stroke-width": 7, fill: "none", "stroke-linejoin": "round"}, g)});
      const panneau = E("g", {}, g);
      E("rect", {x: -12, y: 1120, width: 24, height: 360, fill: "#8B5A2B", stroke: INK, "stroke-width": 6}, panneau);
      E("rect", {x: -150, y: 1000, width: 300, height: 130, rx: 16, fill: "#2E8B57", stroke: INK, "stroke-width": 8}, panneau);
      E("rect", {x: -138, y: 1012, width: 276, height: 106, rx: 10, fill: "none", stroke: "#fff", "stroke-width": 4}, panneau);
      texte(panneau, 0, 1068, "LA MER →", 50);
      texte(panneau, 0, 1108, "412 km", 32);
      const gerard = grillePain(g);
      const oiseau = mouette(g);
      // Bulle de la mouette : un croque-monsieur et un « ? »
      const question = bulle(g, 300, 220, 60, 150);
      const cm = E("g", {transform: "translate(-45 -15)"}, question);
      E("rect", {x: -70, y: 10, width: 140, height: 34, rx: 14, fill: "#E2A050", stroke: INK, "stroke-width": 6}, cm);
      E("path", {d: "M-72 4 Q-50 22 -30 6 Q-10 22 10 6 Q30 22 50 6 Q65 18 74 4 L74 14 L-72 14 Z", fill: "#FF9DAE", stroke: INK, "stroke-width": 5, "stroke-linejoin": "round"}, cm);
      E("path", {d: "M-66 -6 L66 -6 L66 2 L40 2 L34 24 L28 2 L-66 2 Z", fill: "#FFD447", stroke: INK, "stroke-width": 5, "stroke-linejoin": "round"}, cm);
      E("rect", {x: -70, y: -44, width: 140, height: 38, rx: 16, fill: "#E2A050", stroke: INK, "stroke-width": 6}, cm);
      texte(question, 95, 30, "?", 120, "#E2483D");
      const F0 = sc.c[0] + .05, F1 = sc.c[0] + 1.4, Q = sc.a(0, .2), R = sc.a(1, .3);

      return (lt, t) => {
        const o = off(lt), v = vitesse(lt);
        nuages.forEach((n) => TR(n.el, `translate(${wrap(n.x - o * .1, 1500) - 220} ${n.y}) scale(${n.s})`));
        loin.forEach((h) => h.el.setAttribute("cx", wrap(h.x - o * .3, 1500) - 250));
        pres.forEach((h) => h.el.setAttribute("cx", wrap(h.x - o * .6, 1500) - 250));
        arbres.forEach((a) => TR(a.el, `translate(${wrap(a.x - o * .6, 1500) - 250} ${a.y})`));
        fleurs.forEach((f) => TR(f.el, `translate(${wrap(f.x - o * .85, 1500) - 200} ${f.y})`));
        tirets.forEach((d, k) => d.setAttribute("x", wrap(k * 180 - o, 1620) - 180));
        touffes.forEach((f) => TR(f.el, `translate(${wrap(f.x - o * 1.1, 1500) - 200} ${f.y})`));
        const px = 800 + offB - o;
        TR(panneau, `translate(${px} 0)`);
        let humeur = "content", regard = [.5, 0];
        if (lt > B - .2) { humeur = "fixe"; regard = [1, -.8]; }
        if (lt > sc.c[1]) { humeur = "agace"; regard = [-.2, 0]; }
        if (lt > CR) { humeur = "decide"; regard = [1, 0]; }
        gerard.set({x: 330, y: 1650, s: .72, marche: o / 45, amp: sm(clamp(v * 1.4)), humeur, regard, t});
        const fp = seg(lt, F0, F1);
        oiseau.set({x: lerp(1250, px, sm(fp)), y: lerp(380, 1000, fp) - 160 * Math.sin(fp * Math.PI), s: .75, sens: -1, vole: fp < 1, t, cache: lt < F0, saut: fp >= 1 ? Math.abs(Math.sin(t * 3)) * 4 : 0});
        const bs = back(seg(lt, Q, Q + .35)) * (1 - sm(seg(lt, R, R + .25)));
        question.setAttribute("opacity", lt > Q && bs > .01 ? 1 : 0);
        TR(question, `translate(${px - 90} 720) scale(${Math.max(.001, bs)})`);
      };
    }},

    // ---------- Scène 3 : la plage ----------
    {fin: 1.6, phrases: [
      "Deux jours plus tard, il arrive enfin à la plage.",
      "Il regarde la mer. La mer le regarde.",
      "Et là, Gérard se souvient d'un détail : il est électrique.",
      "Alors il est resté sur le sable, et il fait des tartines pour toutes les mouettes.",
      "Gérard. Grille-pain. Héros des mouettes."],
    construire(g, sc) {
      const defs = E("defs", {}, g);
      const ciel = E("linearGradient", {id: "ciel", x1: 0, y1: 0, x2: 0, y2: 1}, defs);
      E("stop", {offset: 0, "stop-color": "#7FCBF5"}, ciel); E("stop", {offset: 1, "stop-color": "#FFE1B3"}, ciel);
      E("rect", {width: 1080, height: 840, fill: "url(#ciel)"}, g);
      const halo = E("circle", {cx: 800, r: 175, fill: "#FFF2B0", opacity: .5}, g);
      const soleil = E("circle", {cx: 800, r: 120, fill: "#FFD447"}, g);
      nuage(g, 200, 300, 1.1); nuage(g, 560, 180, .8);
      E("rect", {y: 820, width: 1080, height: 420, fill: "#2C8BD0"}, g);
      E("rect", {y: 820, width: 1080, height: 26, fill: "#2373B3"}, g);
      const vagues = [880, 950, 1030, 1110, 1180].map((y) => ({y, el: E("path", {stroke: "#fff", "stroke-width": 7, fill: "none", "stroke-linecap": "round", "stroke-dasharray": "70 50", opacity: .45}, g)}));
      const yeuxMer = [600, 820].map((cx) => { const o = E("g", {transform: `translate(${cx} 1000)`}, g); const d = E("g", {}, o); E("ellipse", {rx: 70, ry: 58, fill: "#fff", stroke: INK, "stroke-width": 9}, d); const pu = E("g", {}, d); E("circle", {r: 26, fill: INK}, pu); E("circle", {cx: -8, cy: -9, r: 8, fill: "#fff"}, pu); return {o, d, pu}; });
      E("rect", {y: 1225, width: 1080, height: 695, fill: "#F7D791"}, g);
      for (let k = 0; k < 70; k++) E("ellipse", {cx: rnd() * 1080, cy: 1260 + rnd() * 650, rx: 6, ry: 4, fill: "#E5BE6F"}, g);
      const ecume = E("path", {fill: "#fff", opacity: .92}, g);
      const couchant = E("rect", {width: 1080, height: 1240, fill: "#FF7A3D", opacity: 0}, g);
      E("path", {d: "M150 1640 L196 1250", stroke: "#8B5A2B", "stroke-width": 14, "stroke-linecap": "round"}, g);
      E("path", {d: "M40 1300 Q196 1110 352 1300 Z", fill: "#E2483D", stroke: INK, "stroke-width": 8, "stroke-linejoin": "round"}, g);
      E("path", {d: "M150 1300 Q170 1190 196 1164 Q190 1210 220 1300 Z", fill: "#fff"}, g);
      E("path", {d: "M40 1300 Q196 1110 352 1300 Z", fill: "none", stroke: INK, "stroke-width": 8, "stroke-linejoin": "round"}, g);
      const eclair = E("g", {}, g);
      E("circle", {r: 72, fill: "#FFE24D", stroke: "#E2483D", "stroke-width": 10}, eclair);
      E("path", {d: "M12 -50 L-28 8 L0 8 L-12 52 L30 -10 L4 -10 Z", fill: INK, stroke: INK, "stroke-width": 4, "stroke-linejoin": "round"}, eclair);
      const PLACES = [[650, 1800], [820, 1690], [975, 1820], [960, 1540]];
      const mouettes = PLACES.map(() => mouette(g));
      const gerard = grillePain(g);
      const volantes = []; for (let k = 0; k < 16; k++) volantes.push(tartineVolante(g));
      const E1 = sc.a(1, .5), P = sc.a(2, .7), T0 = sc.a(3, .35);
      const lancers = []; for (let k = 0; k < 16; k++) { const x = T0 + k * .6; if (x + .8 < sc.d) lancers.push(x); }

      return (lt, t) => {
        const soir = sm(seg(lt, sc.c[4] - .5, sc.c[4] + 2));
        soleil.setAttribute("cy", 560 + 160 * soir); halo.setAttribute("cy", 560 + 160 * soir);
        couchant.setAttribute("opacity", .22 * soir);
        vagues.forEach((w, k) => { let d = ""; for (let x = -20; x <= 1100; x += 20) d += (x < 0 ? "M" : "L") + x + " " + (w.y + 8 * Math.sin(x / 60 + t * 1.8 + k * 1.3)); w.el.setAttribute("d", d); });
        let d = "M0 1205"; for (let x = 0; x <= 1080; x += 20) d += " L" + x + " " + (1205 + 9 * Math.sin(x / 80 + t * 2.2)); for (let x = 1080; x >= 0; x -= 20) d += " L" + x + " " + (1240 + 6 * Math.sin(x / 50 - t * 1.7)); ecume.setAttribute("d", d + " Z");
        // la mer ouvre les yeux
        const ouvert = back(seg(lt, E1, E1 + .4)) * (1 - sm(seg(lt, sc.c[3] + .3, sc.c[3] + .9)));
        const grand = lt > P ? 1.15 : 1, cl = cligne(t, 1.7) ? .1 : 1;
        yeuxMer.forEach((e) => { e.o.setAttribute("opacity", ouvert > .02 ? 1 : 0); TR(e.d, `scale(${grand} ${Math.max(.02, ouvert) * grand * cl})`); TR(e.pu, `translate(-26 22) scale(${lt > P ? .6 : 1})`); });
        // Gérard
        const wp = seg(lt, sc.c[0], sc.c[0] + 2.4), x = lerp(-220, 330, 1 - (1 - wp) * (1 - wp));
        let humeur = "content", regard = [.6, 0], tremble = 0;
        if (lt > sc.c[1]) { humeur = "reveur"; regard = [.8, -1]; }
        if (lt > E1 + .25) { humeur = "fixe"; regard = [.9, -.8]; }
        if (lt > P && lt < sc.c[3] + .2) { humeur = "panique"; regard = [.6, -.6]; tremble = 1; }
        if (lt > sc.c[3] + .2) { humeur = "content"; regard = [.7, -.1]; }
        let tartine = 0; lancers.forEach((x0) => { tartine = Math.max(tartine, seg(lt, x0 - .15, x0) * (1 - seg(lt, x0, x0 + .3))); });
        gerard.set({x, y: 1720, s: .85, marche: x / 42, amp: wp < 1 ? 1 : 0, humeur, regard, tremble, t, tartine});
        const bp = back(seg(lt, P, P + .35)) * (1 - sm(seg(lt, sc.c[3], sc.c[3] + .3)));
        eclair.setAttribute("opacity", lt > P && bp > .01 ? 1 : 0);
        TR(eclair, `translate(560 1450) scale(${Math.max(.001, bp)}) rotate(${Math.sin(t * 25) * 8})`);
        // mouettes et tartines
        const sauts = PLACES.map(() => 0);
        volantes.forEach((el, k) => {
          const x0 = lancers[k]; if (x0 === undefined) { el.setAttribute("opacity", 0); return; }
          const p = seg(lt, x0, x0 + .75), j = k % 4;
          const sx0 = 330 + (k % 2 ? 57 : -57), ex = PLACES[j][0] - 80, ey = PLACES[j][1] - 85;
          el.setAttribute("opacity", p > 0 && p < 1 ? 1 : 0);
          TR(el, `translate(${lerp(sx0, ex, p)} ${lerp(1440, ey, p) - 330 * 4 * p * (1 - p)}) rotate(${540 * p}) scale(.8)`);
          sauts[j] = Math.max(sauts[j], bosse(lt, x0 + .75, x0 + 1.05) * 26);
        });
        mouettes.forEach((m, j) => {
          const f0 = sc.c[3] + .2 + j * .35, p = seg(lt, f0, f0 + 1.1);
          m.set({x: lerp(1250 + j * 40, PLACES[j][0], sm(p)), y: lerp(250 + j * 90, PLACES[j][1], p) - 140 * Math.sin(p * Math.PI), s: .7, sens: -1, vole: p < 1, t: t + j * .3, cache: lt < f0,
            saut: p >= 1 ? sauts[j] + (lt > sc.c[4] ? Math.abs(Math.sin(t * 5 + j)) * 18 : 0) : 0});
        });
      };
    }},
  ],
});
