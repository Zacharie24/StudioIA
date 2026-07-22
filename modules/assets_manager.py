import os, requests, zipfile, shutil, sys
from pathlib import Path

# Fix pour imports relatifs quand exécuté directement
try:
    from .api_keys import PEXELS_KEY, UNSPLASH_KEY
except ImportError:
    parent_dir = Path(__file__).parent
    sys.path.insert(0, str(parent_dir))
    from api_keys import PEXELS_KEY, UNSPLASH_KEY

def log(msg):
    print(f"[ASSETS] {msg}")

FONTS_DIR  = "C:\\StudioIA\\assets\\fonts"
MUSIC_DIR  = "C:\\StudioIA\\assets\\music"
BG_DIR     = "C:\\StudioIA\\assets\\backgrounds"

# Polices gratuites Google Fonts
POLICES = {
    "Cinzel":           "https://fonts.google.com/download?family=Cinzel",
    "Cormorant":        "https://fonts.google.com/download?family=Cormorant+Garamond",
    "Playfair":         "https://fonts.google.com/download?family=Playfair+Display",
    "Montserrat":       "https://fonts.google.com/download?family=Montserrat",
    "Lora":             "https://fonts.google.com/download?family=Lora",
    "Oswald":           "https://fonts.google.com/download?family=Oswald",
    "Raleway":          "https://fonts.google.com/download?family=Raleway",
}

# Musiques de fond gratuites (Free Music Archive / ccMixter)
MUSIQUES = {
    "ambient_prayer_1": "https://files.freemusicarchive.org/storage-freemusicarchive-org/music/no_curator/Kai_Engel/Satin/Kai_Engel_-_01_-_Satin.mp3",
    "ambient_calm_2":   "https://files.freemusicarchive.org/storage-freemusicarchive-org/music/ccCommunity/Kai_Engel/Chapter_Two_-_White/Kai_Engel_-_01_-_Hope.mp3",
}

# Mots-cles images supplementaires
IMAGES_SUPP = {
    "divine_light":     "divine light rays heaven",
    "peaceful_nature":  "peaceful nature morning",
    "open_bible":       "open bible light",
    "church_worship":   "church worship praise",
    "sunset_prayer":    "sunset prayer silhouette",
}

# API keys imported from api_keys.py (lines 5-10)

def telecharger_polices():
    os.makedirs(FONTS_DIR, exist_ok=True)
    log("Telechargement polices Google Fonts...")
    for nom, url in POLICES.items():
        zip_path = os.path.join(FONTS_DIR, f"{nom}.zip")
        dest_dir = os.path.join(FONTS_DIR, nom)
        if os.path.exists(dest_dir):
            log(f"  {nom} deja installe")
            continue
        try:
            log(f"  Telechargement {nom}...")
            r = requests.get(url, timeout=30)
            with open(zip_path, "wb") as f:
                f.write(r.content)
            with zipfile.ZipFile(zip_path, 'r') as z:
                z.extractall(dest_dir)
            os.remove(zip_path)
            log(f"  OK : {nom}")
        except Exception as e:
            log(f"  ECHEC {nom} : {e}")

def telecharger_musiques():
    os.makedirs(MUSIC_DIR, exist_ok=True)
    log("Telechargement musiques de fond...")
    for nom, url in MUSIQUES.items():
        dest = os.path.join(MUSIC_DIR, f"{nom}.mp3")
        if os.path.exists(dest):
            log(f"  {nom} deja present")
            continue
        try:
            log(f"  Telechargement {nom}...")
            r = requests.get(url, timeout=60, stream=True)
            with open(dest, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
            taille = os.path.getsize(dest) / 1024
            log(f"  OK : {nom} ({taille:.0f} KB)")
        except Exception as e:
            log(f"  ECHEC {nom} : {e}")

def telecharger_images_supp():
    os.makedirs(BG_DIR, exist_ok=True)
    log("Telechargement images supplementaires...")
    for nom, mot_cle in IMAGES_SUPP.items():
        dest = os.path.join(BG_DIR, f"global_{nom}.jpg")
        if os.path.exists(dest):
            log(f"  {nom} deja present")
            continue
        try:
            # Essai Pexels
            headers = {"Authorization": PEXELS_KEY}
            url = f"https://api.pexels.com/v1/search?query={mot_cle}&per_page=1&orientation=landscape"
            r = requests.get(url, headers=headers, timeout=15)
            data = r.json()
            if data.get("photos"):
                img_url = data["photos"][0]["src"]["large2x"]
                img_r = requests.get(img_url, timeout=30)
                with open(dest, "wb") as f:
                    f.write(img_r.content)
                log(f"  OK : {nom}")
            else:
                log(f"  ECHEC : {nom}")
        except Exception as e:
            log(f"  ECHEC {nom} : {e}")

def menu():
    print("\n  ================================")
    print("  GESTIONNAIRE D ASSETS")
    print("  ================================")
    print("  [1] Telecharger polices Google Fonts")
    print("  [2] Telecharger musiques de fond")
    print("  [3] Telecharger images supplementaires")
    print("  [4] Tout telecharger")
    print("  [5] Voir ce qui est installe")
    print("  [0] Quitter")

    choix = input("\n  Votre choix : ").strip()

    if choix == "1":
        telecharger_polices()
    elif choix == "2":
        telecharger_musiques()
    elif choix == "3":
        telecharger_images_supp()
    elif choix == "4":
        telecharger_polices()
        telecharger_musiques()
        telecharger_images_supp()
    elif choix == "5":
        print(f"\n  Polices   : {len(os.listdir(FONTS_DIR))} dossiers")
        print(f"  Musiques  : {len([f for f in os.listdir(MUSIC_DIR) if f.endswith('.mp3')])} fichiers")
        print(f"  Images    : {len([f for f in os.listdir(BG_DIR) if f.endswith('.jpg')])} fichiers")

if __name__ == "__main__":
    menu()