import json, os, sys, uuid
from pathlib import Path
import subprocess

FFMPEG = "C:\\StudioIA\\tools\\ffmpeg\\ffmpeg.exe"

def lire_json(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)

def get_duree_audio(wav_path):
    result = subprocess.run([FFMPEG, "-i", wav_path],
        capture_output=True, text=True)
    for line in result.stderr.split("\n"):
        if "Duration" in line:
            t = line.strip().split("Duration:")[1].split(",")[0].strip()
            h, m, s = t.split(":")
            return float(h)*3600 + float(m)*60 + float(s)
    return 60

def tc(secondes):
    h = int(secondes // 3600)
    m = int((secondes % 3600) // 60)
    s = secondes % 60
    fr = int((s % 1) * 25)
    return f"{h:02d}:{m:02d}:{int(s):02d}.{fr:02d}"

def frames(secondes, fps=25):
    return int(secondes * fps)

def generer_kdenlive(project_path):
    data = lire_json(os.path.join(project_path, "project.json"))
    chapitres = data.get("chapitres", [])
    export_dir = os.path.join(project_path, "export")
    os.makedirs(export_dir, exist_ok=True)

    projet_id = data.get("id", "projet")
    sujet = data.get("sujet", "Projet")
    kdenlive_path = os.path.join(export_dir, f"{projet_id}_edit.kdenlive")

    # Collecter fichiers
    items = []
    curseur = 0.0

    for ch in chapitres:
        ch_id = ch["id"]
        audio_path = os.path.join(project_path, "audio", f"{ch_id}.wav")
        img_rel    = ch.get("image_file", "")

        # Chercher image dans images_data si image_file vide
        if not img_rel:
            images_data = data.get("images_data", {})
            bgs = images_data.get("backgrounds", [])
            idx = chapitres.index(ch) % len(bgs) if bgs else -1
            if idx >= 0:
                img_rel = bgs[idx]["fichier"]

        img_path = os.path.join(project_path, img_rel) if img_rel else ""

        if not os.path.exists(audio_path):
            continue

        duree = get_duree_audio(audio_path)
        items.append({
            "ch_id": ch_id,
            "audio": audio_path.replace("\\", "/"),
            "image": img_path.replace("\\", "/") if img_path and os.path.exists(img_path) else None,
            "duree": duree,
            "debut": curseur,
            "uuid_audio": str(uuid.uuid4()),
            "uuid_image": str(uuid.uuid4()),
        })
        curseur += duree

    duree_totale = curseur
    fps = 25

    # Generer XML avec UUIDs corrects
    x = []
    x.append('<?xml version="1.0" encoding="utf-8"?>')
    x.append('<!DOCTYPE mlt SYSTEM "https://mltframework.org/schema/mlt.xsd">')
    x.append(f'<mlt LC_NUMERIC="C" version="7.28.0" root="{export_dir.replace(chr(92),"/")}" global_feed="1">')
    x.append('  <profile frame_rate_num="25" sample_aspect_num="1" display_aspect_num="16"')
    x.append('    colorspace="709" progressive="1" description="HD 1080p 25 fps"')
    x.append('    display_aspect_den="9" frame_rate_den="1" width="1920"')
    x.append('    sample_aspect_den="1" height="1080"/>')

    # Producers avec UUID
    for item in items:
        dur_fr = frames(item["duree"])

        # Audio producer
        x.append(f'  <producer id="{item["uuid_audio"]}" in="0" out="{dur_fr}">')
        x.append(f'    <property name="resource">{item["audio"]}</property>')
        x.append(f'    <property name="mlt_service">avformat</property>')
        x.append(f'    <property name="kdenlive:clipname">Audio {item["ch_id"]}</property>')
        x.append(f'    <property name="kdenlive:id">{item["uuid_audio"]}</property>')
        x.append(f'  </producer>')

        # Image producer
        if item["image"]:
            x.append(f'  <producer id="{item["uuid_image"]}" in="0" out="{dur_fr}">')
            x.append(f'    <property name="resource">{item["image"]}</property>')
            x.append(f'    <property name="mlt_service">pixbuf</property>')
            x.append(f'    <property name="kdenlive:clipname">Image {item["ch_id"]}</property>')
            x.append(f'    <property name="kdenlive:id">{item["uuid_image"]}</property>')
            x.append(f'    <property name="ttl">1</property>')
            x.append(f'  </producer>')

    # Black
    x.append('  <producer id="black_track" in="0" out="999999">')
    x.append('    <property name="resource">black</property>')
    x.append('    <property name="mlt_service">color</property>')
    x.append('  </producer>')

    # Main bin avec tous les clips
    x.append('  <playlist id="main_bin">')
    for item in items:
        dur_fr = frames(item["duree"])
        x.append(f'    <entry producer="{item["uuid_audio"]}" in="0" out="{dur_fr}"/>')
        if item["image"]:
            x.append(f'    <entry producer="{item["uuid_image"]}" in="0" out="{dur_fr}"/>')
    x.append('  </playlist>')

    # Piste video (V1)
    x.append('  <playlist id="playlist_video">')
    for item in items:
        if item["image"]:
            dur_fr = frames(item["duree"])
            x.append(f'    <entry producer="{item["uuid_image"]}" in="0" out="{dur_fr}"/>')
        else:
            dur_fr = frames(item["duree"])
            x.append(f'    <blank length="{dur_fr}"/>')
    x.append('  </playlist>')

    # Piste audio (A1)
    x.append('  <playlist id="playlist_audio">')
    for item in items:
        dur_fr = frames(item["duree"])
        x.append(f'    <entry producer="{item["uuid_audio"]}" in="0" out="{dur_fr}"/>')
    x.append('  </playlist>')

    # Tractor
    total_fr = frames(duree_totale)
    x.append(f'  <tractor id="tractor0" in="0" out="{total_fr}" title="{sujet}">')
    x.append('    <property name="kdenlive:projectTracks">2</property>')
    x.append('    <track hide="video" producer="black_track"/>')
    x.append('    <track producer="playlist_video"/>')
    x.append('    <track hide="video" producer="playlist_audio"/>')
    x.append('  </tractor>')
    x.append('</mlt>')

    xml = "\n".join(x)
    with open(kdenlive_path, "w", encoding="utf-8") as f:
        f.write(xml)

    print(f"Projet Kdenlive : {kdenlive_path}")
    print(f"Chapitres : {len(items)}")
    print(f"Duree totale : {tc(duree_totale)}")

if __name__ == "__main__":
    project_path = sys.argv[1] if len(sys.argv) > 1 else "C:\\StudioIA\\projects\\video_20260614_074242"
    generer_kdenlive(project_path)