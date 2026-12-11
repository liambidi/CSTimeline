# Mode multijoueur en ligne, plan d'implémentation

> Spec : `docs/superpowers/specs/2026-12-11-multijoueur-en-ligne-design.md`.
> Exécution : en ligne, dans la session (pas de sous-agents).

**But :** 2 à 4 joueurs jouent la même partie depuis leurs appareils, reliés par un code de 4 lettres.

**Architecture :** tout reste dans `index.html`. Une copie locale de la partie (`enLigne.partie`)
est tenue à jour par un flux `EventSource` sur Firebase ; à chaque changement, on la convertit
en `gameState` (même forme que le mode local) puis on appelle les fonctions de rendu existantes.
Seul le joueur du tour écrit un coup (`PATCH` multi-chemins).

**Technique :** JavaScript sans bibliothèque, API REST Firebase Realtime Database, Python 3
(bibliothèque standard) pour le faux serveur de test.

## Contraintes globales

- Mode local inchangé et sans appel réseau, sauf la correction du bug des quiz (apostrophes).
- Aucun `<script src>`, aucun `<link>` externe.
- `FIREBASE_URL = "https://cstimeline-8bbb1-default-rtdb.europe-west1.firebasedatabase.app"`.
- Surcharge `?firebase=<url>` acceptée **seulement** si la page est servie depuis `localhost` ou `127.0.0.1` (tests).
- Alphabet des codes : `ABCDEFGHJKMNPQRSTUVWXYZ` (sans O, I, L).
- Présence : battement toutes les 20 s, « hors ligne » au-delà de 45 s.
- Identité : `sessionStorage` (survit au rechargement de l'onglet) ; `localStorage` garde
  `{code, id, nom}` pour proposer « Reprendre la partie » dans un nouvel onglet.
- Aucun tiret cadratin. Commentaires en français.

## Fichiers

| Fichier | Rôle |
|---|---|
| `index.html` | CSS des onglets, salle d'attente et bandeaux ; HTML de l'onglet « En ligne » ; module JS `enLigne` |
| `tests/faux_firebase.py` | imite l'API REST + flux SSE + règles, et sert `index.html` |
| `tests/README.md` | comment lancer le faux serveur et le scénario |

## Tâches

### Tâche 1 : faux serveur Firebase
- GET, PUT (avec `if-match: null_etag` → 412 si la partie existe), PATCH multi-chemins, OPTIONS (CORS).
- `{".sv":"timestamp"}` remplacé par l'heure du serveur.
- Flux : `Accept: text/event-stream` → `put` initial sur `/`, puis `put`/`patch` à chaque écriture.
- Règles : `/parties/<CODE>` seulement, code validé par regex, sinon 401.
- Sert `index.html` sur `/`.
- **Test :** suite `curl` : 401 sur `/parties.json`, création, 412 au second PUT, PATCH, flux.

### Tâche 2 : correction du quiz (apostrophes)
- `answerQuiz(cardId, index)` lit le choix dans `CARDS_DATA` au lieu de le recevoir dans le HTML.
- **Test :** navigateur, mode local, carte 1969 (« L'entrée est gratuite ») : le clic marque la réponse.

### Tâche 3 : onglets et formulaire « En ligne »
- Onglets « Sur cet écran » / « En ligne » au-dessus du formulaire actuel.
- Onglet « En ligne » : nom, niveau, « Créer la partie » ; code + « Rejoindre » ; bandeau
  « Reprendre la partie » si `localStorage` en contient une ; message si `FIREBASE_URL` vide.
- `?partie=ABCD` ouvre l'onglet « En ligne » avec le code pré-rempli.

### Tâche 4 : création, salle d'attente, lancement
- `creerPartie()`, `rejoindrePartie()`, `ouvrirFlux()`, `lancerPartie()` (hôte), `quitterEnLigne()`.
- Salle d'attente : code, lien, bouton Copier, liste des joueurs, Lancer (hôte, dès 2).

### Tâche 5 : partie en ligne
- `partieVersGameState()` ; la main affichée est la mienne ; garde « pas ton tour ».
- `placeCard()` en ligne : calcul local puis `envoyerCoup()` ; affichage via `coup.n`.
- Fiche ouverte chez tous si bien placé ; quiz réservé au joueur ; réponse diffusée.
- Victoire chez tous.

### Tâche 6 : présence et pannes
- Battement, badge « hors ligne », « Passer son tour » pour l'hôte, bandeau « Reconnexion… ».
- Échec d'écriture : message + retour à l'état du serveur.

### Tâche 7 : vérification
- Scénario complet, deux onglets (origines `localhost` et `127.0.0.1` pour séparer les identités).
- Partie locale complète.
- Aller-retour réel sur la vraie base (création puis suppression d'une partie de test).
- `README.md` : section « Jouer en ligne ».
