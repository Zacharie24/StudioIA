import json, sys, os, requests

def log(msg):
    print(f"[BRAIN] {msg}")

def lire_json(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)

def ecrire_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def charger_regles_redaction():
    try:
        with open("C:\\StudioIA\\style_redaction.json", "r", encoding="utf-8-sig") as f:
            regles = json.load(f)
        mots_eviter = ", ".join(regles.get("mots_a_eviter", [])[:10])
        regles_gen  = "\n".join([f"- {r}" for r in regles.get("regles_generales", [])])
        return mots_eviter, regles_gen
    except:
        return "", ""

def get_prompt_chapitre(type_contenu, sujet, numero, total, titre, mots_cible, langue):
    mots_eviter, regles_gen = charger_regles_redaction()

    # CONSIGNES LINGUISTIQUES STRICTES
    if langue == "fr":
        consigne_langue = """CRITICAL LANGUAGE RULE:
- YOU MUST WRITE EXCLUSIVELY IN FRENCH
- NEVER use English words or phrases
- If you accidentally use English, correct it immediately
- All text must be in French, period."""
    else:
        consigne_langue = """CRITICAL LANGUAGE RULE:
- YOU MUST WRITE EXCLUSIVELY IN ENGLISH
- NEVER use French words or phrases
- If you accidentally use French, correct it immediately
- All text must be in English, period."""

    if type_contenu == "priere":
        if langue == "en":
            return f"""You are a Protestant Christian author writing a prayer.
Write chapter {numero} of {total} of a long Christian prayer about: "{sujet}"
Chapter title: {titre}

CRITICAL INSTRUCTION FOR CHAPTER 1:
- Start with a STRONG HOOK: a surprising question, shocking statistic, or compelling anecdote
- Make the first 3 sentences irresistible to keep viewers watching

Rules:
- Write ONLY in English
- Exactly {mots_cible} words
- Oral style, flowing, spoken directly to God
- No Catholic symbols, no saints, no Virgin Mary
- NEVER repeat ideas from previous chapters
- No titles, no markdown, continuous text only
Write directly:"""
        else:
            return f"""Tu es un auteur chretien protestant qui ecrit une priere.
Ecris le chapitre {numero} sur {total} d'une longue priere chretienne sur : "{sujet}"
Titre du chapitre : {titre}

CRITICAL INSTRUCTION FOR CHAPTER 1:
- Start with a PROFESSIONAL HOOK: start with a prayer address or a biblical truth
- Make the first 3 sentences clear and spiritually meaningful
- Avoid personal anecdotes or specific family stories
- Focus on PRAYER FOR others in similar situations

INSTRUCTION CRITIQUE POUR LE CHAPITRE 1:
- Commencer par une ACCROCHE PROFESSIONNELLE: une adresse a Dieu ou une verite biblique
- Faire en sorte que les 3 premieres phrases soient claires et spirituellement significatives
- Eviter les anecdotes personnelles ou des histoires de famille specifiques
- Se concentrer sur la PRIERE POUR les autres dans des situations similaires

{consigne_langue}

Regles specifiques pour les prières :
- Ecris UNIQUEMENT en francais
- Exactement {mots_cible} mots
- Style oral, fluide, parle directement a Dieu
- INTERCESSION PRIORAIRE : Prier POUR les autres avant de prier pour soi
- Prier pour des personnes qui vivent des situations SPECIFIQUES (maladie, dispute, deuil, perte d emploi)
- NE JAMAIS raconter des anecdotes personnelles (ex: "ma femme", "mon fils malade", "nous avons dispute")
- Utiliser le language de l intercession: "Seigneur, je prie pour ceux qui...", "Pareils aux personnes qui...", "Protège ceux qui..."
- Pas de symboles catholiques, pas de saints, pas de vierge Marie
- NE REPETE JAMAIS les idees des chapitres precedents
- Pas de titres, pas de markdown, texte continu uniquement
Ecris directement :"""

    elif type_contenu == "storytelling":
        if langue == "en":
            return f"""You are a professional storyteller and narrator.
Write chapter {numero} of {total} of an engaging story about: "{sujet}"
Chapter title: {titre}

CRITICAL INSTRUCTION FOR CHAPTER 1:
- Start with a STRONG HOOK: a surprising question, shocking fact, or compelling anecdote
- Make the first 3 sentences irresistible to keep viewers watching

Rules:
- Write ONLY in English
- Exactly {mots_cible} words
- Narrative style, immersive, with vivid descriptions
- Create characters, emotions, tension, and atmosphere
- Each chapter must advance the story
- NEVER repeat scenes or ideas from previous chapters
- No titles, no markdown, continuous narrative text only
Write directly:"""
        else:
            return f"""Tu es un narrateur professionnel et conteur d'histoires.
Ecris le chapitre {numero} sur {total} d'une histoire captivante sur : "{sujet}"
Titre du chapitre : {titre}

INSTRUCTION CRITIQUE POUR LE CHAPITRE 1:
- Commence par une ACCROCHE FORTHE: une question surprenante, un fait choquant, ou une anecdote captivante
- Fais en sorte que les 3 premieres phrases soient irresistibles pour garder les spectateurs attentifs

{consigne_langue}

Regles :
- Ecris UNIQUEMENT en francais
- Exactement {mots_cible} mots
- Style narratif, immersif, avec des descriptions vivantes
- Cree des personnages, des emotions, de la tension et de l'atmosphere
- Chaque chapitre doit faire avancer l'histoire
- NE REPETE JAMAIS des scenes ou des idees des chapitres precedents
- Pas de titres, pas de markdown, texte narratif continu uniquement
Ecris directement :"""

    else:
        # general
        if langue == "en":
            return f"""You are a professional content creator for YouTube.
Write chapter {numero} of {total} of an engaging video script about: "{sujet}"
Chapter title: {titre}

CRITICAL INSTRUCTION FOR CHAPTER 1:
- Start with a STRONG HOOK: a surprising question, shocking statistic, or compelling anecdote
- Make the first 3 sentences irresistible to keep viewers watching

Rules:
- Write ONLY in English
- Exactly {mots_cible} words
- Engaging, clear, and informative style
- NEVER repeat ideas from previous chapters
- No titles, no markdown, continuous text only
Write directly:"""
        else:
            return f"""Tu es un createur de contenu professionnel pour YouTube.
Ecris le chapitre {numero} sur {total} d'un script video captivant sur : "{sujet}"
Titre du chapitre : {titre}

INSTRUCTION CRITIQUE POUR LE CHAPITRE 1:
- Commence par une ACCROCHE FORTHE: une question surprenante, une statistique choc, ou une anecdote captivante
- Fais en sorte que les 3 premieres phrases soient irresistibles pour garder les spectateurs attentifs

{consigne_langue}

Regles :
- Ecris UNIQUEMENT en francais
- Exactement {mots_cible} mots
- Style engageant, clair et informatif
- NE REPETE JAMAIS les idees des chapitres precedents
- Pas de titres, pas de markdown, texte continu uniquement
Ecris directement :"""

def get_prompt_plan(type_contenu, sujet, nb_chapitres, langue):
    if type_contenu == "priere":
        if langue == "en":
            return f"""You are a Protestant Christian author.
Create a plan of {nb_chapitres} DIFFERENT chapters for a Christian prayer about: "{sujet}"
Each chapter must cover a UNIQUE aspect: praise, confession, intercession, thanksgiving, etc.
Reply ONLY with valid JSON:
{{"chapitres": ["Title 1", "Title 2", "Title 3"]}}"""
        else:
            return f"""Tu es un auteur chretien protestant.
Cree un plan de {nb_chapitres} chapitres DIFFERENTS pour une priere chretienne sur : "{sujet}"
Chaque chapitre doit couvrir un aspect UNIQUE : louange, confession, intercession, action de grace, etc.
Reponds UNIQUEMENT avec un JSON valide :
{{"chapitres": ["Titre 1", "Titre 2", "Titre 3"]}}"""

    elif type_contenu == "storytelling":
        if langue == "en":
            return f"""You are a professional storyteller.
Create a plan of {nb_chapitres} chapters for an engaging story about: "{sujet}"
The chapters must follow a narrative arc: introduction, rising action, climax, resolution.
Each chapter must be a unique and essential part of the story.
Reply ONLY with valid JSON:
{{"chapitres": ["Chapter title 1", "Chapter title 2", "Chapter title 3"]}}"""
        else:
            return f"""Tu es un narrateur professionnel.
Cree un plan de {nb_chapitres} chapitres pour une histoire captivante sur : "{sujet}"
Les chapitres doivent suivre un arc narratif : introduction, montee en tension, climax, resolution.
Chaque chapitre doit etre une partie unique et essentielle de l'histoire.
Reponds UNIQUEMENT avec un JSON valide :
{{"chapitres": ["Titre chapitre 1", "Titre chapitre 2", "Titre chapitre 3"]}}"""

    else:
        if langue == "en":
            return f"""You are a YouTube content creator.
Create a plan of {nb_chapitres} chapters for an engaging video about: "{sujet}"
Each chapter must cover a different and unique aspect of the topic.
Reply ONLY with valid JSON:
{{"chapitres": ["Title 1", "Title 2", "Title 3"]}}"""
        else:
            return f"""Tu es un createur de contenu YouTube.
Cree un plan de {nb_chapitres} chapitres pour une video captivante sur : "{sujet}"
Chaque chapitre doit couvrir un aspect different et unique du sujet.
Reponds UNIQUEMENT avec un JSON valide :
{{"chapitres": ["Titre 1", "Titre 2", "Titre 3"]}}"""

def appeler_ollama(prompt, modele=None, temperature=0.8):
    import sys
    sys.path.insert(0, "C:\\StudioIA\\modules\\brain")
    from model_selector import choisir_meilleur_modele
    if modele is None:
        modele = choisir_meilleur_modele()
    response = requests.post("http://localhost:11434/api/generate", json={
        "model": modele,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": temperature,
            "repeat_penalty": 1.3,
            "repeat_last_n": 128
        }
    })
    return response.json()["response"], modele

def generer_plan(sujet, nb_chapitres, type_contenu, langue):
    prompt = get_prompt_plan(type_contenu, sujet, nb_chapitres, langue)
    # Qwen2.5 pour le plan (meilleur en structure)
    texte, _ = appeler_ollama(prompt, modele="qwen2.5:7b", temperature=0.7)
    debut = texte.find("{")
    fin = texte.rfind("}") + 1
    return json.loads(texte[debut:fin])

def generer_chapitre(sujet, numero, total, titre, mots_cible, type_contenu, langue):
    prompt = get_prompt_chapitre(type_contenu, sujet, numero, total, titre, mots_cible, langue)
    response = requests.post("http://localhost:11434/api/generate", json={
        "model": "mistral",
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.8,
            "repeat_penalty": 1.3,
            "repeat_last_n": 128
        }
    })
    return response.json()["response"]

def calculer_nb_chapitres(duree_minutes):
    if duree_minutes <= 15:
        return 5
    elif duree_minutes <= 30:
        return 8
    elif duree_minutes <= 60:
        return 15
    elif duree_minutes <= 90:
        return 20
    else:
        return 25

def calculer_mots_par_chapitre(duree_minutes, nb_chapitres):
    # 130 mots/minute mais on demande 20% de plus pour compenser
    # le fait que lIA genere souvent moins que demande
    mots_total = duree_minutes * 130 * 1.2
    return int(mots_total // nb_chapitres)

def main():
    project_path = sys.argv[1]
    config = lire_json("C:\\StudioIA\\config.json")
    project = lire_json(os.path.join(project_path, "project.json"))

    sujet        = project["sujet"]
    langue       = project.get("langue", "fr")
    type_contenu = project.get("type_contenu", "general")
    duree        = config.get("target_duration_minutes", 30)
    nb_chapitres = calculer_nb_chapitres(duree)

    mots_par_ch  = calculer_mots_par_chapitre(duree, nb_chapitres)

    log(f"Sujet        : {sujet}")
    log(f"Type         : {type_contenu}")
    log(f"Langue       : {langue}")
    log(f"Duree cible  : {duree} minutes")
    log(f"Mots/chapitre: {mots_par_ch}")

    ecrire_json(os.path.join(project_path, "project.json"),
        {**project, "etapes": {**project["etapes"], "script": "en_cours"}})

    log("Generation du plan...")
    plan = generer_plan(sujet, nb_chapitres, type_contenu, langue)
    titres = plan["chapitres"]
    log(f"Plan genere : {len(titres)} chapitres")

    script_complet = ""
    chapitres_data = []

    for i, titre in enumerate(titres, 1):
        ch_file = os.path.join(project_path, "chapters", f"ch{i:02d}.txt")

        if os.path.exists(ch_file):
            log(f"Chapitre {i} deja existe, on saute.")
            with open(ch_file, "r", encoding="utf-8") as f:
                texte = f.read()
        else:
            log(f"Generation chapitre {i}/{len(titres)} : {titre}")
            texte = generer_chapitre(sujet, i, len(titres), titre,
                                     mots_par_ch, type_contenu, langue)
            nb_mots = len(texte.split())
            with open(ch_file, "w", encoding="utf-8") as f:
                f.write(texte)
            log(f"Chapitre {i} OK ({nb_mots} mots)")

        script_complet += texte + "\n\n"
        chapitres_data.append({
            "id": f"ch{i:02d}",
            "titre": titre,
            "script_file": f"chapters/ch{i:02d}.txt",
            "audio_file":  f"audio/ch{i:02d}.wav",
            "image_file":  "",
            "statut_tts":  "en_attente"
        })

    with open(os.path.join(project_path, "script.txt"), "w", encoding="utf-8") as f:
        f.write(script_complet)

    mots_total    = len(script_complet.split())
    duree_estimee = mots_total / 130
    log(f"Script complet : {mots_total} mots")
    log(f"Duree estimee  : {duree_estimee:.0f} min ({duree_estimee/60:.1f}h)")

    pjson = os.path.join(project_path, "project.json")
    data  = lire_json(pjson)
    data["chapitres"]                    = chapitres_data
    data["etapes"]["script"]             = "termine"
    data["etapes"]["chapitres"]          = "termine"
    data["meta"]["duree_estimee_minutes"] = round(duree_estimee)
    ecrire_json(pjson, data)

    log("Script genere avec succes !")

if __name__ == "__main__":
    main()