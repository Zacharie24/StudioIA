import sys
import threading

def choisir_avec_timeout(options_dict, defaut, timeout=10, message="Votre choix"):
    """
    Affiche un menu et attend le choix.
    Si pas de reponse apres timeout secondes, retourne defaut.
    """
    resultat = [defaut]
    choix_fait = [False]

    def lire_input():
        try:
            choix = input(f"\n  {message} [{defaut}] (auto dans {timeout}s) : ").strip()
            if choix in options_dict:
                resultat[0] = choix
            elif choix == "":
                resultat[0] = defaut
            choix_fait[0] = True
        except:
            choix_fait[0] = True

    thread = threading.Thread(target=lire_input, daemon=True)
    thread.start()
    thread.join(timeout=timeout)

    if not choix_fait[0]:
        print(f"\n  Timeout — choix automatique : {defaut}")

    return resultat[0]