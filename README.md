# CSTimeline, Histoire de la communication scientifique

Jeu de plateau numérique **multijoueur (2 à 4 joueurs)**, inspiré du jeu *Timeline*.
Les joueurs replacent dans l'ordre chronologique les grandes dates de l'histoire de la
communication scientifique. Le premier à poser toutes ses cartes gagne.

Objectif pédagogique : ancrer des repères historiques **et** ouvrir la discussion sur la
sociologie des sciences et techniques (qui parle de science, à qui, et pourquoi).

---

## Comment le lancer

**Double-clique sur `index.html`.** C'est tout.

Pas de `npm install`, pas de `npm run dev`, pas de serveur. Le jeu est un **fichier HTML
unique et autonome** : le HTML, le CSS et le JavaScript sont tous dedans. Le mode
invité sur un même écran fonctionne hors ligne, sur n'importe quel
ordinateur, y compris sans connexion (utile en salle de formation).

> ⚠️ `npm run dev` ne marchera **jamais** ici, et c'est normal : ce n'est pas un projet
> Node/React. Il n'y a pas de `package.json` parce qu'il n'en faut pas.

---

## Jouer en ligne, chacun sur son appareil

L'écran d'accueil a deux onglets :

- **Sur cet écran** : le mode d'origine, tous les joueurs sur le même appareil. Il reste
  100 % hors ligne.
- **En ligne** : chacun joue depuis son ordinateur ou son téléphone.
  1. L'hôte tape son nom et clique sur **Créer la partie**. Un code de
     4 lettres s'affiche (sans O, I ni L, pour éviter les confusions), avec un lien à partager.
  2. Les autres ouvrent le lien, ou tapent le code, puis cliquent sur **Rejoindre**.
  3. Dans la salle d'attente, l'hôte choisit le nombre total de cartes en jeu,
     puis clique sur **Lancer la partie** (2 à 4 joueurs).
  4. Chacun voit la frise et **sa propre main**. Quand une carte est bien posée, la fiche
     s'ouvre chez tout le monde ; seul le joueur qui l'a posée répond au quiz.
  5. Un téléphone qui se met en veille ou une page rechargée retrouve sa place. Un joueur
     parti depuis plus de 45 s apparaît « hors ligne », et l'hôte peut **passer son tour**.

**Ce qu'il faut savoir :**

- Le mode en ligne a besoin d'Internet et d'une adresse web : sur un téléphone, on ne peut
  pas double-cliquer sur un fichier. Le jeu doit donc être publié (Netlify).
- Les parties sont stockées sur **Firebase Realtime Database**, projet `cstimeline-8bbb1`,
  offre gratuite Spark (100 appareils connectés en même temps), base en Belgique.
  L'adresse est la constante `FIREBASE_URL_OFFICIELLE` dans `index.html`.
- Aucune bibliothèque n'est chargée : le jeu parle à Firebase par de simples requêtes web.
- Les salons en ligne restent accessibles par code aux invités. Toute personne connaissant
  un code peut modifier ce salon. Les parties terminées restent dans la base, quelques Ko chacune.
- Les règles Realtime Database figurent dans `database.rules.json`. Les salons, les
  comptes et les messages utilisent des chemins distincts.

### Comptes joueurs

- Depuis **Compte joueur**, crée un compte par e-mail ou connecte-toi. Le pseudo est unique
  et définitif. Il sert à retrouver ton profil. Ton adresse e-mail reste dans Firebase
  Authentication et ne figure pas sur ton profil. La connexion est conservée pendant la
  session de l'onglet, y compris si tu recharges la page.
- Cherche un pseudo exact dans **Amis** pour voir le profil et envoyer une invitation.
  Après acceptation, les deux joueurs peuvent s'écrire. La conversation affiche les
  50 derniers messages. Retirer un ami coupe l'accès à la conversation.
- **Compte joueur → Succès** affiche 50 objectifs de placement, d’exploration, de mini-quiz
  et de victoire. Chaque objectif affiche sa condition et sa progression. Les profils
  consultés affichent les succès débloqués.
- Sur un même écran, les placements et les victoires comptent pour le compte associé au
  joueur 1 au lancement. En ligne, les mini-quiz comptent lorsque tu réponds correctement
  au quiz d’une carte que tu viens de poser. Chaque carte distincte compte une seule fois
  par objectif de placement, d’intervalle ou de quiz.
- Les placements et les quiz déjà enregistrés alimentent les nouveaux paliers. Une ancienne
  victoire enregistrée compte pour une victoire au total. Le jeu enregistre le sujet et le
  mode pour les victoires suivantes. Les succès servent de repères de progression personnels.

#### Activer les comptes sur le site hébergé

1. Dans le projet Firebase `cstimeline-8bbb1`, active **Authentication → E-mail/Mot de passe**
   et ajoute le domaine du site aux domaines autorisés.
2. Crée ou ouvre l'application Web du projet dans **Paramètres du projet** et renseigne
   son `apiKey` dans la constante `CLE_WEB_COMPTES` de `index.html`. Il s'agit de la
   clé publique de configuration Web de Firebase.
3. Publie les règles de `database.rules.json` dans l'onglet **Règles** de Realtime Database
   ou avec `firebase deploy --only database --project cstimeline-8bbb1`.
4. Publie `index.html` sur le site HTTPS. Vérifie l'inscription, la connexion et le lien
   de réinitialisation du mot de passe avec un compte de test.

#### Vérifier les comptes avec les émulateurs

Avec Node.js et Java 21 ou plus, lance dans un premier terminal :

```bash
npx --yes firebase-tools@15.39.0 emulators:start --only auth,database --project demo-cstimeline
```

Dans un autre terminal :

```bash
python tests/test_comptes.py
python -m http.server 8766 --bind 127.0.0.1
```

Ouvre `http://127.0.0.1:8766/?comptes=emulateur`. Utilise deux profils de navigateur
isolés pour tester les invitations et les messages en parallèle. L'authentification,
les salons et les données de compte de cette URL utilisent les émulateurs locaux.

### Tester sans toucher à la vraie base

```bash
python tests/faux_firebase.py
```

Puis ouvrir `http://127.0.0.1:8765/?firebase=http://127.0.0.1:8765`. Ce faux serveur imite
Firebase en mémoire (tout est perdu à l'arrêt). Pour jouer à deux sur le même ordinateur,
ouvrir le second joueur dans une **fenêtre de navigation privée** : deux onglets normaux
partagent la même mémoire de « reprise de partie ».

---

## Comment ça marche (les règles)

1. On choisit le nombre de joueurs (2 à 4), leurs noms et le nombre total de cartes en jeu.
   Avec le paquet CST, le minimum est de 8 cartes à 2 joueurs, de 11 à 3 joueurs et de 14
   à 4 joueurs. Le maximum est de 19. Le repère affiche **Facile** en vert,
   **Intermédiaire** en ambre ou **Difficile** en rouge selon le total choisi.
2. Une carte est posée au centre pour démarrer la frise.
3. Chaque joueur reçoit **3 cartes**, dont l'année est cachée. Les cartes restantes vont
   dans la pioche. Plus le total choisi est élevé, plus la pioche est grande.
4. À son tour, un joueur choisit une carte et l'insère à un endroit de la frise.
   - **Bien placée** → la carte reste dans la frise et son année se révèle. Un clic
     sur une carte de la frise ouvre sa fiche (contexte historique, affirmation +
     preuve + source, et parfois un quiz). En ligne, la fiche s'ouvre toute seule
     sur tous les écrans.
   - **Mal placée** → **l'année reste cachée**. La carte revient dans la main du joueur.
5. Après chaque placement, réussi ou non, le joueur pioche une carte s'il en reste.
   Le premier joueur à vider sa main après cette étape gagne.

---

### Bilan et révisions après la partie

- L’écran de fin récapitule les cartes placées du premier coup, les erreurs, les mini-quiz
  manqués et les intervalles où des erreurs ont été commises. Il propose jusqu’à deux
  cartes à revoir. Sur un même écran, le bilan est commun. En ligne, il est personnel.
- La **Pioche de révision** propose jusqu’à cinq questions sur des dates ou des mini-quiz.
  Les questions ratées peuvent revenir dès la séance suivante. En cas de bonnes réponses
  consécutives, les rappels s’espacent à 1, 3, 7, 14 puis 30 jours. Le navigateur conserve
  les échéances par sujet sur cet appareil.

## État du contenu (à connaître avant de l'utiliser en formation)

Le jeu contient **19 cartes**, de **1750 à 2007**. Mais elles ne sont **pas toutes au même
niveau de finition** :

| | Cartes | Ce que voit le joueur |
|---|---|---|
| ✅ **Complètes** | **4** (1750, 1900, 1968, 1986) | Contexte + affirmation + preuve + source + quiz |
| ⚠️ **Squelettes** | **15** (toutes les autres) | Juste l'année et une phrase de description |

**Conséquence concrète :** le jeu *fonctionne* parfaitement avec les 19 cartes (le
placement chronologique marche), mais la **valeur pédagogique ne se déclenche que sur 4
cartes sur 19**. Sur les 15 autres, le panneau de droite s'ouvre presque vide.
Le code ne plante pas (il vérifie la présence de chaque champ avant de l'afficher), 
c'est un manque de **contenu**, pas un bug.

C'est le chantier n°1 si tu veux t'en servir sérieusement en médiation.

### Sources actuellement citées
- Chavot & Masseran, 2010 (3 cartes)
- Frank Oppenheimer (1 carte, Exploratorium)

---

## Comment ajouter ou compléter une carte

Tout le contenu est dans le tableau `CARDS_DATA`, au début de la balise `<script>`
(vers la **ligne 813**). Une carte complète a exactement cette forme :

```js
{
    id: 20,                               // un numéro unique, jamais réutilisé
    year: 2015,                           // l'année (sert au classement chronologique)
    description: "Titre court de l'événement",

    // ── Tout ce qui suit est optionnel, mais c'est là qu'est la pédagogie ──

    context: "Le récit historique : ce qui se passe à cette époque, pourquoi c'est un tournant.",

    claim: {
        statement: "L'idée à retenir, formulée comme une affirmation discutable.",
        evidence:  "Le fait concret qui appuie cette affirmation.",
        source:    "Auteur, année"        // la traçabilité : d'où vient l'info
    },

    quiz: {
        question: "Une question à choix unique pour ancrer le repère ?",
        options:  ["Mauvaise réponse", "La bonne réponse", "Autre mauvaise"],
        answer:   "La bonne réponse"      // doit être IDENTIQUE à l'option correcte
    }
}
```

**Deux pièges à éviter :**
- `answer` doit être **exactement** la même chaîne de caractères que dans `options`
  (sinon la bonne réponse est comptée comme fausse).
- Les `id` doivent rester **uniques** (ils servent à retrouver la carte dans la main du joueur).

---

## Historique

- **2025-11-07**, création du jeu (généré via Perplexity).
- **2026-07-14**, extrait en projet autonome. **Nettoyage de sécurité** : le fichier
  d'origine chargeait 3 ressources externes non désirées (2 scripts JavaScript tiers, 
  dont un hébergé sur le CDN de Discord, et une police depuis le CDN de Perplexity).
  Résidus d'injection de l'outil de génération. Tout a été supprimé : le jeu ne fait plus
  **aucun appel réseau**. La police bascule sur la police système, l'apparence est inchangée.
- **2026-07-23** : ajout des flèches de navigation au-dessus de la frise et du **niveau
  Expert**, où la date reste secrète après une erreur (commit `17700f8`).
- **2026-08-09** : resynchronisation de la copie du portfolio, restée bloquée sur la version
  du 14 juillet pendant 9 jours. Les deux ajouts ci-dessus n'étaient donc pas jouables en
  ligne. Voir la section suivante, la recopie reste manuelle.
- **2026-12-11** : sur ordinateur (plus de 1100 px de large), la frise et la main tiennent
  sur un seul écran dès 1280×720, sans défilement. La main passe sur une rangée de cartes
  compactes, et la pastille devient « Année ? ». Le mobile est inchangé.
  **Pas encore recopié dans le portfolio.**
- **2026-12-11** : **mode en ligne** (voir plus haut), via Firebase. Au passage, correction
  d'un bug des quiz : un choix contenant une apostrophe (« L'entrée est gratuite ») cassait
  le bouton, et le clic ne faisait rien. Chacun des 19 quiz avait au moins un bouton cassé.

---

## Où il est utilisé

Une copie est servie comme démo jouable dans le portfolio :
`dev/my-showcase-site/public/demos/cstimeline/index.html` (projet n°5, onglet *Projets*).

⚠️ **Les deux fichiers sont des copies indépendantes.** Si tu modifies le jeu ici, pense à
recopier `index.html` vers le portfolio, sinon la démo en ligne restera l'ancienne version.
