# Pistes animées et 3D

**Version 3.** Pour un nouveau film, suivre continuite.md. Préparer le brief source avec score.py puis donner le chemin du fichier ready.json à studio.py pour chaque rendu. Les repères sync et l’horloge Ondée sont réservés au moteur classique. En mode continu, utiliser contacts. Ne pas traiter deux fois une piste déjà mixée.


## Construire une scène dans le moteur principal

Copier les scripts comme indiqué dans production.md. Le moteur de base produit le film de référence à partir de brief.json. Les clés facultatives `tracks` et `shutter` de `assets/tracks.json` s’ajoutent au niveau racine de ce brief. Reprendre uniquement les pistes utiles. Le dernier plan de l’exemple nécessite les PNG du rendu 3D. Tous les chemins sont relatifs au brief.

- La toile des pistes fait 900 × 1600 unités, origine en haut à gauche, centre (450,800). Les pistes se composent dans l’ordre du tableau. Les bornes `in` incluse et `out` exclue sont en secondes du montage final, indépendantes du remappage sync du moteur de base. Une piste `solid` opaque placée avant les autres peut recouvrir un plan.
- Pour x, y, rotation en degrés, scale, opacity et les paramètres numériques animables, fournir une constante ou un couple [départ, arrivée]. `delay` retarde le mouvement et `span` fixe sa durée. Les valeurs finales persistent jusqu’à out. Découper en pistes adjacentes aux points de changement de vitesse. Raccorder position, échelle et vitesse des deux côtés.
- `ease` accepte quatre coefficients de Bézier cubique, `linear` ou `spring`. Utiliser [0.2,0.8,0.2,1] pour l’arrivée, [0.76,0,0.24,1] pour la permutation et spring pour le rebond amorti d’un contrôle. Éviter les ressorts sur les textes longs. Pour la parallaxe, séparer avant-plan, écran et fond, même courbe avec amplitudes par exemple 140, 72 et 24 unités dans le sens opposé au mouvement caméra.
- `morph` attend deux chaînes de tracés SVG locaux `from` et `to`, mono-contour, centrés sur le pivot. Le script rééchantillonne à longueur d’arc constante puis choisit sens et point de départ. Pour un élément fermé, utiliser `closed: true`, `stroke: 0` pour remplir. Extraire au préalable les tracés, appliquer les transformations et convertir les lettres en courbes. Pour des contreformes, composer les sous-tracés par masque pair-impair dans la copie du moteur. Vérifier aux fractions 0, 0,25, 0,5, 0,75 et 1. En cas de pli, scinder aux points homologues. Pour Ondée, faire correspondre les trois rubans à O, D et e final seulement si cette transformation est demandée. Utiliser trois pistes simultanées, décaler les autres lettres vers leur position finale et conserver l’accent.
- `type` anime un texte sous masque avec offset vertical, size, width, font et color. Une piste par ligne permet la cascade. `liquid` introduit un aplat ondulé, raccorder à une scène de même couleur. `lens` réfracte les calques déjà composés dans un disque de rayon r avec strength. Laisser passer le reflet sur le signe avant la lecture.
- `sequence` accepte une suite PNG RGBA. Fournir `file` avec le champ `{frame:04d}`, `fps`, `first` et `width`. Une image fixe utilise un chemin sans champ. Vérifier que la suite couvre la durée exacte. Pour une capture en mouvement, extraire et recadrer le geste choisi en images. Superposer la suite sous le cadre, révéler la sélection puis maintenir le résultat. Conserver sa cadence d’origine et la déclarer si elle est moindre.
- `shutter` accepte `samples` de 2 à 8, `angle` de 90 à 180 degrés, `in`, `out` et `cuts` en secondes réelles. Un échantillon désactive le flou. Placer toutes les coupes franches dans cuts. Le moteur accumule les poses sous-image en lumière approximativement linéaire. Éviter un double flou sur une passe externe et vérifier les lettres à pleine résolution.

## Plan produit Blender

Le script phone.py génère un smartphone générique avec châssis métallique chanfreiné, verre, écran texturé, boutons, caméra à profondeur de champ et trois sources de studio. Il utilise Cycles, crée une scène .blend avec écran intégré et fond transparent. Un environnement EXR ou HDR autorisé peut être ajouté avec `--hdri media/studio.exr`. Utiliser une capture sans cadre proche de 3,01/6,55 et vérifier l’absence de double encoche. Adapter géométrie, éclairage, trajectoire et cadrage à la marque.

```bash
blender -b --factory-startup --python-exit-code 1 -P scripts/phone.py -- media/screen.png preview3d --width 270 --samples 12 --preview
blender -b preview3d/phone.blend -o //controle- -f 1,60,120
blender -b --factory-startup --python-exit-code 1 -P scripts/phone.py -- media/screen.png phone --width 1080 --frames 90 --fps 60 --samples 64
blender -b phone/phone.blend -a
```

La création du fichier .blend et le rendu de toute la suite sont distincts. Pour le master, recalculer la passe à 2160 de large, 180 images à 120 i/s pour 1,5 s dans un autre dossier, et actualiser les paramètres de sequence. Pour le brouillon, une passe réduite suffit. Déplacer les sources si le reflet masque le geste. Prévoir un plan d’ombre ou un shadow catcher si l’objet repose sur un support. Pour une interface animée, remplacer la texture fixe par une séquence synchronisée, puis contrôler trois poses. Utiliser une chaîne EXR et composition en haute précision pour une scène HDR linéaire native. Ne pas charger de script externe non vérifié dans Blender.

## Moteurs web facultatifs

Détecter les outils présents dans le projet avant de les sélectionner. Les modèles fournis nécessitent des dépendances locales séparées. Garder les versions du projet et le verrou de dépendances dans les sources. Sans dépendance disponible, réaliser la scène dans le moteur Python ou Blender. Ne pas annoncer un rendu sans l’avoir ouvert.

- **GSAP et HyperFrames** — copier `assets/web/index.html` dans un projet HyperFrames, fournir gsap.min.js local depuis la distribution GSAP installée, remplacer texte, courbe SVG et palette. Garder une timeline en pause enregistrée dans window.__timelines. Valider avec le binaire local hyperframes lint, puis inspect et render. Contrôler le cadrage au milieu des transitions. Recalculer les durées si le film change.
- **Remotion** — utiliser `assets/web/remotion.mjs` comme point d’entrée React dans un environnement Remotion compatible, placer screen.png dans public. Le composant AppShot expose nom, capture et palette. Tester le rendu avec le CLI local via `remotion render remotion.mjs AppShot scene.mp4`. Pour une passe transparente, utiliser un export d’images RGBA pris en charge par la version installée. Calculer chaque position depuis le numéro d’image.
- **Three.js** — importer `glass` depuis `assets/web/glass.mjs` dans le bundler local avec three. Passer un canvas, une texture sRGB prête au bon rapport et la résolution voulue. Appeler render avec une phase entre zéro et un à chaque image après chargement des textures, puis dispose. La lentille GLSL combine réfraction, dispersion et reflet. Capturer des PNG déterministes sans minuterie réelle. Pour la 3D complexe choisir Blender.
- Les modes web sont des plans intermédiaires. Conserver une base de temps commune au film, éviter de recompresser un extrait déjà publié et faire le mix final une seule fois.
