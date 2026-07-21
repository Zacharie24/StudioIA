import os, sys, subprocess
from pathlib import Path
import json

def lire_json(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)

def main():
    project_path = sys.argv[1]
    data = lire_json(os.path.join(project_path, "project.json"))

    print(f"\nProjet : {data['sujet']}")
    print(f"Dossiers a importer dans Kdenlive :")
    print(f"\n  1. AUDIO (WAV) :")
    audio_dir = os.path.join(project_path, "audio")
    for f in sorted(Path(audio_dir).glob("*.wav")):
        print(f"     {f}")
    print(f"\n  2. SOUS-TITRES (SRT) :")
    for f in sorted(Path(audio_dir).glob("*.srt")):
        print(f"     {f}")
    print(f"\n  3. IMAGES :")
    img_dir = os.path.join(project_path, "images", "backgrounds")
    for f in sorted(Path(img_dir).glob("*.jpg")):
        print(f"     {f}")
    print(f"\n  4. VIDEO FINALE :")
    export_dir = os.path.join(project_path, "export")
    for f in sorted(Path(export_dir).glob("*_final.mp4")):
        print(f"     {f}")

    # Ouvrir les dossiers dans explorateur
    subprocess.Popen(["explorer.exe", audio_dir])
    subprocess.Popen(["explorer.exe", os.path.join(project_path, "images", "backgrounds")])
    subprocess.Popen(["explorer.exe", export_dir])

    print(f"\nLes dossiers sont ouverts dans l'explorateur.")
    print(f"Dans Kdenlive : glisse les fichiers depuis l'explorateur vers la bibliotheque.")

if __name__ == "__main__":
    project_path = sys.argv[1] if len(sys.argv) > 1 else "C:\\StudioIA\\projects\\video_20260614_074242"
    main()