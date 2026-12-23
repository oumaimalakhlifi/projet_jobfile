import docx
import pdfplumber
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import psycopg2

def extraire_texte_docx(chemin_fichier):
    """Lit un fichier .docx et retourne tout son texte."""
    document = docx.Document(chemin_fichier)
    texte = " ".join([paragraphe.text for paragraphe in document.paragraphs])
    return texte


def extraire_texte_pdf(chemin_fichier):
    """Lit un fichier .pdf et retourne tout son texte."""
    texte = ""
    with pdfplumber.open(chemin_fichier) as pdf:
        for page in pdf.pages:
            page_texte = page.extract_text()
            if page_texte:
                texte += page_texte + " "
    return texte


def extraire_texte_cv(chemin_fichier):
    """Choisit automatiquement la bonne methode selon l'extension du fichier."""
    if chemin_fichier.endswith(".docx"):
        return extraire_texte_docx(chemin_fichier)
    elif chemin_fichier.endswith(".pdf"):
        return extraire_texte_pdf(chemin_fichier)
    else:
        raise ValueError("Format non supporte. Utilisez un fichier .docx ou .pdf")



def charger_offres_depuis_bdd():
    """Se connecte a PostgreSQL et recupere toutes les offres sous forme de DataFrame."""
    connexion = psycopg2.connect(
        host="127.0.0.1",
        dbname="jobfile_db",
        user="jobfile_user",
        password="VOTRE_MOT_DE_PASSE"
    )
    offres = pd.read_sql("SELECT id, position AS \"Position\", company AS \"Company\", location AS \"Location\", description AS \"Description\" FROM offres;", connexion)
    connexion.close()
    return offres


def trouver_offres_similaires(texte_cv, nb_resultats=5):
    """
    Compare le texte du CV avec toutes les offres de la base de donnees
    et retourne les 'nb_resultats' offres les plus proches.
    """
    offres = charger_offres_depuis_bdd()

    # On combine tous les textes des offres avec le CV dans une seule liste
    # pour que TF-IDF les compare tous ensemble
    textes_offres = offres["Description"].tolist()
    tous_les_textes = [texte_cv] + textes_offres

    # TF-IDF transforme le texte en vecteurs numeriques
    vectoriseur = TfidfVectorizer(stop_words="english")
    matrice_tfidf = vectoriseur.fit_transform(tous_les_textes)

    # On compare le CV (premiere ligne) avec toutes les offres (les suivantes)
    scores_similarite = cosine_similarity(matrice_tfidf[0:1], matrice_tfidf[1:])[0]

    # On ajoute le score a chaque offre et on trie du meilleur au moins bon
    offres["score"] = scores_similarite
    offres_triees = offres.sort_values(by="score", ascending=False)

    return offres_triees.head(nb_resultats)
