// Exemple de la skill video-2d-histoire : « Pourquoi le ciel est bleu » (une partie, 5 scènes, 12 phrases).
// Il montre la syntaxe et le style « motion design » : fond clair, en-tête numéroté, cadres, schémas qui
// se construisent, zone des schémas entre y 250 et 1060 (sous-titres et présentateur en dessous).
// Les outils du moteur (E, TR, seg, sm, lerp, back, texte, cadre, pastille, PAL…) sont globaux.
const rnd = alea(11);

// ---------- Outils de cet exemple ----------
function fond(g, num, titre) {   // fond clair et en-tête de scène : numéro en accent, titre en encre
  E("rect", {width: 1080, height: 1920, fill: PAL.fond}, g);
  const t = E("g", {}, g);
  texte(t, 80, 150, num, 28, PAL.accent, "start", 600).setAttribute("letter-spacing", "4");
  texte(t, 80, 214, titre, 58, PAL.encre, "start", 700);
  return t;
}
function melange(a, b, p) {   // mélange de deux couleurs "#rrggbb"
  const u = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16)), v = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  return `rgb(${u.map((x, k) => Math.round(lerp(x, v[k], p))).join(",")})`;
}
const COULEURS = ["#6D4AA8", "#2F6FB5", "#2E9BB0", "#3E8E5A", "#E0A526", "#D9772B", "#C2412D"];   // violet -> rouge
function onde(p, couleur, ep = 6) {   // onde horizontale : set(x0, x1, y, longueur, amplitude, phase)
  const el = E("path", {stroke: couleur, "stroke-width": ep, fill: "none", "stroke-linecap": "round"}, p);
  return {el, set(x0, x1, y, L, A, ph) {
    let d = ""; for (let x = x0; x <= x1; x += 4) d += (d ? "L" : "M") + x + " " + (y + A * Math.sin(2 * Math.PI * x / L - ph)).toFixed(1);
    el.setAttribute("d", x1 - x0 < 4 ? "" : d);
  }};
}
// Fondu qui monte ; (x, y) = position de l'élément s'il a déjà une translation (pastille).
const monte = (el, p, x = 0, y = 0) => { el.setAttribute("opacity", clamp(p * 1.6)); TR(el, `translate(${x} ${y + 26 * (1 - sm(p))})`); };

HISTOIRE({
  titre: "Pourquoi le ciel est bleu",
  partie: 1, parties: 1,
  voix: "fr-FR-HenriNeural", debit: "+0%",
  dire: [],
  scenes: [
    // ---------- 01 : la lumière blanche est un mélange ----------
    {phrases: [
      "La lumière du Soleil est blanche. Alors pourquoi le ciel, lui, est-il bleu ?",
      "Parce que cette lumière blanche est en fait un mélange de toutes les couleurs, comme dans un arc-en-ciel.",
      {texte: "Et chaque couleur voyage comme une vague : le bleu fait des petites vagues serrées, le rouge de grandes vagues espacées.", geste: "explique"}],
    construire(g, sc) {
      const tete = fond(g, "01", "Pourquoi le ciel est bleu ?");
      const S = [190, 420];
      const rayons = E("g", {}, g);
      for (let k = 0; k < 12; k++) E("path", {d: "M0 -106 L0 -132", stroke: PAL.ocre, "stroke-width": 8, "stroke-linecap": "round", transform: `rotate(${k * 30})`}, rayons);
      const soleil = E("circle", {r: 82, fill: PAL.ocre, stroke: PAL.encre, "stroke-width": 4}, g);
      const ENTREE = [498, 600], SORTIE = [706, 610];   // sur les faces gauche et droite du prisme
      const eventail = E("g", {}, g);
      COULEURS.forEach((c, k) => { const h = 380 / 7, y = 420 + k * h; E("path", {d: `M${SORTIE[0]} ${SORTIE[1]} L1040 ${y} L1040 ${y + h} Z`, fill: c}, eventail); });
      const faisceau = [E("path", {stroke: PAL.encre, "stroke-width": 26, "stroke-linecap": "round"}, g), E("path", {stroke: "#FFF8E6", "stroke-width": 16, "stroke-linecap": "round"}, g)];
      const prisme = E("path", {d: "M600 410 L780 740 L420 740 Z", fill: "#fff", stroke: PAL.encre, "stroke-width": 4, "stroke-linejoin": "round"}, g);
      const etiq = pastille(g, 200, 600, "lumière blanche");
      const carteB = cadre(g, 80, 790, 920, 125), carteR = cadre(g, 80, 935, 920, 125);
      texte(carteB, 112, 836, "Bleu", 34, PAL.bleu, "start"); texte(carteB, 200, 836, "petites vagues serrées", 30, PAL.doux, "start", 500);
      texte(carteR, 112, 981, "Rouge", 34, PAL.rouge, "start"); texte(carteR, 222, 981, "grandes vagues espacées", 30, PAL.doux, "start", 500);
      const ob = onde(carteB, PAL.bleu, 7), or = onde(carteR, PAL.rouge, 7);   // longueurs 80 et 124 : rapport 450 / 700
      const F0 = sc.a(0, .1), SP = sc.a(1, .15), B0 = sc.a(2, .25), R0 = sc.a(2, .65);

      return (lt, t) => {
        monte(tete, seg(lt, 0, .5));
        const sp = Math.max(.001, back(seg(lt, .1, .6)));
        TR(soleil, `translate(${S[0]} ${S[1]}) scale(${sp})`);
        TR(rayons, `translate(${S[0]} ${S[1]}) rotate(${t * 10}) scale(${sp})`);
        monte(prisme, seg(lt, .3, .8));
        const f = sm(seg(lt, F0, F0 + 1.1));
        faisceau.forEach((el) => el.setAttribute("d", f < .01 ? "" : `M${S[0] + 70} ${S[1] + 50} L${lerp(S[0] + 70, ENTREE[0], f)} ${lerp(S[1] + 50, ENTREE[1], f)}`));
        monte(etiq, seg(lt, F0 + .8, F0 + 1.3), 200, 600);
        const e = sm(seg(lt, SP, SP + .9));
        eventail.setAttribute("opacity", e > 0 ? 1 : 0);
        TR(eventail, `translate(${SORTIE[0]} 0) scale(${Math.max(.001, e)} 1) translate(${-SORTIE[0]} 0)`);
        monte(carteB, seg(lt, B0, B0 + .6)); monte(carteR, seg(lt, R0, R0 + .6));
        ob.set(112, 968, 880, 80, 20, t * 6); or.set(112, 968, 1025, 124, 20, t * 6 * 80 / 124);
      };
    }},

    // ---------- 02 : l'air fait rebondir la lumière ----------
    {phrases: [
      "Pour arriver jusqu'à nous, cette lumière traverse l'air, rempli de minuscules molécules, bien trop petites pour être vues.",
      "Quand la lumière les touche, une partie rebondit dans toutes les directions.",
      {texte: "Et les petites vagues bleues rebondissent bien plus que les grandes vagues rouges : environ six fois plus.", geste: "doigt"}],
    construire(g, sc) {
      const tete = fond(g, "02", "L'air fait rebondir la lumière");
      const M = [540, 540];
      const anneaux = [0, 1, 2, 3].map(() => ({b: E("circle", {cx: M[0], cy: M[1], fill: "none", stroke: PAL.bleu, "stroke-width": 5}, g), r: E("circle", {cx: M[0], cy: M[1], fill: "none", stroke: PAL.rouge, "stroke-width": 5}, g)}));
      const ob = onde(g, PAL.bleu, 6), or = onde(g, PAL.rouge, 6);
      const mol = E("g", {}, g);
      [-44, 44].forEach((dx) => E("circle", {cx: dx, r: 58, fill: PAL.accentPale, stroke: PAL.encre, "stroke-width": 4}, mol));
      const etiq = pastille(g, M[0], 660, "molécule d'air");
      // barres : bleu (450 nm) contre rouge (700 nm), rapport (700 / 450)⁴ ≈ 5,9
      const carte = cadre(g, 80, 740, 920, 320);
      texte(carte, 112, 792, "Ce qui rebondit", 34, PAL.encre, "start");
      texte(carte, 112, 880, "Bleu", 34, PAL.bleu, "start"); texte(carte, 112, 996, "Rouge", 34, PAL.rouge, "start");
      const bb = E("rect", {x: 240, y: 840, height: 58, rx: 12, fill: PAL.bleu, stroke: PAL.encre, "stroke-width": 3}, carte);
      E("rect", {x: 240, y: 956, width: 96, height: 58, rx: 12, fill: PAL.rouge, stroke: PAL.encre, "stroke-width": 3}, carte);
      const fois = pastille(carte, 0, 869, "× 6", {fond: PAL.accent, bord: PAL.accent, couleur: "#fff"});
      const MO = sc.a(0, .62), D0 = sc.a(1, .35), C0 = sc.a(2, .05), B0 = sc.a(2, .45);

      return (lt, t) => {
        monte(tete, seg(lt, 0, .5));
        const w = sm(seg(lt, .3, 1.6));
        ob.set(80, lerp(80, 1000, w), 505, 52, 20, t * 8); or.set(80, lerp(80, 1000, w), 575, 80, 20, t * 8 * 52 / 80);
        TR(mol, `translate(${M[0]} ${M[1]}) scale(${Math.max(.001, back(seg(lt, MO, MO + .45)))}) rotate(${Math.sin(t * 1.3) * 6})`);
        monte(etiq, seg(lt, MO + .3, MO + .8), M[0], 660);
        const d = seg(lt, D0, D0 + .4);
        anneaux.forEach((a, k) => {
          const r = 110 + wrap((lt - D0) * 160 + k * 70, 280), o = d * (1 - (r - 110) / 280);
          a.b.setAttribute("r", r); a.b.setAttribute("opacity", .85 * o);
          a.r.setAttribute("r", r + 16); a.r.setAttribute("opacity", .15 * o);   // rouge : six fois moins
        });
        monte(carte, seg(lt, C0, C0 + .6));
        const pb = sm(seg(lt, B0, B0 + 1.1)), lb = 96 * lerp(1, 5.9, pb);
        bb.setAttribute("width", lb);
        TR(fois, `translate(${240 + lb + 70} 869) scale(${Math.max(.001, back(seg(lt, B0 + 1, B0 + 1.4)))})`);
      };
    }},

    // ---------- 03 : le bleu vient de partout ----------
    {phrases: [{texte: "Résultat : du bleu nous arrive de partout dans le ciel. C'est lui que nous voyons.", geste: "ouvert"}],
    construire(g, sc) {
      const tete = fond(g, "03", "Le bleu vient de partout");
      const ciel = cadre(g, 80, 270, 920, 790, {fond: PAL.bleuPale});
      E("rect", {x: 82, y: 950, width: 916, height: 108, fill: PAL.bord}, ciel);
      const O = [540, 950];
      const obs = E("g", {transform: `translate(${O[0]} ${O[1]})`}, ciel);
      E("circle", {cy: -62, r: 16, fill: PAL.encre}, obs);
      E("path", {d: "M0 -44 L0 -14 M-18 -32 L18 -32 M0 -14 L-13 0 M0 -14 L13 0", stroke: PAL.encre, "stroke-width": 7, "stroke-linecap": "round"}, obs);
      const points = [], lignes = [];
      for (let k = 0; k < 22; k++) {
        const x = 140 + rnd() * 800, y = 320 + rnd() * 540, d = rnd();
        points.push({ph: rnd(), d, a: E("circle", {cx: x, cy: y, fill: "none", stroke: PAL.bleu, "stroke-width": 4}, ciel), m: E("circle", {cx: x, cy: y, r: 10, fill: PAL.bleu}, ciel)});
        if (k % 3 === 0) lignes.push({x, y, el: E("path", {stroke: PAL.bleu, "stroke-width": 3, "stroke-linecap": "round"}, ciel)});
      }
      const etiq = pastille(g, 540, 1010, "c'est le ciel bleu", {fond: PAL.encre, couleur: "#fff"});
      const L0 = sc.a(0, .3), E0 = sc.a(0, .8);

      return (lt, t) => {
        monte(tete, seg(lt, 0, .5)); monte(ciel, seg(lt, .1, .6));
        points.forEach((p) => { const v = seg(lt, .4 + p.d, .8 + p.d), r = 12 + 56 * wrap(t * .7 + p.ph, 1); p.a.setAttribute("r", r); p.a.setAttribute("opacity", (1 - (r - 12) / 56) * v); p.m.setAttribute("opacity", v); });
        lignes.forEach((l, k) => { const f = sm(seg(lt, L0 + k * .15, L0 + k * .15 + .8)); l.el.setAttribute("d", f < .01 ? "" : `M${l.x} ${l.y} L${lerp(l.x, O[0], f)} ${lerp(l.y, O[1] - 80, f)}`); });
        monte(etiq, seg(lt, E0, E0 + .5), 540, 1010);
      };
    }},

    // ---------- 04 : et le violet ? ----------
    {phrases: [
      "Mais le violet fait des vagues encore plus serrées. Alors pourquoi le ciel n'est-il pas violet ?",
      "D'abord, le Soleil envoie moins de violet que de bleu.",
      {texte: "Ensuite, nos yeux voient mal le violet. Le mélange qui nous arrive, notre cerveau le voit bleu ciel.", geste: "doigt"}],
    construire(g, sc) {
      const tete = fond(g, "04", "Et le violet ?");
      const graphe = cadre(g, 80, 270, 920, 590);
      const X = (l) => 120 + (l - 380) / 320 * 840, Y0 = 830, H = 400;   // courbes schématiques (formes, pas des mesures)
      const soleil = (l) => (1 - Math.exp(-(l - 370) / 40)) * (1 - .0008 * Math.max(0, l - 480));
      const oeil = (l) => Math.exp(-(((l - 555) / 50) ** 2));
      const cs = E("path", {stroke: PAL.ocre, "stroke-width": 8, fill: "none", "stroke-linecap": "round"}, graphe);
      const co = E("path", {stroke: PAL.vert, "stroke-width": 8, fill: "none", "stroke-linecap": "round"}, graphe);
      const trace = (el, f, p) => { let d = ""; for (let l = 380; l <= lerp(380, 700, p); l += 4) d += (d ? "L" : "M") + X(l).toFixed(1) + " " + (Y0 - H * f(l)).toFixed(1); el.setAttribute("d", d); };
      const legS = pastille(graphe, 300, 326, "lumière du Soleil", {fond: PAL.ocrePale, bord: PAL.ocre});
      const legO = pastille(graphe, 330, 396, "ce que l'œil voit bien", {fond: PAL.vertPale, bord: PAL.vert, couleur: PAL.vert});
      const bande = E("g", {}, g);
      COULEURS.forEach((c, k) => E("rect", {x: 80 + k * 920 / 7, y: 900, width: 920 / 7 + 1, height: 90, fill: c}, bande));
      E("rect", {x: 80, y: 900, width: 920, height: 90, rx: 16, fill: "none", stroke: PAL.encre, "stroke-width": 3}, bande);
      texte(bande, 84, 1040, "violet", 30, PAL.doux, "start", 500); texte(bande, 996, 1040, "rouge", 30, PAL.doux, "end", 500);
      const cadreV = E("rect", {x: 70, y: 890, width: 152, height: 110, rx: 22, fill: "none", stroke: PAL.violet, "stroke-width": 7}, g);
      const question = pastille(g, 146, 840, "?", {fond: PAL.accent, bord: PAL.accent, couleur: "#fff", taille: 40});
      const S0 = sc.a(1, .1), O0 = sc.a(2, .1);

      return (lt, t) => {
        monte(tete, seg(lt, 0, .5)); monte(graphe, seg(lt, .2, .7)); monte(bande, seg(lt, .4, .9));
        cadreV.setAttribute("opacity", seg(lt, sc.a(0, .1), sc.a(0, .3)) * (1 - .75 * seg(lt, sc.a(2, .5), sc.a(2, .7))) * (.75 + .25 * Math.sin(t * 4)));
        const q = back(seg(lt, sc.a(0, .55), sc.a(0, .7)));
        question.setAttribute("opacity", q > .01 ? 1 - seg(lt, S0, S0 + .4) : 0);
        TR(question, `translate(146 840) scale(${Math.max(.001, q)})`);
        trace(cs, soleil, sm(seg(lt, S0, S0 + 1.4))); monte(legS, seg(lt, S0, S0 + .5), 300, 326);
        trace(co, oeil, sm(seg(lt, O0, O0 + 1.4))); monte(legO, seg(lt, O0, O0 + .5), 330, 396);
      };
    }},

    // ---------- 05 : le coucher de soleil ----------
    {fin: 1.6, phrases: [
      "Au coucher du soleil, sa lumière doit traverser beaucoup plus d'air pour nous atteindre.",
      {texte: "En chemin, presque tout le bleu rebondit ailleurs : il ne reste que l'orange et le rouge.", geste: "explique"}],
    construire(g, sc) {
      const tete = fond(g, "05", "Et au coucher du soleil ?");
      const zone = E("clipPath", {id: "s5-zone"}, g); E("rect", {x: 0, y: 250, width: 1080, height: 820}, zone);
      const dessin = E("g", {"clip-path": "url(#s5-zone)"}, g);
      const CT = [760, 2050], RT = 1150, RA = 1290, O = [760, 900];   // Terre, air (épaisseur exagérée), observateur
      E("circle", {cx: CT[0], cy: CT[1], r: RA, fill: PAL.bleuPale}, dessin);
      const soir = E("circle", {cx: CT[0], cy: CT[1], r: RA, fill: "#F6D2B4", opacity: 0}, dessin);
      const dehors = E("path", {stroke: PAL.encre, "stroke-width": 4, "stroke-dasharray": "14 12", "stroke-linecap": "round"}, dessin);
      const dedans = E("path", {"stroke-width": 16, "stroke-linecap": "round"}, dessin);
      const diffuses = []; for (let k = 0; k < 7; k++) diffuses.push(E("path", {stroke: PAL.bleu, "stroke-width": 8, "stroke-linecap": "round"}, dessin));
      E("circle", {cx: CT[0], cy: CT[1], r: RT, fill: PAL.gris, stroke: PAL.encre, "stroke-width": 4}, dessin);
      const obs = E("g", {transform: `translate(${O[0]} ${O[1]})`}, dessin);
      E("circle", {cy: -62, r: 16, fill: PAL.encre}, obs);
      E("path", {d: "M0 -44 L0 -14 M-18 -32 L18 -32 M0 -14 L-13 0 M0 -14 L13 0", stroke: PAL.encre, "stroke-width": 7, "stroke-linecap": "round"}, obs);
      const soleil = E("circle", {r: 70, stroke: PAL.encre, "stroke-width": 4}, dessin);
      const etiq = pastille(g, 300, 1000, "l'air · épaisseur exagérée");
      const RAD = Math.PI / 180;
      const trajet = (a) => { const d = [-Math.cos(a), -Math.sin(a)], m = [O[0] - CT[0], O[1] - CT[1]], b = m[0] * d[0] + m[1] * d[1], c = m[0] ** 2 + m[1] ** 2 - RA * RA; return {d, s: -b + Math.sqrt(b * b - c)}; };
      const sHaut = trajet(65 * RAD).s, sBas = trajet(8 * RAD).s, D0 = sc.a(1, .1);

      return (lt, t) => {
        monte(tete, seg(lt, 0, .5)); monte(etiq, seg(lt, sc.a(0, .3), sc.a(0, .5)), 300, 1000);
        const a = lerp(65, 8, sm(seg(lt, sc.a(0, .05), sc.a(0, .8)))) * RAD, {d, s} = trajet(a), k = seg(s, sHaut, sBas);
        const P = [O[0] + d[0] * 520, O[1] + d[1] * 520], A = [O[0] + d[0] * s, O[1] + d[1] * s];
        soleil.setAttribute("cx", P[0]); soleil.setAttribute("cy", P[1]); soleil.setAttribute("fill", melange(PAL.ocre, "#D9572B", k));
        dehors.setAttribute("d", `M${P[0]} ${P[1]} L${A[0]} ${A[1]}`); dehors.setAttribute("stroke-dashoffset", -t * 40);
        const rougit = seg(lt, D0, D0 + 1.2);
        dedans.setAttribute("d", `M${A[0]} ${A[1]} L${O[0]} ${O[1] - 40}`);
        dedans.setAttribute("stroke", melange("#FFF1CF", "#D9772B", Math.max(.35 * k, rougit)));
        soir.setAttribute("opacity", .9 * rougit);
        diffuses.forEach((el, j) => {   // petits traits bleus qui quittent le rayon
          const f = (j + .5) / diffuses.length, B = [lerp(A[0], O[0], f), lerp(A[1], O[1] - 40, f)];
          const p = wrap(t * .9 + j * .37, 1), n = [d[1] * (j % 2 ? 1 : -1), -d[0] * (j % 2 ? 1 : -1)];
          el.setAttribute("d", `M${B[0] + n[0] * 120 * p} ${B[1] + n[1] * 120 * p} l${n[0] * 40} ${n[1] * 40}`);
          el.setAttribute("opacity", seg(lt, D0, D0 + .5) * (1 - p));
        });
      };
    }},
  ],
});
