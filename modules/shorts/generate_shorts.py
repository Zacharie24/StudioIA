import json, os, sys, requests, subprocess, random, shutil
from pathlib import Path

# Import voix_config - support pour module et mode direct
try:
    from ..tts.voix_config import VOIX_MAP_SHORTS
except (ImportError, ValueError):
    # En mode direct (python generate_shorts.py)
    parent = Path(__file__).parent.parent
    sys.path.insert(0, str(parent))
    from tts.voix_config import VOIX_MAP_SHORTS

FFMPEG = "C:\\StudioIA\\tools\\ffmpeg\\ffmpeg.exe"
MUSIC_DIR = "C:\\StudioIA\\assets\\music"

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
    mots_cible = int(duree_secondes * 2.2)  # ~130 mots/min

    if type_contenu == "priere":
        style = "une courte priere chretienne protestante, personnelle et sincere"
    elif type_contenu == "storytelling":
        style = "une histoire courte captivante avec debut, tension et resolution"
    else:
        style = "un contenu court et engageant"

    # CONSIGNE LINGUISTIQUE STRICTE POUR FORCER LE FRANCAIS
    if langue == "fr":
        consigne_langue = """CRITICAL LANGUAGE RULE - LECTURE OBLIGATOIRE:
- TU DOIS ECRIRE EXCLUSIVEMENT EN FRANCAIS
- JAMAIS de mots ou phrases en anglais
- Si tu utilises un mot anglais par erreur, CORRIGE-LE IMMEDIATEMENT
- Tout le texte doit etre en francais, point final."""
    else:
        consigne_langue = """CRITICAL LANGUAGE RULE - MANDATORY READING:
- YOU MUST WRITE EXCLUSIVELY IN ENGLISH
- NO French words or phrases whatsoever
- Correct any French errors immediately
- All text must be in English, period."""

    prompt = f"""{consigne_langue}

Tu es un createur YouTube Shorts.
Titre du Short : "{titre}"
Sujet central : "{sujet}"
Style : {style}
Langue : {"francais" if langue == "fr" else "anglais"}
Ecris exactement {mots_cible} mots.
Style oral, dynamique, adapte au format vertical court.
Pas de titres, pas de markdown, texte continu uniquement.
Commence directement sans introduction."""

    return ollama(prompt)

def generer_audio_short(texte, output_wav, langue, voix_choix="3"):
    venv_python = "C:\\tts-pentest\\venv\\Scripts\\python.exe"

    cfg = VOIX_MAP_SHORTS.get(voix_choix, VOIX_MAP_SHORTS["3"])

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

def generer_srt_for_short(audio_path, texte, output_srt):
    """Génère un fichier SRT simple avec le texte synchronisé à l'audio"""
    duree = get_duree(audio_path)

    # Calculer le temps par mot (en supposant ~130 mots/min)
    mots = texte.split()
    nb_mots = len(mots)
    temps_par_mot = duree / nb_mots if nb_mots > 0 else 1

    srt_lines = []
    srt_lines.append("1")

    debut = 0.0
    fin = temps_par_mot
    srt_lines.append(f"{int(debut//3600):02d}:{int((debut%3600)//60):02d}:{int(debut%60):02d},{int((debut%1)*1000):03d} --> {int(fin//3600):02d}:{int((fin%3600)//60):02d}:{int(fin%60):02d},{int((fin%1)*1000):03d}")

    # Premier mot en début d'audio
    mot = mots[0] if mots else "..."
    srt_lines.append(mot)
    srt_lines.append("")

    # Créer des blocs de mots par intervalles
    intervalle = int(len(mots) * 0.1)  # 10% des mots par bloc
    if intervalle < 1:
        intervalle = 1

    for i in range(1, len(mots), intervalle):
        fin_bloc = min(i + intervalle, len(mots))
        bloc = " ".join(mots[i:fin_bloc])

        debut_bloc = i * temps_par_mot
        fin_bloc_time = fin_bloc * temps_par_mot

        srt_lines.append(f"{len(srt_lines)//2 + 1}")
        srt_lines.append(f"{int(debut_bloc//3600):02d}:{int((debut_bloc%3600)//60):02d}:{int(debut_bloc%60):02d},{int((debut_bloc%1)*1000):03d} --> {int(fin_bloc_time//3600):02d}:{int((fin_bloc_time%3600)//60):02d}:{int(fin_bloc_time%60):02d},{int((fin_bloc_time%1)*1000):03d}")
        srt_lines.append(bloc)
        srt_lines.append("")

    with open(output_srt, "w", encoding="utf-8") as f:
        f.write("\n".join(srt_lines).strip() + "\n")

    return os.path.exists(output_srt)

def get_duree(path):
    result = subprocess.run([FFMPEG, "-i", path], capture_output=True, text=True)
    for line in result.stderr.split("\n"):
        if "Duration" in line:
            t = line.strip().split("Duration:")[1].split(",")[0].strip()
            h, m, s = t.split(":")
            return float(h)*3600 + float(m)*60 + float(s)
    return 60

# Effets pour les Shorts (Ken Burns en vertical)
EFFETS_KENBURNS_SHORTS = [
    "zoom_in_centre", "zoom_out_centre",
    "pan_haut_bas", "pan_bas_haut",
]

def get_kenburns_vf_shorts(effet, w, h, duree):
    fps = 25
    frames = int(duree * fps)
    if effet == "zoom_in_centre":
        zp = f"z='min(1+on/{frames}*0.3,1.3)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={fps}"
    elif effet == "zoom_out_centre":
        zp = f"z='if(lte(on,1),1.3,max(1.0,1.3-on/{frames}*0.3))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={fps}"
    elif effet == "pan_haut_bas":
        zp = f"z=1.2:y='on/{frames}*(ih-(ih/zoom))':x='iw/2-(iw/zoom/2)':d={frames}:s={w}x{h}:fps={fps}"
    elif effet == "pan_bas_haut":
        zp = f"z=1.2:y='(ih-(ih/zoom))-on/{frames}*(ih-(ih/zoom))':x='iw/2-(iw/zoom/2)':d={frames}:s={w}x{h}:fps={fps}"
    else:
        zp = f"z=1.2:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={fps}"
    return f"scale=8000:-1,zoompan={zp}"

def choisir_musique(music_path):
    music_dir = Path(music_path)
    if not music_dir.exists(): return None
    fichiers = list(music_dir.glob("*.mp3")) + list(music_dir.glob("*.wav"))
    return str(fichiers[0]) if fichiers else None

def ajouter_musique(video_path, music_path, output_path, music_volume=0.15):
    cmd = [
        FFMPEG, "-y", "-i", video_path,
        "-stream_loop", "-1", "-i", music_path,
        "-filter_complex",
        f"[1:a]volume={music_volume}[music];[0:a][music]amix=inputs=2:duration=first:dropout_transition=3[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0

def lire_video_config(project_path=None):
    # Pour les shorts, on utilise la config globale
    cfg_path = "C:\\StudioIA\\config_video.json"
    if os.path.exists(cfg_path):
        with open(cfg_path, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    return {"qualite": "1", "audio_fmt": "1", "zoompan": "0"}

def get_parametres_qualite(qualite_choix, zoompan_choix):
    qualites = {
        "1": {"crf": "28", "preset": "veryfast"},
        "2": {"crf": "23", "preset": "fast"},
        "3": {"crf": "18", "preset": "slow"}
    }
    zoompan_map = {"0": False, "1": True, "2": True}
    q = qualites.get(qualite_choix, qualites["1"])
    z = zoompan_map.get(zoompan_choix, False)
    return q["crf"], q["preset"], z

def creer_video_short(audio_path, image_path, output_path, titre, config, use_zoompan=False, langue="fr"):
    duree = get_duree(audio_path)

    # Format vertical 9:16 pour Shorts
    W, H = 1080, 1920

    qualite_cfg = lire_video_config()
    crf, preset, use_zoompan = get_parametres_qualite(
        qualite_cfg.get("qualite", "1"),
        qualite_cfg.get("zoompan", "0")
    )

    # Texte titre adapte
    titre_court = titre[:40] + "..." if len(titre) > 40 else titre

    # Effet Ken Burns optionnel
    if use_zoompan:
        kb_effet = random.choice(EFFETS_KENBURNS_SHORTS)
        kb_vf = get_kenburns_vf_shorts(kb_effet, W, H, duree)
        vf = f"{kb_vf},scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,format=yuv420p"
    else:
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},format=yuv420p"

    # Recherche du fichier SRT associe
    srt_path = audio_path.replace(".wav", ".srt")
    srt_used = None
    if os.path.exists(srt_path):
        srt_used = srt_path
    else:
        # Chercher dans le dossier audio
        audio_dir = os.path.dirname(audio_path)
        srt_files = list(Path(audio_dir).glob("short_*.srt"))
        if srt_files:
            srt_used = str(srt_files[0])

    # Ajouter les sous-titres SRT si disponibles
    if srt_used:
        srt_escaped = srt_used.replace("\\", "/").replace("C:", "C\\:")
        # Style sous-titres pour Shorts (colori, centré, bordure)
        vf += f",subtitles='{srt_escaped}':force_style='FontName=Arial,FontSize=24,PrimaryColour=&H00FFFFFF&,OutlineColour=&H00000000&,Outline=2,Shadow=1,Alignment=2,MarginV=80,BorderStyle=1'"
        log(f"  SRT ajoute: {os.path.basename(srt_used)}")

    # Constructeur de commande FFmpeg
    cmd = [
        FFMPEG, "-y",
        "-loop", "1", "-i", image_path,
        "-i", audio_path,
        "-vf", vf,
        "-c:v", "libx264", "-preset", preset, "-crf", crf,
        "-r", "25", "-t", str(duree),
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        output_path
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    # Ajouter musique de fond apres la video de base
    music_file = choisir_musique(config.get("music_path", ""))
    if music_file and result.returncode == 0:
        video_intermediaire = output_path.replace(".mp4", "_temp.mp4")
        shutil.copy(output_path, video_intermediaire)
        ok_m = ajouter_musique(video_intermediaire, music_file, output_path, config.get("music_volume", 0.15))
        if ok_m:
            os.remove(video_intermediaire)
        else:
            # Si echec musique, garder la video sans musique
            log(f"  Note: musique non ajoutee (video conservee)")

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

        # 2b. Generation SRT
        srt_path = audio_path.replace(".wav", ".srt")
        generer_srt_for_short(audio_path, script, srt_path)
        log(f"  SRT genere")

        # 3. Image
        image = choisir_image(config["assets_path"], sujet, langue)
        if not image:
            log("  Aucune image disponible")
            continue

        # 4. Video (avec musique, parametres de qualite et sous-titres)
        log("  Creation video Short...")
        ok_video = creer_video_short(audio_path, image, video_path, titre, config, langue=langue)
        if not ok_video:
            log("  ECHEC video")
            continue

        # 5. Thumbnail
        generer_thumbnail_short(titre, thumb_path)

        log(f"  Short {i} OK : {os.path.basename(video_path)}")
        succes += 1

        # Générer projet Shotcut pour chaque short
        log("  Generation projet Shotcut...")
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "gen_shotcut",
                "C:\\StudioIA\\modules\\video\\gen_shotcut.py"
            )
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            # Créer un projet Shotcut pour ce short
            short_export_dir = str(shorts_path / "export")
            mod.generer_mlt_for_short(str(shorts_path), i, titre, audio_path, image, video_path, config)
        except Exception as e:
            log(f"  Shotcut non genere: {e}")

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