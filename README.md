<p align="center">
  <img src="./docs/brand-motion.svg" width="100%" alt="Brand Motion 3.0 — Du logo au geste, en un seul mouvement.">
</p>

<p align="center">
  <strong>Un skill pour Codex qui transforme ton logo, tes captures et un morceau en film vertical.</strong>
</p>

<p align="center">
  <a href="#installation">Installation</a> ·
  <a href="#premier-film">Premier film</a> ·
  <a href="#demo">Démo en local</a> ·
  <a href="#exports">Exports</a> ·
  <a href="./skills/brand-motion/SKILL.md">Lire le skill</a>
</p>

## Une appli, trois rythmes

Le logo se replie en icône. L’icône s’allonge pour former un téléphone. Le texte accompagne le glissement des écrans, puis le téléphone retrouve la forme du logo. Les trois films ci-dessous utilisent les mêmes visuels et durent **12 secondes**.

<p align="center">
  <img src="./docs/rhythms.webp" width="640" alt="Comparaison animée de Sillage, de gauche à droite en mode tranquille, normal et dynamique.">
</p>

| Tranquille · gauche | Normal · centre | Dynamique · droite |
| :--- | :--- | :--- |
| Mouvements amples, pauses longues | Équilibre entre le geste et la lecture | Accélérations courtes, davantage de gestes |
| 0,7 à 1,4 s par transition | 0,35 à 0,7 s | 0,15 à 0,4 s |

*Les durées sont indicatives. Sillage est une application fictive créée pour cette démo. L’aperçu est muet. Le script génère les visuels et les bruitages du MP4 sur ta machine.*

<a id="installation"></a>
## Installation

Télécharge [le dépôt en ZIP](https://github.com/Vitoff22/brand-motion/archive/refs/heads/main.zip) ou clone-le avec Git. Depuis le dossier qui contient ce README, copie le dossier du skill dans ton répertoire personnel Codex.

```bash
git clone https://github.com/Vitoff22/brand-motion.git
cd brand-motion
```

<details open>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
$skills = Join-Path $HOME ".agents\skills"
New-Item -ItemType Directory -Force -Path $skills | Out-Null
Copy-Item -Recurse -Path ".\skills\brand-motion" -Destination $skills
```

</details>

<details>
<summary><strong>macOS et Linux · Terminal</strong></summary>

```bash
mkdir -p "$HOME/.agents/skills"
cp -R skills/brand-motion "$HOME/.agents/skills/"
```

</details>

Ouvre une nouvelle conversation Codex et sélectionne `$brand-motion`. Si tu utilises déjà une copie personnalisée, sauvegarde-la avant la mise à jour. Pour lancer les rendus, installe aussi les [dépendances du moteur](#demo) dans l’environnement où Codex travaille.

<a id="premier-film"></a>
## Premier film

> Utilise $brand-motion pour créer un TikTok de 15 secondes pour mon appli de randonnée. Pars du trait du logo, prolonge-le sur la carte puis transforme-le en profil d’altitude. Garde un rythme dynamique et ramène la dernière image à la première. Je joins trois captures et un morceau. Utilise le passage à partir de 00:22 et garde le mix intact.

Si des informations manquent, Codex te demande quelle action montrer, à qui s’adresse le film, quel rythme choisir et quel son utiliser. Tu peux aussi demander une vidéo silencieuse ou uniquement des bruitages.

**Pour de bons résultats**, prépare un logo transparent, une à trois captures verticales sans cadre, un visuel de fond et une phrase courte. Pour montrer un geste précis, ajoute un enregistrement de l’écran. Utilise des médias que tu peux diffuser et masque les données personnelles.

<a id="demo"></a>
## Reproduire la démo en local

Le moteur Python fonctionne aussi sans Codex. L’exemple ci-dessous utilise Linux ou WSL, Python 3.10+, Cairo, FFmpeg et ffprobe. Les commandes système ciblent Debian et Ubuntu.

```bash
sudo apt install python3-venv python3-dev build-essential pkg-config libcairo2-dev ffmpeg fonts-dejavu-core
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python examples/demo.py build/normal --rhythm normal
```

Ouvre **`build/normal/preview.mp4`**. Le brouillon fait 270 × 480 à 24 i/s. Les images du projet, le brief et la chronologie sont dans le même dossier. Pour comparer les rythmes, utilise un nouveau dossier à chaque essai.

```bash
python examples/demo.py build/calme --rhythm tranquille
python examples/demo.py build/rapide --rhythm dynamique
```

### Passer du brouillon au film

```bash
python skills/brand-motion/scripts/studio.py build/normal/edit/ready.json build/social.mp4 --preset social
python skills/brand-motion/scripts/raccords.py build/normal/edit/ready.json build/social.mp4 build/raccords
python skills/brand-motion/scripts/quality.py build/social.mp4 build/controle --expect social
```

Examine `build/raccords/joins.jpg` pour voir chaque transition avant, pendant et après le contact. La planche `build/controle/safe.jpg` aide à repérer les titres proches des commandes des réseaux sociaux. Les alertes sont à vérifier à l’œil et à l’oreille.

<a id="exports"></a>
## Exports

| Profil | Définition verticale | Cadence | Encodage |
| :--- | :--- | ---: | :--- |
| `social` · `reels` | 1080 × 1920 | 60 i/s | H.264 · Rec.709 |
| `shorts` | 2160 × 3840 | 60 i/s | H.264 · Rec.709 |
| `hdr` | 2160 × 3840 | 120 i/s | HEVC Main 10 · PQ · BT.2020 |
| `prores` | 2160 × 3840 | 60 i/s | ProRes 422 HQ · fichier MOV |

Le moteur recalcule les mouvements à chaque cadence. Le profil HDR convertit des graphismes RVB 8 bits vers une sortie 10 bits. Les captures conservent leur niveau de détail d’origine. Ce profil demande Linux, un compilateur C++17 et FFmpeg avec libx265. Prévois de l’espace pour les masters, surtout en ProRes.

## Approfondir

| Pour aller plus loin | Guide |
| --- | --- |
| Choisir une direction et écrire le découpage | [Dix styles visuels](skills/brand-motion/references/styles.md) |
| Caler la pose sur la musique et construire une boucle | [Rythme et raccords](skills/brand-motion/references/continuite.md) |
| Animer un SVG ou éclairer un téléphone dans Blender | [Animation et 3D](skills/brand-motion/references/motion.md) |
| Analyser une référence, mixer et vérifier les fichiers | [Studio et livraison](skills/brand-motion/references/studio.md) |
| Adapter les médias et les polices | [Guide de production](skills/brand-motion/references/production.md) |

Blender, Tesseract, OpenCV, Librosa et les moteurs web sont facultatifs. Les modèles web nécessitent leurs propres dépendances. Les médias d’origine d’Ondée et les morceaux commerciaux ne sont pas inclus.

---

<p align="center">Créé par <a href="https://github.com/Vitoff22"><strong>Vitoff22</strong></a> · <a href="https://github.com/Vitoff22/brand-motion/issues">Signaler un problème</a></p>
