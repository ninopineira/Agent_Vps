# Catalogue video-3d-ville

Généré par `scene3d.py --catalog`. Noms à utiliser dans story.json.

## Décors (74) — `"set"`

| Nom | Description | Ciel |
|---|---|---|
| `field` | prairie verte et collines | day |
| `road` | bord d'autoroute : herbe, glissière, asphalte, collines | day |
| `street` | rue résidentielle : trottoir et maison à bardage | day |
| `city` | centre-ville : immeubles, trottoir, lampadaires, route | day |
| `city_night` | ville la nuit : fenêtres allumées, lampadaires | night |
| `park` | parc : pelouse, allée, arbres, banc, lampadaire | day |
| `playground` | aire de jeux : toboggan, balançoire, bac à sable | day |
| `beach` | plage : sable, mer, parasol, palmier | day |
| `desert` | désert : dunes, cactus, soleil écrasant | day |
| `snow` | montagne enneigée : neige, sapins, bonhomme de neige | overcast |
| `forest` | forêt : sapins et feuillus, chemin de terre | day |
| `mountain` | haute montagne : rochers, sommets enneigés | day |
| `lake` | lac : berge, canards, barque, roseaux | day |
| `farm` | ferme : grange, clôture, bottes de foin, tracteur | day |
| `garden` | jardin : pelouse, fleurs, nain de jardin, maison derrière | day |
| `parking` | parking : places tracées, voitures | day |
| `gas_station` | station-service : auvent, pompes | day |
| `bus_stop` | arrêt de bus : abribus, trottoir, route | day |
| `train_station` | quai de gare : voie, TGV, horloge | day |
| `construction` | chantier : terre, grue, cônes, barrières, briques | day |
| `stadium` | stade de foot : pelouse rayée, cage, tribunes | day |
| `space` | espace : étoiles, planète à anneau | space |
| `moon` | surface lunaire : cratères, fusée, Terre au loin | space |
| `underwater` | fond marin : sable, algues, poissons, bulles | underwater |
| `rooftop` | toit-terrasse : béton, parapet, ville au loin, antenne | day |
| `village_square` | place de village : pavés, fontaine, maisons | day |
| `market` | marché : étals colorés, caisses de fruits | day |
| `school_yard` | cour d'école : bâtiment, panier de basket | day |
| `airport` | piste d'aéroport : avion, tour de contrôle | day |
| `harbor` | port : quai en bois, mer, bateau, caisses | day |
| `island` | île déserte : sable, palmier, mer tout autour | day |
| `camping` | camping au coucher du soleil : tente, feu de camp, sapins | sunset |
| `volcano` | volcan en éruption | sunset |
| `cemetery` | cimetière la nuit (humour noir léger) | night |
| `office` | bureau : mur crépi, bureau blanc, climatiseur | indoor |
| `open_space` | open space : bureaux avec écrans, plantes | indoor |
| `living_room` | salon : papier peint rayé, parquet, canapé vert | indoor |
| `kitchen` | cuisine : frigo, cuisinière, évier, carrelage | indoor |
| `bedroom` | chambre : lit, lampe, armoire | indoor |
| `bathroom` | salle de bain : carrelage, WC, baignoire, lavabo, miroir | indoor |
| `classroom` | salle de classe : tableau noir, pupitres | indoor |
| `supermarket` | supermarché : rayons garnis, caisse, caddie | indoor |
| `restaurant` | restaurant : tables nappées, chaises, cadres | indoor |
| `bakery` | boulangerie : vitrine de pains, comptoir | indoor |
| `hospital` | chambre d'hôpital : lit, rideau, moniteur cardiaque | indoor |
| `police_station` | commissariat : guichet POLICE, drapeau | indoor |
| `courtroom` | tribunal : estrade du juge, boiseries | indoor |
| `tv_studio` | plateau de JT : bureau présentateur, écran géant, projecteurs | indoor |
| `gym` | salle de sport : banc de muscu, tapis, miroirs | indoor |
| `library` | bibliothèque : rayonnages, table de lecture | indoor |
| `town_hall` | mairie / préfecture : guichets, borne à tickets, écran d'appel | indoor |
| `bank` | banque : guichet, distributeur, porte de coffre | indoor |
| `cinema` | salle de cinéma vue depuis l'écran : gradins de fauteuils rouges face caméra, éclairés par l'écran (s'asseoir : at [x, 0.35], pose sit, seat none) | indoor |
| `elevator` | ascenseur : parois métal, boutons | indoor |
| `garage` | garage : voiture, établi, étagère d'outils | indoor |
| `laundromat` | laverie : rangée de machines à laver | indoor |
| `metro` | rame de métro : sièges, barres, fenêtres | indoor |
| `airplane_cabin` | cabine d'avion : rangées de sièges, hublots | indoor |
| `waiting_room` | salle d'attente : chaises alignées, écran de numéro, plante | indoor |
| `prison` | cellule de prison : barreaux, lit de camp | indoor |
| `fast_food` | fast-food : comptoir, menus lumineux, plateaux | indoor |
| `hair_salon` | salon de coiffure : fauteuils, miroirs | indoor |
| `museum` | musée : tableaux, socle avec buste | indoor |
| `attic` | grenier : poutres, cartons, vieux fauteuil | indoor |
| `cellar` | cave : murs de pierre, bouteilles, tonneau | indoor |
| `castle` | salle de château : pierre, trône, drapeaux | indoor |
| `studio` | fond uni coloré (set_color) — idéal pour isoler un personnage | day |
| `boulevard` | boulevard haussmannien piéton de jour : immeubles crème, commerces, arbres, lampadaires, guirlandes multicolores, mairie au fond (axe +Y, piétons entre x = −6 et 6) | day |
| `boulevard_nuit` | le même boulevard la nuit : fenêtres et guirlandes allumées, lampadaires | night |
| `chambre` | chambre aux murs bleus : lit en bois couette rouge, chevet + lampe + réveil (clock = heure), tapis rond jaune, armoire, fenêtre à volets verts | indoor |
| `village` | rue de petit village de jour : école en brique, boulangerie, glacier, pharmacie, maisons colorées, arbres, bancs, lampadaires, mairie au fond (allée piétonne x = −6…6) | day |
| `village_nuit` | le même village la nuit, fenêtres et lampadaires allumés | night |
| `port` | village de pêcheurs sur une île : quai en pierre, mer, pontons, barques, maisons colorées, palmiers, lanternes, fanions, phare sur un rocher (la mer commence à y = 6) | day |
| `port_nuit` | le même port la nuit : lanternes, fenêtres et phare allumés | night |

Ciels disponibles pour `"sky"` : day, sunset, night, storm, space, overcast, underwater, indoor.

## Actions (103) — `"actions"`

| Nom | Effet |
|---|---|
| `rest` | revient à la pose neutre (bras le long du corps, visage normal) |
| `talk` | parle avec des gestes de la main droite (bouche synchronisée si speaking) |
| `explain` | explique avec les deux mains, paumes ouvertes |
| `whisper` | chuchote : se penche, main près de la bouche |
| `shout` | crie : bouche grande ouverte, penché en avant, poings serrés |
| `give` | tend un objet vers l'avant (side) |
| `hold` | tient un objet devant soi (side) — automatique si un accessoire est tenu |
| `show` | brandit un objet en l'air pour le montrer (side) |
| `point` | pointe du doigt devant (side) |
| `point_up` | pointe le ciel (side) |
| `point_side` | montre quelque chose sur le côté (side) |
| `wave` | fait coucou (side) |
| `phone` | regarde / téléphone avec un objet près du visage (side, l par défaut) |
| `call` | téléphone collé à l'oreille (side) |
| `type` | tape sur un clavier (mains devant, doigts qui bougent) |
| `eat` | mange : porte la main à la bouche plusieurs fois (side) |
| `drink` | boit : bras levé, tête en arrière (side) |
| `throw` | lance un objet (side) : armé puis lancer |
| `push` | pousse avec les deux mains |
| `pull` | tire quelque chose vers soi |
| `punch` | coup de poing cartoon répété (side) |
| `kick` | coup de pied (side) |
| `hug` | fait un câlin (bras en cercle devant) |
| `salute` | salut militaire (side) |
| `thumbs_up` | pouce levé, content (side) |
| `shock` | choc : bras en l'air, yeux exorbités, bouche ouverte, petit saut |
| `arms_up` | lève les deux bras |
| `surprise` | surpris : recule la tête, yeux grands, sourcils hauts |
| `scared` | a peur : tremble, mains devant, sourcils inquiets |
| `angry` | en colère : sourcils froncés, tremble |
| `rage` | fureur : poings serrés qui tremblent, crie |
| `sad` | triste : tête basse, épaules tombantes, sourcils tristes |
| `cry` | pleure : larmes qui coulent, tête basse |
| `laugh` | rit aux éclats : secoue le buste, bouche ouverte, yeux plissés |
| `smile` | sourit, content |
| `love` | amoureux : yeux qui battent, mains jointes sur le cœur, se dandine |
| `disgust` | dégoûté : recule, grimace, main levée |
| `proud` | fier : torse bombé, poings sur les hanches, menton levé |
| `bored` | s'ennuie : soupire, tête sur le côté, paupières lourdes |
| `confused` | perplexe : se gratte la tête, sourcil levé |
| `think` | réfléchit : main au menton, regard en l'air |
| `idea` | a une idée : doigt levé, petit saut, yeux grands |
| `facepalm` | facepalm : main sur le visage, tête baissée |
| `hide_face` | se cache le visage dans les mains |
| `shrug` | hausse les épaules, mains ouvertes |
| `sleep` | dort : yeux fermés, tête penchée, respire lentement |
| `yawn` | bâille, bras qui s'étirent |
| `stretch` | s'étire, bras au ciel, sur la pointe des pieds |
| `wink` | fait un clin d'œil, sourire en coin |
| `blink` | cligne des yeux plusieurs fois |
| `sweat` | transpire, stressé (goutte bleue sur le front) |
| `nod` | acquiesce (oui de la tête) |
| `refuse` | secoue la tête (non), sourcils froncés |
| `look` | tourne la tête : dir = left / right / up / down / camera |
| `look_around` | regarde à gauche puis à droite, méfiant |
| `headbang` | headbang (tête qui bat la mesure) |
| `bow` | révérence / s'incline |
| `lean` | s'appuie / se penche sur le côté (dir = left / right) |
| `kneel` | se met à genoux |
| `pray` | supplie / prie : à genoux, mains jointes |
| `sit_down` | s'assoit (sur ce qu'il y a derrière lui) |
| `stand_up` | se lève (depuis assis) |
| `fall` | tombe à la renverse (à plat dos) |
| `faint` | s'évanouit : vacille puis tombe en arrière |
| `fall_forward` | tombe face contre terre |
| `lie` | allongé sur le dos (immobile) dès le début |
| `tpose` | T-pose (bras à l'horizontale, comme un bug de jeu vidéo) |
| `dab` | fait un dab |
| `dance` | danse (hanches, bras et rebonds) |
| `disco` | danse disco : doigt pointé haut puis bas |
| `celebrate` | célèbre : sauts répétés, bras en l'air |
| `cheer` | encourage : poing qui pompe en l'air (side) |
| `clap` | applaudit |
| `flex` | montre ses muscles |
| `tremble` | tremble de froid ou de peur (tout le corps) |
| `shake` | secousse légère (vibration) |
| `wobble` | vacille comme une gelée (corps qui se déforme) |
| `walk` | marche jusqu'à dest [x, y] (se tourne tout seul) |
| `run` | court jusqu'à dest [x, y] (bras pliés, foulées rapides) |
| `sneak` | avance en douce, accroupi, sur la pointe des pieds (dest) |
| `moonwalk` | moonwalk : glisse en arrière vers dest |
| `slide` | glisse sans bouger les jambes jusqu'à dest (comme sur la glace) |
| `jump` | saute sur place (height) |
| `bounce` | rebondit en boucle comme une balle |
| `backflip` | salto arrière |
| `spin` | tourne sur lui-même (turns = nombre de tours) |
| `turn` | se tourne vers l'angle face (degrés) |
| `fly` | s'envole vers le ciel (height), bras écartés |
| `float` | lévite et flotte doucement (height) |
| `sink` | s'enfonce dans le sol ou dans un objet (depth) — pour se cacher |
| `rise` | surgit du sol ou d'un objet (depth) |
| `enter` | entre dans le champ depuis le côté (from_side = left / right) |
| `exit` | sort du champ en marchant (to_side = left / right) |
| `teleport` | disparaît puis réapparaît à dest [x, y] |
| `pop` | apparaît d'un coup (scale 0 → 1 avec rebond) |
| `vanish` | disparaît d'un coup (scale → 0) |
| `grow` | grandit (factor) |
| `shrink` | rapetisse (factor) |
| `squash` | s'écrase comme une crêpe puis reprend sa forme |
| `inflate` | gonfle comme un ballon |
| `explode` | gonfle puis explose (disparaît avec un flash de scale) |
| `stretch_tall` | s'étire en hauteur comme un élastique puis revient |
| `still` | ne bouge plus du tout (fige le personnage) |

## Accessoires (196) — `"props": [{"type": …}]`

| Nom | Description |
|---|---|
| `bottle` | biberon / bouteille d'eau |
| `wine` | bouteille de vin (text = étiquette) |
| `phone` | smartphone (text = heure / message à l'écran, color = écran) |
| `paper` | feuille avec en-tête rouge (text = AMENDE, PLAINTE…) |
| `letter` | enveloppe |
| `card` | carte bancaire / carte vitale (text) |
| `money` | liasse de billets |
| `coin` | grosse pièce d'or |
| `handcuffs` | menottes |
| `baguette` | baguette de pain (scale 5–15 pour une baguette géante) |
| `croissant` | croissant |
| `cheese` | part de fromage |
| `banana` | banane |
| `apple` | pomme |
| `carrot` | carotte |
| `ice_cream` | cornet de glace |
| `donut` | donut |
| `burger` | hamburger |
| `pizza` | pizza (à plat ; rot3 [90,0,0] pour la montrer) |
| `cake` | gâteau d'anniversaire (text) |
| `mug` | tasse / mug (text) |
| `cup` | pot de yaourt / gobelet (text) ; base au sol, scale 10–15 pour un pot géant |
| `toilet_paper` | rouleau de papier toilette |
| `plunger` | ventouse de plombier |
| `key` | grosse clé |
| `remote` | télécommande |
| `controller` | manette de jeu |
| `book` | livre (text = titre) |
| `laptop` | ordinateur portable ouvert (text = écran) ; base en z = 0 |
| `mic` | micro |
| `guitar` | guitare |
| `ball` | ballon (color) |
| `trophy` | trophée doré (text) ; base au sol |
| `crown` | couronne |
| `gift` | paquet cadeau ; base au sol |
| `suitcase` | valise ; base au sol |
| `broom` | balai |
| `hammer` | marteau |
| `umbrella` | parapluie ouvert (tenu) |
| `sign` | panneau sur pied (text, color) ; base au sol |
| `icon` | grosse pastille flottante avec une lettre (text, color) : notification, Bluetooth… |
| `bubble` | bulle de BD (text) flottante |
| `text` | texte 3D flottant (text, size, color) |
| `box` | boîte générique (size [l,p,h], color, text) ; base au sol |
| `crate` | caisse en bois ; base au sol |
| `bin` | poubelle ; base au sol |
| `chair` | chaise |
| `stool` | tabouret |
| `table` | table |
| `desk` | bureau d'écolier / de travail |
| `sofa` | canapé (color) |
| `armchair` | fauteuil |
| `bed` | lit (color = couette) |
| `hospital_bed` | lit d'hôpital |
| `lamp` | lampadaire d'intérieur (allumé) |
| `tv` | télé à écran plat sur meuble (text, color = écran) |
| `monitor` | écran d'ordinateur avec bandeau (text = titre, color = bandeau) ; centré |
| `computer` | ordinateur de bureau posé (écran + clavier) ; text = écran |
| `fridge` | frigo (text = magnet) |
| `oven` | cuisinière avec four |
| `sink` | évier / lavabo sur meuble |
| `washing_machine` | machine à laver |
| `toilet` | WC |
| `bathtub` | baignoire |
| `shower` | cabine de douche |
| `mirror` | miroir mural (z = hauteur du centre) |
| `wardrobe` | armoire |
| `bookshelf` | bibliothèque remplie de livres |
| `shelf` | rayon de supermarché garni de produits |
| `counter` | comptoir / guichet (text = pancarte au-dessus, color) |
| `checkout` | caisse de supermarché avec tapis |
| `display_case` | vitrine réfrigérée de boulangerie avec pains |
| `cash_register` | caisse enregistreuse |
| `blackboard` | tableau noir mural (text écrit à la craie) ; base au sol |
| `frame` | tableau accroché (z = centre ; color = peinture) |
| `clock` | horloge murale (z = centre) |
| `plant` | plante en pot |
| `curtain` | rideau / paravent |
| `bars` | barreaux de cellule (largeur 3 m) |
| `menu_board` | tableau de menu lumineux (z = centre) |
| `tray` | plateau repas fast-food |
| `ticket_machine` | borne à tickets d'attente |
| `queue_display` | écran « numéro appelé » (text = numéro ; z = centre) |
| `atm` | distributeur de billets |
| `vault` | porte de coffre-fort (z = centre) |
| `vending_machine` | distributeur de boissons |
| `cart` | caddie de supermarché |
| `cinema_seat` | rangée de 4 fauteuils de cinéma (rouges) |
| `plane_seat` | rangée de 3 sièges (avion, métro, train) |
| `judge_bench` | estrade de juge en bois (text) |
| `news_desk` | bureau de présentateur TV (text) |
| `podium` | pupitre d'orateur (text) |
| `dumbbell` | haltère (tenu) |
| `gym_mat` | tapis de sport |
| `bench_press` | banc de musculation avec barre |
| `pedestal` | socle de musée avec buste (text = cartel) |
| `house` | maison à bardage blanc, porte rouge (color) |
| `building` | immeuble (color, floors) |
| `shop` | devanture de magasin (text = enseigne, color) |
| `barn` | grange rouge |
| `tree` | arbre feuillu (color) |
| `pine` | sapin (color ; neige si snow: true) |
| `palm` | palmier |
| `cactus` | cactus |
| `bush` | buisson |
| `flower` | fleur (color = pétales) |
| `rock` | rocher (color) |
| `mushroom` | champignon géant |
| `fence` | clôture en bois (longueur 4 m) |
| `bench` | banc public |
| `streetlight` | lampadaire de rue (allumé) |
| `traffic_light` | feu tricolore (color = feu allumé : red / orange / green) |
| `cone` | cône de chantier |
| `barrier` | barrière de chantier rouge et blanche |
| `bus_shelter` | abribus (text = nom de l'arrêt) |
| `mailbox` | boîte aux lettres jaune |
| `hydrant` | bouche à incendie |
| `fountain` | fontaine de place |
| `stall` | étal de marché avec auvent rayé (color) et fruits |
| `hay` | botte de foin |
| `gas_pump` | pompe à essence |
| `canopy` | auvent de station-service (8 × 5 m) |
| `goal` | cage de foot |
| `hoop` | panier de basket |
| `swing` | balançoire |
| `slide` | toboggan |
| `parasol` | parasol de plage rayé |
| `sandcastle` | château de sable |
| `tent` | tente de camping (color) |
| `campfire` | feu de camp |
| `snowman` | bonhomme de neige |
| `snow_pile` | tas de neige |
| `pond` | mare (rayon 2 m) |
| `duck` | canard jaune |
| `fish` | poisson (color) |
| `seaweed` | algues |
| `boat` | barque (color) |
| `car` | voiture (color) |
| `bus` | bus (color, text = destination) |
| `truck` | camion (color) |
| `tractor` | tracteur |
| `bicycle` | vélo |
| `scooter` | trottinette électrique |
| `airplane` | avion de ligne (garé) |
| `helicopter` | hélicoptère |
| `train` | train / TGV (color) |
| `rails` | voie ferrée (longueur 30 m, axe X) |
| `rocket` | fusée |
| `ufo` | soucoupe volante (z = altitude) |
| `crane` | grue de chantier |
| `bricks` | palette de briques |
| `tower` | tour de contrôle |
| `planet` | planète avec anneau (color ; z = altitude) |
| `earth` | Terre vue de l'espace (z = altitude) |
| `sun` | soleil souriant (z = altitude) |
| `moon` | lune (z = altitude) |
| `cloud` | nuage (z = altitude) |
| `star` | étoile dorée (z = altitude) |
| `volcano` | volcan avec lave |
| `mountain` | montagne enneigée |
| `flag` | drapeau sur mât (color, text) |
| `gnome` | nain de jardin |
| `tombstone` | pierre tombale (text) — pour l'humour noir léger |
| `ladder` | échelle |
| `door` | porte seule dans son cadre (color, text) |
| `radar` | radar routier (rayures jaune et noir) |
| `speed_camera` | radar routier sur poteau ; base au sol |
| `spotlight` | projecteur de studio (allumé, orienté vers −Y) |
| `treasure` | coffre au trésor ouvert plein d'or |
| `reveil` | réveil digital, chiffres rouges lumineux (text = heure, ex. 07:00) ; base au sol |
| `table_chevet` | table de chevet en bois ; base au sol |
| `lampe_chevet` | petite lampe de chevet allumée ; base au sol |
| `tapis` | tapis rond (color) ; posé au sol |
| `fenetre` | fenêtre à volets verts (z = centre ; color = ciel derrière, ex. #1b2a55 la nuit) |
| `bonbonne` | bonbonne d'eau bleue avec étiquette goutte (à la main ou posée) |
| `lait` | bouteille de lait en verre, bouchon rouge (à la main) |
| `verre_lait` | verre de lait (à la main) |
| `doudou` | doudou ours en peluche (color) |
| `pomme_rouge` | grosse pomme rouge brillante (à la main) |
| `arbre_rond` | arbre de boulevard taillé en boules (color) |
| `lampadaire_paris` | lampadaire parisien noir à lanterne (allumé) |
| `potelet` | potelet / borne noire de trottoir |
| `guirlande` | guirlande lumineuse multicolore tendue (largeur 8 m ; color ignoré) |
| `choc` | traits d'emphase blancs autour d'un objet (« ding ! »), face caméra |
| `immeuble_paris` | immeuble haussmannien (façade vers −Y, 8 m de large ; lit = fenêtres allumées) |
| `mairie` | hôtel de ville : dôme, horloge, drapeaux, MAIRIE (façade vers −Y, 34 m) |
| `fanions` | guirlande de fanions colorés tendue (largeur 8 m) |
| `pancarte` | pancarte en carton tenue à la main (text, color = encre) |
| `lanterne` | lanterne sur poteau en bois (allumée) |
| `maison_couleur` | maison de village colorée à toit pentu, volets (color = murs, lit = fenêtres allumées) |
| `ecole` | école en brique rouge, portes bleues, bandeau ECOLE (text = autre nom) |
| `commerce` | commerce de village : façade crème, store rayé (color), enseigne (text = BOULANGERIE…) |
| `phare` | phare en pierre à bandes rouges, lanterne allumée (banners: true = bannières éclair) |
| `monstre_marin` | serpent de mer géant : anneaux qui sortent de l'eau (base = surface), tête à œil vert |
| `oeil_geant` | œil de monstre en très gros plan : écailles, iris vert lumineux, pupille fendue |
| `bulles` | colonne de bulles qui montent (sous l'eau) |
