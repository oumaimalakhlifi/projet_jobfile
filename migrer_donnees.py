import csv
import psycopg2

# Connexion a la base de donnees
connexion = psycopg2.connect(
    host="127.0.0.1",
    dbname="jobfile_db",
    user="jobfile_user",
    password="VOTRE_MOT_DE_PASSE"
)
curseur = connexion.cursor()

# On vide la table au cas ou le script serait relance plusieurs fois
curseur.execute("DELETE FROM offres;")

# On lit le CSV et on insere chaque ligne dans la table offres
with open("data/jobs.csv", newline="", encoding="utf-8") as fichier_csv:
    lecteur = csv.DictReader(fichier_csv)
    compteur = 0
    for ligne in lecteur:
        curseur.execute(
            """
            INSERT INTO offres (position, company, location, description)
            VALUES (%s, %s, %s, %s)
            """,
            (ligne["Position"], ligne["Company"], ligne["Location"], ligne["Description"])
        )
        compteur += 1

connexion.commit()
curseur.close()
connexion.close()

print(f"{compteur} offres migrees avec succes vers PostgreSQL.")
