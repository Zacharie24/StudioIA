import json, os, sys, requests, subprocess, random
from pathlib import Path

FFMPEG = "C:\\StudioIA\\tools\\ffmpeg\\ffmpeg.exe"

def log(msg):
    print(f"[SHORTS] {msg}")

def lire_json(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)

def ecrire_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def ollama(prompt, modele="mistral"):
    try:
        r = requests.post("http://localhost:11434/api/generate", json={
            "model": modele, "prompt": prompt, "stream": False,
            "options": {"temperature": 0.8, "repeat_penalty": 1.3}
        })
        return r.json()["response"].strip()
    except Exception as e:
        log(f"Ollama erreur : {e}")
        return ""

def generer_plan_shorts(sujet, nb_shorts, type_contenu, langue):
    langue_nom = "francais" if langue == "fr" else "anglais"
    prompt = f"""Tu es un createur de contenu YouTube Shorts.
Sujet central : "{sujet}"
Type : {type_contenu}
Langue : {langue_nom}
Genere exactement {nb_shorts} titres de Shorts DIFFERENTS et UNIQUES sur ce sujet.
Chaque Short doit avoir un angle different et captivant.
Reponds UNIQUEMENT en JSON valide :
{{"shorts": ["Titre 1", "Titre 2", "Titre 3"]}}"""
    
    try:
        r = requests.post("http://localhost:11434/api/generate", json={
            "model": "mistral", "prompt": prompt, "stream": False,
            "options": {"temperature": 0.9}
        })
        texte = r.json()["response"]
        debut = texte.find("{")
        fin   = texte.rfind("}") + 1
        return json.loads(texte[debut:fin])["shorts"]
    except:
        return [f"{sujet} - Short {i+1}" for i in range(nb_shorts)]

def generer_script_short(titre, sujet, type_contenu, langue, duree_secondes=60):
    langue_nom = "francais" if langue == "fr" else "anglais"
    mots_cible = int(duree_secondes * 2.2)  # ~130 mots/min

    if type_contenu == "priere":
        style = "une courte priere chretienne protestante, personnelle et sincere"
    elif type_contenu == "storytelling":
        style = "une histoire courte captivante avec debut, tension et resolution"
    else:
        style = "un contenu court et engageant"

    prompt = f"""Tu es un createur YouTube Shorts.
Titre du Short : "{titre}"
Sujet central : "{sujet}"
Style : {style}
Langue : {langue_nom}
Ecris exactement {mots_cible} mots.
Style oral, dynamique, adapte au format vertical court.
Pas de titres, pas de markdown, texte continu uniquement.
Commence directement sans introduction."""

    return ollama(prompt)

def generer_audio_short(texte, output_wav, langue, voix_choix="3"):
    venv_python = "C:\\tts-pentest\\venv\\Scripts\\python.exe"
    
    voix_map = {
        "1": {"moteur": "xtts", "voix": "xtts_clone_vwa_gra"},
        "2": {"moteur": "xtts", "voix": "xtts_clone_vwa_soft"},
        "3": {"moteur": "edge", "voix": "fr_FR_henri"},
        "4": {"moteur": "edge", "voix": "fr_FR_denise"},
        "8": {"moteur": "edge", "voix": "en_US_steffan"},
        "9": {"moteur": "edge", "voix": "en_GB_ryan"},
    }
    cfg = voix_map.get(voix_choix, voix_map["3"])

    script = f"""
import sys
sys.path.insert(0, r"C:\\tts-pentest")
from tts_total import initialiser_projet, generer_long_texte
import shutil, os

initialiser_projet("short_gen")
resultat = generer_long_texte(
    texte={repr(texte)},
    moteur="{cfg['moteur']}",
    voice_key="{cfg['voix']}",
    nom_fichier="short_audio"
)
if resultat and os.path.exists(resultat):
    shutil.copy(resultat, r"{output_wav}")
    print("OK:" + resultat)
else:
    print("ECHEC")
"""
    script_path = output_wav.replace(".wav", "_gen.py")
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(script)

    subprocess.run([venv_python, script_path], cwd="C:\\tts-pentest", capture_output=False)
    
    if os.path.exists(script_path):
        os.remove(script_path)

    return os.path.exists(output_wav)

def get_duree(path):
    result = subprocess.run([FFMPEG, "-i", path], capture_output=True, text=True)
    for line in result.stderr.split("\n"):
        if "Duration" in line:
            t = line.strip().split("Duration:")[1].split(",")[0].strip()
            h, m, s = t.split(":")
            return float(h)*3600 + float(m)*60 + float(s)
    return 60

def creer_video_short(audio_path, image_path, output_path, titre):
    duree = get_duree(audio_path)
    
    # Format vertical 9:16 pour Shorts
    W, H = 1080, 1920

    # Texte titre adapte
    titre_court = titre[:40] + "..." if len(titre) > 40 else titre

    vf = (
        f"scale={W}:{H}:force_original_aspect_ratio=increase,"
        f"crop={W}:{H},"
        f"format=yuv420p,"
        f"drawtext=text='{titre_court}':"
        f"fontfile='C\\:/Windows/Fonts/arialbd.ttf':"
        f"fontsize=55:fontcolor=white:"
        f"borderw=3:bordercolor=black:"
        f"x=(w-text_w)/2:y=h-180:"
        f"box=1:boxcolor=black@0.5:boxborderw=10"
    )

    cmd = [
        FFMPEG, "-y",
        "-loop", "1", "-i", image_path,
        "-i", audio_path,
        "-vf", vf,
        "-c:v", "libx264", "-preset", "fast", "-crf", "26",
        "-r", "25", "-t", str(duree),
        "-c:a", "aac", "-b:a", "128k",
        "-shortest", "-movflags", "+faststart",
        output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0

def choisir_image(assets_path, sujet, langue):
    bg_dir = Path(assets_path) / "backgrounds"
    images = list(bg_dir.glob("*.jpg")) + list(bg_dir.glob("*.png"))
    if images:
        return str(random.choice(images))
    return None

def generer_thumbnail_short(titre, output_path, style_couleur=(255,215,0)):
    try:
        from PIL import Image, ImageDraw, ImageFont
        W, H = 1080, 1920
        img  = Image.new("RGB", (W,H), (10,5,20))
        draw = ImageDraw.Draw(img)

        try:
            font_grand  = ImageFont.truetype("C:\\Windows\\Fonts\\arialbd.ttf", 90)
            font_petit  = ImageFont.truetype("C:\\Windows\\Fonts\\arial.ttf", 45)
        except:
            font_grand = font_petit = ImageFont.load_default()

        # Gradient
        for y in range(H):
            ratio = y/H
            r = int(10 + 40*ratio)
            g = int(5 + 20*ratio)
            b = int(20 + 60*ratio)
            draw.line([(0,y),(W,y)], fill=(r,g,b))

        # Titre
        mots = titre.split()
        lignes = []
        buf = ""
        for mot in mots:
            test = (buf+" "+mot).strip()
            bbox = draw.textbbox((0,0), test, font=font_grand)
            if bbox[2]-bbox[0] > W-100:
                if buf: lignes.append(buf)
                buf = mot
            else:
                buf = test
        if buf: lignes.append(buf)

        y_start = H//2 - len(lignes)*100//2
        for ligne in lignes:
            bbox = draw.textbbox((0,0), ligne, font=font_grand)
            tw = bbox[2]-bbox[0]
            x  = (W-tw)//2
            draw.text((x+3,y_start+3), ligne, font=font_grand, fill=(0,0,0,200))
            draw.text((x,y_start), ligne, font=font_grand, fill=style_couleur)
            y_start += 110

        # Hashtag
        draw.text((W//2-100, H-120), "#Shorts", font=font_petit, fill=(200,200,200))

        img.save(output_path, "PNG", quality=95)
        return True
    except Exception as e:
        log(f"Thumbnail erreur : {e}")
        return False

def main():
    config = lire_json("C:\\StudioIA\\config.json")

    print("\n  ================================")
    print("  GENERATEUR YOUTUBE SHORTS")
    print("  ================================")

    sujet = input("\n  Sujet central des Shorts : ").strip()
    if not sujet: return

    print("\n  Type de contenu :")
    print("  [1] Priere chretienne (FR)")
    print("  [2] Storytelling (FR)")
    print("  [3] Storytelling (EN)")
    print("  [4] General (FR)")
    type_choix = input("  Choix [1] : ").strip() or "1"

    langue = "fr"
    type_contenu = "priere"
    if type_choix == "2": langue, type_contenu = "fr", "storytelling"
    elif type_choix == "3": langue, type_contenu = "en", "storytelling"
    elif type_choix == "4": langue, type_contenu = "fr", "general"

    print("\n  Duree de chaque Short :")
    print("  [1] 30 secondes")
    print("  [2] 60 secondes (1 minute)")
    print("  [3] 90 secondes")
    duree_choix = input("  Choix [2] : ").strip() or "2"
    duree_sec = {"1": 30, "2": 60, "3": 90}.get(duree_choix, 60)

    nb = input("\n  Nombre de Shorts a generer [5] : ").strip() or "5"
    nb_shorts = int(nb) if nb.isdigit() else 5

    print("\n  Voix TTS :")
    print("  [3] Edge Henri (FR)  [4] Edge Denise (FR)")
    print("  [8] Edge Steffan (EN) [9] Edge Ryan (EN)")
    voix_choix = input("  Choix [3] : ").strip() or "3"

    # Dossier projet Shorts
    import re, time
    nom_safe = re.sub(r'[^a-z0-9_]', '_', sujet.lower())[:25]
    shorts_id   = f"shorts_{nom_safe}_{int(time.time())}"
    shorts_path = Path(config["projects_path"]) / shorts_id
    shorts_path.mkdir(parents=True, exist_ok=True)
    (shorts_path / "scripts").mkdir(exist_ok=True)
    (shorts_path / "audio").mkdir(exist_ok=True)
    (shorts_path / "export").mkdir(exist_ok=True)
    (shorts_path / "thumbnails").mkdir(exist_ok=True)

    log(f"Projet Shorts : {shorts_id}")
    log(f"Nombre : {nb_shorts} Shorts de {duree_sec}s")

    # Generer plan
    log("Generation des titres...")
    titres = generer_plan_shorts(sujet, nb_shorts, type_contenu, langue)
    log(f"{len(titres)} titres generes")

    # Sauvegarder plan
    plan = {
        "id": shorts_id, "sujet": sujet,
        "langue": langue, "type_contenu": type_contenu,
        "duree_sec": duree_sec, "nb_shorts": nb_shorts,
        "titres": titres, "statut": "en_cours"
    }
    ecrire_json(str(shorts_path / "plan.json"), plan)

    succes = 0
    for i, titre in enumerate(titres, 1):
        log(f"\nShort {i}/{nb_shorts} : {titre}")

        # Chemins
        nom_safe_titre = re.sub(r'[^a-z0-9_]', '_', titre.lower())[:30]
        script_path_f  = str(shorts_path / "scripts" / f"short_{i:02d}.txt")
        audio_path     = str(shorts_path / "audio"   / f"short_{i:02d}.wav")
        video_path     = str(shorts_path / "export"  / f"short_{i:02d}_{nom_safe_titre}.mp4")
        thumb_path     = str(shorts_path / "thumbnails" / f"short_{i:02d}.png")

        # 1. Script
        log("  Generation script...")
        script = generer_script_short(titre, sujet, type_contenu, langue, duree_sec)
        with open(script_path_f, "w", encoding="utf-8") as f:
            f.write(script)
        log(f"  Script : {len(script.split())} mots")

        # 2. Audio
        log("  Generation audio...")
        ok_audio = generer_audio_short(script, audio_path, langue, voix_choix)
        if not ok_audio:
            log(f"  ECHEC audio — on saute")
            continue

        # 3. Image
        image = choisir_image(config["assets_path"], sujet, langue)
        if not image:
            log("  Aucune image disponible")
            continue

        # 4. Video
        log("  Creation video Short...")
        ok_video = creer_video_short(audio_path, image, video_path, titre)
        if not ok_video:
            log("  ECHEC video")
            continue

        # 5. Thumbnail
        generer_thumbnail_short(titre, thumb_path)

        log(f"  Short {i} OK : {os.path.basename(video_path)}")
        succes += 1

    # Rapport final
    print(f"\n  ================================")
    print(f"  SHORTS TERMINES !")
    print(f"  {succes}/{nb_shorts} Shorts generes")
    print(f"  Dossier : {shorts_path / 'export'}")
    print(f"  ================================")

    # Ouvrir dossier
    ouvrir = input("\n  Ouvrir le dossier export ? (o/n) : ").strip()
    if ouvrir == "o":
        subprocess.Popen(["explorer.exe", str(shorts_path / "export")])

if __name__ == "__main__":
    main()