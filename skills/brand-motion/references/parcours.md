# Guides ciblés

Le parcours standard est autonome. Pour un cas particulier, cibler la section utile du fichier correspondant. Réserver les longs diagnostics à une anomalie ou une demande explicite.

## Départ

Depuis la racine du skill, initialiser un nouveau dossier avec flow.py init. Le modèle Ondée montre la structure, remplacer tous les textes, couleurs, fonctions et médias d’exemple. Utiliser Python 3.10+ avec Cairo, NumPy, Pillow, SciPy, fontTools et FFmpeg, ffprobe et g++ pour le HDR. Sur Linux essayer /usr/bin/python3 si les paquets système ne sont pas visibles. Si le projet existe, conserver ses personnalisations. Pour un ancien projet compatible v3, copier seulement flow.py et notes.py à côté de ses scripts. Un ancien moteur sans score, un plan de moins de quatre secondes ou un rendu entièrement personnalisé utilise ses propres commandes et les mêmes contrôles de livraison.

## Sources et idées

Pour une page enregistrée, notes.py extrait les titres, le contenu visible et des indices de style avec une limite de 1 500 caractères. Pour un long README ou une page, --find isole les lignes pertinentes. Ce résumé est indicatif. Confirmer les détails avec les sources officielles et une planche des captures réelles. En présence de musique, sélectionner une phrase entière et une respiration finale en écoutant les candidats. Les scripts analyse.py et sound.py écrivent les résultats complets sur disque. Pour un film de référence, observer les poses, tenues, transitions, variations de vitesse et la relation aux attaques. Sans référence, partir du signe en gros plan, révéler le contexte, démontrer l’action et retrouver le signe en fin de film. Consulter direction.md pour reproduire la grammaire Ondée.

Différencier trois propositions par accroche, objet, preuve produit et fin. Si une direction est imposée, varier la narration à l’intérieur de ce choix. Garder un découpage local avec temps, texte exact, geste, poses, ressource et accent. Préserver la qualité artistique du sur-mesure. Pour une application de bureau, transformer le signe en fenêtre plutôt qu’en téléphone. Ne pas imposer de 3D à une interface plane. Si elle apporte du volume, suivre motion.md et vérifier silhouettes, lumière, matières, lisibilité et cadence native.

## Itérations

Chaque commande renvoie le dossier de travail et les noms des étapes. La partition est dans montage/data. Ne pas éditer les fichiers produits sous renders. Modifier le brief, la scène et les médias du projet puis relancer preview. Les entrées modifiées changent le dossier de rendu. Relancer la même commande après une interruption conserve les étapes terminées et crée un nouveau dossier pour l’étape interrompue. Attendre la fin du processus, lire les dernières lignes de run.log en cas d’erreur. Éviter les interrogations répétées. Ne pas exécuter deux fois la même commande simultanément. Après changement de polices système, dépendances, environnement ou ressource personnalisée hors brief, utiliser --fresh pour chaque commande concernée.

La partition partagée pilote les exports. Pour une correction manuelle, contacts associe un nom de geste affiché à une seconde du montage. Ne pas modifier le contact loop. Préserver la vitesse des séquences et le geste au moment de la pose. Sur un rendu externe ou pour une passe spéciale, conserver ready.json, score et les chemins relatifs. Si seul un encodage, un contrôle ou une analyse est demandé, appeler directement le script concerné. N’appliquer aucun second mix au même signal.

## Contrôle

Ouvrir les planches de raccords, les zones sûres et les images aux instants signalés. Contrôler le film en taille téléphone et plein écran, la fluidité, la boucle éventuelle, les fins de mots et les effets audio. Comparer les retouches au mix source. Un impact synthétique peut cacher un décalage. Écouter aussi la piste isolée. Vérifier les couleurs du SDR et du master HDR10 sur un lecteur adapté ou une prévisualisation convertie. Ne pas confondre une captation HDR native avec la mise en lumière HDR de graphismes SDR. Une alerte sur une tenue voulue exige une inspection visuelle. Corriger les vrais défauts à la source puis refaire les contrôles. Un extrait de test ne constitue pas un export complet.

Fournir le brief, la partition, les scripts, les scènes, les pistes séparées et les médias redistribuables avec chemins relatifs, versions et commandes. Exclure caches, journaux, données privées et ressources sous licence non transférable. Documenter leur reliaison. Décompresser et refaire une planche et des images de contrôle avant livraison.
