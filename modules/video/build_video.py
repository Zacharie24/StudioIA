import json, os, sys, subprocess, shutil, random
from pathlib import Path

FFMPEG = "C:\\StudioIA\\tools\\ffmpeg\\ffmpeg.exe"

def log(msg):
    print(f"[VIDEO] {msg}")

def lire_json(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)

def ecrire_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

STYLES_SOUS_TITRES = {
    "1": {"nom": "Or classique",   "couleur": "&H00FFD700&", "contour": "&H00000000&", "taille": 18},
    "2": {"nom": "Blanc pur",      "couleur": "&H00FFFFFF&", "contour": "&H00000000&", "taille": 18},
    "3": {"nom": "Cyan lumineux",  "couleur": "&H00FFFF00&", "contour": "&H00800000&", "taille": 18},
    "4": {"nom": "Rose spirituel", "couleur": "&H00FF69B4&", "contour": "&H00000000&", "taille": 18},
    "5": {"nom": "Vert emeraude",  "couleur": "&H0050C878&", "contour": "&H00000000&", "taille": 18},
    "6": {"nom": "Jaune dore",     "couleur": "&H0000FFFF&", "contour": "&H00000000&", "taille": 18},
    "7": {"nom": "Aleatoire",      "couleur": None,           "contour": None,           "taille": 18},
}

EFFETS_PARTICULES = {
    "1": "pluie_or",
    "2": "etincelles",
    "3": "lueurs",
    "4": "neige",
    "5": "aleatoire",
    "6": "aucun",
}

EFFETS_KENBURNS = [
    "zoom_in_centre","zoom_out_centre","pan_gauche_droite",
    "pan_droite_gauche","zoom_in_gauche","zoom_in_droite","pan_haut_bas",
]

def get_kenburns_vf(effet, w, h, duree):
    fps = 25
    frames = int(duree * fps)
    if effet == "zoom_in_centre":
        zp = f"z='min(1+on/{frames}*0.3,1.3)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={fps}"
    elif effet == "zoom_out_centre":
        zp = f"z='if(lte(on,1),1.3,max(1.0,1.3-on/{frames}*0.3))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={fps}"
    elif effet == "pan_gauche_droite":
        zp = f"z=1.2:x='on/{frames}*(iw-(iw/zoom))':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={fps}"
    elif effet == "pan_droite_gauche":
        zp = f"z=1.2:x='(iw-(iw/zoom))-on/{frames}*(iw-(iw/zoom))':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={fps}"
    elif effet == "zoom_in_gauche":
        zp = f"z='min(1+on/{frames}*0.3,1.3)':x='0':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={fps}"
    elif effet == "zoom_in_droite":
        zp = f"z='min(1+on/{frames}*0.3,1.3)':x='iw-(iw/zoom)':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={fps}"
    else:
        zp = f"z=1.2:x='iw/2-(iw/zoom/2)':y='on/{frames}*(ih-(ih/zoom))':d={frames}:s={w}x{h}:fps={fps}"
    return f"scale=8000:-1,zoompan={zp}"

def get_particules_vf(effet):
    if effet == "pluie_or":
        return "noise=alls=25:allf=t+u,colorchannelmixer=rr=1.3:gg=1.15:bb=0.6:aa=1"
    elif effet == "etincelles":
        return "noise=alls=30:allf=t+u,colorchannelmixer=rr=1.4:gg=1.3:bb=1.0:aa=1"
    elif effet == "lueurs":
        return "gblur=sigma=4,colorchannelmixer=rr=1.15:gg=1.08:bb=0.85:aa=1,noise=alls=12:allf=t"
    elif effet == "neige":
        return "noise=alls=28:allf=t+u,colorchannelmixer=rr=1.0:gg=1.0:bb=1.3:aa=1"
    return None

def fix_srt(srt_path, output_path, max_chars=42):
    import re
    try:
        with open(srt_path, "r", encoding="utf-8") as f:
            contenu = f.read()
        blocs = contenu.strip().split("\n\n")
        nouveau = []
        compteur = 1
        for bloc in blocs:
            lignes = bloc.strip().split("\n")
            if len(lignes) < 3:
                continue
            timing = lignes[1]
            texte = " ".join(lignes[2:]).strip()
            texte = re.sub(r'\s+', ' ', texte)
            if len(texte) <= max_chars:
                nouveau.append(f"{compteur}\n{timing}\n{texte}")
                compteur += 1
            else:
                match = re.match(r'(\d+:\d+:\d+,\d+) --> (\d+:\d+:\d+,\d+)', timing)
                if not match:
                    nouveau.append(f"{compteur}\n{timing}\n{texte[:max_chars]}")
                    compteur += 1
                    continue
                def tc_ms(tc):
                    h,m,s = tc.replace(',','.').split(':')
                    return int(float(h)*3600000+float(m)*60000+float(s)*1000)
                def ms_tc(ms):
                    h=ms//3600000; ms%=3600000; m=ms//60000; ms%=60000
                    s=ms//1000; ms%=1000
                    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
                d_ms = tc_ms(match.group(1))
                f_ms = tc_ms(match.group(2))
                mots = texte.split()
                groupes = []
                buf = ""
                for mot in mots:
                    test = (buf+" "+mot).strip()
                    if len(test) <= max_chars:
                        buf = test
                    else:
                        if buf: groupes.append(buf)
                        buf = mot
                if buf: groupes.append(buf)
                dpg = (f_ms - d_ms) // max(len(groupes),1)
                for j, g in enumerate(groupes):
                    td = d_ms + j*dpg
                    tf = td + dpg - 50
                    nouveau.append(f"{compteur}\n{ms_tc(td)} --> {ms_tc(tf)}\n{g}")
                    compteur += 1
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n\n".join(nouveau))
        return True
    except Exception as e:
        log(f"Erreur SRT fix: {e}")
        return False

def get_duree_audio(wav_path):
    result = subprocess.run([FFMPEG, "-i", wav_path], capture_output=True, text=True)
    for line in result.stderr.split("\n"):
        if "Duration" in line:
            t = line.strip().split("Duration:")[1].split(",")[0].strip()
            h, m, s = t.split(":")
            return float(h)*3600 + float(m)*60 + float(s)
    return 60

def get_filtre_video_simple(w, h):
    """Filtre simple sans zoompan - beaucoup plus rapide"""
    return f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,format=yuv420p"

def construire_segment(img_path, audio_path, srt_path, output_path,
                       kenburns, particules, style_st, resolution,
                       logo_path="", langue="fr", nom_chaine="", crf="23", preset="fast"):
    w, h = resolution.split("x")
    duree = get_duree_audio(audio_path)

    kb_vf   = get_kenburns_vf(kenburns, w, h, duree)
    part_vf = get_particules_vf(particules)

    if part_vf and particules != "aucun":
        vf = f"{kb_vf},{part_vf},format=yuv420p"
    else:
        vf = f"{kb_vf},format=yuv420p"

    # Sous-titres corriges
    if srt_path and os.path.exists(srt_path):
        srt_fixed = srt_path.replace(".srt", "_fixed.srt")
        fix_srt(srt_path, srt_fixed)
        srt_use = srt_fixed if os.path.exists(srt_fixed) else srt_path
        srt_escaped = srt_use.replace("\\", "/").replace("C:", "C\\:")
        couleur = style_st["couleur"]
        contour = style_st["contour"]
        taille  = style_st["taille"]
        vf += f",subtitles='{srt_escaped}':force_style='FontName=Arial,FontSize={taille},PrimaryColour={couleur},OutlineColour={contour},Outline=2,Shadow=1,Alignment=2,MarginV=40,BorderStyle=1'"

    # Watermark texte si pas de logo
    if not logo_path and nom_chaine:
        vf += f",drawtext=text='{nom_chaine}':fontsize=20:fontcolor=white@0.7:x=w-tw-20:y=h-th-20:shadowx=1:shadowy=1"

    cmd = [
        FFMPEG, "-y",
        "-loop", "1", "-i", img_path,
        "-i", audio_path,
        "-vf", vf,
        "-c:v", "libx264", "-preset", preset, "-crf", crf,
        "-r", "25", "-t", str(duree),
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        output_path
    ]

    # Ajouter logo PNG si present
    if logo_path and os.path.exists(logo_path):
        cmd = [
            FFMPEG, "-y",
            "-loop", "1", "-i", img_path,
            "-i", audio_path,
            "-i", logo_path,
            "-filter_complex",
            f"[0:v]{vf}[bg];[bg][2:v]overlay=W-w-20:H-h-20:format=auto,format=yuv420p[out]",
            "-map", "[out]", "-map", "1:a",
            "-c:v", "libx264", "-preset", preset, "-crf", crf,
            "-r", "25", "-t", str(duree),
            "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart",
            output_path
        ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        log(f"Erreur FFmpeg : {result.stderr[-300:]}")
    return result.returncode == 0

def fusionner_videos(segments, output_path, temp_dir):
    liste_path = os.path.join(temp_dir, "liste.txt")
    with open(liste_path, "w", encoding="utf-8") as f:
        for seg in segments:
            f.write(f"file '{seg.replace(chr(92), '/')}'\n")
    cmd = [FFMPEG, "-y", "-f", "concat", "-safe", "0",
           "-i", liste_path, "-c", "copy", output_path]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0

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

def generer_projet_kdenlive(project_path, segments, data):
    projet_id = data.get("id", "projet")
    sujet = data.get("sujet", "Projet")
    kdenlive_path = os.path.join(project_path, "export", f"{projet_id}.kdenlive")

    lignes = []
    lignes.append('<?xml version="1.0" encoding="utf-8"?>')
    lignes.append('<!DOCTYPE mlt SYSTEM "https://mltframework.org/schema/mlt.xsd">')
    lignes.append('<mlt LC_NUMERIC="C" version="7.28.0" root="" global_feed="1">')
    lignes.append('  <profile frame_rate_num="25" sample_aspect_num="1"')
    lignes.append('    display_aspect_num="16" colorspace="709" progressive="1"')
    lignes.append('    description="HD 1080p 25 fps" display_aspect_den="9"')
    lignes.append('    frame_rate_den="1" width="1920" sample_aspect_den="1" height="1080"/>')

    for i, seg in enumerate(segments):
        seg_escaped = seg.replace("\\", "/")
        nom_seg = os.path.basename(seg)
        lignes.append(f'  <producer id="producer{i}" in="00:00:00.000" out="99:00:00.000">')
        lignes.append(f'    <property name="resource">{seg_escaped}</property>')
        lignes.append(f'    <property name="mlt_service">avformat</property>')
        lignes.append(f'    <property name="kdenlive:clipname">{nom_seg}</property>')
        lignes.append(f'    <property name="kdenlive:folderid">-1</property>')
        lignes.append(f'  </producer>')

    lignes.append('  <playlist id="main_bin">')
    for i in range(len(segments)):
        lignes.append(f'    <entry producer="producer{i}" in="00:00:00.000" out="99:00:00.000"/>')
    lignes.append('  </playlist>')

    lignes.append('  <producer id="black_track" in="00:00:00.000" out="99:00:00.000">')
    lignes.append('    <property name="resource">black</property>')
    lignes.append('    <property name="mlt_service">color</property>')
    lignes.append('  </producer>')

    lignes.append('  <playlist id="playlist0">')
    for i in range(len(segments)):
        lignes.append(f'    <entry producer="producer{i}" in="00:00:00.000" out="99:00:00.000"/>')
    lignes.append('  </playlist>')

    lignes.append('  <tractor id="tractor0" in="00:00:00.000" out="99:00:00.000"')
    lignes.append(f'    title="{sujet}">')
    lignes.append('    <property name="kdenlive:projectTracks">1</property>')
    lignes.append('    <track hide="video" producer="black_track"/>')
    lignes.append('    <track producer="playlist0"/>')
    lignes.append('  </tractor>')
    lignes.append('</mlt>')

    xml = "\n".join(lignes)
    with open(kdenlive_path, "w", encoding="utf-8") as f:
        f.write(xml)
    log(f"Projet Kdenlive : {kdenlive_path}")
    return kdenlive_path
def choisir_image(images_data, index):
    bgs = images_data.get("backgrounds", [])
    if not bgs: return None
    return bgs[index % len(bgs)]["fichier"]

def choisir_musique(music_path):
    music_dir = Path(music_path)
    if not music_dir.exists(): return None
    fichiers = list(music_dir.glob("*.mp3")) + list(music_dir.glob("*.wav"))
    return str(fichiers[0]) if fichiers else None

def choisir_style():
    import sys
    sys.path.insert(0, "C:\\StudioIA\\modules\\utils")
    from timeout_input import choisir_avec_timeout
    print("\n[VIDEO] Style sous-titres :")
    for k, v in STYLES_SOUS_TITRES.items():
        print(f"  [{k}] {v['nom']}")
    choix = choisir_avec_timeout(STYLES_SOUS_TITRES, "7", 10, "Style sous-titres")
    if choix == "7":
        return random.choice([v for k,v in STYLES_SOUS_TITRES.items() if k != "7"])
    return STYLES_SOUS_TITRES.get(choix, STYLES_SOUS_TITRES["1"])

def choisir_particules():
    from timeout_input import choisir_avec_timeout
    print("\n[VIDEO] Effet particules :")
    for k, v in EFFETS_PARTICULES.items():
        print(f"  [{k}] {v}")
    choix = choisir_avec_timeout(EFFETS_PARTICULES, "5", 10, "Effet particules")
    if choix == "5":
        return random.choice([v for k,v in EFFETS_PARTICULES.items() if k not in ["5","6"]])
    return EFFETS_PARTICULES.get(choix, "aucun")

def choisir_kenburns():
    from timeout_input import choisir_avec_timeout
    print("\n[VIDEO] Mouvement image :")
    for i, e in enumerate(EFFETS_KENBURNS, 1):
        print(f"  [{i}] {e}")
    print("  [8] Aleatoire par chapitre")
    opts = {str(i+1): e for i, e in enumerate(EFFETS_KENBURNS)}
    opts["8"] = "aleatoire"
    choix = choisir_avec_timeout(opts, "8", 10, "Mouvement image")
    if choix == "8": return "aleatoire"
    try: return EFFETS_KENBURNS[int(choix)-1]
    except: return "aleatoire"

def lire_video_config(project_path):
    cfg_path = os.path.join(project_path, "video_config.json")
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

def main():
    project_path = sys.argv[1]
    pjson = os.path.join(project_path, "project.json")
    config    = lire_json("C:\\StudioIA\\config.json")
    data      = lire_json(pjson)
    vid_cfg   = lire_video_config(project_path)
    crf, preset, use_zoompan = get_parametres_qualite(
        vid_cfg.get("qualite","1"),
        vid_cfg.get("zoompan","0")
    )
    audio_fmt = {"1":"mp3","2":"aac","3":"wav"}.get(vid_cfg.get("audio_fmt","1"),"mp3")
    log(f"Qualite : CRF {crf} / {preset}")
    log(f"Zoompan : {use_zoompan}")
    log(f"Audio   : {audio_fmt}")

    langue       = data.get("langue", "fr")
    type_contenu = data.get("type_contenu", "priere")
    chapitres    = data.get("chapitres", [])
    images_data  = data.get("images_data", {})
    resolution   = config.get("video_resolution", "1920x1080")
    logo_path    = data.get("logo_path", "")

    # Nom chaine selon langue et type
    if langue == "en":
        nom_chaine = "Unspoken"
    elif type_contenu == "priere":
        nom_chaine = "Priere Connexion Divine"
    else:
        nom_chaine = "Unspoken"

    temp_dir   = os.path.join(project_path, "temp_video")
    export_dir = os.path.join(project_path, "export")
    os.makedirs(temp_dir, exist_ok=True)
    os.makedirs(export_dir, exist_ok=True)

        # Parametres depuis ligne de commande ou interactif
    if len(sys.argv) > 3:
        st_map = {"1": STYLES_SOUS_TITRES["1"],"2": STYLES_SOUS_TITRES["2"],"3": STYLES_SOUS_TITRES["3"],"4": STYLES_SOUS_TITRES["4"],"5": STYLES_SOUS_TITRES["5"],"6": STYLES_SOUS_TITRES["6"],"7": random.choice([v for k,v in STYLES_SOUS_TITRES.items() if k != "7"])}
        part_map = {"1":"pluie_or","2":"etincelles","3":"lueurs","4":"neige","5":random.choice(["pluie_or","etincelles","lueurs","neige"]),"6":"aucun"}
        kb_map = {"1":"zoom_in_centre","2":"zoom_out_centre","3":"pan_gauche_droite","4":"pan_droite_gauche","5":"zoom_in_gauche","6":"zoom_in_droite","7":"pan_haut_bas","8":"aleatoire"}
        style_st   = st_map.get(sys.argv[2], random.choice([v for k,v in STYLES_SOUS_TITRES.items() if k != "7"]))
        particules = part_map.get(sys.argv[3], "aleatoire")
        kenburns   = kb_map.get(sys.argv[4] if len(sys.argv) > 4 else "8", "aleatoire")
        logo_path  = sys.argv[5] if len(sys.argv) > 5 else ""
    else:
        style_st   = choisir_style()
        particules = choisir_particules()
        kenburns   = choisir_kenburns()

    log(f"Sous-titres : {style_st['nom']}")
    log(f"Particules  : {particules}")
    log(f"Mouvement   : {kenburns}")
    log(f"Chaine      : {nom_chaine}")
    log(f"Logo        : {logo_path if logo_path else 'aucun'}")

    data["etapes"]["video"] = "en_cours"
    ecrire_json(pjson, data)

    segments_ok = []

    for i, ch in enumerate(chapitres):
        ch_id      = ch["id"]
        audio_path = os.path.join(project_path, "audio", f"{ch_id}.wav")
        srt_path   = os.path.join(project_path, "audio", f"{ch_id}.srt")
        seg_output = os.path.join(temp_dir, f"seg_{ch_id}.mp4")

        if os.path.exists(seg_output):
            log(f"{ch_id} deja existe.")
            segments_ok.append(seg_output)
            continue

        if not os.path.exists(audio_path):
            log(f"{ch_id} audio manquant.")
            continue

        img_rel = choisir_image(images_data, i)
        if not img_rel: continue

        img_path = os.path.join(project_path, img_rel)
        if not os.path.exists(img_path): continue

        # Zoompan desactive si qualite rapide
        if not use_zoompan:
            kb = "aucun"
        else:
            kb = random.choice(EFFETS_KENBURNS) if kenburns == "aleatoire" else kenburns
        log(f"Segment {i+1}/{len(chapitres)} : {ch_id} [{kb}]")

        ok = construire_segment(
            img_path, audio_path, srt_path, seg_output,
            kb, particules, style_st, resolution,
            logo_path, langue, nom_chaine,
            crf=crf, preset=preset
        )
        if ok:
            segments_ok.append(seg_output)
            log(f"{ch_id} OK")
        else:
            log(f"{ch_id} ECHEC")

    if not segments_ok:
        log("Aucun segment. Arret.")
        sys.exit(1)

    # Kdenlive remplace par Shotcut

    log(f"Fusion {len(segments_ok)} segments...")
    video_brute  = os.path.join(temp_dir, "video_brute.mp4")
    video_finale = os.path.join(export_dir, f"{data['id']}_final.mp4")
    fusionner_videos(segments_ok, video_brute, temp_dir)

    music_file = choisir_musique(config.get("music_path", ""))
    if music_file:
        log(f"Musique : {os.path.basename(music_file)}")
        ok_m = ajouter_musique(video_brute, music_file, video_finale,
                               config.get("music_volume", 0.15))
        if not ok_m:
            shutil.copy(video_brute, video_finale)
    else:
        log("Pas de musique.")
        shutil.copy(video_brute, video_finale)

    shutil.rmtree(temp_dir, ignore_errors=True)

    data["etapes"]["video"] = "termine"
    data["fichier_final"]   = f"export/{data['id']}_final.mp4"
    ecrire_json(pjson, data)

    taille = os.path.getsize(video_finale) / (1024*1024)
    log(f"Video finale : {video_finale}")
    log(f"Taille       : {taille:.1f} Mo")
    log("VIDEO TERMINEE !")

    # Generer projet Shotcut automatiquement
    log("Generation projet Shotcut...")
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "gen_shotcut",
            "C:\\StudioIA\\modules\\video\\gen_shotcut.py"
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.generer_mlt(project_path, auto=True)
        log("Projet Shotcut cree !")
    except Exception as e:
        log(f"Shotcut erreur : {e}")

if __name__ == "__main__":
    main()