# Live demo script — Yoga et Vie WordPress (10–15 minutes)

Audience: association board / volunteers, non-technical. Language: French (spoken lines below are in French; notes in English).
Goal: they see that **they** can keep the site up to date alone, in a few clicks, with no risk of breaking it.

Install and prepare the laptop with [windows-localwp-setup.md](windows-localwp-setup.md). Hand-out for the association: [client-demo-guide-fr.md](client-demo-guide-fr.md).

> **Say it up front:** it is the real site on the laptop, nothing goes online, no e-mail is sent, the schedule times and event dates are **fictitious examples**, and everything can be reset in one click.

---

## Before they arrive (15 min before)

- [ ] Local running, site started, **Wi-Fi off** (proves it works offline) — or at least not needed.
- [ ] Logged in at `http://yoga-et-vie-demo.local/wp-admin` as `demo-admin` (tab 1). Public site open in tab 2.
- [ ] **Outils ▸ Démo : réinitialiser** done once → clean start.
- [ ] `demo-photos` folder open on the Desktop (3 sample images).
- [ ] Browser zoom 110–125 %, notifications off, laptop on power, screen sleep disabled.
- [ ] The 10 scenarios below rehearsed once (especially *Remplacer ▸ Ouvrir la médiathèque*, the only step the automated test did not click through).

## Timeline

| Min | Step | What you do | What you say (FR) |
| --- | --- | --- | --- |
| 0:00 | **1. The public site** | Tab 2: scroll the home page, open *Les cours* (planning), *Événements*, resize/zoom to show it is readable | « Voici le nouveau site : sobre, lisible, avec le logo officiel. Le planning de la semaine est dans *Les cours*. » |
| 2:00 | **2. Enter the admin** | Tab 1: dashboard; point at the left menu and **Démonstration — raccourcis** | « Voici l'espace d'administration, en français. Tout part de ce menu : Pages, Cours, Articles, Médias. » |
| 3:00 | **3. Edit the home text** | *Pages ▸ Accueil*: click the main title, retype it → **Mettre à jour** → tab 2, reload | « On clique sur le texte, on le change, on clique sur *Mettre à jour*. C'est en ligne. » |
| 4:30 | **4. Replace an image** | Click the image → **Remplacer ▸ Ouvrir la médiathèque ▸ Envoyer des fichiers** → pick `photo-demo-1…jpg` → **Sélectionner** → **Mettre à jour** → reload tab 2 | « Une nouvelle photo, en quelques secondes. Le site l'adapte à toutes les tailles d'écran. » |
| 6:00 | **5. Add a course** | *Cours & planning ▸ Ajouter un cours*: title « Yoga du samedi matin », Jour **Samedi**, **10:00–11:15**, niveau « Tous niveaux » → **Publier** | « Un cours = une fiche. Jour, heure, niveau : trois champs. » |
| 7:30 | **6. Change a course's day/time** | *Cours & planning*: open « Yoga pour tous » → change to **Jeudi 20:00–21:15** → **Mettre à jour** | « Le cours passe au jeudi soir. » |
| 8:30 | **7. The schedule updates itself** | Tab 2: *Les cours* → the planning now shows both changes, sorted by day and time; then the home page planning | « Rien d'autre à faire : le planning de la semaine se met à jour tout seul, partout, et reste trié. » |
| 9:30 | **8. Create an event** | *Articles ▸ Ajouter*: title « Atelier en plein air », category **Événements**, encadré *Événement*: date, horaire, lieu → **Publier** → show it on *Événements* and on the home page | « Un événement, c'est un article avec une date. Il apparaît tout seul à l'accueil. » |
| 11:00 | **9. Upload a photo** | *Médias ▸ Ajouter*: drag `photo-demo-2…jpg` | « On glisse la photo, elle est prête à être utilisée. » |
| 11:45 | **10. Publish a page** | *Pages ▸ Ajouter*: title « Nouvelle page de démo », a sentence (or insert a ready-made section with **+ ▸ Compositions ▸ Yoga et Vie**) → **Publier** → open it | « On peut ajouter une page quand on veut, avec des sections toutes prêtes. » |
| 12:45 | **11. Change contact info** | *Pages ▸ Contact*: replace an « à confirmer » line with a (fake) phone/e-mail → **Mettre à jour** → show it on the site. *(Optional: footer via **Apparence ▸ Éditeur ▸ Pied de page**.)* | « Les coordonnées se changent comme un texte. Les vraies seront ajoutées quand l'association les aura confirmées. » |
| 13:30 | **12. View the result + contact form** | Tab 2: walk through all the changes; open *Contact*, send the form | « Le formulaire est en mode démonstration : il confirme mais n'envoie rien. Plus tard il sera relié à une vraie adresse. » |
| 14:15 | **13. Reset + questions** | **Outils ▸ Démo : réinitialiser** (tick, click) — or announce you will do it after | « Un clic et tout revient au départ : on peut essayer sans crainte. » |

Total ≈ 14–15 min; skip steps 9 and 11 (each ≈ 1 min) to land at 10–12 min.

## Talking points if asked

- **Who maintains it?** The association, with these same screens; nothing technical to learn. Accounts can be created per volunteer, with limited rights if wanted.
- **Cost / ownership?** WordPress is free software; the association owns its content; no builder or paid plugin.
- **Security / privacy?** No tracking, no Google Fonts or Analytics, nothing loaded from other sites; the contact form does not store messages.
- **When does it go live?** After the association validates texts, schedule, rates, photos, and legal notices (see [client-content-checklist.md](client-content-checklist.md)); hosting and the switch from the old site come later and are not part of this demo.
- **What is provisional today?** All texts, the sample schedule and event dates, the illustrations (real photos to come).

## If something goes wrong

- A step does not behave: do **Outils ▸ Démo : réinitialiser** (≈ 1 min) and redo it, or continue on another step.
- Admin looks partly English: the complete French pack was not installed — see setup §4.4 (needs Internet once). Say nothing; use the screens by position.
- Local won't start the site: restart Local; as a last resort show the public Vercel preview (unchanged) and reschedule the admin demo.
- Never improvise on: **Mises à jour**, **Extensions**, **Réglages ▸ Yoga et Vie ▸ Envoi des messages** (e-mail is blocked anyway).

## After the meeting

1. **Outils ▸ Démo : réinitialiser** (or `wp yev-demo reset --yes` in the Local site shell) → original demo content restored.
2. Close the site in Local. Leave the ZIP in `C:\YogaDemo\` for a later fresh start.
