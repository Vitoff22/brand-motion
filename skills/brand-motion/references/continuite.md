# Brand Motion 3.0 • Rythme et raccords

## Choix de réalisation

Demander au client son rythme avec les trois options du mini-brief. Pour un choix délégué, partir de Normal et adapter au geste. Respecter les temps de lecture et les pauses du morceau. Ne pas confondre énergie et volume. Le téléphone, les visuels et la typographie doivent rester liés même au rythme le plus rapide.

| Choix | Valeur rhythm | Durée indicative par mouvement | Geste et son |
|---|---|---|---|
| Tranquille | tranquille | 0,7 à 1,4 s | Trajets amples, dérive lente, ponctuations fines, conserver une respiration |
| Normal | normal | 0,35 à 0,7 s | Accélération et freinage souples, reflets, balayages et impacts choisis |
| Dynamique | dynamique | 0,15 à 0,4 s | Davantage de gestes, trajectoires affirmées, inertie courte et impacts ciblés |

## Générer la partition

Copier les scripts et le modèle assets/brief.json selon production.md. Compléter les chemins et textes de marque avant de lancer les commandes depuis le projet. Ne jamais recopier dans une autre campagne les promesses du modèle Ondée.

- Renseigner rhythm, duration en secondes, music avec un chemin relatif au brief, start en secondes, audio_mode, et loop booléen. La valeur music égale à silence supprime tout son. La valeur sfx produit seulement les effets. Un champ music vide arrête la préparation. Garder sync vide. Réserver les anciens briefs sans rhythm au moteur classique de la version 2.
- Préférer des captures sans cadre de rapport voisin de 9:19,5. Associer les paires benefit, detail, poster aux trois écrans dans leur ordre d’apparition. Vérifier la lisibilité et le sens des textes. Les pistes tracks sont superposées sur la scène. Joindre leurs poses à celles du plan, vérifier le début et la fin. Si une séquence utilise une vidéo, choisir un instant source précis pour le contact, recalculer son départ en soustrayant la durée avant ce geste, puis coïncider avec la pose finale et vérifier le décalage. Ne pas étirer un enregistrement pour corriger un mauvais point de montage.
- Lancer la préparation dans un dossier neuf. Les sources restent intactes. Repartir du brief source dès que changent morceau, timing, médias, réglages ou durée. Employer la même partition pour tous les exports. Relier les passes 3D haute fréquence dans une copie de ready.json en conservant score.

```bash
python3 scripts/score.py brief.json montage
python3 scripts/studio.py montage/ready.json renders/planche.jpg
python3 scripts/studio.py montage/ready.json renders/animatique.mp4 --preset draft
python3 scripts/raccords.py montage/ready.json renders/animatique.mp4 controles-draft
python3 scripts/studio.py montage/ready.json renders/social.mp4 --preset social
python3 scripts/studio.py montage/sans-musique.json renders/sans-musique.mp4 --preset social
python3 scripts/raccords.py montage/ready.json renders/social.mp4 controles-social
python3 scripts/quality.py renders/social.mp4 qualite-social --expect social
```

Le script score.py propose un montage de quatre secondes ou plus. Il ajuste la densité à la durée, au rythme et aux écrans disponibles. Pour un film plus court, composer manuellement un seul geste. Les repères du fichier timeline.json indiquent le début de l’anticipation, la pose à atteindre et les numéros d’image à partir de zéro. Le moteur arrondit le contact au 1/60 s le plus proche puis double son indice à 120 i/s. Les poses intermédiaires sont recalculées. Le brouillon à 24 i/s arrondit à sa propre cadence.

Les attaques sont détectées puis affinées sur l’enveloppe sonore. En l’absence d’accent proche, la pose est libre. Les accents voisins modulent légèrement le mouvement. Les microgestes et respirations doivent suivre la phrase musicale. Vérifier au casque les graves et les changements de section. Corriger manuellement avec contacts, par exemple `{"phone":3.5,"swipe1":6.0}`, en secondes depuis le début du montage. Utiliser uniquement des noms présents dans la partition calculée. Ne pas modifier le contact loop réservé à la fin. Vérifier la place laissée pour lire la signature après édition.

## Construire un plan continu

1. Lire la partition puis adapter scripts/continuous.py et l’ordre de scripts/score.py dans la copie du projet. Choisir un fil conducteur propre à la marque, par exemple un tracé qui devient trajet, altitude et signature. Le moteur fournit une base logo → icône → téléphone → geste → signature. Modifier l’objet, le cadrage et la preuve produit pour chaque campagne. Changer les trajectoires et les matières entre films. Sur un film long ajouter des gestes utiles ou des passes animées pendant les longues tenues.
2. Animer les mêmes objets dans un espace partagé. Les bornes d’une pose sont start et contact. L’interpolation à vitesse et accélération nulles aux extrémités convient aux arrêts. Pour un mouvement traversant, conserver la tangente et la vitesse avec une courbe commune. Anticiper la révélation et faire arriver le résultat sur le temps fort. Laisser le regard se poser avant de relancer.
3. Partager la même progression entre masque, image, texte et caméra. Privilégier une seule action dominante. Les captures glissent dans le même écran, les différents titres traversent des espaces distincts. Limiter le flou aux déplacements rapides. Les commandes de l’appli et le résultat restent lisibles. Exclure les éclairs et les coupes décoratives.
4. Si loop est vrai, la coque rejoint le signe initial avec alignement du cadre et de la dérive. Comparer les images en lecture répétée. Les superpositions externes doivent également se raccorder. Cette option est visuelle. Pour une boucle musicale demandée, choisir les mesures et raccords à l’oreille, traiter la jonction dans la copie du mix puis réanalyser.

## Décisions audio

- auto conserve le titre choisi, laisse de la place aux attaques existantes et ajoute seulement des accents sélectionnés. Il réduit le gain du mix si la marge de crête le demande. Pour un rendu plus travaillé, ajuster la copie du mix et les pistes individuelles. Aucun changement de vitesse ou de structure implicite.
- intact conserve le mix sans bruitages, compression ou changement de niveau. L’encodage final peut le transcoder. Garder l’analyse pour synchroniser la vidéo.
- effects ajoute les ponctuations sans compression multibande. remix applique en plus la compression multibande et le réglage de niveau. Conserver les fichiers de travail et écouter les versions avant et après. Éviter la surenchère de sons, le masquage de la voix et les basses continues. Si le montage se suffit à lui-même, employer intact.
- Le balayage culmine au milieu du déplacement. Les impacts et sons tactiles commencent à la pose de contact. Pour ajuster les effets, modifier les événements dans une copie de mix.json et relancer sound.py mix. Mettre à jour music et start dans une copie de ready.json. Garder les marqueurs d’origine si le rythme n’a pas changé.

## Vérification

Examiner joins.jpg pour chaque mouvement. Les colonnes montrent le départ, le milieu, l’image précédente, le contact et l’image suivante. joins.json signale les variations visuelles abruptes, la distance à l’attaque détectée la plus proche et l’écart moyen entre dernière et première image de la boucle. Un effet peut masquer une attaque du morceau. Valider aussi sur la piste isolée. Contrôler à vitesse normale puis au ralenti, et revoir les titres, le cadrage, le passage de la caméra et chaque raccord. Corriger dans le projet puis relancer l’animatique et les contrôles avant livraison. L’absence d’alerte ne garantit pas la qualité artistique. Conserver l’arborescence relative des pistes, du montage, des médias et du brief dans les sources.
