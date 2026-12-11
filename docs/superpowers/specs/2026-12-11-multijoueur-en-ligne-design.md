# Mode multijoueur en ligne, spécification

Date : 2026-12-11. Statut : design validé par Liam (option A), en attente de relecture de la spec.

## 1. But

Permettre à 2 à 4 joueurs de jouer la même partie, chacun sur son appareil (ordinateur,
téléphone, tablette), en se rejoignant par un code de 4 lettres. Usage visé : en salle
(Wi-Fi d'établissement ou 4G) **et** à distance.

**Critère de réussite :** une partie complète se joue entre deux appareils, chaque coup
apparaît chez les autres en 1 à 2 secondes, et une coupure réseau ne fait perdre ni sa place
ni sa main.

**Hors périmètre :** comptes joueurs, chat, mode « écran central + manettes », QR code,
classement entre parties, recopie dans le portfolio.

## 2. Décisions prises

| Sujet | Décision |
|---|---|
| Infrastructure | Firebase Realtime Database, offre gratuite Spark (100 connexions simultanées). Supabase écarté : 2 projets actifs déjà utilisés, mise en pause après 7 jours. |
| Accès à Firebase | **Option A** : API REST et flux `EventSource`, **aucun script tiers** chargé. |
| Écrans | Chaque appareil voit la frise complète et sa propre main. |
| Fiche pédagogique | S'ouvre sur tous les écrans. Seul le joueur qui a posé répond au quiz, sa réponse s'affiche chez les autres. |
| Hébergement | Site Netlify dédié, publié depuis ce dossier, après confirmation de Liam. |
| Mode local | **Inchangé**, toujours hors ligne. Aucun appel réseau tant qu'on ne choisit pas « Jouer en ligne ». |

## 3. Parcours joueur

1. **Accueil** : le formulaire actuel reste. Au-dessus, deux onglets : « Sur cet écran »
   (formulaire actuel) et « En ligne ».
2. **En ligne, créer** : nom + niveau (Classique / Expert) puis « Créer la partie ».
   Le jeu affiche le **code** en grand et un **lien direct** `…/?partie=ABCD` avec un bouton Copier.
3. **En ligne, rejoindre** : code + nom puis « Rejoindre ». Ouvrir le lien direct pré-remplit le code.
4. **Salle d'attente** (tout le monde) : code, liste des joueurs présents, niveau.
   Seul l'hôte voit « Lancer la partie », actif dès 2 joueurs. Max 4.
5. **Partie** : même écran de jeu que le mode local. En haut, un bandeau « C'est ton tour »
   ou « Tour de Marie ». Hors de son tour, la main est visible mais les cartes et les
   emplacements de la frise ne réagissent pas au clic.
6. **Après un coup** : le résultat (bien ou mal placé) s'affiche chez tous. Si bien placé, la fiche
   s'ouvre chez tous ; le quiz n'est cliquable que pour le joueur concerné ; quand il répond,
   les autres voient le choix et s'il était juste.
7. **Fin** : l'écran de victoire s'affiche chez tous. « Rejouer » ramène à l'accueil.

## 4. Code de partie

- 4 lettres parmi 23 : alphabet sans **O, I, L**, soit `A-H J K M N P-Z`. Environ 280 000 codes.
- Création **conditionnelle** : `PUT` avec l'en-tête `if-match: null_etag`. Si le code existe déjà,
  Firebase répond 412 et on tire un autre code (jusqu'à 5 essais).
- Saisie insensible à la casse, convertie en majuscules.

## 5. Données dans Firebase

Une partie = un nœud `parties/<CODE>`. On n'y stocke que des **numéros de cartes** ; le
texte pédagogique reste dans `CARDS_DATA`.

```json
{
  "statut": "attente",            // attente | en_cours | finie
  "niveau": "classic",            // classic | expert
  "hote": "p_x7k2…",              // id du joueur hôte
  "cree_le": 1765400000000,       // horodatage serveur {".sv":"timestamp"}
  "joueurs": {
    "p_x7k2…": { "nom": "Marie", "arrivee": 1765400000000, "vu": 1765400020000 }
  },
  "ordre":   ["p_x7k2…", "p_9fq1…"],  // fixé au lancement, ordre d'arrivée
  "tour":    0,                       // index dans "ordre"
  "frise":   [7],                     // ids de cartes, dans l'ordre posé
  "pioche":  [3, 12, 5],
  "mains":   { "p_x7k2…": [1, 4, 9, 15] },
  "coup":    { "n": 4, "joueur": "p_x7k2…", "carte": 9, "bien": true },
  "quiz":    { "n": 4, "choix": "…", "juste": true },
  "gagnant": null
}
```

- `coup.n` augmente à chaque coup. Chaque appareil mémorise le dernier `n` affiché : un `n`
  nouveau déclenche le message et la fiche. Un rechargement de page ne rejoue pas l'ancien coup.
- **Identité** : à la première visite, un id `p_` + 10 caractères aléatoires est créé et gardé
  dans `localStorage`, avec le code de la partie en cours. Au rechargement, on retrouve sa place.

## 6. Qui écrit quoi

| Moment | Qui | Écriture |
|---|---|---|
| Créer | hôte | `PUT parties/CODE` conditionnel, statut `attente`, lui seul dans `joueurs` |
| Rejoindre | arrivant | `PATCH parties/CODE/joueurs/<id>` (refusé côté client si statut ≠ attente ou 4 joueurs) |
| Lancer | hôte | `PATCH parties/CODE` : ordre, pioche mélangée, mains, frise de départ, statut `en_cours` |
| Jouer | joueur du tour seulement | `PATCH parties/CODE` : frise, pioche, sa main, tour, coup, et gagnant / statut si main vide |
| Quiz | joueur du coup | `PATCH parties/CODE/quiz` |
| Présence | chacun, toutes les 20 s | `PATCH parties/CODE/joueurs/<id>` avec `vu` = horodatage serveur |
| Passer un tour | hôte | `PATCH parties/CODE` : tour suivant |

Un seul joueur peut jouer à un instant donné, donc deux coups ne peuvent pas entrer en
conflit. Le calcul du coup réutilise la logique actuelle de `placeCard()`.

## 7. Lecture en direct

- `new EventSource(URL + "/parties/CODE.json")`. Les événements `put` et `patch` mettent à jour
  une copie locale de la partie, puis on redessine l'écran.
- `cancel` ou erreur : bandeau « Reconnexion… ». `EventSource` se reconnecte seul ; à la
  reconnexion, Firebase renvoie l'état complet (`put` sur `/`).

## 8. Cas limites

| Situation | Comportement |
|---|---|
| Code inconnu | « Aucune partie avec ce code. » |
| Partie déjà lancée, joueur inconnu | « Cette partie a déjà commencé. » |
| Partie pleine | « La partie est complète (4 joueurs). » |
| Joueur connu qui revient | il retrouve sa place, même partie lancée |
| Joueur absent | marqué « hors ligne » si `vu` a plus de 45 s ; l'hôte voit « Passer son tour » quand c'est le tour de l'absent |
| Réseau coupé | bandeau, reconnexion automatique, aucune action possible pendant la coupure |
| Écriture refusée | message « Le coup n'a pas pu être envoyé, réessaie », l'état local n'est pas modifié |

## 9. Règles de sécurité Firebase

```json
{
  "rules": {
    ".read": false,
    ".write": false,
    "parties": {
      "$code": {
        ".read": true,
        ".write": true,
        ".validate": "$code.matches(/^[A-HJKMNP-Z]{4}$/)"
      }
    }
  }
}
```

On ne peut ni lister toutes les parties ni écrire ailleurs. **Limite assumée :** sans comptes,
quiconque connaît un code peut modifier cette partie. Les années restent lisibles dans le code
de la page, comme aujourd'hui.

## 10. Configuration

Une seule constante en tête du script : `const FIREBASE_URL = "https://…firebasedatabase.app";`
Si elle est vide, l'onglet « En ligne » affiche « Mode en ligne non configuré » et le reste du
jeu marche normalement.

## 11. Tests

- **Faux serveur local** `tests/faux_firebase.py` (Python, bibliothèque standard seulement) qui
  imite l'API REST : GET, PUT conditionnel, PATCH, flux `EventSource`, horodatage serveur.
  Il permet de tester sans toucher au vrai projet.
- **Scénario automatisé** dans un navigateur piloté, deux onglets : créer, rejoindre, lancer,
  jouer un coup juste et un coup faux, quiz, recharger un onglet en pleine partie, aller jusqu'à
  la victoire.
- **Mode local** : une partie complète sur un écran, pour vérifier que rien n'a changé.
- **Test réel** par Liam : un ordinateur + un téléphone en 4G sur le site Netlify.
