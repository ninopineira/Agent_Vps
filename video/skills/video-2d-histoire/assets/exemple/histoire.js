// Exemple de la skill video-2d-histoire : « Pourquoi le ciel est bleu » (une partie, 4 scènes, 12 phrases).
// Il dure environ 50 s : il montre la syntaxe et le style (schémas sobres, fond sombre, ondes, courbes,
// étiquettes), mais il est trop court pour un rendu (60 s au moins).
// Les outils du moteur (E, TR, seg, sm, lerp, back, texte…) sont globaux.
const rnd = alea(11);

// ---------- Palette : fond sombre, peu de couleurs, chacune a un sens (bleu = bleu, rouge = rouge) ----------
const C = {fond: "#0E1726", grille: "#16233A", texte: "#E8EEF6", doux: "#8FA3BF", lumiere: "#F7F3E8",
  bleu: "#4EA8FF", rouge: "#FF5A4E", orange: "#FF9F43", violet: "#9B7BFF", soleil: "#FFE3A1", vert: "#7CF2C4"};

function fond(g) {
  E("rect", {width: 1080, height: 1920, fill: C.fond}, g);
  let d = "";
  for (let x = 0; x <= 1080; x += 90) d += `M${x} 0 V1920 `;
  for (let y = 0; y <= 1920; y += 90) d += `M0 ${y} H1080 `;
  E("path", {d, stroke: C.grille, "stroke-width": 2}, g);   // quadrillage discret : ambiance « cahier de labo »
}
// Mélange de deux couleurs "#rrggbb" (p de 0 à 1).
function melange(a, b, p) {
  const u = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16)), v = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  return `rgb(${u.map((x, k) => Math.round(lerp(x, v[k], p))).join(",")})`;
}
// Couleur approximative d'une longueur d'onde visible (nm).
const SPECTRE = [[380, "#7B4DFF"], [440, "#3B6BFF"], [490, "#22C3EE"], [530, "#3EDB7A"], [580, "#F5D33B"], [620, "#FF8A3D"], [700, "#E8413B"]];
function couleurOnde(l) {
  for (let k = 1; k < SPECTRE.length; k++) if (l <= SPECTRE[k][0]) return melange(SPECTRE[k - 1][1], SPECTRE[k][1], seg(l, SPECTRE[k - 1][0], SPECTRE[k][0]));
  return SPECTRE[SPECTRE.length - 1][1];
}
// Onde sinusoïdale horizontale : set(x0, x1, y, longueur d'onde, amplitude, phase).
function onde(p, couleur, ep = 6) {
  const el = E("path", {stroke: couleur, "stroke-width": ep, fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round"}, p);
  return {el, set(x0, x1, y, L, A, phase) {
    if (x1 - x0 < 2) { el.setAttribute("d", ""); return; }
    let d = "";
    for (let x = x0; x <= x1; x += 4) d += (x === x0 ? "M" : "L") + x.toFixed(1) + " " + (y + A * Math.sin(2 * Math.PI * x / L - phase)).toFixed(1);
    el.setAttribute("d", d);
  }};
}

HISTOIRE({
  titre: "Pourquoi le ciel est bleu",
  partie: 1, parties: 1,
  voix: "fr-FR-HenriNeural", debit: "+0%",
  dire: [],
  scenes: [
    // ---------- Scène 1 : la lumière blanche est un mélange ----------
    {phrases: [
      "La lumière du Soleil est blanche. Alors pourquoi le ciel, lui, est-il bleu ?",
      "Parce que cette lumière blanche est en fait un mélange de toutes les couleurs, comme dans un arc-en-ciel.",
      "Et chaque couleur voyage comme une vague : le bleu fait des petites vagues serrées, le rouge de grandes vagues espacées."],
    construire(g, sc) {
      fond(g);
      const S = [190, 330];
      const halo = E("circle", {cx: S[0], cy: S[1], r: 150, fill: C.soleil, opacity: .16}, g);
      const rayons = E("g", {}, g);
      for (let k = 0; k < 12; k++) { const a = k * Math.PI / 6; E("path", {d: `M${Math.cos(a) * 110} ${Math.sin(a) * 110} L${Math.cos(a) * 135} ${Math.sin(a) * 135}`, stroke: C.soleil, "stroke-width": 6, "stroke-linecap": "round"}, rayons); }
      E("circle", {cx: S[0], cy: S[1], r: 85, fill: C.soleil}, g);
      // prisme, faisceau blanc, puis éventail des couleurs
      const ENTREE = [522, 620], SORTIE = [688, 630];   // sur les faces gauche et droite du prisme
      const faisceau = E("path", {stroke: C.lumiere, "stroke-width": 12, "stroke-linecap": "round"}, g);
      const eventail = E("g", {}, g);
      SPECTRE.forEach(([, c], k) => { const h = 360 / SPECTRE.length, y0 = 470 + k * h; E("path", {d: `M${SORTIE[0]} ${SORTIE[1] - 6 + k * 2} L1040 ${y0} L1040 ${y0 + h} Z`, fill: c, opacity: .9}, eventail); });
      E("path", {d: "M600 470 L760 760 L440 760 Z", fill: "#A9C4E8", "fill-opacity": .16, stroke: "#CFE0F5", "stroke-width": 4, "stroke-linejoin": "round"}, g);
      const etiq = texte(g, 250, 590, "LUMIÈRE BLANCHE", 34, C.doux);
      TR(etiq, "rotate(41 250 590)");
      const titre = E("g", {}, g);
      texte(titre, 540, 1010, "POURQUOI LE CIEL", 76, C.texte);
      texte(titre, 540, 1100, "EST-IL BLEU ?", 76, C.bleu);
      // les deux ondes, à l'échelle l'une de l'autre (90 / 140 = 450 / 700)
      const ob = onde(g, C.bleu), or = onde(g, C.rouge);
      const lb = texte(g, 120, 1450, "BLEU : VAGUES SERRÉES", 40, C.bleu, "start"), lr = texte(g, 120, 1592, "ROUGE : VAGUES ESPACÉES", 40, C.rouge, "start");
      const F0 = sc.a(0, 0), F1 = sc.a(0, .35), SP = sc.a(1, .2), B0 = sc.a(2, .35), R0 = sc.a(2, .7);

      return (lt, t) => {
        TR(rayons, `translate(${S[0]} ${S[1]}) rotate(${t * 8})`);
        halo.setAttribute("r", 150 + 8 * Math.sin(t * 2));
        const f = sm(seg(lt, F0, F1));
        faisceau.setAttribute("d", `M${S[0] + 60} ${S[1] + 50} L${lerp(S[0] + 60, ENTREE[0], f)} ${lerp(S[1] + 50, ENTREE[1], f)}`);
        etiq.setAttribute("opacity", f);
        const sp = sm(seg(lt, SP, SP + .8));
        eventail.setAttribute("opacity", sp > 0 ? 1 : 0);
        TR(eventail, `translate(${SORTIE[0]} 0) scale(${Math.max(.001, sp)} 1) translate(${-SORTIE[0]} 0)`);
        titre.setAttribute("opacity", 1 - seg(lt, sc.c[1], sc.c[1] + .4));
        const wb = sm(seg(lt, B0, B0 + .7)), wr = sm(seg(lt, R0, R0 + .7));
        ob.set(120, lerp(120, 900, wb), 1500, 90, 30, t * 6);
        or.set(120, lerp(120, 900, wr), 1642, 140, 30, t * 6 * 90 / 140);
        lb.setAttribute("opacity", wb); lr.setAttribute("opacity", wr);
      };
    }},

    // ---------- Scène 2 : la diffusion de Rayleigh ----------
    {phrases: [
      "Pour arriver jusqu'à nous, cette lumière traverse l'air, rempli de minuscules molécules, bien trop petites pour être vues.",
      "Quand la lumière les touche, une partie rebondit dans toutes les directions.",
      "Et les petites vagues bleues rebondissent bien plus que les grandes vagues rouges : environ six fois plus.",
      "Résultat : du bleu nous arrive de partout dans le ciel. C'est lui que nous voyons."],
    construire(g, sc) {
      fond(g);
      const M = [560, 640];
      const principal = E("g", {}, g);
      const anneaux = [0, 1, 2, 3].map(() => ({b: E("circle", {cx: M[0], cy: M[1], fill: "none", stroke: C.bleu, "stroke-width": 5}, principal),
        r: E("circle", {cx: M[0], cy: M[1], fill: "none", stroke: C.rouge, "stroke-width": 5}, principal)}));
      const ob = onde(principal, C.bleu, 5), or = onde(principal, C.rouge, 5);
      const mol = E("g", {}, principal);
      [-24, 24].forEach((dx) => E("circle", {cx: dx, r: 30, fill: "#9CC9F5", stroke: C.texte, "stroke-width": 4}, mol));
      const lm = texte(principal, M[0], 740, "MOLÉCULE D'AIR", 34, C.doux);
      // barres : bleu (450 nm) contre rouge (700 nm), rapport (700 / 450)⁴ ≈ 5,9
      const barres = E("g", {}, g);
      const bb = E("rect", {x: 240, y: 1462, height: 70, rx: 12, fill: C.bleu}, barres), br = E("rect", {x: 240, y: 1582, height: 70, rx: 12, fill: C.rouge}, barres);
      texte(barres, 220, 1515, "BLEU", 40, C.bleu, "end"); texte(barres, 220, 1635, "ROUGE", 40, C.rouge, "end");
      const fois = texte(barres, 0, 1515, "× 6", 44, C.texte, "start");
      // le ciel : des molécules partout, qui diffusent surtout du bleu
      const champ = E("g", {}, g);
      const voile = E("rect", {width: 1080, height: 1600, fill: C.bleu}, champ);
      const points = []; for (let k = 0; k < 28; k++) { const x = 70 + rnd() * 940, y = 110 + rnd() * 980; points.push({x, y, ph: rnd() * 2, a: E("circle", {cx: x, cy: y, fill: "none", stroke: C.bleu, "stroke-width": 4}, champ), m: E("circle", {cx: x, cy: y, r: 9, fill: "#9CC9F5"}, champ)}); }
      // l'observateur au sol : le bleu lui arrive de partout
      const vers = points.filter((p, k) => k % 4 === 0).map((p) => E("path", {d: `M${p.x} ${p.y} L540 1540`, stroke: C.bleu, "stroke-width": 4, "stroke-dasharray": "16 14", opacity: .55}, champ));
      E("rect", {y: 1600, width: 1080, height: 320, fill: "#16263B"}, champ);
      const obs = E("g", {transform: "translate(540 1600)"}, champ);
      E("circle", {cy: -50, r: 13, fill: C.texte}, obs);
      E("path", {d: "M0 -36 L0 -12 M-14 -26 L14 -26 M0 -12 L-10 0 M0 -12 L10 0", stroke: C.texte, "stroke-width": 6, "stroke-linecap": "round"}, obs);
      const D0 = sc.a(1, .1), B0 = sc.a(2, .45), CH = sc.c[3];

      return (lt, t) => {
        const ap = back(seg(lt, sc.a(0, .55), sc.a(0, .7)));
        TR(mol, `translate(${M[0]} ${M[1]}) scale(${Math.max(.001, ap)}) rotate(${Math.sin(t * 1.3) * 8})`);
        lm.setAttribute("opacity", seg(lt, sc.a(0, .6), sc.a(0, .75)));
        const w = sm(seg(lt, .2, 1.4));
        ob.set(40, lerp(40, 1040, w), 610, 54, 18, t * 8);
        or.set(40, lerp(40, 1040, w), 672, 84, 18, t * 8 * 54 / 84);
        const d = seg(lt, D0, D0 + .4);
        anneaux.forEach((a, k) => {
          const r = 60 + wrap((lt - D0) * 200 + k * 110, 440), o = d * (1 - (r - 60) / 440);
          a.b.setAttribute("r", r); a.b.setAttribute("opacity", .85 * o);
          a.r.setAttribute("r", r + 18); a.r.setAttribute("opacity", .15 * o);   // rouge : six fois moins
        });
        const pb = sm(seg(lt, B0, B0 + .9));
        bb.setAttribute("width", 105 * lerp(1, 5.9, pb)); br.setAttribute("width", 105);
        fois.setAttribute("x", 260 + 105 * lerp(1, 5.9, pb)); fois.setAttribute("opacity", seg(lt, B0 + .7, B0 + 1));
        barres.setAttribute("opacity", seg(lt, sc.a(2, .1), sc.a(2, .3)) * (1 - seg(lt, CH, CH + .5)));
        const c = sm(seg(lt, CH, CH + 1));
        principal.setAttribute("opacity", 1 - c);
        champ.setAttribute("opacity", c);
        voile.setAttribute("opacity", .18 * c);
        vers.forEach((v) => v.setAttribute("stroke-dashoffset", -t * 60));
        points.forEach((p) => { const r = 10 + 60 * wrap(t * .7 + p.ph, 1); p.a.setAttribute("r", r); p.a.setAttribute("opacity", 1 - (r - 10) / 60); });
      };
    }},

    // ---------- Scène 3 : et le violet ? ----------
    {phrases: [
      "Mais le violet fait des vagues encore plus serrées. Alors pourquoi le ciel n'est-il pas violet ?",
      "D'abord, le Soleil envoie moins de violet que de bleu.",
      "Ensuite, nos yeux voient mal le violet. Le mélange qui nous arrive, notre cerveau le voit bleu ciel."],
    construire(g, sc) {
      fond(g);
      const X = (l) => 120 + (l - 380) / 320 * 840, Y0 = 860, H = 380;
      for (let l = 380; l < 700; l += 10) E("rect", {x: X(l), y: 880, width: X(l + 10) - X(l) + 1, height: 60, fill: couleurOnde(l + 5)}, g);
      texte(g, X(380), 1000, "VIOLET", 32, C.violet, "start"); texte(g, X(700), 1000, "ROUGE", 32, C.rouge, "end");
      E("path", {d: `M${X(380)} ${Y0} H${X(700)}`, stroke: C.doux, "stroke-width": 3}, g);
      // courbes schématiques (formes qualitatives, pas des mesures)
      const soleil = (l) => (1 - Math.exp(-(l - 370) / 40)) * (1 - .0008 * Math.max(0, l - 480));
      const oeil = (l) => Math.exp(-(((l - 555) / 50) ** 2));
      const courbe = (f, c) => E("path", {stroke: c, "stroke-width": 7, fill: "none", "stroke-linecap": "round"}, g);
      const cs = courbe(soleil, C.soleil), co = courbe(oeil, C.vert);
      const trace = (el, f, p) => { let d = ""; for (let l = 380; l <= lerp(380, 700, p); l += 4) d += (d ? "L" : "M") + X(l).toFixed(1) + " " + (Y0 - H * f(l)).toFixed(1); el.setAttribute("d", d); };
      const legS = E("g", {}, g), legO = E("g", {}, g);
      E("path", {d: "M120 300 H190", stroke: C.soleil, "stroke-width": 8, "stroke-linecap": "round"}, legS); texte(legS, 215, 314, "LUMIÈRE DU SOLEIL", 38, C.soleil, "start");
      E("path", {d: "M120 380 H190", stroke: C.vert, "stroke-width": 8, "stroke-linecap": "round"}, legO); texte(legO, 215, 394, "CE QUE L'ŒIL VOIT BIEN", 38, C.vert, "start");
      const cadre = E("rect", {x: X(380) - 8, y: 864, width: X(440) - X(380) + 16, height: 92, rx: 12, fill: "none", stroke: C.violet, "stroke-width": 6}, g);
      const question = texte(g, X(410), 820, "?", 150, C.violet);
      const S0 = sc.a(1, .1), O0 = sc.a(2, .1);

      return (lt, t) => {
        const q = back(seg(lt, sc.a(0, .55), sc.a(0, .7)));
        const attenue = 1 - .7 * seg(lt, sc.a(2, .5), sc.a(2, .7));
        cadre.setAttribute("opacity", seg(lt, sc.a(0, .1), sc.a(0, .3)) * attenue * (.75 + .25 * Math.sin(t * 4)));
        question.setAttribute("opacity", q > .01 ? (1 - seg(lt, S0, S0 + .4)) : 0);
        TR(question, `translate(${X(410)} 820) scale(${Math.max(.001, q)}) translate(${-X(410)} -820)`);
        trace(cs, soleil, sm(seg(lt, S0, S0 + 1.4))); legS.setAttribute("opacity", seg(lt, S0, S0 + .4));
        trace(co, oeil, sm(seg(lt, O0, O0 + 1.4))); legO.setAttribute("opacity", seg(lt, O0, O0 + .4));
      };
    }},

    // ---------- Scène 4 : le coucher de soleil ----------
    {fin: 1.6, phrases: [
      "Au coucher du soleil, sa lumière doit traverser beaucoup plus d'air pour nous atteindre.",
      "En chemin, presque tout le bleu rebondit ailleurs : il ne reste que l'orange et le rouge."],
    construire(g, sc) {
      fond(g);
      const CT = [820, 2000], RT = 1000, RA = 1120, O = [820, 1000];   // Terre, atmosphère (épaisseur exagérée), observateur
      const ciel = E("circle", {cx: CT[0], cy: CT[1], r: RA, fill: C.bleu, opacity: .28}, g);
      const cielSoir = E("circle", {cx: CT[0], cy: CT[1], r: RA, fill: C.orange, opacity: 0}, g);
      const exterieur = E("path", {stroke: C.lumiere, "stroke-width": 4, "stroke-dasharray": "14 12", "stroke-linecap": "round"}, g);
      const dedans = E("path", {"stroke-width": 11, "stroke-linecap": "round"}, g);
      const diffuses = []; for (let k = 0; k < 7; k++) diffuses.push(E("path", {stroke: C.bleu, "stroke-width": 8, "stroke-linecap": "round"}, g));
      E("circle", {cx: CT[0], cy: CT[1], r: RT, fill: "#16263B", stroke: "#2B4366", "stroke-width": 4}, g);
      const obs = E("g", {transform: `translate(${O[0]} ${O[1]})`}, g);
      E("circle", {cy: -50, r: 13, fill: C.texte}, obs);
      E("path", {d: "M0 -36 L0 -12 M-14 -26 L14 -26 M0 -12 L-10 0 M0 -12 L10 0", stroke: C.texte, "stroke-width": 6, "stroke-linecap": "round"}, obs);
      const soleil = E("circle", {r: 60}, g);
      const etiq = texte(g, 470, 1110, "L'AIR (ÉPAISSEUR EXAGÉRÉE)", 30, C.doux);
      const angle = (lt) => lerp(80, 8, sm(seg(lt, sc.a(0, .05), sc.a(0, .75)))) * Math.PI / 180;
      // longueur du trajet dans l'air : du bord de l'atmosphère jusqu'à l'observateur
      const trajet = (a) => { const d = [-Math.cos(a), -Math.sin(a)], m = [O[0] - CT[0], O[1] - CT[1]], b = m[0] * d[0] + m[1] * d[1], c = m[0] ** 2 + m[1] ** 2 - RA * RA; return {d, s: -b + Math.sqrt(b * b - c)}; };
      const sHaut = trajet(80 * Math.PI / 180).s, sBas = trajet(8 * Math.PI / 180).s;
      const D0 = sc.a(1, .1);

      return (lt, t) => {
        const a = angle(lt), {d, s} = trajet(a), k = seg(s, sHaut, sBas);
        const P = [O[0] + d[0] * 700, O[1] + d[1] * 700], A = [O[0] + d[0] * s, O[1] + d[1] * s];
        soleil.setAttribute("cx", P[0]); soleil.setAttribute("cy", P[1]);
        soleil.setAttribute("fill", melange(C.soleil, C.orange, k));
        exterieur.setAttribute("d", `M${P[0]} ${P[1]} L${A[0]} ${A[1]}`);
        exterieur.setAttribute("stroke-dashoffset", -t * 40);
        dedans.setAttribute("d", `M${A[0]} ${A[1]} L${O[0]} ${O[1] - 30}`);
        const rougit = seg(lt, D0, D0 + 1.2);
        dedans.setAttribute("stroke", melange(C.lumiere, C.orange, Math.max(.4 * k, rougit)));
        ciel.setAttribute("opacity", .28 * (1 - .5 * rougit)); cielSoir.setAttribute("opacity", .3 * rougit);
        etiq.setAttribute("opacity", 1 - seg(lt, sc.c[1], sc.c[1] + .4));
        diffuses.forEach((el, j) => {   // petits traits bleus qui quittent le rayon
          const f = (j + .5) / diffuses.length, B = [lerp(A[0], O[0], f), lerp(A[1], O[1] - 30, f)];
          const p = wrap(t * .9 + j * .37, 1), n = [d[1] * (j % 2 ? 1 : -1), -d[0] * (j % 2 ? 1 : -1)];
          el.setAttribute("d", `M${B[0] + n[0] * 120 * p} ${B[1] + n[1] * 120 * p} l${n[0] * 40} ${n[1] * 40}`);
          el.setAttribute("opacity", seg(lt, D0, D0 + .5) * (1 - p));
        });
      };
    }},
  ],
});
