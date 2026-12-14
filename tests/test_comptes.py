"""Vérifie les règles de compte sur les émulateurs Firebase, sans service distant."""

import json
import unittest
import urllib.error
import urllib.parse
import urllib.request
import uuid


AUTH = "http://127.0.0.1:9099/identitytoolkit.googleapis.com/v1/accounts:signUp?key=demo"
BASE = "http://127.0.0.1:9000"
NAMESPACE = "demo-cstimeline-default-rtdb"


def requete(url, methode="GET", donnees=None):
    corps = json.dumps(donnees).encode() if donnees is not None else None
    demande = urllib.request.Request(
        url, data=corps, method=methode, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(demande, timeout=10) as resultat:
            return resultat.status, json.load(resultat)
    except urllib.error.HTTPError as erreur:
        return erreur.code, json.load(erreur)


def compte():
    pseudo = "test_" + uuid.uuid4().hex[:12]
    statut, credentials = requete(
        AUTH,
        "POST",
        {"email": f"{pseudo}@example.test", "password": "mdp-pour-les-tests", "returnSecureToken": True},
    )
    if statut != 200:
        raise RuntimeError(f"Inscription dans l'émulateur impossible (HTTP {statut})")
    return pseudo, credentials["localId"], credentials["idToken"]


def base(chemin, jeton=None, methode="GET", donnees=None, **filtre):
    params = {"ns": NAMESPACE, **filtre}
    if jeton:
        params["auth"] = jeton
    url = f"{BASE}/{urllib.parse.quote(chemin)}.json?{urllib.parse.urlencode(params)}"
    return requete(url, methode, donnees)


class ReglesComptes(unittest.TestCase):
    def test_comptes_contacts_messages_et_succes(self):
        pseudo_a, a, jeton_a = compte()
        pseudo_b, b, jeton_b = compte()
        pseudo_c, c, jeton_c = compte()

        def statut(attendu, *args, **kwargs):
            code, corps = base(*args, **kwargs)
            self.assertEqual(code, attendu, corps)
            return corps

        # Le jeu historique reste accessible par code, y compris sans compte.
        statut(200, "parties/TSTX")
        statut(401, "parties/0000")
        statut(401, "parties")
        for pseudo, uid, jeton in [(pseudo_a, a, jeton_a), (pseudo_b, b, jeton_b), (pseudo_c, c, jeton_c)]:
            statut(401, f"profils/{uid}", jeton, "PUT", pseudo)
            statut(200, "", jeton, "PATCH", {f"pseudos/{pseudo}": uid, f"profils/{uid}": pseudo})
        statut(401, f"pseudos/{pseudo_a}")
        statut(401, "pseudos", jeton_a)
        statut(401, "profils", jeton_a)
        self.assertEqual(statut(200, f"pseudos/{pseudo_a}", jeton_b), a)
        self.assertEqual(statut(200, f"profils/{a}", jeton_b), pseudo_a)
        statut(401, f"profils/{a}", jeton_b, "PUT", pseudo_b)
        statut(401, "", jeton_c, "PATCH", {f"pseudos/{pseudo_a}": c, f"profils/{c}": pseudo_a})

        paire_ab, paire_ba = f"contacts/{a}/{b}", f"contacts/{b}/{a}"
        statut(401, paire_ab, jeton_a, "PUT", "envoyee")
        statut(401, "", jeton_a, "PATCH", {paire_ab: "amis", paire_ba: "amis"})
        statut(200, "", jeton_a, "PATCH", {paire_ab: "envoyee", paire_ba: "recue"})
        self.assertEqual(statut(200, f"contacts/{b}", jeton_b), {a: "recue"})
        statut(401, f"contacts/{a}", jeton_b)
        statut(401, "", jeton_a, "PATCH", {paire_ab: "amis", paire_ba: "amis"})
        statut(401, "", jeton_c, "PATCH", {paire_ab: "amis", paire_ba: "amis"})
        statut(401, paire_ba, jeton_b, "DELETE")

        conversation = f"messages/{a}/{b}"
        message = f"{conversation}/{uuid.uuid4()}"
        contenu = {"texte": "Salut !", "date": {".sv": "timestamp"}}
        filtre = {"orderBy": '"date"', "limitToLast": 50}
        statut(401, message, jeton_a, "PUT", contenu)
        statut(200, "", jeton_b, "PATCH", {paire_ab: "amis", paire_ba: "amis"})
        statut(401, message, jeton_b, "PUT", contenu)
        statut(401, message, jeton_a, "PUT", {**contenu, "date": 123})
        statut(401, message, jeton_a, "PUT", {**contenu, "texte": "a" * 1001})
        statut(200, message, jeton_a, "PUT", contenu)
        statut(401, message, jeton_a, "PUT", contenu)
        statut(401, conversation, jeton_b)
        statut(401, conversation, jeton_c, **filtre)
        statut(401, conversation, **filtre)
        self.assertEqual(list(statut(200, conversation, jeton_b, **filtre).values())[0]["texte"], "Salut !")
        statut(200, "", jeton_b, "PATCH", {paire_ab: None, paire_ba: None})
        statut(401, conversation, jeton_b, **filtre)

        statut(200, f"progres/{a}", jeton_a, "PATCH", {"cartes/cst_1": True, "victoire": True})
        victoire_locale = "cst_local_12345678-1234-1234-1234-123456789abc"
        victoire_en_ligne = "onu-droits_ligne_ABCD-1797206400000"
        progression = {
            "intervalles/cst_1": True,
            f"victoires/{victoire_locale}": True,
            f"victoires/{victoire_en_ligne}": True,
        }
        statut(200, f"progres/{a}", jeton_a, "PATCH", progression)
        statut(200, f"progres/{a}", jeton_a, "PATCH", progression)
        donnees = statut(200, f"progres/{a}", jeton_a)
        self.assertIs(donnees["victoire"], True)
        self.assertEqual(donnees["victoires"], {victoire_locale: True, victoire_en_ligne: True})
        statut(401, f"progres/{a}/intervalles/cst_1", jeton_a, "PUT", False)
        statut(401, f"progres/{a}/intervalles/cst_zero", jeton_a, "PUT", True)
        statut(401, f"progres/{a}/victoires/cst_ligne_invalide", jeton_a, "PUT", True)
        statut(401, f"progres/{a}/victoires/{victoire_locale}", jeton_b, "PUT", True)
        statut(401, f"progres/{a}", jeton_b)
        statut(401, f"progres/{a}/quiz/cst_1", jeton_b, "PUT", True)
        statut(401, f"succes/{a}/victoire", jeton_b, "PUT", True)
        statut(401, f"succes/{a}/inventé", jeton_a, "PUT", True)
        statut(200, f"succes/{a}/victoire", jeton_a, "PUT", True)
        statut(200, f"succes/{a}/reperes-onu-droits", jeton_a, "PUT", True)
        self.assertEqual(statut(200, f"succes/{a}", jeton_b), {"victoire": True, "reperes-onu-droits": True})
        statut(401, f"succes/{a}")


if __name__ == "__main__":
    unittest.main()
