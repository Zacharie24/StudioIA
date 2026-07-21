import json, os, sys, subprocess
from pathlib import Path

def lire_json(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)

def main():
    project_path = sys.argv[1] if len(sys.argv) > 1 else "C:\\StudioIA\\projects\\video_20260614_074242"
    data = lire_json(os.path.join(project_path, "project.json"))
    chapitres = data.get("chapitres", [])

    # Collecter tous les fichiers
    fichiers = []
    for ch in chapitres:
        ch_id = ch["id"]
        audio = os.path.join(project_path, "audio", f"{ch_id}.wav")
        if os.path.exists(audio):
            fichiers.append(audio)

    # Ajouter images
    images_data = data.get("images_data", {})
    for bg in images_data.get("backgrounds", []):
        img = os.path.join(project_path, bg["fichier"])
        if os.path.exists(img):
            fichiers.append(img)

    # Ajouter SRT
    for ch in chapitres:
        ch_id = ch["id"]
        srt = os.path.join(project_path, "audio", f"{ch_id}.srt")
        if os.path.exists(srt):
            fichiers.append(srt)

    # Ajouter video finale si existe
    export_dir = os.path.join(project_path, "export")
    for mp4 in Path(export_dir).glob("*_final.mp4"):
        fichiers.append(str(mp4))

    # Ouvrir Kdenlive avec tous les fichiers
    kdenlive = "C:\\Program Files\\kdenlive\\bin\\kdenlive.exe"
    if os.path.exists(kdenlive):
        cmd = [kdenlive] + fichiers
        subprocess.Popen(cmd)
        print(f"Kdenlive ouvert avec {len(fichiers)} fichiers")
        print("Dans Kdenlive : les fichiers apparaissent dans la bibliotheque")
        print("Glisse-les dans la timeline pour creer tes pistes")
    else:
        print("Kdenlive non trouve")

if __name__ == "__main__":
    main()