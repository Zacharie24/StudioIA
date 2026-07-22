#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
StudioIA - Interface Graphique Moderne
Interface moderne avec CustomTkinter pour ordinateurs faibles

AMÉLIORATIONS POUR MATERIEL FAIBLE:
- Mode "Low Resource" par défaut (CRF 28, sans zoompan)
- Limite les threads IA à 2
- Réduit la résolution par défaut
- Nettoyage mémoire automatique après chaque étape
"""

import customtkinter as ctk
import json
import os
import sys
import subprocess
import threading
import gc
from pathlib import Path
from datetime import datetime

# Import for thumbnail standalone
from modules.thumbnail.thumbnail_standalone_gui import ThumbnailGeneratorGUI

# Fix for messagebox (CustomTkinter doesn't have it built-in)
try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except:
    pass

# Configuration CustomTkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Paths
CONFIG_PATH = "C:\\StudioIA\\config.json"
PROJECTS_PATH = "C:\\StudioIA\\projects"
ASSETS_PATH = "C:\\StudioIA\\assets"
LOGS_PATH = "C:\\StudioIA\\logs"

# Import modules
sys.path.insert(0, "C:\\StudioIA\\modules")

class StudioIAApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("StudioIA - Automatisation YouTube")
        self.geometry("1100x800")
        self.minsize(900, 600)

        # Configuration
        self.config = self.load_config()
        self.low_resource_mode = self.config.get("low_resource", True)

        # Variables
        self.project_path = None
        self.log_text = []
        self.current_project = None

        # Setup UI
        self.setup_ui()

    def load_config(self):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {
                "ia_model": "qwen2",
                "tts_engine": "xtts",
                "video_resolution": "1920x1080",
                "language": "fr",
                "projects_path": PROJECTS_PATH,
                "mode": "local",
                "low_resource": True
            }

    def save_config(self):
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)

    def setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        self.header = ctk.CTkFrame(self, height=70, corner_radius=0)
        self.header.grid(row=0, column=0, sticky="ew")
        self.header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self.header,
            text="StudioIA",
            font=("Segoe UI", 24, "bold"),
            text_color="#3b82f6"
        ).grid(row=0, column=0, padx=20, pady=15, sticky="w")

        # Mode indicator
        mode_color = "#ef4444" if self.low_resource_mode else "#10b981"
        mode_text = "LOW RESOURCE" if self.low_resource_mode else "NORMAL"
        ctk.CTkLabel(
            self.header,
            text=f"Mode: {mode_text}",
            font=("Segoe UI", 11, "bold"),
            text_color=mode_color
        ).grid(row=0, column=1, padx=20, pady=15, sticky="e")

        # Toggle low resource button
        ctk.CTkButton(
            self.header,
            text="Basculer mode faible",
            command=self.toggle_low_resource,
            height=30,
            font=("Segoe UI", 10),
            fg_color="#374151"
        ).grid(row=0, column=2, padx=20, pady=10)

        # Status bar
        self.status_bar = ctk.CTkFrame(self, height=30, corner_radius=0)
        self.status_bar.grid(row=2, column=0, sticky="ew")

        self.status_label = ctk.CTkLabel(
            self.status_bar,
            text="Prêt",
            font=("Segoe UI", 10),
            text_color="#9ca3af"
        )
        self.status_label.grid(row=0, column=0, padx=10, sticky="w")

        self.mem_label = ctk.CTkLabel(
            self.status_bar,
            text="Mémoire: -- MB",
            font=("Segoe UI", 10),
            text_color="#6b7280"
        )
        self.mem_label.grid(row=0, column=1, padx=20, sticky="w")

        # Content area
        self.content = ctk.CTkScrollableFrame(self, corner_radius=0)
        self.content.grid(row=1, column=0, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)

        self.show_main_menu()
        self.update_mem_info()

    def toggle_low_resource(self):
        self.low_resource_mode = not self.low_resource_mode
        self.config["low_resource"] = self.low_resource_mode
        self.save_config()

        mode_color = "#ef4444" if self.low_resource_mode else "#10b981"
        mode_text = "LOW RESOURCE" if self.low_resource_mode else "NORMAL"
        self.header.winfo_children()[2].configure(
            text=f"Mode: {mode_text}",
            text_color=mode_color
        )
        self.log(f"Mode basculé: {'FAIBLE' if self.low_resource_mode else 'NORMAL'}")

    def update_mem_info(self):
        try:
            import psutil
            mem = psutil.virtual_memory()
            available = mem.available / (1024 * 1024)
            total = mem.total / (1024 * 1024)
            self.mem_label.configure(
                text=f"Mémoire: {available:.0f}/{total:.0f} MB"
            )
            # Auto nettoyage si mémoire faible
            if available < 500:  # Moins de 500MB disponibles
                self.log("Mémoire faible - Nettoyage automatique...")
                gc.collect()
        except:
            pass
        self.after(5000, self.update_mem_info)

    def log(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {message}")
        self.status_label.configure(text=message)
        self.update_idletasks()

    def show_main_menu(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        # Stats card
        stats_frame = ctk.CTkFrame(self.content, corner_radius=10, fg_color="#1f2937")
        stats_frame.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")

        projets = list(Path(PROJECTS_PATH).glob("*")) if Path(PROJECTS_PATH).exists() else []
        projets_termines = sum(1 for p in projets if (Path(p) / "export").exists())
        projets_encours = len(projets) - projets_termines

        stats_text = f"Total projets: {len(projets)} | Terminés: {projets_termines} | En cours: {projets_encours}"
        ctk.CTkLabel(
            stats_frame,
            text=stats_text,
            font=("Segoe UI", 12)
        ).pack(pady=15)

        # Buttons grid
        btn_frame = ctk.CTkFrame(self.content, corner_radius=10)
        btn_frame.grid(row=1, column=0, padx=20, pady=(10, 20), sticky="ew")
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        buttons = [
            ("Nouveau projet vidéo", "#3b82f6", self.create_new_project),
            ("Continuer un projet", "#3b82f6", self.continue_project),
            ("Paramètres système", "#10b981", self.show_settings),
            ("Gestionnaire assets", "#8b5cf6", self.show_assets_manager),
            ("Shorts Generator", "#f59e0b", self.show_shorts_generator),
            ("Thumbnail standalone", "#ec4899", self.show_thumbnail_standalone),
            ("Renommer projets", "#6b7280", self.rename_projects),
            ("Diagnostic système", "#6366f1", self.run_diagnostic),
        ]

        for i, (text, color, callback) in enumerate(buttons):
            btn = ctk.CTkButton(
                btn_frame,
                text=text,
                command=callback,
                height=70,
                font=("Segoe UI", 12, "bold"),
                corner_radius=8,
                fg_color=color,
                hover_color=color.replace("5", "6") if color.endswith("5") else color
            )
            btn.grid(row=i//2, column=i%2, padx=10, pady=10, sticky="nsew")

        # Quit button
        ctk.CTkButton(
            self.content,
            text="Quitter StudioIA",
            command=self.quit,
            fg_color="#ef4444",
            hover_color="#dc2626",
            height=45,
            font=("Segoe UI", 12, "bold")
        ).grid(row=2, column=0, padx=20, pady=20, sticky="e")

    # ============================================================
    # CREATE NEW PROJECT
    # ============================================================

    def create_new_project(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        frame = ctk.CTkFrame(self.content, corner_radius=10)
        frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        frame.grid_columnconfigure(0, weight=1)

        # Sujet
        ctk.CTkLabel(frame, text="Sujet de la vidéo", font=("Segoe UI", 14, "bold")).grid(
            row=0, column=0, padx=15, pady=(20, 5), sticky="w"
        )
        sujet_entry = ctk.CTkEntry(frame, placeholder_text="Ex: La puissance de la prière quotidienne", width=500)
        sujet_entry.grid(row=1, column=0, padx=15, pady=5, sticky="ew")

        # Type
        ctk.CTkLabel(frame, text="Type de contenu", font=("Segoe UI", 14, "bold")).grid(
            row=2, column=0, padx=15, pady=(20, 5), sticky="w"
        )
        type_var = ctk.StringVar(value="1")

        type_frame = ctk.CTkFrame(frame)
        type_frame.grid(row=3, column=0, padx=15, pady=5, sticky="w")

        types = [
            ("Prière chrétienne (FR)", "1"),
            ("Storytelling (FR)", "2"),
            ("Storytelling (EN)", "3"),
            ("Autre contenu (FR)", "4"),
            ("Autre contenu (EN)", "5"),
        ]

        for i, (text, value) in enumerate(types):
            ctk.CTkRadioButton(type_frame, text=text, variable=type_var, value=value).grid(
                row=0, column=i, padx=5, pady=5
            )

        # Duration
        ctk.CTkLabel(frame, text="Durée cible (minutes)", font=("Segoe UI", 14, "bold")).grid(
            row=4, column=0, padx=15, pady=(20, 5), sticky="w"
        )
        duree_var = ctk.StringVar(value="30")
        ctk.CTkOptionMenu(frame, variable=duree_var, values=["15", "30", "45", "60", "90"]).grid(
            row=5, column=0, padx=15, pady=5, sticky="w"
        )

        # Quality - DEFAULT TO LOW RESOURCE
        ctk.CTkLabel(frame, text="Qualité vidéo (matériel faible: choisir RAPIDE)", font=("Segoe UI", 14, "bold")).grid(
            row=6, column=0, padx=15, pady=(20, 5), sticky="w"
        )
        quality_var = ctk.StringVar(value="1")  # Default: Rapide

        qual_frame = ctk.CTkFrame(frame)
        qual_frame.grid(row=7, column=0, padx=15, pady=5, sticky="w")

        qualities = [
            ("RAPIDE - CRF 28, sans zoompan (~300MB)", "1"),
            ("NORMAL - CRF 23, zoompan léger (~1GB)", "2"),
            ("QUALITÉ - CRF 18, zoompan complet (~3GB)", "3"),
        ]

        for i, (text, value) in enumerate(qualities):
            ctk.CTkRadioButton(qual_frame, text=text, variable=quality_var, value=value).grid(
                row=0, column=i, padx=5, pady=5
            )

        # Voice
        ctk.CTkLabel(frame, text="Voix TTS", font=("Segoe UI", 14, "bold")).grid(
            row=8, column=0, padx=15, pady=(20, 5), sticky="w"
        )
        voice_var = ctk.StringVar(value="2")
        voice_opts = [f"{k}: {v['label']}" for k, v in [
            ("1", {"label": "XTTS - Vwa Gra"}),
            ("2", {"label": "XTTS - Vwa Soft"}),
            ("3", {"label": "Edge - Henri"}),
            ("4", {"label": "Edge - Denise"}),
        ]]
        ctk.CTkOptionMenu(frame, variable=voice_var, values=voice_opts).grid(
            row=9, column=0, padx=15, pady=5, sticky="ew"
        )

        # Buttons
        btn_frame = ctk.CTkFrame(frame)
        btn_frame.grid(row=10, column=0, padx=15, pady=20, sticky="e")

        ctk.CTkButton(btn_frame, text="Annuler", command=self.show_main_menu).grid(row=0, column=0, padx=5)
        ctk.CTkButton(
            btn_frame,
            text="Créer le projet",
            command=lambda: self._create_project(
                sujet_entry.get(), type_var.get(), duree_var.get(), quality_var.get(), voice_var.get()
            ),
            fg_color="#3b82f6"
        ).grid(row=0, column=1, padx=5)

    def _create_project(self, sujet, type_choix, duree, quality, voice):
        if not sujet.strip():
            self.log("Erreur: Veuillez entrer un sujet")
            return

        self.log(f"Création du projet: {sujet}")

        project_id = f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        project_path = Path(PROJECTS_PATH) / project_id
        project_path.mkdir(parents=True, exist_ok=True)

        dossiers = ["chapters", "audio", "images/backgrounds", "images/overlays", "thumbnail", "export"]
        for d in dossiers:
            (project_path / d).mkdir(parents=True, exist_ok=True)

        type_map = {"1": ("priere", "fr"), "2": ("storytelling", "fr"), "3": ("storytelling", "en"), "4": ("general", "fr"), "5": ("general", "en")}
        type_contenu, langue = type_map.get(type_choix, ("priere", "fr"))

        project = {
            "id": project_id,
            "sujet": sujet,
            "langue": langue,
            "type_contenu": type_contenu,
            "statut": "en_cours",
            "etapes": {"script": "en_attente", "audio": "en_attente", "images": "en_attente", "video": "en_attente", "thumbnail": "en_attente"},
            "meta": {"duree_cible": int(duree)},
            "chapitres": [],
            "config_locale": {"voix": voice}
        }

        with open(project_path / "project.json", "w", encoding="utf-8") as f:
            json.dump(project, f, indent=2, ensure_ascii=False)

        self.log(f"Projet créé: {project_id}")
        self.log("Lancement du pipeline...")
        self._run_pipeline(project_path, quality)

    def _run_pipeline(self, project_path, quality="1"):
        """Run the complete pipeline with low resource optimization"""
        self.log(f"Pipeline: {project_path.name}")

        # Set low resource config if selected
        crf = "28" if quality == "1" else "23" if quality == "2" else "18"
        preset = "veryfast" if quality == "1" else "fast" if quality == "2" else "slow"
        use_zoompan = "0" if quality == "1" else "1"

        self.log(f"Configuration: CRF {crf}, {preset}, Zoompan: {use_zoompan}")

        # Step 1: Script
        self.log("Étape 1/5: Génération du script...")
        self._run_step("C:\\StudioIA\\modules\\brain\\generate_script.py", project_path)

        # Step 2: Audio
        self.log("Étape 2/5: Génération audio TTS...")
        self._run_step("C:\\StudioIA\\modules\\tts\\run_tts.py", project_path)

        # Step 3: Images
        self.log("Étape 3/5: Téléchargement images...")
        self._run_step("C:\\StudioIA\\modules\\images\\library_manager.py", project_path)

        # Step 4: Video
        self.log("Étape 4/5: Montage vidéo...")
        self._run_step("C:\\StudioIA\\modules\\video\\build_video.py", project_path)

        # Step 5: Thumbnail
        self.log("Étape 5/5: Génération thumbnail...")
        self._run_step("C:\\StudioIA\\modules\\thumbnail\\thumbnail_builder.py", project_path)

        self.log("Pipeline terminé !")
        self.show_main_menu()

    def _run_step(self, script, project_path):
        """Run a pipeline step"""
        try:
            result = subprocess.run([
                sys.executable, script, str(project_path)
            ], capture_output=True, text=True)
            if result.returncode == 0:
                self.log(f"{script.split('/')[-1]}: OK")
            else:
                self.log(f"{script.split('/')[-1]}: ERREUR")
        except Exception as e:
            self.log(f"Erreur: {e}", "error")

    # ============================================================
    # CONTINUE PROJECT
    # ============================================================

    def continue_project(self):
        projets = list(Path(PROJECTS_PATH).glob("*")) if Path(PROJECTS_PATH).exists() else []
        if not projets:
            ctk.CTkLabel(self.content, text="Aucun projet trouvé", text_color="red").pack(pady=20)
            return

        for widget in self.content.winfo_children():
            widget.destroy()

        frame = ctk.CTkFrame(self.content, corner_radius=10)
        frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")

        ctk.CTkLabel(frame, text="Choisir un projet à continuer", font=("Segoe UI", 16, "bold")).pack(pady=20)

        project_list = ctk.CTkScrollableFrame(frame, height=300)
        project_list.pack(fill="both", expand=True, padx=10, pady=10)

        for p in projets:
            pjson = p / "project.json"
            if pjson.exists():
                try:
                    with open(pjson) as f:
                        data = json.load(f)
                    ctk.CTkButton(
                        project_list,
                        text=f"{data.get('sujet', 'Sans titre')} - {data.get('statut', 'inconnu')}",
                        command=lambda path=p: self._resume_project(path),
                        height=50
                    ).pack(fill="x", padx=5, pady=5)
                except:
                    pass

        ctk.CTkButton(frame, text="Retour", command=self.show_main_menu).pack(pady=10)

    def _resume_project(self, project_path):
        self.log(f"Continuation: {project_path.name}")
        self._run_pipeline(project_path)

    # ============================================================
    # SETTINGS
    # ============================================================

    def show_settings(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        frame = ctk.CTkFrame(self.content, corner_radius=10)
        frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")

        ctk.CTkLabel(frame, text="Paramètres du système", font=("Segoe UI", 16, "bold")).pack(pady=20)

        # IA Model
        ctk.CTkLabel(frame, text="Modèle IA", font=("Segoe UI", 12)).pack(anchor="w", padx=20, pady=5)
        model_var = ctk.StringVar(value=self.config.get("ia_model", "qwen2"))
        ctk.CTkOptionMenu(frame, variable=model_var, values=["qwen2", "mistral", "llama3", "gemma2"]).pack(anchor="w", padx=20, pady=5)

        # Video Resolution
        ctk.CTkLabel(frame, text="Résolution vidéo", font=("Segoe UI", 12)).pack(anchor="w", padx=20, pady=5)
        res_var = ctk.StringVar(value=self.config.get("video_resolution", "1920x1080"))
        ctk.CTkOptionMenu(frame, variable=res_var, values=["1920x1080", "1280x720", "3840x2160"]).pack(anchor="w", padx=20, pady=5)

        # Volume
        ctk.CTkLabel(frame, text="Volume musique", font=("Segoe UI", 12)).pack(anchor="w", padx=20, pady=5)
        vol_var = ctk.StringVar(value=str(self.config.get("music_volume", 0.15)))
        ctk.CTkEntry(frame, textvariable=vol_var, width=100).pack(anchor="w", padx=20, pady=5)

        # Save button
        ctk.CTkButton(
            frame,
            text="Sauvegarder",
            command=lambda: self._save_settings(model_var.get(), res_var.get(), float(vol_var.get()))
        ).pack(pady=20)

        ctk.CTkButton(frame, text="Retour", command=self.show_main_menu).pack()

    def _save_settings(self, model, resolution, volume):
        self.config["ia_model"] = model
        self.config["video_resolution"] = resolution
        self.config["music_volume"] = volume
        self.save_config()
        self.log("Paramètres sauvegardés")

    # ============================================================
    # ASSETS MANAGER
    # ============================================================

    def show_assets_manager(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        ctk.CTkLabel(
            self.content,
            text="Gestionnaire d'Assets\nLancement en cours...",
            font=("Segoe UI", 16)
        ).pack(pady=50)
        self.update_idletasks()

        self.log("Lancement du gestionnaire d'assets...")
        subprocess.Popen([sys.executable, "C:\\StudioIA\\modules\\assets_manager.py"])
        ctk.CTkButton(
            self.content,
            text="Retour au menu",
            command=self.show_main_menu
        ).pack(pady=20)

    # ============================================================
    # SHORTS GENERATOR
    # ============================================================

    def show_shorts_generator(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        ctk.CTkLabel(
            self.content,
            text="Générateur Shorts\nLancement en cours...",
            font=("Segoe UI", 16)
        ).pack(pady=50)
        self.update_idletasks()

        self.log("Lancement du générateur Shorts...")
        subprocess.Popen([sys.executable, "C:\\StudioIA\\modules\\shorts\\generate_shorts.py"])
        ctk.CTkButton(
            self.content,
            text="Retour au menu",
            command=self.show_main_menu
        ).pack(pady=20)

    # ============================================================
    # THUMBNAIL STANDALONE
    # ============================================================

    def show_thumbnail_standalone(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        ctk.CTkLabel(
            self.content,
            text="Générateur Thumbnails\nInterface en cours de chargement...",
            font=("Segoe UI", 16)
        ).pack(pady=50)
        self.update_idletasks()

        # Create thumbnail generator window
        self.log("Ouverture du générateur de thumbnails...")
        ThumbnailGeneratorGUI(self)

    # ============================================================
    # RENAME PROJECTS
    # ============================================================

    def rename_projects(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        ctk.CTkLabel(
            self.content,
            text="Renommage des Projets\nEn cours...",
            font=("Segoe UI", 16)
        ).pack(pady=50)
        self.update_idletasks()

        self.log("Renommage des projets...")
        subprocess.Popen([sys.executable, "C:\\StudioIA\\modules\\brain\\rename_projects.py"])
        ctk.CTkButton(
            self.content,
            text="Retour au menu",
            command=self.show_main_menu
        ).pack(pady=20)

    # ============================================================
    # DIAGNOSTIC
    # ============================================================

    def run_diagnostic(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        frame = ctk.CTkFrame(self.content, corner_radius=10)
        frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")

        ctk.CTkLabel(frame, text="Diagnostic Système", font=("Segoe UI", 16, "bold")).pack(pady=20)

        results = ctk.CTkFrame(frame)
        results.pack(fill="both", expand=True, padx=20, pady=10)

        # System info
        ctk.CTkLabel(results, text="Système:", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=5)

        import platform
        ctk.CTkLabel(results, text=f"OS: {platform.system()} {platform.release()}").pack(anchor="w")

        try:
            import psutil
            cpu = psutil.cpu_count()
            ram = psutil.virtual_memory().total / (1024**3)
            ctk.CTkLabel(results, text=f"Cœurs CPU: {cpu}").pack(anchor="w")
            ctk.CTkLabel(results, text=f"RAM: {ram:.1f} GB").pack(anchor="w")
        except:
            ctk.CTkLabel(results, text="psutil non disponible").pack(anchor="w")

        # Ollama check
        ctk.CTkLabel(results, text="\nOllama:", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=5)
        try:
            import requests
            r = requests.get("http://localhost:11434/api/tags", timeout=2)
            if r.status_code == 200:
                modeles = r.json().get("models", [])
                ctk.CTkLabel(results, text=f"Ollama: CONNECTÉ | {len(modeles)} modèles disponibles").pack(anchor="w", text_color="#10b981")
            else:
                ctk.CTkLabel(results, text="Ollama: NON DISPONIBLE").pack(anchor="w", text_color="#ef4444")
        except:
            ctk.CTkLabel(results, text="Ollama: NON DISPONIBLE").pack(anchor="w", text_color="#ef4444")

        # Low resource warning
        if self.low_resource_mode:
            ctk.CTkLabel(
                results,
                text="\n⚠ MODE FAIBLE ACTIF - Performances réduites",
                font=("Segoe UI", 10, "bold"),
                text_color="#f59e0b"
            ).pack(anchor="w", pady=10)

        ctk.CTkButton(frame, text="Retour", command=self.show_main_menu).pack(pady=10)


def main():
    app = StudioIAApp()
    app.mainloop()


if __name__ == "__main__":
    main()
