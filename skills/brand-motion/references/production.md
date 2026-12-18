# Produire une campagne verticale

**Version 3.** Pour un nouveau film, suivre continuite.md. Préparer le brief source avec score.py puis donner le chemin du fichier ready.json à studio.py pour chaque rendu. Les repères sync et l’horloge Ondée sont réservés au moteur classique. En mode continu, utiliser contacts. Ne pas traiter deux fois une piste déjà mixée.


## Préparer un dossier autonome

Utiliser Python 3.10+ avec Pycairo, NumPy, SciPy, fontTools et Pillow 9.2+, FFmpeg avec libx264, libx265 et AAC, ffprobe et g++ compatible C++17 pour le master sous Linux. Sur les environnements où les bibliothèques sont installées par le système, tester aussi /usr/bin/python3. Travailler dans un dossier de projet neuf. Définir SKILL comme le dossier contenant ce SKILL.md.

```bash
mkdir -p scripts media renders
cp "$SKILL"/scripts/*.py "$SKILL"/scripts/pq.cpp scripts/
cp "$SKILL/assets/brief.json" brief.json
python3 -c 'import numpy, cairo, PIL, scipy, fontTools'
ffmpeg -hide_banner -encoders | grep -E 'libx264 |libx265 | aac '
```

Le brief fourni est un exemple de structure pour Ondée. Les chemins média sont à renseigner avec les fichiers du projet. Aucune piste ni capture n’est intégrée.

## Renseigner brief.json

- **name, signature, link, action, cta** — nom public, graphie de signature, domaine court vérifié, action courte de la fiche et invitation finale. En l’absence de site, remplacer la barre d’adresse par un geste d’accès réel dans la scène chrome.
- **symbol** — garder `ondee-waves` exclusivement pour le signe Ondée. Sinon donner le chemin du signe seul, en PNG transparent haute définition. Le moteur emploie son alpha comme masque teinté. Utiliser uniquement une variante monochrome permise. Pour une identité multicolore, adapter symbol, icon, reveal et word pour composer les couleurs et la signature originales.
- **colors** — quatre couples nom et hexadécimal à six chiffres dans l’ordre couleur principale claire, fond profond, accent lisible sur fond profond, papier clair. Si la marque utilise un fond blanc, adapter les fonctions de contraste et les dégradés dans scene.py. **fonts** accepte des chemins relatifs par rôle, par exemple `{"b":"media/Gras.ttf","r":"media/Regular.ttf"}`. Les autres rôles sont l pour léger, s pour demi-gras, x pour extra-gras et m pour monospace. Le moteur cherche Inter, Open Sans et DM Mono puis DejaVu Sans. Consigner les polices réelles et leurs licences dans les sources.
- **profile, promise, benefit, detail, poster** — deux lignes chacune. Garder les lignes de gros titre courtes pour conserver leur impact. **words** contient quatre éléments de l’univers de l’appli. Désactiver **earbud** hors des usages audio.
- **screens** — une à trois captures verticales sans cadre, par ordre d’apparition. Préférer un rapport proche de 9:19,5. **art** — un à quatre visuels horizontaux, le premier sert d’affiche. Les médias sont cadrés au centre sans étirement puis réutilisés si nécessaire. Avec un seul écran, remplacer le balayage vers le même écran par un geste ou un agrandissement pertinent. Vérifier tout recadrage.
- **music** — chemin relatif vers l’extrait demandé ou le mix validé. La valeur null bloque le rendu. Réserver la chaîne `silence` à un choix explicite sans piste. Pour des bruitages seuls, indiquer le fichier du mix de bruitages. **start** est la position de départ en secondes dans ce fichier. **duration** est la durée cible en secondes, arrondie à l’image près. Pour synchroniser les deux exports, préférer un multiple de 1/60 s.
- **sync** — liste de couples croissants [seconde de la nouvelle vidéo, seconde de référence]. Le début et la fin sont implicites. Par exemple `[[5.4,5.96],[12.35,12.70],[27.9,29.05]]` pour faire coïncider icône, promesse et mosaïque avec trois accents dans un film de 30 secondes. Écouter puis affiner les raccords. Si la durée varie beaucoup, réécrire aussi le découpage pour conserver les pauses.

## Adapter le scénario

Dans scripts/scene.py, modifier d’abord frame et late, puis les fonctions de plan. La composition utilise 900 × 1600 unités visibles autour de (592,480). Les coordonnées du rectangle visible vont de (142,−320) à (1042,1280). Les petites cases de la mosaïque sont rendues dans un cadre 1184 × 960. Les temps de scène sont internes. studio.render convertit les secondes musicales en secondes de référence puis en temps interne. Pour remplacer un plan, conserver ses bornes ou mettre à jour le raccord, les indicateurs de la planche dans KEYS et les temps des vignettes dans montage. Ne jamais rappeler la mosaïque dans une vignette.

- reveal, icon, mobile et home partagent le signe. Remplacer le tracé générique par des courbes du véritable logo si disponibles. Pour un morphing de lettres, rééchantillonner les tracés avec une même orientation et un nombre de points compatible. Contrôler les silhouettes intermédiaires.
- chrome, profile, title, colors et typepage présentent l’identité. Remplacer une démonstration de palette par un écran utile quand le produit doit primer.
- wake, stack, sounds et billboard sont des scènes interchangeables. Adapter au moins la mise en situation et le geste produit au scénario. Employer une véritable capture de l’action si le geste est complexe. Pour un objet qui tourne fortement, réaliser une passe 3D avec profondeur et lumière cohérentes.
- pattern et montage signent le film avec les éléments déjà vus. Allonger la tenue du logo ou du CTA si le domaine est long.

## Produire et vérifier les sorties

Depuis le dossier du projet, en adaptant les noms et l’interpréteur, utiliser des chemins de sortie neufs. Le script refuse tout écrasement.

```bash
python3 -B scripts/studio.py brief.json renders/planche.jpg
python3 -B scripts/studio.py brief.json renders/animatique.mp4 --preset draft
python3 -B scripts/studio.py brief.json renders/TikTok.mp4 --preset social
python3 -B scripts/studio.py brief.json renders/Master-HDR10.mp4 --preset hdr
```

Faire un test technique avec `--test-frames 30` et un autre nom avant un long rendu. La planche montre 18 instants. Le brouillon est calculé à 24 i/s. Chaque export final recalcule les positions à sa cadence, sans interpolation d’un MP4 antérieur. Le son est transcodé en AAC stéréo 48 kHz, cible 320 kbit/s si présent. Conserver la piste originale pour les sources selon les droits disponibles.

Pour le master, pq.cpp convertit les graphismes RVB 8 bits en lumière linéaire, applique une courbe de hautes lumières, convertit les primaires vers BT.2020 puis applique ST 2084 et écrit du YUV 4:2:0 10 bits. Les blancs atteignent environ 425 nits. Le moniteur de référence est déclaré à 1 000 nits. Un contenu filmé en HDR natif exige une chaîne haute précision distincte. Ne pas recopier les mesures MaxCLL ou MaxFALL d’une autre campagne.

```bash
ffprobe -v error -show_streams -show_format renders/TikTok.mp4
ffprobe -v error -select_streams v -read_intervals '%+#1' -show_frames renders/Master-HDR10.mp4
ffmpeg -v error -sseof -1 -i renders/Master-HDR10.mp4 -f null -
ffmpeg -hide_banner -i renders/TikTok.mp4 -vn -af ebur128=peak=true -f null -
```

Omettre le contrôle audio pour le silence. Le script vérifie les dimensions, le nombre d’images, la cadence, le codec, la colorimétrie et la durée du son. Inspecter le début, le milieu et la fin en mouvement, y compris les dégradés et les transitions sur les accents. Contrôler les sous-titres ou textes éventuels sans les recouvrir avec l’interface TikTok. Joindre les seules ressources du projet dans l’archive. Exclure brouillons, caches, binaires temporaires, identifiants et tout média sans autorisation de redistribution.
