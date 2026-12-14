# Vérification de la fiche pédagogique CSTimeline

## Comparaison visuelle

- [Maquette choisie](<C:/Users/liamb/Downloads/ChatGPT Image Dec 11, 2026, 04_08_23 AM.png>)
- [Comparaison du plateau complet](<C:/Users/liamb/AppData/Local/Temp/cstimeline-fiche-2f520541/comparaison.png>) et [comparaison centrée sur la fiche](<C:/Users/liamb/AppData/Local/Temp/cstimeline-fiche-2f520541/comparaison-fiche.png>)
- [Rendu sur ordinateur](<C:/Users/liamb/AppData/Local/Temp/cstimeline-fiche-2f520541/desktop.png>), [sur portable](<C:/Users/liamb/AppData/Local/Temp/cstimeline-fiche-2f520541/laptop.png>) et [sur mobile](<C:/Users/liamb/AppData/Local/Temp/cstimeline-fiche-2f520541/mobile.png>)

La maquette et la capture principale mesurent 1487 × 1058 px. Le rendu utilise un viewport CSS de 1487 × 1058 à densité 1. Les deux vues montrent la fiche de 1900 ouverte avec les mêmes cartes sur le plateau et une grille de quiz sans réponse sélectionnée. La planche côte à côte met les deux images à la même échelle.

- La hiérarchie suit la maquette. L’année et le titre sont visibles en tête. L’encadré « À retenir » se distingue du contexte, de la preuve et du quiz.
- Le titre, les paragraphes et les choix du quiz sont agrandis. Les textes intégraux du jeu occupent des lignes supplémentaires dans le contexte et la preuve.
- La palette gris zinc, les surfaces blanches et les pictogrammes d’origine correspondent au style de la maquette. Les contours distinguent la carte ouverte et les réponses du quiz.
- La première comparaison a montré une rangée de quatre cartes qui ne remplissait pas sa largeur et un encadré « À retenir » trop compact. La capture finale confirme que la rangée remplit la largeur et que l’encadré montre deux lignes de texte à 1487 px.
- La fiche dispose d’un bouton de fermeture ajouté pour faciliter le retour au plateau. À 1280 × 720, la fiche défile dans sa colonne. À 390 px, elle occupe une colonne et le clic sur une carte amène la fiche à l’écran.

## Vérifications fonctionnelles

- Chrome en session locale isolée, sans erreur JavaScript pendant les scénarios vérifiés.
- À 1487, 390 et 320 px, ouverture et fermeture de la fiche, repère de la carte ouverte, retour du focus, lecture des champs facultatifs, réponses au quiz, placement d’une carte et nouvelle partie.
- Partie à deux clients sur le serveur Firebase de test local. Une pose correcte ouvre la fiche chez les deux joueurs. Le second voit l’état d’attente, puis la réponse au quiz se synchronise sur les deux écrans.

final result: passed
