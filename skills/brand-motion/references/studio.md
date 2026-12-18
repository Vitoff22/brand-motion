# Analyse, son et livraison

**Version 3.** Pour un nouveau film, suivre continuite.md. Préparer le brief source avec score.py puis donner le chemin du fichier ready.json à studio.py pour chaque rendu. Les repères sync et l’horloge Ondée sont réservés au moteur classique. En mode continu, utiliser contacts. Ne pas traiter deux fois une piste déjà mixée.


## Entrées et recherche

Après le mini-brief, utiliser la page officielle et la fiche App Store ou Google Play du même éditeur si disponibles. Vérifier date, région, public, fonctionnalités et modèle économique. Recouper promesse et captures avec la version à promouvoir. Distinguer une action réelle de l’app d’un décor publicitaire. Relever les sources et droits de diffusion dans le dossier du projet. Conserver les couleurs du thème pertinent, les références de fontes et les proportions du signe. Télécharger seulement les ressources publiques nécessaires ou utiliser les fichiers fournis. Éviter d’inclure données personnelles, cookies, secrets ou pages entières dans l’archive.

Copier les scripts comme indiqué dans production.md et lancer depuis le projet. Utiliser un dossier neuf pour chaque sortie. Les commandes suivantes illustrent des entrées locales après collecte. Les analyses de fichiers n’accèdent pas au réseau.

```bash
python3 scripts/analyse.py brand identite media/site.html media/marque.css media/logo.png media/screen.png
python3 scripts/analyse.py reference vision media/reference.mp4 --hz 10
python3 scripts/sound.py beats media/morceau.wav tempo --start 22 --seconds 30
```

- **Marque.** Lire brand.json et moodboard.jpg. Les couleurs dominantes sont des suggestions. Les sélecteurs CSS et fichiers HTML locaux fournissent couleurs, familles de polices, titres et chemins d’éléments graphiques. Pour des styles calculés dynamiquement, vérifier la page rendue. Composer ensuite la planche créative en ajoutant deux références de lumière ou de matière pertinentes et un exemple de hiérarchie visuelle.
- **Référence.** Examiner contact.jpg et reference.json. La variation de luminance et d’histogramme suggère des frontières. dx et dy expriment le déplacement apparent en fraction du cadre par échantillon. Avec OpenCV, le flux optique donne également une estimation de zoom radial. Sans OpenCV, la corrélation de phase estime la translation, le zoom reste indéterminé. Contrôler le zoom visuellement sur deux repères. Distinguer mouvement de caméra, geste de l’objet et simple transition graphique. Une accélération correspond à une variation de vitesse à confirmer visuellement. Les temps sont quantifiés au pas d’échantillonnage. Décoder les images voisines à cadence native pour décider du raccord. Pour une longue référence, travailler par extraits 9:16 et reporter les décalages de départ. Le rapport est un outil d’aide, jamais une liste de coupes à appliquer automatiquement.
- **Piste.** Comparer beats.json au son entendu. Librosa, si disponible, estime les temps. SciPy détecte aussi les attaques, les graves entre 30 et 150 Hz et les variations d’énergie. Un grave peut être une basse tenue ou une grosse caisse. Vérifier les tempos doubles ou divisés par deux en comptant huit pulsations. Si bpm est nul, suivre les respirations. Analyser la piste de référence uniquement pour comprendre ses raccords. Toujours recalculer la grille sur le morceau retenu. Les temps sont relatifs à l’extrait, sauf source_start. Reporter les couples utiles de suggested_sync dans sync. Déplacer le point de contact et non le début de l’anticipation sur la pulsation, à l’image près.

## Mixage autorisé

1. Si la consigne est de garder le mix intact, utiliser music et start dans le brief. Éviter tout traitement supplémentaire. Prévenir si le niveau pose un problème. Un transcodage AAC ne garantit pas une copie bit à bit.
2. Pour un habillage autorisé, copier assets/mix.json dans le projet. Remplacer les événements de démonstration par ceux du découpage. Renseigner music, start et duration. Sans musique, laisser music à null seulement si des effets seuls sont demandés. Un événement comprend le début at, length en secondes, un niveau crête isolé db et une position pan de −1 à +1 ou un couple pour une trajectoire. Les cinq sons synthétisés sont riser, impact, sub, whoosh et ui. Faire arriver le riser sur l’accent, centrer le whoosh sur le passage rapide, garder la sub au centre et réserver les impacts aux changements d’échelle.
3. Exécuter `python3 scripts/sound.py mix mix.json mixage`. Le moteur produit sfx.wav, premix.wav, mix.wav et mix.json à 48 kHz stéréo. Les fichiers de travail flottants peuvent dépasser 0 dBFS avant gain final. Utiliser uniquement le fichier mix.wav contrôlé dans le brief, avec start à zéro. Renseigner sfx.wav dans un second brief pour la version sans morceau. Ne pas additionner deux fois la piste de référence.
4. Si nécessaire, activer compress dans le fichier de mixage pour une compression douce sur trois bandes séparées à 160 Hz et 3,4 kHz avec détection stéréo liée. Ajuster music_db et doser les éléments à l’écoute. Le gain final vise par défaut −14 LUFS intégrés, avec priorité à la marge de −1,6 dBTP avant encodage. Ces repères sont des choix de mixage. Vérifier à bas volume, au casque, sur haut-parleur de téléphone et en mono. Pour de la voix, automatiser les baisses de musique dans une copie multipiste et vérifier chaque phrase.
5. Pour une composition originale explicitement demandée, construire un arrangement original séparé, puis l’analyser comme le morceau fourni. Le générateur d’effets ne compose pas à lui seul un morceau.

## Rendus

Partir du brief validé. Prévoir l’espace avec un test court dans la scène la plus chargée, en particulier pour le ProRes et les séquences 3D. Ne jamais fabriquer une cadence en répétant un fichier web. Utiliser le même timecode pour tous les exports. Pour les deux plateformes en 1080p60, utiliser un seul fichier commun si elles reçoivent exactement le même montage.

```bash
python3 scripts/studio.py brief.json renders/TikTok-Reels.mp4 --preset social
python3 scripts/studio.py brief-reels.json renders/Reels.mp4 --preset reels
python3 scripts/studio.py brief.json renders/Shorts.mp4 --preset shorts
python3 scripts/studio.py brief-120.json renders/Master-HDR10.mp4 --preset hdr
python3 scripts/studio.py brief.json renders/ProRes-HQ.mov --preset prores
python3 scripts/studio.py brief-sfx.json renders/Sans-musique.mp4 --preset social
python3 scripts/studio.py brief.json renders/Muet.mp4 --preset social --mute
```

Le second brief 120 est nécessaire seulement si des passes ou gestes changent à 120 i/s. Les sorties sociales sont en H.264 Rec.709 60 i/s et AAC si piste présente, TikTok et Reels en 1080 × 1920, Shorts en 2160 × 3840. Le master HEVC Main 10 est vertical 4K à 120 i/s avec transfert PQ et couleurs BT.2020. ProRes 422 HQ est en 4K60 Rec.709 10 bits avec PCM 24 bits si son. Indiquer que le moteur vectoriel part de graphismes RVB 8 bits et que les médias intégrés conservent leurs limites intrinsèques.

## Contrôle et correction

```bash
python3 scripts/quality.py renders/TikTok-Reels.mp4 qc-social --expect social --poster 12.9
python3 scripts/quality.py renders/Master-HDR10.mp4 qc-master --expect hdr
python3 scripts/quality.py renders/ProRes-HQ.mov qc-prores --expect prores
```

- Examiner quality.json, safe.jpg et cover.png. La miniature est extraite à la seconde choisie. Privilégier la source SDR et une pose lisible. Ajouter un titre composé dans la scène si nécessaire. Les rectangles de sécurité sont des marges indicatives, à adapter à la plateforme et au placement réel des commandes. Pour les langues installées dans Tesseract, utiliser par exemple `--ocr fra`. Relire aussi les captures et textes source, surtout noms, chiffres, accents et URL. Une détection de mots ne vérifie pas l’orthographe.
- Le contrôle décode le film, vérifie les horodatages vidéo, les pauses possibles à partir de 150 ms, la durée et les débuts des pistes, l’encodage et la colorimétrie. Avec son, il mesure LUFS et crête vraie. Les indicateurs ne détectent pas un retard perceptuel à l’intérieur d’une piste. Comparer les contacts visuels et sonores au début, au milieu et à la fin. Vérifier le détail des lettres, le banding, les aplats et reliefs en mouvement à taille réelle. Pour toute alerte, isoler la séquence, corriger la courbe, le cadrage, le débit ou les sources puis refaire le même test dans un dossier neuf.
- Si le remix est autorisé et qu’une crête excède −1 dBTP, `--fix-peak` crée une nouvelle copie avec gain réduit et répète le contrôle. Préférer une correction à la source pour éviter une génération AAC supplémentaire. Aucune suppression automatique des pauses ou réécriture du logo. Les erreurs bloquantes doivent être corrigées ou signalées avant livraison.
- Archiver brief, découpage, mix, pistes autorisées, scripts, fichiers de scène, ressources, polices redistribuables, commandes, versions et chemins de reliaison. Exclure les rendus temporaires, caches, environnements, sources privées non nécessaires et médias non redistribuables. Tester la reconstruction d’une planche et de quelques images après extraction dans un autre dossier. Associer chaque fichier livré à un usage et signaler tout profil non produit.
