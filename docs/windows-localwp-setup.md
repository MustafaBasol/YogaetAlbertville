# Running the real WordPress site on a Windows 11 laptop with LocalWP

Goal: show the association the **real** Yoga et Vie WordPress site and its **real administration panel** in person, on your Windows laptop, **without Internet** during the meeting.

This is separate from the Vercel preview (`preview-dist/`), which is **not touched**. Nothing here is deployed, nothing touches OVH, DNS or the old Joomla site.

> **French version for the association:** [client-demo-guide-fr.md](client-demo-guide-fr.md) · **Live demo plan:** [client-demo-script.md](client-demo-script.md)

---

## 0. What was tested, and what was not (read this first)

The package and scripts were built and tested **on Linux** (PHP 8.3, MariaDB 10.11, MySQL 8.0, WordPress 7.1.2, Chromium driven by Playwright). **LocalWP itself and Windows 11 were not available**, so every step that involves them is **untested** and is marked ⚠️ below.

| Area | Status |
| --- | --- |
| Import package contents: one `.sql` + `wp-content/`, imports into **MariaDB 10.11** and **MySQL 8.0** (strict mode), `wp_` prefix, no MariaDB-only syntax | ✅ tested (Linux) |
| Site works after import at a **different address** (address replaced like Local does) | ✅ tested (Linux, emulated with `wp search-replace`) |
| All 10 demo scenarios in the real admin UI, then reset by button | ✅ tested (Linux, Chromium). Caveat: the image swap was driven through the editor’s API, not by clicking *Remplacer ▸ Ouvrir la médiathèque* (standard WordPress UI, to rehearse once) |
| French admin, Europe/Paris, French dates, contact form in demo mode, no e-mail, no external requests (HTTP and browser) | ✅ tested (Linux) — *French admin is complete only after the online step in §4.4, see below* |
| Manual (fallback) setup with `wp eval-file` | ✅ tested (Linux) |
| **Editor ⇄ public site parity** (6 pages, widths 1440/1920/1000 px, Tablet/Mobile preview, no block silently migrated) and the **update of an existing install** (old package → copy files → `fix-stored-content.php`, user edits/accounts/settings kept) | ✅ tested (Linux, Chromium) — see §11 and [editor-parity.md](editor-parity.md) |
| **Footer “Espace administration” link** (admin_url(), same tab, contrast 6.15:1, ≥ 24 px target, 320–1440 px, keyboard focus, customised footer, removed from the static export) and the **files-only update** (database checksum identical before/after) | ✅ tested (Linux, Chromium) |
| **LocalWP accepts and imports this ZIP** | ⚠️ **NOT verified.** The format (one `.sql` at the root + `wp-content/`) follows what LocalWP staff say Local needs; the official page could not be fetched from the build environment |
| LocalWP installer, site creation, hosts-file prompt, Site Shell, “One-click admin” on Windows 11 | ⚠️ not tested |
| `install-into-local-site.ps1` (PowerShell) | ⚠️ not tested (manual copy gives the same result) |
| Running fully offline **inside LocalWP** | ⚠️ not tested (the site itself makes no outbound request — tested; Local’s own behaviour offline is not) |

**French admin — important:** the sandbox that built the package could not reach `wordpress.org`, so the ZIP only carries a *partial* French pack (WordPress 6.4 `.mo` files: most admin screens French, but the block editor and some newer strings stay English). The **complete** French pack is downloaded in one command (§4.4) the first time you have Internet. After that, everything works offline.

---

## 1. Two ways to install — pick one

| | **A. Import ZIP** (fastest) | **B. Fallback** (most reproducible) |
| --- | --- | --- |
| What you do | Drag one `.zip` into LocalWP | Create an empty Local site, copy files, run one command |
| Needs | the ZIP (delivered separately — it contains a database, so it is **not** in git) | the repository (GitHub “Download ZIP” of the branch is enough) |
| Risk | ⚠️ Local may reject the ZIP (“not a compatible zip”) → use B | fewer unknowns: only standard Local features |
| Result | identical site | identical site |

Try **A** first; if Local refuses, **B** takes ~10 minutes.

## 2. Prerequisites

- Windows 11, ~3 GB free disk, 8 GB RAM recommended.
- **Internet for the first setup only** (download Local, and the French language pack).
- You can accept a Windows administrator prompt (Local edits the *hosts* file so `yoga-et-vie-demo.local` works) ⚠️.

## 3. Install LocalWP (both ways)

1. Open <https://localwp.com/> → **Download** → Windows. (A free account is not required; choose “skip” if asked — wording may vary.)
2. Run the installer, accept the Windows prompts (including a firewall prompt: **Allow**).
3. Start **Local**. Accept the defaults on first launch.

## 4A. Way A — import the ZIP

You need `yoga-et-vie-demo-localwp-import.zip` (and its `.sha256`). Put it in `C:\YogaDemo\`. *(Optional check, PowerShell: `Get-FileHash C:\YogaDemo\yoga-et-vie-demo-localwp-import.zip -Algorithm SHA256` — compare with the `.sha256` file.)*

### 4A.1 Import
1. In Local, **drag the `.zip` onto the Local window**, or use the **import** entry of the menu (*File ▸ Import Site* — the exact wording depends on your Local version) ⚠️.
2. Site name: **`Yoga et Vie Demo`** → the domain becomes `yoga-et-vie-demo.local`, the same address the package was built with (safest). Keep the suggested domain.
3. Environment: **Preferred** is fine **if PHP is 8.2 or newer** (the plugin requires it). Otherwise choose **Custom** and select PHP 8.2+ (8.3 recommended), MySQL 8.x, nginx or Apache. Accept the Windows administrator prompt.
4. Wait until the import ends. If Local says the ZIP is **not compatible** → go to **§4B**.
5. Click **Start site** if it is not running, then **Open site** (public site) — you should see the home page with the official logo.

### 4A.2 Set the demo administrator password (you choose it; it is never stored in the repo)
The package contains the administrator **`demo-admin`** with a random password that nobody knows. Set your own:

1. Right-click the site in Local → **Open site shell** (a terminal opens, with `wp` ready).
2. Run (choose any password you like, letters and digits recommended):
   ```
   wp user update demo-admin --user_pass="YourOwnPasswordHere"
   ```
3. Alternative: Local’s **One-click admin** button logs you in without a password ⚠️ (untested here).

Admin address: `http://yoga-et-vie-demo.local/wp-admin` — login `demo-admin`.

### 4A.3 If the site redirects to another address
Run in the site shell (replace the second address by the one Local shows):
```
wp search-replace http://yoga-et-vie-demo.local http://YOUR-ADDRESS.local --all-tables
```

Then continue with **§4.4** (French).

## 4B. Way B — fallback (empty Local site + one command)

1. In Local: **+ Create a new site** → name **`Yoga et Vie Demo`** → **Preferred** (PHP 8.2+) → **WordPress username `demo-admin`**, **a password of your choice**, e-mail `demo-admin@example.test` (any address; nothing is ever sent) → create. Wait, then start the site.
2. Get the repository on the laptop: on GitHub open the repository, branch **`claude/tender-mayer-25xspk`**, **Code ▸ Download ZIP**, extract to `C:\YogaDemo\repo` (the folder that contains `wordpress`, `tools`, `docs`).
3. In Local, right-click the site → **Go to site folder** → note the path (it contains `app`, `conf`, `logs`), e.g. `C:\Users\You\Local Sites\yoga-et-vie-demo`.
4. Copy the files — either:
   - **PowerShell** ⚠️ (untested):
     ```
     cd C:\YogaDemo\repo
     powershell -ExecutionPolicy Bypass -File .\tools\localwp\windows\install-into-local-site.ps1 -SitePath "C:\Users\You\Local Sites\yoga-et-vie-demo"
     ```
   - **or by hand** (Explorer) into `…\app\public\wp-content\`:

     | Copy this (from the repo) | to this (in `wp-content`) |
     | --- | --- |
     | `wordpress\wp-content\themes\yoga-et-vie` | `themes\yoga-et-vie` |
     | `wordpress\wp-content\plugins\yoga-et-vie-core` | `plugins\yoga-et-vie-core` |
     | `tools\localwp\mu-plugins\yev-demo-support.php` | `mu-plugins\yev-demo-support.php` (create `mu-plugins` if missing) |
     | contents of `tools\localwp\seed\` | `yev-demo\` (create it) |
     | `tools\seed-demo-content.php` | `yev-demo\seed-demo-content.php` |
     | `tools\fix-stored-content.php` | `yev-demo\fix-stored-content.php` |
     | `tools\demo-content` (folder) | `yev-demo\demo-content` |
     | `tools\localwp\demo-photos` (folder) | `yev-demo\demo-photos` |
5. Site shell (right-click the site → **Open site shell**), **with Internet**:
   ```
   wp eval-file wp-content/yev-demo/setup-demo.php
   ```
   It activates the theme and plugin, downloads the **complete French pack**, installs the pages, courses, events and sample schedule, sets Europe/Paris and French dates, and leaves **your** `demo-admin` password untouched. It ends with `Success: Démonstration installée`.
6. Open the site and `…/wp-admin`; log in with `demo-admin` and the password you chose in step 1.

*(If the shell can’t find WordPress, run `cd app\public` first.)*

## 4.4 French administration — one command, with Internet (way A; way B already did it)

In the site shell:
```
wp eval-file wp-content/yev-demo/install-french.php
```
Expected: `Success: Traduction française COMPLÈTE installée`. If you see `PARTIELLE`, there is no Internet: reconnect and run it again. Afterwards no Internet is needed.

## 5. Check that everything works (5 minutes, at home, before the meeting)

Log in as `demo-admin`, then tick:

- [ ] The admin menu is French (Tableau de bord, Articles, **Cours & planning**, Médias, Pages…) and the editor buttons are French (“Mettre à jour”, “Publier”).
- [ ] Dashboard shows **Démonstration — raccourcis** (quick links) and no “WordPress Events and News”.
- [ ] Public site: logo, 7 menu entries, **Les cours** shows a weekly planning (Lundi 18h30 … Vendredi 18h30) — *sample times, fictitious*.
- [ ] **Événements** shows 3 events with French dates (e.g. “samedi 19 décembre 2026”).
- [ ] **Contact** form: fill it in, send → says it is in demo mode and nothing was sent.
- [ ] **Réglages ▸ Général**: timezone *Paris*, date format “2 décembre 2026”.
- [ ] Footer: a small **🔒 Espace administration** link under the legal links; clicking it opens the WordPress login **in the same tab**.
- [ ] **Outils ▸ Démo : réinitialiser** exists.
- [ ] Switch Wi-Fi off, restart the site in Local, reload the pages and the admin: everything still works, no long waits ⚠️.

## 6. The day of the meeting

1. 15 minutes before: start Local → **Start site**; log in; do **Outils ▸ Démo : réinitialiser** once so you start from the original content.
2. Keep two browser tabs: the **public site** and the **admin**. Copy `demo-photos` (3 sample images, in `…\app\public\wp-content\yev-demo\demo-photos\` or in the repo `tools\localwp\demo-photos\`) to the Desktop.
3. Do **not** use Local’s *Live Link* (it would put the site on the Internet) and do not click **Mises à jour** in WordPress.
4. Follow [client-demo-script.md](client-demo-script.md).

## 7. Reset after the meeting (restore the original demo content)

Pick one — the first is the simplest:

1. **In WordPress:** **Outils ▸ Démo : réinitialiser** → tick the box → **Réinitialiser la démonstration** (takes up to a minute or two).
2. **In the site shell:** `wp yev-demo reset --yes`
3. **Nuclear:** delete the Local site and import the ZIP again (way A) / redo way B.

What the reset does: deletes all pages, courses, posts/events, uploaded media, edited header/footer, categories and tags, then rebuilds the original demo content (sample schedule, events dated from the day of the reset, logo, settings). **Administrator accounts and their passwords are not touched.** Tested on Linux, from the CLI and from the admin button.

## 8. What the demo layer changes (and why it is safe)

Everything specific to the demo lives in **`wp-content/mu-plugins/yev-demo-support.php`** and **`wp-content/yev-demo/`**. The mu-plugin only works when the site address ends in `.local`, `.test` or is `localhost`, and the `yev_demo_mode` option is on. It:

- blocks every **outbound HTTP request** (no update checks, no Gravatar, no Openverse, no remote patterns) → no tracking, no external runtime dependency, no waiting when offline;
- blocks **all e-mail** (`wp_mail`); the contact form also stays in demo mode (“Réglages ▸ Yoga et Vie”: sending off);
- removes the editor welcome guide (it loads an image from `s.w.org`);
- adds the dashboard shortcuts and **Outils ▸ Démo : réinitialiser**.

Fonts (Lora, Figtree) are bundled in the theme; the only external *link* left is a plain “Open map on OpenStreetMap” hyperlink the visitor may click (not loaded automatically).

**Not for production.** Never copy the mu-plugin or `yev-demo/` to a live site.

## 9. Rebuild the import ZIP (when the theme/plugin changes)

The ZIP contains a database, so it is **git-ignored**; rebuild it from the repository on Linux, macOS or **WSL** (Windows Subsystem for Linux):

```bash
# Ubuntu / WSL, once:
sudo apt update && sudo apt install -y php-cli php-mysql php-gd php-xml php-mbstring php-curl php-zip composer mariadb-server zip unzip
# From the repository root:
./tools/localwp/build-import-package.sh          # → dist/localwp/yoga-et-vie-demo-localwp-import.zip
./tools/localwp/verify-import-package.sh         # 60+ automated checks
RUN_UI=1 ./tools/localwp/verify-import-package.sh  # + the 10 demo scenarios in a real browser (needs Playwright)
./tools/localwp/verify-manual-setup.sh           # way B
```
With Internet access to `wordpress.org`, the build embeds the **complete** French pack automatically. The administrator password is generated randomly and **never stored or shown**.

## 10. Troubleshooting

| Problem | What to do |
| --- | --- |
| Local says the ZIP is not compatible | Use **way B** (§4B). |
| `yoga-et-vie-demo.local` does not open | Allow Local’s Windows administrator prompt (hosts file); restart Local; check the address under the site name in Local. |
| The site redirects to another address | §4A.3 (`wp search-replace`). |
| Blank page / PHP error | Use PHP **8.2 or newer** (Local site ▸ Change PHP version / Custom environment). |
| Admin partly English | Run §4.4 with Internet. |
| Images missing after a domain change | Same as the redirect row. |
| Forgot the `demo-admin` password | Site shell: `wp user update demo-admin --user_pass="NewPassword"`. |
| Contact form: “error” instead of “demo mode” | Someone ticked “Envoi des messages” in *Réglages ▸ Yoga et Vie*; untick it (e-mail is blocked in the demo anyway). |

## 11. Update an existing LocalWP site (theme/plugin files only — no re-import)

> **Which steps do I need?** Step 4 (`fix-stored-content.php`) is only for releases that change the *markup of pages already saved* (the editor-parity release). **Files-only releases — such as the footer “Espace administration” link — need steps 1, 2, 3 and 5 only: no command, no database change.** Running step 4 anyway is harmless (“Rien à corriger”).

Use this when the theme/plugin changed (for example the **editor parity fix**: cards stacked in the editor, “Fiche Yoga et Vie” placeholders, raw contact shortcode). It replaces **files** and runs one small script on the pages **already in your database**. Your accounts, passwords, settings, uploaded media and the edits already made are kept; nothing is re-imported.

1. **Backup (30 seconds, optional but recommended).** Local → right-click the site → **Open site shell**:
   ```
   wp db export ../../sauvegarde-avant-maj.sql
   ```
   (written in the site folder, outside the repository).
2. **Get the new files.** GitHub → branch **`claude/tender-mayer-25xspk`** → **Code ▸ Download ZIP** → extract over `C:\YogaDemo\repo` (replace the old folder).
3. **Copy the files** — the same script as the installation, run again (it only copies files):
   ```
   cd C:\YogaDemo\repo
   powershell -ExecutionPolicy Bypass -File .\tools\localwp\windows\install-into-local-site.ps1 -SitePath "C:\Users\You\Local Sites\yoga-et-vie-demo"
   ```
   ⚠️ untested on Windows. **By hand instead:** overwrite, in `…\app\public\wp-content\`, the folders/files listed in the table of §4B (theme, plugin, `mu-plugins\yev-demo-support.php`, `yev-demo\…`). Accept “Replace the files in the destination”. New files appear (`themes\yoga-et-vie\assets\css\editor.css`, `plugins\yoga-et-vie-core\assets\editor-bindings.js`, `yev-demo\fix-stored-content.php`).
4. **Upgrade the stored pages** (site shell). First a **dry run** — it lists what would change and writes nothing:
   ```
   wp eval-file wp-content/yev-demo/fix-stored-content.php
   ```
   Expected on the demo site: *Accueil*, *Les cours* (cards grid / schedule) and *Contact* (form block). Then apply:
   ```
   wp eval-file wp-content/yev-demo/fix-stored-content.php apply
   ```
   Running it again says “Rien à corriger”. Each changed page keeps its previous version in **Révisions**.
5. **Refresh** the browser tabs with **Ctrl + F5** (the theme/plugin version is now 0.1.1, so the CSS/JS reload by themselves; the hard refresh is a safety).
6. **Check** in the admin: **Pages ▸ Accueil** → the three event cards are **side by side**, with real dates (“Samedi 19 décembre 2026 · 14h – 17h”), not “Fiche Yoga et Vie”; **Les cours** → schedule rows with days/times; **Contact** → the real form instead of `[yev_contact_form]`. Resize the browser window: the cards stack only when the canvas is really narrow, exactly like the public site.

Alternatives: **Outils ▸ Démo : réinitialiser** also gives corrected pages (but erases your edits); or delete the site and import the new ZIP (way A).

If you only changed files and skip step 4, the old pages still open with stacked cards **and the editor may save that degraded layout** — do step 4.

## 12. Security notes

- No password is stored in the repository, the ZIP or these documents. The package’s `demo-admin` password is random and discarded; you choose yours on your laptop.
- Nothing from the old Joomla site is imported; the package contains only this repository’s theme/plugin, the demo content, the official logo and generated illustrations.
- Search engines are discouraged (`blog_public = 0`); the site is only reachable from your laptop.
