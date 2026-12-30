# Du cadrage au montage

## Préparer le plan

Conserver le brief et les choix validés. Décrire le point de vue, la focale, le mouvement, une action lisible, la lumière et le raccord avec le plan suivant. Identifier ce qui risque de paraître artificiel. Comparer les proportions et les reflets à des références autorisées. Pour chaque modèle, texture ou HDRI externe, noter la provenance, la licence et les crédits. Respecter les dimensions réelles et distinguer les détails déduits des éléments fournis.

Pour un volume filmé, utiliser Blender. Pour une interface seule, conserver le moteur graphique. Si un serveur MCP Blender est déjà configuré, l'utiliser pour ajuster une copie de travail. La ligne de commande suffit pour les contrôles ci-dessous. Travailler localement par défaut. Vérifier la disponibilité effective du GPU avant de le déclarer utilisé. Mesurer une image représentative avant de lancer un long calcul.

## Vérifier une scène Cycles

Depuis un projet initialisé avec director.py, adapter le fichier et la plage au plan. Utiliser un dossier neuf par essai. Pour un ancien projet, appeler le script du skill par son chemin complet.

```sh
blender -b media/volume/phone.blend --python-exit-code 1 -P scripts/shot_review.py -- renders/v01/clay
blender -b media/volume/phone.blend --python-exit-code 1 -P scripts/shot_review.py -- renders/v01/look --mode look --clip --start 1 --end 60
```

1. Examiner les PNG du début, du milieu et de la fin en argile. Contrôler silhouette, échelle, contacts et marges. Corriger la caméra si le sujet se perd. Ajouter --clip pour juger la trajectoire. Les sources lumineuses colorées restent actives. Les vitrages peuvent devenir opaques.
2. En mode look, évaluer les matières originales, les reflets et la mise au point. Pour un doute, comparer à caméra fixe en changeant un seul paramètre. Augmenter --samples ou --percent si le bruit masque le défaut. Par défaut, 4 échantillons et 25 % des dimensions nominales. Le proxy ignore le compositeur et le séquenceur. Les PNG préservent la transparence, le MP4 muet la perd.
3. Après correction, calculer la vraie séquence avec les réglages de livraison. Utiliser le champ media du parcours director avec une numérotation commençant à 1. Réserver les fichiers view aux contrôles. Vérifier ensuite le montage complet avec son et habillage.

## Revue chronométrée et reprise

Regarder à vitesse normale puis ralentir les passages suspects. Faire trois lectures ciblées du montage.

- Sans son, suivre le sujet, son poids, sa vitesse et la lisibilité du geste sur mobile.
- Examiner les bords, le fond, les ombres et chaque transition. Vérifier les scintillements et les sauts de cadence.
- Avec son si présent, associer les accents audibles aux actions et relever les décalages.

Compléter REVIEW.md dans le dossier du contrôle. Pour un montage sans Blender, créer ce journal avec temps, observation, cause probable, correction et version vérifiée. Le script prépare les repères, l'examen visuel reste à faire. Si la lecture vidéo ou audio manque, préciser les contrôles impossibles.

Conserver scène, paramètres, aperçu et journal par version. Résumer dans PROGRESS.md la meilleure version, les défauts restants, le budget utilisé et la prochaine plage à calculer. À la reprise, vérifier les fichiers et reprendre au dernier état valide. Recalculer la plage corrigée avec ses raccords puis revoir le film entier. Arrêter dès que la revue ne révèle plus de défaut pertinent, au plafond fixé par le client ou après quatre cycles par défaut. Livrer la meilleure version vérifiée en indiquant les limites restantes.
