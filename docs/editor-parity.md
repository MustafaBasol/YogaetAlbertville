# Parité éditeur / site public

*Note pour les mainteneurs. Objectif : ce que les bénévoles voient dans l'éditeur de blocs (Gutenberg) doit ressembler à ce que verront les visiteurs, pour qu'ils modifient le site sans surprise.*

## Ce qui n'allait pas (constaté dans l'éditeur, page d'accueil et « Les cours »)

| Symptôme dans l'éditeur | Cause |
| --- | --- |
| Les 3 cartes « Événements & actualités » (et les cartes de cours) **empilées**, images énormes (1097 × 731 px au lieu de 344 × 229) | **Cause racine** (voir ci-dessous) : l'éditeur remplaçait la grille par une colonne unique. |
| Badges de date/horaire affichant « **Fiche Yoga et Vie** » à la place de « Lundi · 18h30 – 19h45 » | La source de liaison `yoga-et-vie/field` n'existait que côté PHP ; l'éditeur ne sait pas la résoudre et affiche le libellé de la source. |
| Formulaire de contact affiché comme du code `[yev_contact_form]` | Bloc « Code court » : aucun aperçu possible. |
| Invite parasite « Add “read more” link text » dans la 1re carte ; message « Aucun événement… » toujours visible | Aides de l'éditeur sans équivalent sur le site. |

### Cause racine

Les trois compositions qui contiennent un bloc **Boucle de requête** (`events`, `courses-grid`, `schedule`) et les modèles `home/index/search/archive` écrivaient un espacement en ligne sur le conteneur de la boucle :

```html
<!-- wp:query {…,"style":{"spacing":{"margin":{"top":"var:preset|spacing|50"}}},…} -->
<div class="wp-block-query alignwide" style="margin-top:var(--wp--preset--spacing--50)">
```

Or le bloc `core/query` **n'a aucune prise en charge de l'espacement** : le HTML que l'éditeur génère (`save()`) n'a donc pas ce `style`. À l'ouverture, l'éditeur compare, trouve une différence et applique en silence une **migration** (« Block successfully updated for `core/query` »). Cette migration réécrit le bloc enfant *Modèle d'article* avec une mise en page par défaut : `{"type":"grid","minimumColumnWidth":"18rem"}` devient `{"type":"default"}` → cartes empilées.

Le site public, lui, affiche le HTML enregistré tel quel, donc la grille y était correcte. Pire : à l'enregistrement suivant, **la version dégradée aurait été écrite en base** et aurait aussi cassé le site public. Le test `qa:blocks` ne le voyait pas (le bloc est « valide » après migration).

Ce n'étaient pas : `theme.json`, `add_editor_style()`, la largeur du canevas, les points de rupture, ni le CSS de grille — les mêmes règles s'appliquent dans l'éditeur dès que la grille n'est plus écrasée.

## Correctifs

- **Balisage** (compositions et modèles) : plus de `style` sur la boucle ; l'espacement est une **classe** (`yev-mt-50`, `yev-mt-60`, définie dans `global.css`, chargé aussi dans l'éditeur). Même rendu public qu'avant (vérifié au pixel près).
- **Contenu déjà enregistré** : `tools/fix-stored-content.php` (WP-CLI, simulation par défaut, `apply` pour appliquer, répétable, révisions conservées) convertit les pages existantes sans rien réimporter.
- **Aperçus dynamiques** :
  - `plugins/yoga-et-vie-core/assets/editor-bindings.js` (~100 lignes, **éditeur uniquement**, pas de build, aucun JS visiteur) enregistre côté éditeur la source `yoga-et-vie/field` : mêmes clés, mêmes formats et mêmes repères « à confirmer » que `yev_course_value()` (**à garder synchronisés**). Les valeurs restent modifiables dans « Informations pratiques » de la fiche.
  - Bloc `yoga-et-vie/contact-form` (PHP, rendu serveur, `autoRegister`) : l'éditeur affiche le vrai formulaire. Le code court `[yev_contact_form]` continue de fonctionner.
- **Éditeur seulement** : `assets/css/editor.css` masque l'invite « Lire la suite » et le message « aucun résultat » (visible dès qu'on le sélectionne dans la vue en liste).
- Versions du thème et de l'extension passées à 0.1.1 : les navigateurs rechargent le CSS/JS.

## Règles pour écrire des compositions

1. **Jamais de `style` (marge, padding…) sur un bloc qui ne le prend pas en charge** : le HTML enregistré doit être exactement ce que `save()` produit. Pour la Boucle de requête, utiliser une classe ou un groupe parent.
2. Valeurs dynamiques : liaisons `yoga-et-vie/field` (clé existante) ; toute nouvelle clé doit être ajoutée **dans les deux** : `block-bindings.php` et `editor-bindings.js`.
3. Après toute modification de balisage : `npm run qa:blocks` (échoue aussi sur un bloc « réparé en silence») et `npm run qa:parity`.

## Tests

```bash
# site local lancé (voir README), compte administrateur
npm install --no-save playwright axe-core
npm run qa:blocks   -- http://localhost:8888 admin admin      # blocs invalides OU migrés en silence
npm run qa:parity   -- http://localhost:8888 admin admin tools/qa/screenshots/parity
PARITY_WIDTHS=1440,1920,1000 PARITY_PAGES=accueil,les-cours,contact,posts:stage-respirer-sancrer node tools/qa/editor-parity.mjs …
PARITY_DEVICE=Mobile node tools/qa/editor-parity.mjs …        # aperçu mobile de l'éditeur
```

`editor-parity.mjs` ouvre chaque page dans l'éditeur **et** sur le site à la même largeur de canevas, photographie chaque section des deux côtés (images « côte à côte »), et compare : hauteur, cartes par rangée, largeur des cartes, taille des images, textes des champs dynamiques ; il échoue si l'éditeur a migré un bloc.

Captures avant / après : [`docs/screenshots/editor-parity/`](screenshots/editor-parity/) (site public · éditeur avant · éditeur après).
