<p align="center">
  <img src="./docs/brand-motion.svg" width="100%" alt="Brand Motion 4.3 — Motion design pour Codex, par Vitoff22">
</p>

<p align="center">
  <strong>Transforme ton logo, tes captures et ta bande-son en film de marque.</strong><br>
  Crée dans Codex, compare plusieurs ouvertures et exporte en local.
</p>

<p align="center">
  <a href="#installer"><strong>Installer</strong></a> ·
  <a href="#demo">Démo</a> ·
  <a href="#brief">Brief</a> ·
  <a href="#sorties">Exports</a> ·
  <a href="#guides">Guides</a>
</p>

<p align="center">
  <a href="./examples/orbite.py"><img src="./docs/orbite.webp" width="720" alt="Orbite en mouvement. Un cercle devient une vague, une étoile puis une orbite. De gauche à droite, Swiss, Tech et Brutal."></a>
</p>

<p align="center"><strong>Orbite</strong>　 / 　Swiss　·　Tech　·　Brutal</p>

Même scénario, trois directions visuelles. Suis le cercle pendant huit secondes. Sur papier crème, il trace une vague vermillon. Sur fond bleu nuit, son trajet devient lumineux. Sur vert acide, la forme violette prend toute la place.

[Reproduire les trois films avec leurs bruitages](#demo) · [Voir le script](examples/orbite.py)

<details>
<summary><strong>Comparer les rythmes sur une interface mobile</strong></summary>

<p align="center"><img src="./docs/rhythms.webp" width="640" alt="Sillage à trois rythmes, du plus lent au plus rapide"></p>

À gauche, le téléphone dérive lentement. Au centre, le geste laisse le temps de lire l’écran. À droite, les mouvements courts s’enchaînent. [Reproduire Sillage avec le moteur 3.1](examples/demo.py).

</details>

## Du premier geste au dernier plan

**Direction artistique** · Combine deux des onze styles et compare trois accroches sur le même montage. En mode Signature, les trois ouvertures sont animées.

**Animation** · Fais passer un trait du logo à l’interface avec des tracés SVG, des masques et des courbes de mouvement. Décris les poses en JSON ou écris une scène sur mesure en Python.

**Son** · Compare trois extraits de ta piste et cale les gestes sur ses accents. Pour un film sans musique, choisis parmi 24 bruitages synthétiques ou garde le silence.

**Déclinaisons** · Adapte le cadrage en vertical, paysage, carré ou 4:5. Le cache sépare les plans et le mix pour limiter les recalculs lors des retouches.

> [!TIP]
> **Nouveau en 4.3 · Contrôle des plans Blender**  
> Vérifie le cadrage sur trois vues en argile, puis regarde un aperçu animé avec les matériaux d’origine. Note les défauts à la seconde près et recalcule le passage concerné. [Suivre le guide 3D](skills/brand-motion/references/plan-3d.md)

<a id="installer"></a>
## Installer dans Codex

[Télécharge le projet](https://github.com/Vitoff22/brand-motion/archive/refs/heads/main.zip) ou clone-le. Ouvre un terminal à la racine du dossier extrait. Pour une mise à jour, conserve d’abord une copie de tes éventuelles personnalisations.

```bash
git clone https://github.com/Vitoff22/brand-motion.git
cd brand-motion
```

<details>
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
## Reproduire Orbite

Orbite est une marque fictive. La démo génère les trois vidéos et leurs bruitages sans média externe. Sur Debian ou Ubuntu, y compris sous WSL, utilise Python 3.10+ et FFmpeg avec ffprobe.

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
## Formats de sortie

| Profil | Vertical 9:16 | Cadence | Codec |
| :--- | ---: | ---: | :--- |
| `draft` · prévisualisation | 360 × 640 | 24 i/s | H.264 |
| `social` · TikTok et Reels | 1080 × 1920 | 60 i/s | H.264 |
| `shorts` | 2160 × 3840 | 60 i/s | H.264 |
| `hdr` | 2160 × 3840 | 120 i/s | HEVC Main 10 · PQ · BT.2020 |
| `prores` | 2160 × 3840 | 60 i/s | ProRes 422 HQ |

<details>
<summary><strong>Masters 4K, HDR et montage dans DaVinci Resolve</strong></summary>

Enlève `--only social` pour produire les quatre profils finaux. Prévois plusieurs gigaoctets pour les masters. Le HDR demande Linux ou WSL, g++ et FFmpeg avec zscale et libx265. Le fond et le compositing passent en haute précision. Les calques Cairo et les captures 8 bits conservent leurs limites.

Le XML de montage décrit les coupes, le master et le mix à relier dans Resolve. Le JSON reste la source modifiable pour les lettres et les formes. Vérifie les cadences à l’import. Les traductions sont fournies par Codex ou par toi. Le classement musical et la simulation de compression demandent une vérification à l’écoute et à l’écran.

</details>

<a id="guides"></a>
## Guides de production

| Besoin | Ressource |
| :--- | :--- |
| Comprendre le skill | [SKILL.md](skills/brand-motion/SKILL.md) |
| Décrire une campagne et ses transitions | [Guide du moteur 4.2](skills/brand-motion/references/director.md) |
| Vérifier le son, les coupes et la lisibilité | [Revue artistique](skills/brand-motion/references/review.md) |
| Préparer un téléphone en 3D | [Blender et animation](skills/brand-motion/references/motion.md) |
| Contrôler un plan 3D | [Aperçus et corrections](skills/brand-motion/references/plan-3d.md) |
| Reprendre un ancien projet | [Parcours 3.1](skills/brand-motion/references/parcours.md) |
| Vérifier une modification | [Tests locaux](examples/check.py) · `python examples/check.py -v` |

---

<p align="center">Créé par <a href="https://github.com/Vitoff22"><strong>Vitoff22</strong></a>　·　<a href="https://github.com/Vitoff22/brand-motion/issues">Partager un retour</a>　·　<a href="./docs/changes.md">Notes de version</a></p>
