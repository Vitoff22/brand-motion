<p align="center">
  <img src="./docs/brand-motion.svg" width="100%" alt="Brand Motion 4.2 · Une marque. Un geste. Un rythme.">
</p>

<p align="center">
  <strong>Un studio de motion design pour Codex.</strong><br>
  Dessine une trajectoire entre ton logo, ton produit et les accents d’un morceau.
</p>

<p align="center">
  <a href="#installer">Installer</a>　·　<a href="#demo">Lancer la démo</a>　·　<a href="#brief">Écrire un brief</a>　·　<a href="#sorties">Exporter</a>　·　<a href="./docs/changes.md">Nouveautés</a>
</p>

---

### Orbite　/　Un mouvement, trois directions

<p align="center"><img src="./docs/orbite.webp" width="594" alt="Orbite en boucle. Un cercle devient une vague, une étoile et une orbite, dans trois directions graphiques."></p>

| 01　Swiss | 02　Tech | 03　Brutal |
| :--- | :--- | :--- |
| Papier, grille, vermillon. | Bleu nuit, profondeur, lumière froide. | Vert acide, contraste, blocs en mouvement. |

Orbite est une marque fictive. Les trois films de huit secondes utilisent le même scénario. Le [script de la démo](examples/orbite.py) génère les MP4 avec leurs bruitages et l’aperçu animé ci-dessus. Aucun média à télécharger.

## Nouveautés de la 4.3

Vérifie le cadrage d’un plan Blender sur trois images en argile, puis regarde son mouvement avec les matières d’origine. Le [guide de contrôle 3D](skills/brand-motion/references/plan-3d.md) explique comment générer un aperçu MP4 muet, annoter les défauts et reprendre un plan après correction. Blender et FFmpeg ne sont requis ensemble que pour cet aperçu animé.

## Moteur de campagne 4.2

**Ton scénario décide des plans.** Transforme un trait en carte, suis un geste dans l’interface et termine dans le logo. Décris les poses en JSON. Le moteur interpole la forme, l’échelle et la rotation. Tu peux aussi garder toute la scène en Python.

| Direction | Outils |
| :--- | :--- |
| **Création** | 11 styles combinables, trois pistes, accroches A/B/C, préférences locales sur demande |
| **Animation** | Tracés SVG, masques, inertie, lentilles, zoom, gestes, séquences Blender |
| **Musique** | Classement de trois extraits possibles, accents par bande de fréquences, 24 bruitages synthétiques |
| **Déclinaisons** | 9:16 · 16:9 · 1:1 · 4:5, textes localisés, couverture, description |
| **Finition** | Contrôle des raccords, proxy compressé, rapport éditorial, XML de montage, rendu HDR graphique |
| **Retouches** | Cache séparé par analyse, mix et segment. Un changement de texte peut préserver tout le reste du film. |

<details>
<summary><strong>Voir aussi les trois rythmes sur une interface mobile</strong></summary>

<p align="center"><img src="./docs/rhythms.webp" width="640" alt="Sillage en modes tranquille, normal et dynamique"></p>

De gauche à droite, le mode tranquille laisse dériver le téléphone, le mode normal équilibre démonstration et lecture, le mode dynamique multiplie les gestes courts. Cet exemple utilise le moteur 3.1, toujours disponible via [demo.py](examples/demo.py).

</details>

<a id="installer"></a>
## Installer dans Codex

[Télécharge le projet](https://github.com/Vitoff22/brand-motion/archive/refs/heads/main.zip) ou clone-le. Ouvre un terminal à la racine du dossier extrait. Pour une mise à jour, conserve d’abord une copie de tes éventuelles personnalisations.

```bash
git clone https://github.com/Vitoff22/brand-motion.git
cd brand-motion
```

<details open>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
$dest = Join-Path $HOME ".agents\skills\brand-motion"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item -Path ".\skills\brand-motion\*" -Destination $dest -Recurse -Force
```

</details>

<details>
<summary><strong>Linux, WSL et macOS</strong></summary>

```bash
mkdir -p "$HOME/.agents/skills/brand-motion"
cp -R skills/brand-motion/. "$HOME/.agents/skills/brand-motion/"
```

</details>

Sélectionne `$brand-motion` dans une nouvelle conversation Codex. L’installation du skill fournit les instructions et le code. Installe aussi les dépendances dans l’environnement qui calcule les images.

<a id="demo"></a>
## Lancer la démo

Sur Debian ou Ubuntu, y compris sous WSL, utilise Python 3.10+ et FFmpeg avec ffprobe.

```bash
sudo apt install python3-venv python3-dev build-essential pkg-config libcairo2-dev ffmpeg fonts-dejavu-core
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python examples/orbite.py build/orbite
```

Ouvre **build/orbite/orbite.webp** ou les **film.mp4** dans les sous-dossiers de **build/orbite/renders**. Utilise un dossier neuf pour une nouvelle démo. Les scripts fonctionnent localement, sans clé API.

<a id="brief"></a>
## Écrire un brief

> Utilise $brand-motion pour créer un teaser de 15 secondes pour mon appli de randonnée. Le trait du logo devient un itinéraire, puis un profil d’altitude. Garde la même ligne jusqu’à la signature. Public débutant, rythme dynamique, format vertical et carré. Choisis le passage du morceau joint, conserve sa vitesse et ajoute quelques bruits de pas. Propose trois accroches puis rends la meilleure en français et en anglais.

Codex regroupe les questions restantes, vérifie le produit et prépare le projet. Si tu ne veux aucune musique, précise « silence » ou « bruitages seuls ». Fournis les captures anonymisées et les médias que tu peux diffuser.

### De l’idée au premier export

```bash
python skills/brand-motion/scripts/director.py init mon-film
cd mon-film
# Adapter campaign.json et placer ses médias dans media/
python scripts/director.py plan campaign.json
python scripts/director.py preview campaign.json --ab --simulate
# Consulter les aperçus et fixer variant à 0, 1 ou 2 dans campaign.json
python scripts/director.py export campaign.json --only social
```

Le [modèle de campagne](skills/brand-motion/assets/campaign.json) fonctionne tel quel avec des bruitages. Retouche les textes, pas les fichiers générés. Les plans et rapports se trouvent dans `renders/`. Les éléments réutilisables restent dans `.motion/`. Après changement de système, utilise `--fresh`.

<a id="sorties"></a>
## Choisir ses sorties

| Profil | Vertical 9:16 | Cadence | Codec |
| :--- | ---: | ---: | :--- |
| `draft` · prévisualisation | 360 × 640 | 24 i/s | H.264 |
| `social` · TikTok et Reels | 1080 × 1920 | 60 i/s | H.264 |
| `shorts` | 2160 × 3840 | 60 i/s | H.264 |
| `hdr` | 2160 × 3840 | 120 i/s | HEVC Main 10 · PQ · BT.2020 |
| `prores` | 2160 × 3840 | 60 i/s | ProRes 422 HQ |

Enlève `--only social` pour produire les quatre profils finaux. Prévois plusieurs gigaoctets pour les masters. Le HDR demande Linux ou WSL, g++ et FFmpeg avec zscale et libx265. Le fond et le compositing passent en haute précision. Les calques Cairo et les captures 8 bits conservent leurs limites.

Le XML de montage décrit les coupes, le master et le mix à relier dans Resolve. Le JSON reste la source modifiable pour les lettres et les formes. Vérifie les cadences à l’import. Les traductions sont fournies par Codex ou par toi. Le classement musical et la simulation de compression demandent une vérification à l’écoute et à l’écran.

## Guides de production

| Besoin | Ressource |
| :--- | :--- |
| Comprendre le skill | [SKILL.md](skills/brand-motion/SKILL.md) |
| Décrire une campagne et ses transitions | [Guide du moteur 4.2](skills/brand-motion/references/director.md) |
| Vérifier le son, les coupes et la lisibilité | [Revue artistique](skills/brand-motion/references/review.md) |
| Préparer un téléphone en 3D | [Blender et animation](skills/brand-motion/references/motion.md) |
| Reprendre un ancien projet | [Parcours 3.1](skills/brand-motion/references/parcours.md) |
| Vérifier une modification | [Tests locaux](examples/check.py) · `python examples/check.py -v` |

---

<p align="center">Créé par <a href="https://github.com/Vitoff22"><strong>Vitoff22</strong></a>　·　<a href="https://github.com/Vitoff22/brand-motion/issues">Partager un retour</a>　·　<a href="./docs/changes.md">Notes de version</a></p>
