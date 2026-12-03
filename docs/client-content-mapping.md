# Correspondance cahier de validation ↔ site (usage interne développeur)

> **Document interne — ne pas transmettre au client.** Il relie chaque référence du cahier Word `Yoga-et-Vie-Albertville-Validation-des-contenus.docx` à son emplacement exact dans le site (WordPress + thème `yoga-et-vie` + extension `yoga-et-vie-core`). Généré par `tools/client-validation/` à partir du rendu réel de la branche `claude/tender-mayer-25xspk` @ `f1608d7`.

## Comment lire ce document

- **Réf.** : identifiant stable utilisé dans le cahier, les captures (`docs/client-validation/screenshots/<RÉF>.jpg`) et les noms de fichiers photo (`<RÉF>-description.jpg`).
- **Contenu stocké en base** : les pages sont créées à partir des *patterns* du thème par `tools/seed-demo-content.php` (`yev_seed_pattern`) : le contenu est **copié dans chaque page**. Modifier un pattern **ne met pas à jour** les pages existantes. Une section présente sur plusieurs pages (ex. `GEN-04`, `YOG-05`, `ACC-04`, `INF-03`) doit être modifiée **à chaque endroit** listé.
- **Titre / sous-titre des bandeaux de page** (`-01`) : titre de la page WordPress + champ **Extrait** de la page (utilisé aussi comme meta description, `inc/seo.php`).
- **Planning, cartes de cours, cartes d’événements** : générés dynamiquement (Boucle de requête + Block Bindings `yoga-et-vie/field`) → on modifie les **fiches** `CRS-xx` / `EVE-xx`, jamais le bloc.
- Les ID WordPress ci-dessous sont ceux de la base de **démonstration locale** (SQLite) ; en production, identifier les contenus par **slug**.
- Les cases cochées / zones du cahier portent des **balises** de contrôle de contenu : `<RÉF>|<champ>` (ex. `ACC-02|texte`, `CRS-03|jour|mardi`). Elles se lisent avec n’importe quelle bibliothèque DOCX (`w:sdt/w:sdtPr/w:tag`).
- Méthode d’implémentation par défaut : éditer le contenu de la page (éditeur de blocs ou `wp post update`), **sans modifier le thème**, sauf mention contraire. Rien ici ne doit être appliqué avant validation du client.

## Pages publiques inventoriées

| Page | URL | ID démo | Références |
|---|---|---|---|
| Accueil | / | 4 | ACC-01…08 |
| Le yoga | /le-yoga/ | 5 | YOG-01…06 |
| Les cours | /les-cours/ | 6 | COU-01…04 |
| L’association | /association/ | 7 | ASS-01…06, ENS-01…04 |
| Événements & actualités | /evenements/ | 8 | EVT-01…02 |
| Infos pratiques | /infos-pratiques/ | 9 | INF-01…08 |
| Contact | /contact/ | 10 | CON-01…04 |
| Mentions légales | /mentions-legales/ | 11 | LEG-01…05 |
| Politique de confidentialité | /politique-de-confidentialite/ | 12 | CNF-01…08 |
| Cours (×5) | /cours/yoga-pour-tous/, /cours/yoga-doux/, /cours/yoga-debutants/, /cours/respiration-relaxation/, /cours/yoga-pratique-reguliere/ | 13–17 | FIC-01…03, CRS-01…07 |
| Événements/actualités (×4) | /assemblee-generale/, /atelier-decouverte-respiration/, /stage-respirer-sancrer/, /bienvenue-nouveau-site/ | 24, 22, 20, 18 | EVT-03…04, EVE-01…04, ACT-01…02 |
| Archives automatiques | /category/evenements/, /category/actualites/ | — | (même présentation que EVT-02 ; aucun texte propre) |
| Page 404 | toute adresse inexistante | — | GEN-05 |

Éléments transversaux : `GEN-01…07` (toutes pages), `HDR-01…02` (en-tête), `FTR-01…04` (pied de page).

## A. Éléments généraux

### GEN-01 — Logo

- **Page(s)** : Toutes les pages
- **URL publique** : `—`
- **Objet WordPress** : Réglage du site : Logo du site + Icône du site (Apparence > Personnaliser / Éditeur)
- **Pattern / bloc** : parts/header.html (bloc Logo du site)
- **Source de contenu dynamique** : Option WP `custom_logo` et `site_icon`
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/parts/header.html ; wordpress/wp-content/themes/yoga-et-vie/assets/images/branding/yoga-et-vie-logo-original.png ; tools/demo-content/images/yoga-et-vie-logo.png
- **Remplacement d’image** : Médiathèque WP, puis Éditeur du site > En-tête > Logo (ou `set_theme_mod custom_logo`). Icône : Réglages > Général > Icône du site
- **Méthode** : Remplacer le média du logo ; vérifier l’affichage 56 px de large dans l’en-tête et le favicon 512×512.

### GEN-02 — Nom du site et slogan

- **Page(s)** : Toutes les pages
- **URL publique** : `—`
- **Objet WordPress** : Réglages > Général : Titre du site + Slogan (`blogname`, `blogdescription`)
- **Pattern / bloc** : parts/header.html (blocs Titre du site / Slogan du site)
- **Source de contenu dynamique** : Options WP `blogname`, `blogdescription` ; suffixe de titre : `inc/seo.php`
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/parts/header.html ; wordpress/wp-content/themes/yoga-et-vie/inc/seo.php ; tools/seed-demo-content.php (ligne `blogdescription`)
- **Remplacement d’image** : —
- **Méthode** : `wp option update blogname|blogdescription` ou Réglages > Général.

### GEN-03 — Couleurs et polices

- **Page(s)** : Toutes les pages
- **URL publique** : `—`
- **Objet WordPress** : Styles globaux du thème
- **Pattern / bloc** : —
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/theme.json (palette, typographie) ; wordpress/wp-content/themes/yoga-et-vie/style.css ; wordpress/wp-content/themes/yoga-et-vie/assets/css/
- **Remplacement d’image** : —
- **Méthode** : Modifier `theme.json` (settings.color.palette, typography.fontFamilies). Changement de design : hors périmètre « contenu », à valider avant.

### GEN-04 — Bandeau « Envie d’essayer ? »

- **Page(s)** : Accueil, Le yoga, Les cours, L’association, Infos pratiques, pages cours
- **URL publique** : `/ (ACC-08), /le-yoga/ (YOG-06), /les-cours/ (COU-04), /association/ (ASS-06), /infos-pratiques/ (INF-05), /cours/* (FIC-03)`
- **Objet WordPress** : Contenu copié dans chaque page (pattern `yoga-et-vie/contact-cta`) ; pour les cours : template `single-yev_cours`
- **Pattern / bloc** : wordpress/wp-content/themes/yoga-et-vie/patterns/contact-cta.php
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/contact-cta.php ; wordpress/wp-content/themes/yoga-et-vie/templates/single-yev_cours.html
- **Remplacement d’image** : —
- **Méthode** : **Même texte à mettre à jour dans toutes les pages** (le contenu des pages est une copie, pas un lien) : 5 pages + template des cours. Mettre aussi à jour le pattern.

### GEN-05 — Page introuvable (404)

- **Page(s)** : Page automatique
- **URL publique** : `toute adresse inexistante`
- **Objet WordPress** : Modèle de page `404` (non lié à une page WP)
- **Pattern / bloc** : —
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/templates/404.html
- **Remplacement d’image** : —
- **Méthode** : Éditer le modèle 404 dans l’éditeur du site ou modifier le fichier du thème.

### GEN-06 — Bandeau « Site en préparation »

- **Page(s)** : Toutes les pages
- **URL publique** : `—`
- **Objet WordPress** : Réglage : Réglages > Yoga et Vie > « Afficher le bandeau de démonstration »
- **Pattern / bloc** : —
- **Source de contenu dynamique** : Option `yev_settings[demo_notice]`
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/demo-notice.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/settings.php
- **Remplacement d’image** : —
- **Méthode** : Décocher l’option au lancement (`wp option patch update yev_settings demo_notice 0`).

### GEN-07 — Titre et description pour Google

- **Page(s)** : Toutes les pages
- **URL publique** : `—`
- **Objet WordPress** : Extrait (excerpt) de chaque page / cours / article ; page d’accueil : extrait de la page « Accueil »
- **Pattern / bloc** : —
- **Source de contenu dynamique** : Meta description générée depuis l’extrait ou les 30 premiers mots
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/inc/seo.php
- **Remplacement d’image** : —
- **Méthode** : Renseigner le champ « Extrait » de la page concernée (déjà utilisé comme sous-titre visible). Pas de plugin SEO.

## B. En-tête et menu

### HDR-01 — Menu principal

- **Page(s)** : Toutes les pages
- **URL publique** : `—`
- **Objet WordPress** : Menu de navigation « Menu principal » (entité Navigation WP)
- **Pattern / bloc** : parts/header.html (bloc Navigation)
- **Source de contenu dynamique** : Liens vers pages WP ; classes `yev-nav-home`, `yev-nav-cta`
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/parts/header.html ; wordpress/wp-content/themes/yoga-et-vie/styles/ ; wordpress/wp-content/themes/yoga-et-vie/assets/css/
- **Remplacement d’image** : —
- **Méthode** : Éditeur du site > Navigation (ou Apparence > Menus) : renommer / réordonner / ajouter. Le libellé « Événements » diffère du titre de la page.

### HDR-02 — Menu sur téléphone

- **Page(s)** : Toutes les pages
- **URL publique** : `—`
- **Objet WordPress** : Même bloc Navigation que HDR-01 (`overlayMenu: mobile`)
- **Pattern / bloc** : parts/header.html
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/parts/header.html
- **Remplacement d’image** : —
- **Méthode** : Aucune action séparée : suit HDR-01.

## C. Accueil

### ACC-01 — Section principale (bandeau d’accueil)

- **Page(s)** : Accueil
- **URL publique** : `/`
- **Objet WordPress** : Page « Accueil » (modèle `page-no-title`)
- **Pattern / bloc** : yoga-et-vie/hero
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/hero.php ; wordpress/wp-content/themes/yoga-et-vie/templates/page-no-title.html ; wordpress/wp-content/themes/yoga-et-vie/assets/images/hero-montagnes.svg
- **Remplacement d’image** : Bloc Image de la section (illustration `hero-montagnes.svg`, ratio 4/5 en arche) → remplacer par une photo portrait de la médiathèque
- **Méthode** : Éditer le bloc dans la page Accueil (Éditeur de blocs) ; image : remplacer le média + texte alternatif.

### ACC-02 — Présentation de l’association

- **Page(s)** : Accueil
- **URL publique** : `/`
- **Objet WordPress** : Page « Accueil » — bloc Groupe/Colonnes
- **Pattern / bloc** : yoga-et-vie/intro
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/intro.php
- **Remplacement d’image** : —
- **Méthode** : Éditer titre + 2 paragraphes + lien « En savoir plus… » (vers /association/).

### ACC-03 — Types de cours (quatre cartes)

- **Page(s)** : Accueil
- **URL publique** : `/`
- **Objet WordPress** : Page « Accueil » — grille de 4 cartes
- **Pattern / bloc** : yoga-et-vie/course-types
- **Source de contenu dynamique** : Statique (pas lié aux fiches cours)
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/course-types.php
- **Remplacement d’image** : —
- **Méthode** : Éditer chaque carte (numéro, titre, texte). Attention : ces cartes sont **indépendantes** des fiches cours (CRS).

### ACC-04 — Bienfaits de la pratique (cinq blocs)

- **Page(s)** : Accueil
- **URL publique** : `/`
- **Objet WordPress** : Page « Accueil » — 5 blocs + mention médicale
- **Pattern / bloc** : yoga-et-vie/benefits
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/benefits.php
- **Remplacement d’image** : —
- **Méthode** : **Même contenu que YOG-03** : modifier dans les deux pages. Conserver la mention « Le yoga ne remplace pas un avis médical » sauf avis contraire (prudence santé).

### ACC-05 — Planning de la semaine

- **Page(s)** : Accueil
- **URL publique** : `/`
- **Objet WordPress** : Page « Accueil » — Boucle de requête (type de contenu Cours)
- **Pattern / bloc** : yoga-et-vie/schedule
- **Source de contenu dynamique** : Cours (`yev_cours`) triés par jour puis heure ; champs via source Block Bindings `yoga-et-vie/field` (when, level, place)
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/schedule.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/courses.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/block-bindings.php
- **Remplacement d’image** : —
- **Méthode** : Titre/intro/boutons : éditer la page. Lignes : modifier les **fiches cours** (CRS), jamais ce bloc. Même section que COU-02.

### ACC-06 — L’association (aperçu)

- **Page(s)** : Accueil
- **URL publique** : `/`
- **Objet WordPress** : Page « Accueil » — Colonnes image + texte
- **Pattern / bloc** : yoga-et-vie/association
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/association.php ; wordpress/wp-content/themes/yoga-et-vie/assets/images/illustration-cercle.svg
- **Remplacement d’image** : Bloc Image (illustration-cercle.svg) → photo de la médiathèque
- **Méthode** : Éditer texte, liste à puces et bouton (vers /association/).

### ACC-07 — Événements à venir (aperçu)

- **Page(s)** : Accueil
- **URL publique** : `/`
- **Objet WordPress** : Page « Accueil » — Boucle de requête (articles de la catégorie Événements, 3 derniers)
- **Pattern / bloc** : yoga-et-vie/events
- **Source de contenu dynamique** : Articles `post` de la catégorie `evenements` ; champs `yev_event_date`, image mise en avant, extrait
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/events.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/events.php
- **Remplacement d’image** : Image mise en avant de chaque article
- **Méthode** : Titre de section : éditer la page. Cartes : éditer les articles (EVE-xx).

### ACC-08 — Bandeau « Envie d’essayer ? »

- **Page(s)** : Accueil
- **URL publique** : `/`
- **Objet WordPress** : Page « Accueil » (copie du pattern)
- **Pattern / bloc** : yoga-et-vie/contact-cta
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/contact-cta.php
- **Remplacement d’image** : —
- **Méthode** : Voir GEN-04.

## D. Le yoga

### YOG-01 — Titre de la page

- **Page(s)** : Le yoga
- **URL publique** : `/le-yoga/`
- **Objet WordPress** : Page « Le yoga » : titre = Titre de la page ; sous-titre = Extrait de la page
- **Pattern / bloc** : —
- **Source de contenu dynamique** : Titre et extrait de la page WP
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/templates/page.html
- **Remplacement d’image** : —
- **Méthode** : Modifier le titre et l’**extrait** de la page (champ « Extrait »).

### YOG-02 — Qu’est-ce que le yoga ?

- **Page(s)** : Le yoga
- **URL publique** : `/le-yoga/`
- **Objet WordPress** : Page « Le yoga » — Image + texte
- **Pattern / bloc** : yoga-et-vie/image-text
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/image-text.php ; wordpress/wp-content/themes/yoga-et-vie/assets/images/illustration-souffle.svg
- **Remplacement d’image** : Bloc Image (illustration-souffle.svg)
- **Méthode** : Éditer le texte et remplacer l’image.

### YOG-03 — Bienfaits de la pratique

- **Page(s)** : Le yoga
- **URL publique** : `/le-yoga/`
- **Objet WordPress** : Page « Le yoga » (copie du pattern)
- **Pattern / bloc** : yoga-et-vie/benefits
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/benefits.php
- **Remplacement d’image** : —
- **Méthode** : Même contenu que ACC-04 : appliquer la même modification.

### YOG-04 — Citation

- **Page(s)** : Le yoga
- **URL publique** : `/le-yoga/`
- **Objet WordPress** : Page « Le yoga » — Citation
- **Pattern / bloc** : yoga-et-vie/quote
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/quote.php
- **Remplacement d’image** : —
- **Méthode** : Éditer le bloc Citation.

### YOG-05 — Questions fréquentes

- **Page(s)** : Le yoga + Infos pratiques
- **URL publique** : `/le-yoga/ ; /infos-pratiques/ (INF-04)`
- **Objet WordPress** : Pages « Le yoga » et « Infos pratiques » — 5 blocs Détails (accordéon)
- **Pattern / bloc** : yoga-et-vie/faq
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/faq.php
- **Remplacement d’image** : —
- **Méthode** : **Même contenu dans 2 pages** : modifier les blocs « Détails » dans les deux. Données : 5 questions.

### YOG-06 — Bandeau « Envie d’essayer ? »

- **Page(s)** : Le yoga
- **URL publique** : `/le-yoga/`
- **Objet WordPress** : Page « Le yoga » (copie du pattern)
- **Pattern / bloc** : yoga-et-vie/contact-cta
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/contact-cta.php
- **Remplacement d’image** : —
- **Méthode** : Voir GEN-04.

## E. Les cours

### COU-01 — Titre de la page

- **Page(s)** : Les cours
- **URL publique** : `/les-cours/`
- **Objet WordPress** : Page « Les cours » : titre + extrait
- **Pattern / bloc** : —
- **Source de contenu dynamique** : Titre et extrait de la page
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/templates/page.html
- **Remplacement d’image** : —
- **Méthode** : Modifier titre + extrait de la page.

### COU-02 — Planning de la semaine

- **Page(s)** : Les cours
- **URL publique** : `/les-cours/`
- **Objet WordPress** : Page « Les cours » (copie du pattern)
- **Pattern / bloc** : yoga-et-vie/schedule
- **Source de contenu dynamique** : Cours triés par jour puis heure
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/schedule.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/courses.php
- **Remplacement d’image** : —
- **Méthode** : Même section que ACC-05.

### COU-03 — Choisir son cours (cartes)

- **Page(s)** : Les cours
- **URL publique** : `/les-cours/`
- **Objet WordPress** : Page « Les cours » — Boucle de requête (Cours)
- **Pattern / bloc** : yoga-et-vie/courses-grid
- **Source de contenu dynamique** : Cours `yev_cours` : titre, extrait (description courte), champs when/level/place
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/courses-grid.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/courses.php
- **Remplacement d’image** : —
- **Méthode** : Titre/intro : éditer la page. Cartes : fiches cours.

### COU-04 — Bandeau « Envie d’essayer ? »

- **Page(s)** : Les cours
- **URL publique** : `/les-cours/`
- **Objet WordPress** : Page « Les cours » (copie du pattern)
- **Pattern / bloc** : yoga-et-vie/contact-cta
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/contact-cta.php
- **Remplacement d’image** : —
- **Méthode** : Voir GEN-04.

## F. Pages de cours (gabarit)

### FIC-01 — En-tête d’une page de cours

- **Page(s)** : Pages de cours
- **URL publique** : `/cours/<slug>/`
- **Objet WordPress** : Gabarit `single-yev_cours` (Éditeur du site > Modèles)
- **Pattern / bloc** : —
- **Source de contenu dynamique** : Titre, extrait, champs yev_day/yev_start/yev_end (badge `when`)
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/templates/single-yev_cours.html ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/block-bindings.php
- **Remplacement d’image** : —
- **Méthode** : Modifier le gabarit pour un changement structurel ; sinon la fiche cours.

### FIC-02 — Texte et infos pratiques d’une page de cours

- **Page(s)** : Pages de cours
- **URL publique** : `/cours/<slug>/`
- **Objet WordPress** : Gabarit `single-yev_cours`
- **Pattern / bloc** : —
- **Source de contenu dynamique** : Contenu du cours + champs day/time/level/teacher/place/info via Block Bindings
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/templates/single-yev_cours.html ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/block-bindings.php
- **Remplacement d’image** : Image mise en avant du cours (16/9)
- **Méthode** : Textes fixes (phrase tarifs, bouton) : modifier le gabarit. Reste : fiche cours.

### FIC-03 — Bandeau « Envie d’essayer ? »

- **Page(s)** : Page d’un cours (exemple : « Yoga pour tous »)
- **URL publique** : `/cours/yoga-pour-tous/`
- **Objet WordPress** : Gabarit `single-yev_cours`
- **Pattern / bloc** : yoga-et-vie/contact-cta
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/templates/single-yev_cours.html
- **Remplacement d’image** : —
- **Méthode** : Voir GEN-04 ; ici le bloc est dans le gabarit.

## F. Fiches cours

### CRS-01 — Fiche cours — Yoga pour tous

- **Page(s)** : Cours « Yoga pour tous » + planning + cartes
- **URL publique** : `/cours/yoga-pour-tous/ ; /, /les-cours/`
- **Objet WordPress** : Contenu de type **Cours** (`yev_cours`), slug `yoga-pour-tous` (ID démo #13)
- **Pattern / bloc** : Gabarit `single-yev_cours`
- **Source de contenu dynamique** : Champs `yev_day`, `yev_start`, `yev_end`, `yev_level`, `yev_teacher`, `yev_place`, `yev_info` ; titre ; extrait ; contenu ; image mise en avant
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/courses.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/fields.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/block-bindings.php ; wordpress/wp-content/themes/yoga-et-vie/templates/single-yev_cours.html
- **Remplacement d’image** : Image mise en avant du cours (affichée en 16/9 sur la page du cours uniquement)
- **Méthode** : `wp post update <ID>` / éditeur : titre, extrait, contenu ; `wp post meta update <ID> yev_day lundi` (clés lundi…dimanche), `yev_start 18:30`, `yev_end 19:45`. Le planning se met à jour seul. 1 fiche = 1 créneau.

### CRS-02 — Fiche cours — Yoga doux

- **Page(s)** : Cours « Yoga doux » + planning + cartes
- **URL publique** : `/cours/yoga-doux/ ; /, /les-cours/`
- **Objet WordPress** : Contenu de type **Cours** (`yev_cours`), slug `yoga-doux` (ID démo #14)
- **Pattern / bloc** : Gabarit `single-yev_cours`
- **Source de contenu dynamique** : Champs `yev_day`, `yev_start`, `yev_end`, `yev_level`, `yev_teacher`, `yev_place`, `yev_info` ; titre ; extrait ; contenu ; image mise en avant
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/courses.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/fields.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/block-bindings.php ; wordpress/wp-content/themes/yoga-et-vie/templates/single-yev_cours.html
- **Remplacement d’image** : Image mise en avant du cours (affichée en 16/9 sur la page du cours uniquement)
- **Méthode** : `wp post update <ID>` / éditeur : titre, extrait, contenu ; `wp post meta update <ID> yev_day lundi` (clés lundi…dimanche), `yev_start 18:30`, `yev_end 19:45`. Le planning se met à jour seul. 1 fiche = 1 créneau.

### CRS-03 — Fiche cours — Yoga débutants

- **Page(s)** : Cours « Yoga débutants » + planning + cartes
- **URL publique** : `/cours/yoga-debutants/ ; /, /les-cours/`
- **Objet WordPress** : Contenu de type **Cours** (`yev_cours`), slug `yoga-debutants` (ID démo #15)
- **Pattern / bloc** : Gabarit `single-yev_cours`
- **Source de contenu dynamique** : Champs `yev_day`, `yev_start`, `yev_end`, `yev_level`, `yev_teacher`, `yev_place`, `yev_info` ; titre ; extrait ; contenu ; image mise en avant
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/courses.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/fields.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/block-bindings.php ; wordpress/wp-content/themes/yoga-et-vie/templates/single-yev_cours.html
- **Remplacement d’image** : Image mise en avant du cours (affichée en 16/9 sur la page du cours uniquement)
- **Méthode** : `wp post update <ID>` / éditeur : titre, extrait, contenu ; `wp post meta update <ID> yev_day lundi` (clés lundi…dimanche), `yev_start 18:30`, `yev_end 19:45`. Le planning se met à jour seul. 1 fiche = 1 créneau.

### CRS-04 — Fiche cours — Respiration & relaxation

- **Page(s)** : Cours « Respiration & relaxation » + planning + cartes
- **URL publique** : `/cours/respiration-relaxation/ ; /, /les-cours/`
- **Objet WordPress** : Contenu de type **Cours** (`yev_cours`), slug `respiration-relaxation` (ID démo #16)
- **Pattern / bloc** : Gabarit `single-yev_cours`
- **Source de contenu dynamique** : Champs `yev_day`, `yev_start`, `yev_end`, `yev_level`, `yev_teacher`, `yev_place`, `yev_info` ; titre ; extrait ; contenu ; image mise en avant
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/courses.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/fields.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/block-bindings.php ; wordpress/wp-content/themes/yoga-et-vie/templates/single-yev_cours.html
- **Remplacement d’image** : Image mise en avant du cours (affichée en 16/9 sur la page du cours uniquement)
- **Méthode** : `wp post update <ID>` / éditeur : titre, extrait, contenu ; `wp post meta update <ID> yev_day lundi` (clés lundi…dimanche), `yev_start 18:30`, `yev_end 19:45`. Le planning se met à jour seul. 1 fiche = 1 créneau.

### CRS-05 — Fiche cours — Yoga — pratique régulière

- **Page(s)** : Cours « Yoga — pratique régulière » + planning + cartes
- **URL publique** : `/cours/yoga-pratique-reguliere/ ; /, /les-cours/`
- **Objet WordPress** : Contenu de type **Cours** (`yev_cours`), slug `yoga-pratique-reguliere` (ID démo #17)
- **Pattern / bloc** : Gabarit `single-yev_cours`
- **Source de contenu dynamique** : Champs `yev_day`, `yev_start`, `yev_end`, `yev_level`, `yev_teacher`, `yev_place`, `yev_info` ; titre ; extrait ; contenu ; image mise en avant
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/courses.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/fields.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/block-bindings.php ; wordpress/wp-content/themes/yoga-et-vie/templates/single-yev_cours.html
- **Remplacement d’image** : Image mise en avant du cours (affichée en 16/9 sur la page du cours uniquement)
- **Méthode** : `wp post update <ID>` / éditeur : titre, extrait, contenu ; `wp post meta update <ID> yev_day lundi` (clés lundi…dimanche), `yev_start 18:30`, `yev_end 19:45`. Le planning se met à jour seul. 1 fiche = 1 créneau.

### CRS-06 — Fiche cours vierge (nouveau cours)

- **Page(s)** : Nouveau cours
- **URL publique** : `/cours/<slug>/`
- **Objet WordPress** : Nouveau contenu **Cours** (`yev_cours`)
- **Pattern / bloc** : Gabarit `single-yev_cours`
- **Source de contenu dynamique** : Mêmes champs que les autres fiches
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/courses.php
- **Remplacement d’image** : Image mise en avant
- **Méthode** : Créer un Cours (Cours & planning > Ajouter) puis renseigner les champs ; publié = visible dans planning et cartes.

### CRS-07 — Fiche cours vierge (nouveau cours)

- **Page(s)** : Nouveau cours
- **URL publique** : `/cours/<slug>/`
- **Objet WordPress** : Nouveau contenu **Cours** (`yev_cours`)
- **Pattern / bloc** : Gabarit `single-yev_cours`
- **Source de contenu dynamique** : Mêmes champs que les autres fiches
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/courses.php
- **Remplacement d’image** : Image mise en avant
- **Méthode** : Créer un Cours (Cours & planning > Ajouter) puis renseigner les champs ; publié = visible dans planning et cartes.

## G. L’association

### ASS-01 — Titre de la page

- **Page(s)** : L’association
- **URL publique** : `/association/`
- **Objet WordPress** : Page « L’association » : titre + extrait
- **Pattern / bloc** : —
- **Source de contenu dynamique** : Titre et extrait de la page
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/templates/page.html
- **Remplacement d’image** : —
- **Méthode** : Modifier titre + extrait.

### ASS-02 — Notre histoire

- **Page(s)** : L’association
- **URL publique** : `/association/`
- **Objet WordPress** : Page « L’association » — Colonnes titre + texte
- **Pattern / bloc** : Bloc propre à la composition `page-association` (pas de pattern séparé)
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/page-association.php
- **Remplacement d’image** : —
- **Méthode** : Éditer les paragraphes dans la page.

### ASS-03 — Nos valeurs (trois blocs)

- **Page(s)** : L’association
- **URL publique** : `/association/`
- **Objet WordPress** : Page « L’association » — 3 colonnes
- **Pattern / bloc** : yoga-et-vie/values
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/values.php
- **Remplacement d’image** : —
- **Méthode** : Éditer chaque colonne.

### ASS-04 — Les enseignant·e·s (trois emplacements)

- **Page(s)** : L’association
- **URL publique** : `/association/`
- **Objet WordPress** : Page « L’association » — 3 cartes
- **Pattern / bloc** : yoga-et-vie/instructors
- **Source de contenu dynamique** : Statique (les cartes ne sont pas liées au champ « Enseignant·e » des cours)
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/instructors.php ; wordpress/wp-content/themes/yoga-et-vie/assets/images/portrait-a-venir.svg
- **Remplacement d’image** : Image de chaque carte (portrait-a-venir.svg) → photo portrait carrée
- **Méthode** : Éditer chaque carte avec les fiches ENS ; dupliquer/supprimer des cartes selon le nombre d’enseignant·e·s.

### ASS-05 — Rejoindre l’association (adhésion)

- **Page(s)** : L’association
- **URL publique** : `/association/`
- **Objet WordPress** : Page « L’association » — Groupe adhésion
- **Pattern / bloc** : Bloc propre à la composition `page-association`
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/page-association.php
- **Remplacement d’image** : —
- **Méthode** : Éditer le texte ; le montant détaillé est dans INF-02.

### ASS-06 — Bandeau « Envie d’essayer ? »

- **Page(s)** : L’association
- **URL publique** : `/association/`
- **Objet WordPress** : Page « L’association » (copie du pattern)
- **Pattern / bloc** : yoga-et-vie/contact-cta
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/contact-cta.php
- **Remplacement d’image** : —
- **Méthode** : Voir GEN-04.

## G. Fiches enseignant·e·s

### ENS-01 — Fiche enseignant·e 1

- **Page(s)** : L’association (ASS-04)
- **URL publique** : `/association/`
- **Objet WordPress** : Carte n° 1 de la section ASS-04 (blocs dans la page « L’association »)
- **Pattern / bloc** : yoga-et-vie/instructors
- **Source de contenu dynamique** : Statique
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/instructors.php
- **Remplacement d’image** : Image de la carte (portrait)
- **Méthode** : Éditer la carte n° 1 : image, nom (titre 3), présentation, ligne « Cours : … ». Le nom doit être identique au champ « Enseignant·e » des fiches cours concernées.

### ENS-02 — Fiche enseignant·e 2

- **Page(s)** : L’association (ASS-04)
- **URL publique** : `/association/`
- **Objet WordPress** : Carte n° 2 de la section ASS-04 (blocs dans la page « L’association »)
- **Pattern / bloc** : yoga-et-vie/instructors
- **Source de contenu dynamique** : Statique
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/instructors.php
- **Remplacement d’image** : Image de la carte (portrait)
- **Méthode** : Éditer la carte n° 2 : image, nom (titre 3), présentation, ligne « Cours : … ». Le nom doit être identique au champ « Enseignant·e » des fiches cours concernées.

### ENS-03 — Fiche enseignant·e 3

- **Page(s)** : L’association (ASS-04)
- **URL publique** : `/association/`
- **Objet WordPress** : Carte n° 3 de la section ASS-04 (blocs dans la page « L’association »)
- **Pattern / bloc** : yoga-et-vie/instructors
- **Source de contenu dynamique** : Statique
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/instructors.php
- **Remplacement d’image** : Image de la carte (portrait)
- **Méthode** : Éditer la carte n° 3 : image, nom (titre 3), présentation, ligne « Cours : … ». Le nom doit être identique au champ « Enseignant·e » des fiches cours concernées.

### ENS-04 — Fiche enseignant·e 4

- **Page(s)** : L’association (ASS-04)
- **URL publique** : `/association/`
- **Objet WordPress** : Carte n° 4 de la section ASS-04 (blocs dans la page « L’association »)
- **Pattern / bloc** : yoga-et-vie/instructors
- **Source de contenu dynamique** : Statique
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/instructors.php
- **Remplacement d’image** : Image de la carte (portrait)
- **Méthode** : Éditer la carte n° 4 : image, nom (titre 3), présentation, ligne « Cours : … ». Le nom doit être identique au champ « Enseignant·e » des fiches cours concernées.

## H–I. Événements & actualités (pages)

### EVT-01 — Titre de la page

- **Page(s)** : Événements & actualités
- **URL publique** : `/evenements/`
- **Objet WordPress** : Page « Événements & actualités » : titre + extrait
- **Pattern / bloc** : —
- **Source de contenu dynamique** : Titre et extrait de la page
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/templates/page.html
- **Remplacement d’image** : —
- **Méthode** : Modifier titre + extrait. Le libellé du menu (« Événements ») est séparé (HDR-01).

### EVT-02 — Liste des événements et actualités

- **Page(s)** : Événements & actualités
- **URL publique** : `/evenements/`
- **Objet WordPress** : Page « Événements & actualités » — Boucle de requête (articles)
- **Pattern / bloc** : Bloc Query Loop dans la page (sans pattern séparé)
- **Source de contenu dynamique** : Articles `post` (catégories Événements / Actualités) ; champ `yev_event_date` ; images mises en avant
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/templates/home.html ; wordpress/wp-content/themes/yoga-et-vie/templates/archive.html ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/events.php
- **Remplacement d’image** : Images mises en avant des articles
- **Méthode** : Aucun contenu éditorial dans cette liste. Pages d’archives automatiques aussi : /category/evenements/ et /category/actualites/ (même présentation).

### EVT-03 — Page d’un événement

- **Page(s)** : Pages d’événements
- **URL publique** : `/<slug>/`
- **Objet WordPress** : Modèle `single` (articles) + contenu de l’article
- **Pattern / bloc** : yoga-et-vie/event-content
- **Source de contenu dynamique** : Champs d’événement affichés en encadré (via Block Bindings) ; image mise en avant
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/templates/single.html ; wordpress/wp-content/themes/yoga-et-vie/patterns/event-content.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/events.php
- **Remplacement d’image** : Image mise en avant
- **Méthode** : Changement structurel : modèle `single`. Sinon : fiches EVE.

### EVT-04 — Page d’une actualité

- **Page(s)** : Pages d’actualités
- **URL publique** : `/<slug>/`
- **Objet WordPress** : Modèle `single` (articles) — encadré masqué si aucun champ d’événement
- **Pattern / bloc** : —
- **Source de contenu dynamique** : Image mise en avant ; contenu de l’article
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/templates/single.html
- **Remplacement d’image** : Image mise en avant
- **Méthode** : Voir fiches ACT.

## I. Fiches événements

### EVE-01 — Fiche — Assemblée générale de l’association

- **Page(s)** : Page de l’article
- **URL publique** : `/assemblee-generale/ ; /evenements/`
- **Objet WordPress** : Article `post`, slug `assemblee-generale` (ID démo #24), catégorie Événements
- **Pattern / bloc** : Modèle `single` + pattern `yoga-et-vie/event-content` à l’insertion
- **Source de contenu dynamique** : Champs `yev_event_date`, `yev_event_time`, `yev_event_place`, `yev_event_cta_label`, `yev_event_cta_url` ; extrait ; image mise en avant
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/events.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/fields.php ; wordpress/wp-content/themes/yoga-et-vie/templates/single.html ; wordpress/wp-content/themes/yoga-et-vie/patterns/event-content.php
- **Remplacement d’image** : Image mise en avant de l’article
- **Méthode** : `wp post update <ID>` + `wp post meta update <ID> yev_event_date YYYY-MM-DD` (+ time/place/cta). Catégorie `evenements` = événement ; `actualites` = actualité.

### EVE-02 — Fiche — Atelier découverte de la respiration

- **Page(s)** : Page de l’article
- **URL publique** : `/atelier-decouverte-respiration/ ; /evenements/`
- **Objet WordPress** : Article `post`, slug `atelier-decouverte-respiration` (ID démo #22), catégorie Événements
- **Pattern / bloc** : Modèle `single` + pattern `yoga-et-vie/event-content` à l’insertion
- **Source de contenu dynamique** : Champs `yev_event_date`, `yev_event_time`, `yev_event_place`, `yev_event_cta_label`, `yev_event_cta_url` ; extrait ; image mise en avant
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/events.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/fields.php ; wordpress/wp-content/themes/yoga-et-vie/templates/single.html ; wordpress/wp-content/themes/yoga-et-vie/patterns/event-content.php
- **Remplacement d’image** : Image mise en avant de l’article
- **Méthode** : `wp post update <ID>` + `wp post meta update <ID> yev_event_date YYYY-MM-DD` (+ time/place/cta). Catégorie `evenements` = événement ; `actualites` = actualité.

### EVE-03 — Fiche — Stage : respirer, s’ancrer

- **Page(s)** : Page de l’article
- **URL publique** : `/stage-respirer-sancrer/ ; /evenements/`
- **Objet WordPress** : Article `post`, slug `stage-respirer-sancrer` (ID démo #20), catégorie Événements
- **Pattern / bloc** : Modèle `single` + pattern `yoga-et-vie/event-content` à l’insertion
- **Source de contenu dynamique** : Champs `yev_event_date`, `yev_event_time`, `yev_event_place`, `yev_event_cta_label`, `yev_event_cta_url` ; extrait ; image mise en avant
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/events.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/fields.php ; wordpress/wp-content/themes/yoga-et-vie/templates/single.html ; wordpress/wp-content/themes/yoga-et-vie/patterns/event-content.php
- **Remplacement d’image** : Image mise en avant de l’article
- **Méthode** : `wp post update <ID>` + `wp post meta update <ID> yev_event_date YYYY-MM-DD` (+ time/place/cta). Catégorie `evenements` = événement ; `actualites` = actualité.

### EVE-04 — Fiche vierge événement

- **Page(s)** : Nouvel article
- **URL publique** : `/<slug>/`
- **Objet WordPress** : Nouvel article (catégorie Événements)
- **Pattern / bloc** : `yoga-et-vie/event-content` (événement)
- **Source de contenu dynamique** : Mêmes champs que les autres fiches
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/events.php ; wordpress/wp-content/themes/yoga-et-vie/patterns/event-content.php
- **Remplacement d’image** : Image mise en avant
- **Méthode** : Créer un article (Articles > Ajouter) dans la bonne catégorie.

## I. Fiches actualités

### ACT-01 — Fiche — Bienvenue sur le nouveau site de Yoga et Vie

- **Page(s)** : Page de l’article
- **URL publique** : `/bienvenue-nouveau-site/ ; /evenements/`
- **Objet WordPress** : Article `post`, slug `bienvenue-nouveau-site` (ID démo #18), catégorie Actualités
- **Pattern / bloc** : Modèle `single` + pattern `yoga-et-vie/event-content` à l’insertion
- **Source de contenu dynamique** : Champs `yev_event_date`, `yev_event_time`, `yev_event_place`, `yev_event_cta_label`, `yev_event_cta_url` ; extrait ; image mise en avant
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/events.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/fields.php ; wordpress/wp-content/themes/yoga-et-vie/templates/single.html ; wordpress/wp-content/themes/yoga-et-vie/patterns/event-content.php
- **Remplacement d’image** : Image mise en avant de l’article
- **Méthode** : `wp post update <ID>` + `wp post meta update <ID> yev_event_date YYYY-MM-DD` (+ time/place/cta). Catégorie `evenements` = événement ; `actualites` = actualité.

### ACT-02 — Fiche vierge actualité

- **Page(s)** : Nouvel article
- **URL publique** : `/<slug>/`
- **Objet WordPress** : Nouvel article (catégorie Actualités)
- **Pattern / bloc** : `yoga-et-vie/event-content` (événement)
- **Source de contenu dynamique** : Mêmes champs que les autres fiches
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/events.php ; wordpress/wp-content/themes/yoga-et-vie/patterns/event-content.php
- **Remplacement d’image** : Image mise en avant
- **Méthode** : Créer un article (Articles > Ajouter) dans la bonne catégorie.

## J. Infos pratiques

### INF-01 — Titre de la page

- **Page(s)** : Infos pratiques
- **URL publique** : `/infos-pratiques/`
- **Objet WordPress** : Page « Infos pratiques » : titre + extrait
- **Pattern / bloc** : —
- **Source de contenu dynamique** : Titre et extrait de la page
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/templates/page.html
- **Remplacement d’image** : —
- **Méthode** : Modifier titre + extrait.

### INF-02 — Bon à savoir (5 blocs : lieux, tarifs, inscription, à apporter, saison)

- **Page(s)** : Infos pratiques
- **URL publique** : `/infos-pratiques/`
- **Objet WordPress** : Page « Infos pratiques » — grille de 5 cartes
- **Pattern / bloc** : yoga-et-vie/practical-info
- **Source de contenu dynamique** : Statique
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/practical-info.php
- **Remplacement d’image** : —
- **Méthode** : Éditer chaque carte. **Source unique** pour tarifs / adhésion / inscription / saison : les autres pages renvoient ici. Contient aussi des liens internes vers `#lieux` (INF-03) et /contact/.

### INF-03 — Lieux de pratique (deux cartes)

- **Page(s)** : Infos pratiques
- **URL publique** : `/infos-pratiques/`
- **Objet WordPress** : Pages « Infos pratiques » et « Contact » — 2 cartes + liens OpenStreetMap
- **Pattern / bloc** : yoga-et-vie/locations
- **Source de contenu dynamique** : Statique ; liens externes vers OpenStreetMap (aucune carte intégrée)
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/locations.php
- **Remplacement d’image** : —
- **Méthode** : **Même contenu dans 2 pages** (INF-03, CON-04). Remplacer les liens OpenStreetMap par l’adresse réelle (recherche ou coordonnées).

### INF-04 — Questions fréquentes

- **Page(s)** : Infos pratiques
- **URL publique** : `/infos-pratiques/`
- **Objet WordPress** : Page « Infos pratiques » (copie du pattern)
- **Pattern / bloc** : yoga-et-vie/faq
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/faq.php
- **Remplacement d’image** : —
- **Méthode** : Même contenu que YOG-05.

### INF-05 — Bandeau « Envie d’essayer ? »

- **Page(s)** : Infos pratiques
- **URL publique** : `/infos-pratiques/`
- **Objet WordPress** : Page « Infos pratiques » (copie du pattern)
- **Pattern / bloc** : yoga-et-vie/contact-cta
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/contact-cta.php
- **Remplacement d’image** : —
- **Méthode** : Voir GEN-04.

### INF-06 — Tarifs et adhésion (récapitulatif)

- **Page(s)** : Infos pratiques
- **URL publique** : `/infos-pratiques/`
- **Objet WordPress** : Alimente INF-02, ASS-05, fiches CRS
- **Pattern / bloc** : —
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/practical-info.php ; wordpress/wp-content/themes/yoga-et-vie/patterns/page-association.php
- **Remplacement d’image** : —
- **Méthode** : Répercuter dans INF-02 (source) et ASS-05.

### INF-07 — Documents PDF (ajout optionnel)

- **Page(s)** : Infos pratiques
- **URL publique** : `/infos-pratiques/`
- **Objet WordPress** : Nouveau : fichiers PDF dans la médiathèque + liens (bloc Fichier ou bouton)
- **Pattern / bloc** : —
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : —
- **Remplacement d’image** : PDF : médiathèque WP
- **Méthode** : Importer les PDF et ajouter un bloc Fichier/Bouton à l’endroit demandé. Aucune fonction dédiée dans le thème.

### INF-08 — Autres informations utiles

- **Page(s)** : Infos pratiques
- **URL publique** : `/infos-pratiques/`
- **Objet WordPress** : Nouveau contenu éventuel dans la page « Infos pratiques »
- **Pattern / bloc** : —
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/practical-info.php
- **Remplacement d’image** : —
- **Méthode** : Ajouter un bloc dans la page si renseigné.

## K. Contact

### CON-01 — Titre de la page

- **Page(s)** : Contact
- **URL publique** : `/contact/`
- **Objet WordPress** : Page « Contact » : titre + extrait
- **Pattern / bloc** : —
- **Source de contenu dynamique** : Titre et extrait de la page
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/templates/page.html
- **Remplacement d’image** : —
- **Méthode** : Modifier titre + extrait.

### CON-02 — Formulaire de contact

- **Page(s)** : Contact
- **URL publique** : `/contact/`
- **Objet WordPress** : Page « Contact » — code court `[yev_contact_form]`
- **Pattern / bloc** : Composition `page-contact` (code court)
- **Source de contenu dynamique** : Formulaire du plugin ; options Réglages > Yoga et Vie (envoi réel, adresse de réception)
- **Fichiers thème/extension** : wordpress/wp-content/plugins/yoga-et-vie-core/includes/contact-form.php ; wordpress/wp-content/plugins/yoga-et-vie-core/includes/settings.php ; wordpress/wp-content/themes/yoga-et-vie/patterns/page-contact.php
- **Remplacement d’image** : —
- **Méthode** : Textes du formulaire : `contact-form.php` (champs et menu « Objet » codés dans le plugin). Titre/intro : page. Adresse : option `yev_settings[contact_email]` ; activer `contact_enabled`.

### CON-03 — Coordonnées

- **Page(s)** : Contact
- **URL publique** : `/contact/`
- **Objet WordPress** : Page « Contact » — carte Coordonnées ; reprise partielle dans le pied de page
- **Pattern / bloc** : yoga-et-vie/contact-details
- **Source de contenu dynamique** : Statique
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/contact-details.php ; wordpress/wp-content/themes/yoga-et-vie/parts/footer.html
- **Remplacement d’image** : —
- **Méthode** : Éditer la carte ; **répercuter dans FTR-03 (pied de page) et LEG-02**.

### CON-04 — Lieux de pratique

- **Page(s)** : Contact
- **URL publique** : `/contact/`
- **Objet WordPress** : Page « Contact » (copie du pattern)
- **Pattern / bloc** : yoga-et-vie/locations
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/locations.php
- **Remplacement d’image** : —
- **Méthode** : Même contenu que INF-03.

## L. Mentions légales

### LEG-01 — Titre et avertissement

- **Page(s)** : Mentions légales
- **URL publique** : `/mentions-legales/`
- **Objet WordPress** : Page « Mentions légales » (modèle `page-legal`)
- **Pattern / bloc** : yoga-et-vie/legal-notice
- **Source de contenu dynamique** : « Dernière mise à jour » : date de modification de la page (affichée après la première modification)
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/legal-notice.php ; wordpress/wp-content/themes/yoga-et-vie/templates/page-legal.html
- **Remplacement d’image** : —
- **Méthode** : Retirer l’avertissement `yev-note` une fois la page complétée.

### LEG-02 — Éditeur du site

- **Page(s)** : Mentions légales
- **URL publique** : `/mentions-legales/`
- **Objet WordPress** : Page « Mentions légales » (modèle `page-legal`)
- **Pattern / bloc** : yoga-et-vie/legal-notice
- **Source de contenu dynamique** : « Dernière mise à jour » : date de modification de la page (affichée après la première modification)
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/legal-notice.php ; wordpress/wp-content/themes/yoga-et-vie/templates/page-legal.html
- **Remplacement d’image** : —
- **Méthode** : Remplacer les passages entre crochets.

### LEG-03 — Hébergement

- **Page(s)** : Mentions légales
- **URL publique** : `/mentions-legales/`
- **Objet WordPress** : Page « Mentions légales » (modèle `page-legal`)
- **Pattern / bloc** : yoga-et-vie/legal-notice
- **Source de contenu dynamique** : « Dernière mise à jour » : date de modification de la page (affichée après la première modification)
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/legal-notice.php ; wordpress/wp-content/themes/yoga-et-vie/templates/page-legal.html
- **Remplacement d’image** : —
- **Méthode** : À compléter par le développeur à la mise en ligne (hébergeur choisi). Aucun hébergeur n’est encore défini.

### LEG-04 — Propriété intellectuelle

- **Page(s)** : Mentions légales
- **URL publique** : `/mentions-legales/`
- **Objet WordPress** : Page « Mentions légales » (modèle `page-legal`)
- **Pattern / bloc** : yoga-et-vie/legal-notice
- **Source de contenu dynamique** : « Dernière mise à jour » : date de modification de la page (affichée après la première modification)
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/legal-notice.php ; wordpress/wp-content/themes/yoga-et-vie/templates/page-legal.html
- **Remplacement d’image** : —
- **Méthode** : Renseigner les crédits à partir de l’inventaire PHO.

### LEG-05 — Données personnelles

- **Page(s)** : Mentions légales
- **URL publique** : `/mentions-legales/`
- **Objet WordPress** : Page « Mentions légales » (modèle `page-legal`)
- **Pattern / bloc** : yoga-et-vie/legal-notice
- **Source de contenu dynamique** : « Dernière mise à jour » : date de modification de la page (affichée après la première modification)
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/legal-notice.php ; wordpress/wp-content/themes/yoga-et-vie/templates/page-legal.html
- **Remplacement d’image** : —
- **Méthode** : Texte de renvoi uniquement.

## M. Politique de confidentialité

### CNF-01 — Titre et avertissement

- **Page(s)** : Politique de confidentialité
- **URL publique** : `/politique-de-confidentialite/`
- **Objet WordPress** : Page « Politique de confidentialité » (modèle `page-legal`)
- **Pattern / bloc** : yoga-et-vie/privacy-policy
- **Source de contenu dynamique** : « Dernière mise à jour » : date de modification de la page
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/privacy-policy.php ; wordpress/wp-content/themes/yoga-et-vie/templates/page-legal.html
- **Remplacement d’image** : —
- **Méthode** : Retirer l’avertissement une fois la page complétée.

### CNF-02 — Qui est responsable de vos données ?

- **Page(s)** : Politique de confidentialité
- **URL publique** : `/politique-de-confidentialite/`
- **Objet WordPress** : Page « Politique de confidentialité » (modèle `page-legal`)
- **Pattern / bloc** : yoga-et-vie/privacy-policy
- **Source de contenu dynamique** : « Dernière mise à jour » : date de modification de la page
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/privacy-policy.php ; wordpress/wp-content/themes/yoga-et-vie/templates/page-legal.html
- **Remplacement d’image** : —
- **Méthode** : Remplacer les crochets. Reprendre les informations de LEG-02.

### CNF-03 — Quelles données collectons-nous ?

- **Page(s)** : Politique de confidentialité
- **URL publique** : `/politique-de-confidentialite/`
- **Objet WordPress** : Page « Politique de confidentialité » (modèle `page-legal`)
- **Pattern / bloc** : yoga-et-vie/privacy-policy
- **Source de contenu dynamique** : « Dernière mise à jour » : date de modification de la page
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/privacy-policy.php ; wordpress/wp-content/themes/yoga-et-vie/templates/page-legal.html
- **Remplacement d’image** : —
- **Méthode** : Compléter le crochet avec les données d’inscription décrites par l’association.

### CNF-04 — Pourquoi ?

- **Page(s)** : Politique de confidentialité
- **URL publique** : `/politique-de-confidentialite/`
- **Objet WordPress** : Page « Politique de confidentialité » (modèle `page-legal`)
- **Pattern / bloc** : yoga-et-vie/privacy-policy
- **Source de contenu dynamique** : « Dernière mise à jour » : date de modification de la page
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/privacy-policy.php ; wordpress/wp-content/themes/yoga-et-vie/templates/page-legal.html
- **Remplacement d’image** : —
- **Méthode** : Formulation à valider juridiquement.

### CNF-05 — Combien de temps ?

- **Page(s)** : Politique de confidentialité
- **URL publique** : `/politique-de-confidentialite/`
- **Objet WordPress** : Page « Politique de confidentialité » (modèle `page-legal`)
- **Pattern / bloc** : yoga-et-vie/privacy-policy
- **Source de contenu dynamique** : « Dernière mise à jour » : date de modification de la page
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/privacy-policy.php ; wordpress/wp-content/themes/yoga-et-vie/templates/page-legal.html
- **Remplacement d’image** : —
- **Méthode** : Renseigner la durée. Fait technique à confirmer : messages non stockés dans la base du site (`contact-form.php`).

### CNF-06 — Qui y a accès ?

- **Page(s)** : Politique de confidentialité
- **URL publique** : `/politique-de-confidentialite/`
- **Objet WordPress** : Page « Politique de confidentialité » (modèle `page-legal`)
- **Pattern / bloc** : yoga-et-vie/privacy-policy
- **Source de contenu dynamique** : « Dernière mise à jour » : date de modification de la page
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/privacy-policy.php ; wordpress/wp-content/themes/yoga-et-vie/templates/page-legal.html
- **Remplacement d’image** : —
- **Méthode** : Vérifier l’exactitude avec l’association.

### CNF-07 — Cookies et mesure d’audience

- **Page(s)** : Politique de confidentialité
- **URL publique** : `/politique-de-confidentialite/`
- **Objet WordPress** : Page « Politique de confidentialité » (modèle `page-legal`)
- **Pattern / bloc** : yoga-et-vie/privacy-policy
- **Source de contenu dynamique** : « Dernière mise à jour » : date de modification de la page
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/privacy-policy.php ; wordpress/wp-content/themes/yoga-et-vie/templates/page-legal.html
- **Remplacement d’image** : —
- **Méthode** : Texte décrivant l’état technique actuel (aucun traceur). À revoir si un outil tiers est ajouté.

### CNF-08 — Vos droits

- **Page(s)** : Politique de confidentialité
- **URL publique** : `/politique-de-confidentialite/`
- **Objet WordPress** : Page « Politique de confidentialité » (modèle `page-legal`)
- **Pattern / bloc** : yoga-et-vie/privacy-policy
- **Source de contenu dynamique** : « Dernière mise à jour » : date de modification de la page
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/patterns/privacy-policy.php ; wordpress/wp-content/themes/yoga-et-vie/templates/page-legal.html
- **Remplacement d’image** : —
- **Méthode** : Formulation à valider juridiquement.

## N. Pied de page

### FTR-01 — Présentation de l’association

- **Page(s)** : Toutes les pages (en bas)
- **URL publique** : `—`
- **Objet WordPress** : Modèle de partie « Pied de page »
- **Pattern / bloc** : parts/footer.html
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/parts/footer.html
- **Remplacement d’image** : —
- **Méthode** : Éditeur du site > Parties de modèle > Pied de page.

### FTR-02 — Liens « Le site »

- **Page(s)** : Toutes les pages (en bas)
- **URL publique** : `—`
- **Objet WordPress** : Modèle de partie « Pied de page » — menu « Pied de page »
- **Pattern / bloc** : parts/footer.html
- **Source de contenu dynamique** : Entité Navigation WP
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/parts/footer.html
- **Remplacement d’image** : —
- **Méthode** : Modifier le menu du pied de page. Suivre HDR-01 si le menu principal change.

### FTR-03 — Nous joindre

- **Page(s)** : Toutes les pages (en bas)
- **URL publique** : `—`
- **Objet WordPress** : Modèle de partie « Pied de page »
- **Pattern / bloc** : parts/footer.html
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/parts/footer.html
- **Remplacement d’image** : —
- **Méthode** : Reprendre les coordonnées validées en CON-03.

### FTR-04 — Barre du bas (droits, liens légaux, espace administration)

- **Page(s)** : Toutes les pages (en bas)
- **URL publique** : `—`
- **Objet WordPress** : Modèle de partie « Pied de page » + menu « Informations légales »
- **Pattern / bloc** : parts/footer.html
- **Source de contenu dynamique** : Lien admin : `inc/admin-link.php`
- **Fichiers thème/extension** : wordpress/wp-content/themes/yoga-et-vie/parts/footer.html ; wordpress/wp-content/themes/yoga-et-vie/inc/admin-link.php
- **Remplacement d’image** : —
- **Méthode** : Modifier la partie de modèle. Le lien d’administration est ajouté par `admin-link.php`.

## O. Photos et documents

### PHO — Inventaire des photos et documents

- **Page(s)** : Transversal
- **URL publique** : `—`
- **Objet WordPress** : Médiathèque WP
- **Pattern / bloc** : —
- **Source de contenu dynamique** : —
- **Fichiers thème/extension** : —
- **Remplacement d’image** : Médiathèque WP : importer `REF-…` puis remplacer dans la section
- **Méthode** : Renommer en `REF-description.ext`, importer, puis insérer à l’emplacement de la section. Vérifier les droits (case PHO).

## Contrôles de contenu du cahier (convention de balises)

`<RÉF>|choix|conserver|modifier|supprimer|deplacer` · `<RÉF>|titre` · `<RÉF>|soustitre` · `<RÉF>|texte` · `<RÉF>|image|conserver|remplacer|supprimer` · `<RÉF>|fichierN` · `<RÉF>|alt` · `<RÉF>|boutonN_texte` · `<RÉF>|boutonN_lien` · `<RÉF>|remarques` · `FIN-<CHAP>|supprimer|ajouter|ordre|remarques` (fin de chapitre) · `FIN|…` (demandes générales) · `PHO|…` (inventaire).

## Pièges connus

1. `ACC-03` (4 cartes) et `ASS-04` (cartes enseignant·e·s) sont **statiques** : indépendantes des fiches cours et du champ « Enseignant·e ».
2. Une fiche cours = un créneau hebdomadaire. Un cours bi-hebdomadaire = deux contenus `yev_cours`.
3. Le libellé de menu « Événements » (`HDR-01`) diffère du titre de la page « Événements & actualités ».
4. `yev_event_date` n’est pas la date affichée en bas des cartes (celle-ci est la date de **publication** de l’article) ; l’ordre des cartes suit la date de publication.
5. Les dates apparaissent en anglais dans l’environnement local (pack de langue `fr_FR` indisponible hors ligne) ; elles seront en français une fois le pack installé.
6. « Dernière mise à jour » (mentions légales/confidentialité) n’affiche rien tant que la page n’a pas été modifiée après sa création (bloc Date de publication, type *modified*).
7. Le bandeau « Site en préparation » (`GEN-06`) et le mode démonstration du formulaire (`CON-02`) se désactivent dans *Réglages › Yoga et Vie*.

<!-- SIMPLIFIED-START -->

## Édition simplifiée du cahier (Yoga-et-Vie-Albertville-Validation-Simplifiee.docx)

Deuxième version destinée à l’association (≈ 40 pages), générée par `tools/client-validation/build_simplified.py` à partir des mêmes données que le cahier complet, qui reste inchangé. **Les références (ACC-02, CRS-03…) sont identiques** : tout ce qui est décrit plus haut (objet WP, pattern, fichiers, méthode) reste valable pour chacune.

**Balises des contrôles de contenu Word (nouvelle édition)** : une section = `<RÉF>|choix|conserver|modifier|supprimer|deplacer` (cases) + **`<RÉF>|contenu`** (zone libre « Nouveau contenu souhaité / modifications ») + `<RÉF>|photo` (nom du fichier, si applicable). Section regroupée : préfixe = références jointes par `+` (ex. `GEN-01+GEN-02|contenu`). Renvoi : `<RÉF>|choix|different` + `<RÉF>|contenu`. Fiches : `CRS-02|nom, court, complet, niveau, jour, debut, fin, lieu, enseignant, photo, info` ; `ENS-01|nom, cours, presentation, photo, info` ; `EVE-01|titre, court, date, horaire, lieu, bouton, texte, photo, info`. Légal : `LEG|<champ>`. Fin de chapitre : `FIN-<CHAPITRE>|contenu`. Demandes générales : `FIN|contenu`.

**Règle d’interprétation** : une zone laissée vide n’est **pas** une validation du contenu provisoire ; seule une case « À conserver » cochée vaut confirmation. Le reste est à revoir avec l’association avant publication.

| Réf. d’origine | Statut dans l’édition simplifiée | Où dans le document | Balises |
|---|---|---|---|
| GEN-01 | regroupée (ID conservé dans le titre du groupe) | GEN-01 · GEN-02 — Logo, nom de l’association et slogan | `GEN-01+GEN-02|choix|…, GEN-01+GEN-02|contenu, GEN-01+GEN-02|photo` |
| GEN-02 | regroupée (ID conservé dans le titre du groupe) | GEN-01 · GEN-02 — Logo, nom de l’association et slogan | `GEN-01+GEN-02|choix|…, GEN-01+GEN-02|contenu, GEN-01+GEN-02|photo` |
| GEN-03 | retenue (section propre) | GEN-03 — Couleurs et polices | `GEN-03|choix|…, GEN-03|contenu` |
| GEN-04 | retenue (section propre) | GEN-04 — Bandeau « Envie d’essayer ? » (repris sur plusieurs pages) | `GEN-04|choix|…, GEN-04|contenu` |
| GEN-05 | traitée en interne — non applicable à la validation par le client (page introuvable / descriptions pour les moteurs de recherche) ; simple mention dans « Éléments que nous gérons pour vous » | GEN-05 · GEN-06 · GEN-07 — Éléments que nous gérons pour vous | `GEN-05+GEN-06+GEN-07|contenu` |
| GEN-06 | traitée en interne — bandeau de démonstration retiré à la mise en ligne ; mentionné au client | GEN-05 · GEN-06 · GEN-07 — Éléments que nous gérons pour vous | `GEN-05+GEN-06+GEN-07|contenu` |
| GEN-07 | traitée en interne — non applicable à la validation par le client (page introuvable / descriptions pour les moteurs de recherche) ; simple mention dans « Éléments que nous gérons pour vous » | GEN-05 · GEN-06 · GEN-07 — Éléments que nous gérons pour vous | `GEN-05+GEN-06+GEN-07|contenu` |
| HDR-01 | regroupée (ID conservé dans le titre du groupe) | HDR-01 · HDR-02 — Menu de navigation (ordinateur et téléphone) | `HDR-01+HDR-02|choix|…, HDR-01+HDR-02|contenu` |
| HDR-02 | regroupée (ID conservé dans le titre du groupe) | HDR-01 · HDR-02 — Menu de navigation (ordinateur et téléphone) | `HDR-01+HDR-02|choix|…, HDR-01+HDR-02|contenu` |
| ACC-01 | retenue (section propre) | ACC-01 — Section principale (bandeau d’accueil) | `ACC-01|choix|…, ACC-01|contenu, ACC-01|photo` |
| ACC-02 | retenue (section propre) | ACC-02 — Présentation de l’association | `ACC-02|choix|…, ACC-02|contenu` |
| ACC-03 | retenue (section propre) | ACC-03 — Types de cours (quatre cartes) | `ACC-03|choix|…, ACC-03|contenu` |
| ACC-04 | retenue (section propre) | ACC-04 — Bienfaits de la pratique (cinq blocs) | `ACC-04|choix|…, ACC-04|contenu` |
| ACC-05 | retenue (section propre) | ACC-05 — Planning de la semaine | `ACC-05|choix|…, ACC-05|contenu` |
| ACC-06 | retenue (section propre) | ACC-06 — L’association (aperçu) | `ACC-06|choix|…, ACC-06|contenu, ACC-06|photo` |
| ACC-07 | retenue (section propre) | ACC-07 — Événements à venir (aperçu) | `ACC-07|choix|…, ACC-07|contenu` |
| ACC-08 | partagée par renvoi (contenu maître ailleurs) | ACC-08 — Bandeau « Envie d’essayer ? » (renvoie à GEN-04) | `ACC-08|choix|different, ACC-08|contenu` |
| YOG-01 | retenue (section propre) | YOG-01 — Titre de la page | `YOG-01|choix|…, YOG-01|contenu` |
| YOG-02 | retenue (section propre) | YOG-02 — Qu’est-ce que le yoga ? | `YOG-02|choix|…, YOG-02|contenu, YOG-02|photo` |
| YOG-03 | partagée par renvoi (contenu maître ailleurs) | YOG-03 — Bienfaits de la pratique (renvoie à ACC-04) | `YOG-03|choix|different, YOG-03|contenu` |
| YOG-04 | retenue (section propre) | YOG-04 — Citation | `YOG-04|choix|…, YOG-04|contenu` |
| YOG-05 | retenue (section propre) | YOG-05 — Questions fréquentes | `YOG-05|choix|…, YOG-05|contenu` |
| YOG-06 | partagée par renvoi (contenu maître ailleurs) | YOG-06 — Bandeau « Envie d’essayer ? » (renvoie à GEN-04) | `YOG-06|choix|different, YOG-06|contenu` |
| COU-01 | retenue (section propre) | COU-01 — Titre de la page | `COU-01|choix|…, COU-01|contenu` |
| COU-02 | partagée par renvoi (contenu maître ailleurs) | COU-02 — Planning de la semaine (renvoie à ACC-05) | `COU-02|choix|different, COU-02|contenu` |
| COU-03 | retenue (section propre) | COU-03 — Choisir son cours (cartes) | `COU-03|choix|…, COU-03|contenu` |
| COU-04 | partagée par renvoi (contenu maître ailleurs) | COU-04 — Bandeau « Envie d’essayer ? » (renvoie à GEN-04) | `COU-04|choix|different, COU-04|contenu` |
| FIC-01 | regroupée (ID conservé dans le titre du groupe) | FIC-01 · FIC-02 — Page d’un cours (présentation commune aux 5 cours) | `FIC-01+FIC-02|choix|…, FIC-01+FIC-02|contenu` |
| FIC-02 | regroupée (ID conservé dans le titre du groupe) | FIC-01 · FIC-02 — Page d’un cours (présentation commune aux 5 cours) | `FIC-01+FIC-02|choix|…, FIC-01+FIC-02|contenu` |
| FIC-03 | partagée par renvoi (contenu maître ailleurs) | FIC-03 — Bandeau « Envie d’essayer ? » (renvoie à GEN-04) | `FIC-03|choix|different, FIC-03|contenu` |
| CRS-01 | retenue (section propre) | CRS-01 — Fiche cours : Yoga pour tous | `CRS-01|choix|…, CRS-01|nom, court, complet, niveau, jour, debut, fin, lieu, enseignant, photo, info` |
| CRS-02 | retenue (section propre) | CRS-02 — Fiche cours : Yoga doux | `CRS-02|choix|…, CRS-02|nom, court, complet, niveau, jour, debut, fin, lieu, enseignant, photo, info` |
| CRS-03 | retenue (section propre) | CRS-03 — Fiche cours : Yoga débutants | `CRS-03|choix|…, CRS-03|nom, court, complet, niveau, jour, debut, fin, lieu, enseignant, photo, info` |
| CRS-04 | retenue (section propre) | CRS-04 — Fiche cours : Respiration & relaxation | `CRS-04|choix|…, CRS-04|nom, court, complet, niveau, jour, debut, fin, lieu, enseignant, photo, info` |
| CRS-05 | retenue (section propre) | CRS-05 — Fiche cours : Yoga — pratique régulière | `CRS-05|choix|…, CRS-05|nom, court, complet, niveau, jour, debut, fin, lieu, enseignant, photo, info` |
| CRS-06 | regroupée (ID conservé dans le titre du groupe) | CRS-06 · CRS-07 — Fiche cours vierge (à utiliser pour chaque nouveau cours) | `CRS-06|choix|…, CRS-06|nom, court, complet, niveau, jour, debut, fin, lieu, enseignant, photo, info` |
| CRS-07 | regroupée avec CRS-06 (fiche vierge réutilisable) | CRS-06 · CRS-07 — Fiche cours vierge (à utiliser pour chaque nouveau cours) | `CRS-06|nom … (fiche vierge unique : une copie par cours supplémentaire)` |
| ASS-01 | retenue (section propre) | ASS-01 — Titre de la page | `ASS-01|choix|…, ASS-01|contenu` |
| ASS-02 | retenue (section propre) | ASS-02 — Notre histoire | `ASS-02|choix|…, ASS-02|contenu` |
| ASS-03 | retenue (section propre) | ASS-03 — Nos valeurs (trois blocs) | `ASS-03|choix|…, ASS-03|contenu` |
| ASS-04 | retenue (section propre) | ASS-04 — Les enseignant·e·s (trois emplacements) | `ASS-04|choix|…, ASS-04|contenu` |
| ASS-05 | retenue (section propre) | ASS-05 — Rejoindre l’association (adhésion) | `ASS-05|choix|…, ASS-05|contenu` |
| ASS-06 | partagée par renvoi (contenu maître ailleurs) | ASS-06 — Bandeau « Envie d’essayer ? » (renvoie à GEN-04) | `ASS-06|choix|different, ASS-06|contenu` |
| ENS-01 | retenue (section propre) | ENS-01 — Fiche enseignant·e n° 1 | `ENS-01|choix|…, ENS-01|nom, cours, presentation, photo, info` |
| ENS-02 | retenue (section propre) | ENS-02 — Fiche enseignant·e n° 2 | `ENS-02|choix|…, ENS-02|nom, cours, presentation, photo, info` |
| ENS-03 | retenue (section propre) | ENS-03 — Fiche enseignant·e n° 3 | `ENS-03|choix|…, ENS-03|nom, cours, presentation, photo, info` |
| ENS-04 | retenue (section propre) | ENS-04 — Fiche enseignant·e (supplémentaire, vierge) | `ENS-04|choix|…, ENS-04|nom, cours, presentation, photo, info` |
| EVT-01 | retenue (section propre) | EVT-01 — Titre de la page | `EVT-01|choix|…, EVT-01|contenu` |
| EVT-02 | retenue (section propre) | EVT-02 — Liste des événements et actualités | `EVT-02|choix|…, EVT-02|contenu` |
| EVT-03 | regroupée (ID conservé dans le titre du groupe) | EVT-03 · EVT-04 — Page d’un événement et page d’une actualité | `EVT-03+EVT-04|choix|…, EVT-03+EVT-04|contenu` |
| EVT-04 | regroupée (ID conservé dans le titre du groupe) | EVT-03 · EVT-04 — Page d’un événement et page d’une actualité | `EVT-03+EVT-04|choix|…, EVT-03+EVT-04|contenu` |
| EVE-01 | retenue (section propre) | EVE-01 — Fiche : Assemblée générale de l’association | `EVE-01|choix|…, EVE-01|titre, court, date, horaire, lieu, bouton, texte, photo, info` |
| EVE-02 | retenue (section propre) | EVE-02 — Fiche : Atelier découverte de la respiration | `EVE-02|choix|…, EVE-02|titre, court, date, horaire, lieu, bouton, texte, photo, info` |
| EVE-03 | retenue (section propre) | EVE-03 — Fiche : Stage : respirer, s’ancrer | `EVE-03|choix|…, EVE-03|titre, court, date, horaire, lieu, bouton, texte, photo, info` |
| ACT-01 | retenue (section propre) | ACT-01 — Fiche : Bienvenue sur le nouveau site de Yoga et Vie | `ACT-01|choix|…, ACT-01|titre, court, date, horaire, lieu, bouton, texte, photo, info` |
| EVE-04 | retenue (section propre) | EVE-04 — Fiche vierge : nouvel événement | `EVE-04|choix|…, EVE-04|titre, court, date, horaire, lieu, bouton, texte, photo, info` |
| ACT-02 | retenue (section propre) | ACT-02 — Fiche vierge : nouvel article d’actualité | `ACT-02|choix|…, ACT-02|titre, court, date, horaire, lieu, bouton, texte, photo, info` |
| INF-01 | retenue (section propre) | INF-01 — Titre de la page | `INF-01|choix|…, INF-01|contenu` |
| INF-02 | retenue (section propre) | INF-02 — Bon à savoir (cinq blocs) | `INF-02|choix|…, INF-02|contenu` |
| INF-03 | retenue (section propre) | INF-03 — Lieux de pratique (deux cartes) | `INF-03|choix|…, INF-03|contenu` |
| INF-04 | partagée par renvoi (contenu maître ailleurs) | INF-04 — Questions fréquentes (renvoie à YOG-05) | `INF-04|choix|different, INF-04|contenu` |
| INF-05 | partagée par renvoi (contenu maître ailleurs) | INF-05 — Bandeau « Envie d’essayer ? » (renvoie à GEN-04) | `INF-05|choix|different, INF-05|contenu` |
| INF-06 | retenue (section propre) | INF-06 — Tarifs et adhésion | `INF-06|contenu` |
| INF-07 | retenue (section propre) | INF-07 — Documents PDF à télécharger | `INF-07|contenu, INF-07|photo` |
| INF-08 | retenue (section propre) | INF-08 — Horaires, coordonnées et autres informations utiles | `INF-08|contenu` |
| CON-01 | retenue (section propre) | CON-01 — Titre de la page | `CON-01|choix|…, CON-01|contenu` |
| CON-02 | retenue (section propre) | CON-02 — Formulaire de contact | `CON-02|choix|…, CON-02|contenu` |
| CON-03 | retenue (section propre) | CON-03 — Coordonnées | `CON-03|choix|…, CON-03|contenu` |
| CON-04 | partagée par renvoi (contenu maître ailleurs) | CON-04 — Lieux de pratique (renvoie à INF-03) | `CON-04|choix|different, CON-04|contenu` |
| LEG-01 | regroupée (ID conservé dans le titre du groupe) | LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées (chapitre 9) | `LEG|forme_juridique, siege, rna, contact_email, directeur, credits, donnees_contact, lecteurs, inscriptions, conservation, outils, remarques` |
| LEG-02 | regroupée (ID conservé dans le titre du groupe) | LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées (chapitre 9) | `LEG|forme_juridique, siege, rna, contact_email, directeur, credits, donnees_contact, lecteurs, inscriptions, conservation, outils, remarques` |
| LEG-03 | regroupée (ID conservé dans le titre du groupe) | LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées (chapitre 9) | `LEG|forme_juridique, siege, rna, contact_email, directeur, credits, donnees_contact, lecteurs, inscriptions, conservation, outils, remarques` |
| LEG-04 | regroupée (ID conservé dans le titre du groupe) | LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées (chapitre 9) | `LEG|forme_juridique, siege, rna, contact_email, directeur, credits, donnees_contact, lecteurs, inscriptions, conservation, outils, remarques` |
| LEG-05 | regroupée (ID conservé dans le titre du groupe) | LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées (chapitre 9) | `LEG|forme_juridique, siege, rna, contact_email, directeur, credits, donnees_contact, lecteurs, inscriptions, conservation, outils, remarques` |
| CNF-01 | regroupée (ID conservé dans le titre du groupe) | LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées (chapitre 9) | `LEG|forme_juridique, siege, rna, contact_email, directeur, credits, donnees_contact, lecteurs, inscriptions, conservation, outils, remarques` |
| CNF-02 | regroupée (ID conservé dans le titre du groupe) | LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées (chapitre 9) | `LEG|forme_juridique, siege, rna, contact_email, directeur, credits, donnees_contact, lecteurs, inscriptions, conservation, outils, remarques` |
| CNF-03 | regroupée (ID conservé dans le titre du groupe) | LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées (chapitre 9) | `LEG|forme_juridique, siege, rna, contact_email, directeur, credits, donnees_contact, lecteurs, inscriptions, conservation, outils, remarques` |
| CNF-04 | regroupée (ID conservé dans le titre du groupe) | LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées (chapitre 9) | `LEG|forme_juridique, siege, rna, contact_email, directeur, credits, donnees_contact, lecteurs, inscriptions, conservation, outils, remarques` |
| CNF-05 | regroupée (ID conservé dans le titre du groupe) | LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées (chapitre 9) | `LEG|forme_juridique, siege, rna, contact_email, directeur, credits, donnees_contact, lecteurs, inscriptions, conservation, outils, remarques` |
| CNF-06 | regroupée (ID conservé dans le titre du groupe) | LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées (chapitre 9) | `LEG|forme_juridique, siege, rna, contact_email, directeur, credits, donnees_contact, lecteurs, inscriptions, conservation, outils, remarques` |
| CNF-07 | regroupée (ID conservé dans le titre du groupe) | LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées (chapitre 9) | `LEG|forme_juridique, siege, rna, contact_email, directeur, credits, donnees_contact, lecteurs, inscriptions, conservation, outils, remarques` |
| CNF-08 | regroupée (ID conservé dans le titre du groupe) | LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées (chapitre 9) | `LEG|forme_juridique, siege, rna, contact_email, directeur, credits, donnees_contact, lecteurs, inscriptions, conservation, outils, remarques` |
| FTR-01 | regroupée (ID conservé dans le titre du groupe) | FTR-01 · FTR-02 · FTR-03 · FTR-04 — Pied de page (en bas de toutes les pages) | `FTR-01+FTR-02+FTR-03+FTR-04|choix|…, FTR-01+FTR-02+FTR-03+FTR-04|contenu` |
| FTR-02 | regroupée (ID conservé dans le titre du groupe) | FTR-01 · FTR-02 · FTR-03 · FTR-04 — Pied de page (en bas de toutes les pages) | `FTR-01+FTR-02+FTR-03+FTR-04|choix|…, FTR-01+FTR-02+FTR-03+FTR-04|contenu` |
| FTR-03 | regroupée (ID conservé dans le titre du groupe) | FTR-01 · FTR-02 · FTR-03 · FTR-04 — Pied de page (en bas de toutes les pages) | `FTR-01+FTR-02+FTR-03+FTR-04|choix|…, FTR-01+FTR-02+FTR-03+FTR-04|contenu` |
| FTR-04 | regroupée (ID conservé dans le titre du groupe) | FTR-01 · FTR-02 · FTR-03 · FTR-04 — Pied de page (en bas de toutes les pages) | `FTR-01+FTR-02+FTR-03+FTR-04|choix|…, FTR-01+FTR-02+FTR-03+FTR-04|contenu` |
| PHO | retenue (section propre) | PHO — Comment nommer vos fichiers / Inventaire (chapitre 10) | `PHO|droits|oui, PHO|<réf>|fichier, PHO|libre*` |

Autres éléments : `FIN-GEN/ACC/YOG/COU/ASS/EVT/INF/CON/LEG|contenu` remplacent les 4 zones de fin de chapitre du cahier complet ; `FIN|verif|…` = récapitulatif avant envoi. Les captures mobiles MOB-01…06 ne sont pas des références (3 sont reprises au chapitre 1). Les plans de page MAP-* du cahier complet ne sont pas repris (illisibles à cette échelle).

<!-- SIMPLIFIED-END -->
