# Brand Motion 4.3

Le [contrôle de plan](../skills/brand-motion/references/plan-3d.md) ajoute des vues en argile, des aperçus Cycles sur une plage au choix et un journal de revue par version. Le script refuse de réutiliser un dossier existant. Les contrôles de mouvement, de raccords et de synchronisation restent à effectuer sur le montage.

## Brand Motion 4.2

[Retour au studio](../README.md) · [Guide de campagne](../skills/brand-motion/references/director.md) · [Tests](../examples/check.py)

Cette mise à jour réunit les trois volets de la série 4 dans une seule version. Un projet créé avec **brief.json** conserve le moteur 3.1. Pour essayer les nouvelles fonctions, crée un autre projet avec **director.py init** et reprends tes médias dans **campaign.json**.

## 4.0　Direction artistique

- Le questionnaire reprend les décisions déjà prises et précise le geste, le public, la durée, le son et les sorties.
- Onze traitements combinables et trois propositions structurent la recherche. Les exemples automatiques restent un point de départ. Le tableau scenes accepte un ordre inédit et des poses dessinées à la main.
- Tracés vectoriels à plusieurs contours, masques, profondeur, gain de zoom, amortissement et flou par échantillonnage temporel. Un SVG complexe demande de séparer et d’ordonner les contours.
- Le mode Signature anime trois ouvertures. Fixer variant avant d’exporter les masters. L’historique local est facultatif. Il compare les choix de réalisation, sans reconnaissance sémantique du film.

## 4.1　Musique et bruitages

- Avec l’autorisation de choisir le passage, classement de trois fenêtres au maximum, suivant la longueur disponible. L’analyse par bandes estime les attaques et repère les variations de niveau. Les repères manuels priment.
- Vingt-quatre sons synthétiques, panoramique, détection de la plage de fréquences de la parole et signature dérivée du nom de la marque.
- Le mix intact préserve la dynamique du morceau avant encodage. La compression multibande et le raccord sonore restent conditionnés par les choix du brief. Le moteur ne sépare pas les instruments et ne transcrit pas les paroles.

## 4.2　Production

- Cache vérifié par contenu pour l’analyse, le son et les segments vidéo. En modifiant uniquement le deuxième titre de la démo, le test réutilise le mix et trois segments sur cinq. Les deux autres partagent la transition modifiée. Ce résultat mesure les étapes réutilisées, sans estimation du coût en tokens.
- Quatre proportions, captions localisées, animation de captures, intégration de séquences Blender, déclinaisons avec et sans musique, export XML de coupes.
- Composition des lumières en flottant, intermédiaire 16 bits et encodage 10 bits pour le master graphique. Les médias 8 bits conservent leurs limites.
- Chaque version fournit des mesures et une grille éditoriale. La note artistique apparaît uniquement après saisie d’observations. Le proxy de compression est indicatif.

## Vérifications reproductibles

```bash
python examples/check.py -v
python examples/orbite.py build/showcase
python examples/demo.py build/legacy --rhythm normal
```

Le premier test couvre les styles et boucles, les scènes libres, le choix des préférences, la validation des paramètres, les effets, l’analyse et la réutilisation après retouche. Le deuxième génère la comparaison illustrée. Le dernier vérifie le parcours 3.1.

Les essais de production ont aussi porté sur des extraits 1080p60, 4K60, ProRes HQ, HDR 4K120 et une courte passe Blender. L’import XML dans DaVinci Resolve et la restitution sur un moniteur HDR physique restent à contrôler sur le poste de montage.
