# MiniCAD 3D

Modeleur 3D pour Windows inspiré d'AutoCAD, écrit en Python avec PySide6.

## Télécharger

La dernière version de **MiniCAD3D.exe** se trouve dans l'onglet [Releases](../../releases), release
**« MiniCAD 3D — dernière version »** : elle est recompilée et remplacée automatiquement à chaque mise à jour.
Elle se lance d'un double-clic, sans installer Python. Si Windows affiche « Windows a protégé votre ordinateur »,
cliquez sur « Informations complémentaires » puis « Exécuter quand même » (le fichier n'est pas signé).

## Fonctionnalités

- **Solides 3D** : BOITE, CYLINDRE, CONE, SPHERE, EXTRUSION et **RÉVOLUTION** de profils
- **Booléens** : UNION, SOUSTRACTION, INTERSECTION
- **RACCORD** (`RA`) et **CHANFREIN** (`CH`) sur les arêtes droites et les bords circulaires
  (dessus de cylindre, bord de trou, pied de bossage), saillants ou rentrants
- **PRESSER/TIRER** (`PT`) : cliquez une face et tirez-la (ajout de matière) ou enfoncez-la (retrait),
  trous compris ; sur un contour fermé, PT l'extrude directement
- **Dessin 2D** : ligne, polyligne, rectangle, cercle, cote
- **Modification** : déplacer, copier, rotation, effacer, annuler
- **Réseaux** : rectangulaire (`RR`, colonnes × rangées) et polaire (`RP`, éléments répartis sur un cercle
  ou un arc), par exemple pour des séries de perçages
- **Vues** : dessus, face, droite, iso SE/SO, orbite, rendu ombré ou filaire
- **Affichage par la carte graphique (OpenGL)** : faces cachées exactes, ombrage lisse ;
  bascule automatique en rendu logiciel si OpenGL n'est pas disponible (ou `--logiciel`)
- **SCU dynamique (F6)** : survolez une face plane d'un solide pour dessiner directement dessus
  (boîte, cylindre, cône, rectangle, cercle, ligne…), la hauteur part perpendiculairement à la face
- **Mise en plan** (`MEP`, Ctrl+P) : vues de face, dessus et gauche (projection européenne) et perspective,
  arêtes cachées en pointillés, traits d'axe automatiques, cotes d'encombrement et **cotes de détail
  cliquables** (linéaires, en série, en parallèle, diamètres, rayons, angles),
  modifiables et déplaçables, avec **tolérances** (±, écarts, ajustements H7…), texte libre (« 2× Ø10 »),
  style de cote (hauteur, décimales, virgule) ; les cotes qui ne correspondent plus à la pièce passent en rouge, cartouche, A4/A3, échelle normalisée ; **export PDF** et
  **impression** ; cotes et réglages enregistrés dans le fichier `.mcad`
- **Impression des plans 2D** : la mise en plan propose aussi un mode « Dessin 2D » qui imprime la vue de dessus
  avec les cotes et les textes du dessin (par exemple un DXF/DWG importé), à l'échelle, avec cartouche
- Ligne de commande façon AutoCAD, accrochages aux objets, ortho, grille, calques
- **DWG** (optionnel) : import et export via l'ODA File Converter, à activer dans *Fichier > Options DWG*
  uniquement si votre entreprise a le droit de l'utiliser (licence ODA : usage non commercial pour les non-membres)
- **Ouvrir un DXF ou un DWG avec ses cotes et ses textes** : cotes linéaires, alignées, de diamètre et de rayon
  reprises en vraies cotes avec leur texte d'origine, autres annotations (angles, repères) reprises à l'identique
- Fichiers `.mcad`, **import DXF** (lignes, polylignes, cercles, arcs, splines, blocs, calques),
  export **DXF** (3D) et **STL** (impression 3D)

Tapez `AIDE` (ou F1) dans le logiciel pour la liste des commandes.

## Lancer depuis le code source

```
pip install PySide6 numpy manifold3d ezdxf
python minicad3d.py
```

## Construire l'exécutable

- **Sur votre PC** : double-cliquez sur `Construire_EXE.bat`.
- **Automatiquement** : à chaque envoi sur `main`, GitHub Actions compile l'exe et met à jour la release
  « dernière version ». Pour publier en plus une version numérotée, créez une release avec un tag `v…`
  (par exemple `v0.7.0`) : l'exe y est joint automatiquement.
