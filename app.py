import os
import psycopg2
from flask import Flask, render_template, request, redirect
from matcher import extraire_texte_cv, trouver_offres_similaires
import logging
logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


@app.route('/')
def accueil():
    return render_template('index.html')


@app.route('/submit', methods=['POST'])
def submit():
    fichier = request.files.get('userfile')

    if not fichier or fichier.filename == '':
        return render_template('index.html', erreur="Aucun fichier selectionne.")

    if not (fichier.filename.endswith('.docx') or fichier.filename.endswith('.pdf')):
        return render_template('index.html', erreur="Format non supporte. Utilisez .docx ou .pdf")

    chemin = os.path.join(app.config['UPLOAD_FOLDER'], fichier.filename)
    fichier.save(chemin)
    logging.info(f"CV recu : {fichier.filename}")

    # Enregistrer le candidat dans la base de donnees
    try:
        connexion = psycopg2.connect(
            host="127.0.0.1",
            dbname="jobfile_db",
            user="jobfile_user",
            password="VOTRE_MOT_DE_PASSE"
        )
        curseur = connexion.cursor()
        curseur.execute(
            "INSERT INTO candidats (cv_filename) VALUES (%s)",
            (fichier.filename,)
        )
        connexion.commit()
        curseur.close()
        connexion.close()
    except Exception as e:
        logging.error(f"Erreur lors de l'enregistrement du candidat : {e}")

    texte_cv = extraire_texte_cv(chemin)

    resultats = trouver_offres_similaires(texte_cv, nb_resultats=5)
    logging.info(f"{len(resultats)} offres recommandees pour {fichier.filename}")

    job_list = resultats.to_dict('records')
    dropdown_locations = sorted(resultats['Location'].unique().tolist())

    return render_template('index.html', job_list=job_list, dropdown_locations=dropdown_locations)

@app.route('/employeur')
def employeur():
    return render_template('employeur.html')


@app.route('/employeur/publier', methods=['POST'])
def publier_offre():
    position = request.form.get('position')
    company = request.form.get('company')
    location = request.form.get('location')
    description = request.form.get('description')

    try:
        connexion = psycopg2.connect(
            host="127.0.0.1",
            dbname="jobfile_db",
            user="jobfile_user",
            password="VOTRE_MOT_DE_PASSE"
        )
        curseur = connexion.cursor()
        curseur.execute(
            "INSERT INTO offres (position, company, location, description) VALUES (%s, %s, %s, %s)",
            (position, company, location, description)
        )
        connexion.commit()
        curseur.close()
        connexion.close()
        message = "Offre publiee avec succes !"
        logging.info(f"Nouvelle offre publiee : {position} chez {company}")
    except Exception as e:
        message = f"Erreur lors de la publication : {e}"
        logging.error(f"Erreur publication offre : {e}")
    return render_template('employeur.html', message=message)















@app.route('/admin')
def admin():
    connexion = psycopg2.connect(
        host="127.0.0.1",
        dbname="jobfile_db",
        user="jobfile_user",
        password="VOTRE_MOT_DE_PASSE"
    )
    curseur = connexion.cursor()

    curseur.execute("SELECT id, position, company, location, date_publication FROM offres ORDER BY id DESC;")
    liste_offres = curseur.fetchall()

    curseur.execute("SELECT id, cv_filename, date_upload FROM candidats ORDER BY id DESC;")
    liste_candidats = curseur.fetchall()

    curseur.close()
    connexion.close()

    return render_template('admin.html', offres=liste_offres, candidats=liste_candidats)


@app.route('/admin/supprimer_offre/<int:offre_id>', methods=['POST'])
def supprimer_offre(offre_id):
    connexion = psycopg2.connect(
        host="127.0.0.1",
        dbname="jobfile_db",
        user="jobfile_user",
        password="VOTRE_MOT_DE_PASSE"
    )
    curseur = connexion.cursor()
    curseur.execute("DELETE FROM offres WHERE id = %s", (offre_id,))
    logging.info(f"Offre supprimee (id={offre_id}) par l'administrateur")
    connexion.commit()
    curseur.close()
    connexion.close()
    return redirect('/admin')
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
