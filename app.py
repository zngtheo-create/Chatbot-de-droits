from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_bcrypt import Bcrypt
import psycopg2, re
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from dotenv import load_dotenv
import google.generativeai as genai
import os

# créer application Flask
app = Flask(__name__)
load_dotenv()
bcrypt = Bcrypt(app)
app.secret_key = "droitbot123"

stop_words = set(stopwords.words('french'))

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

gemini = genai.GenerativeModel("gemini-2.5-flash")

def nettoyer_texte(texte):
    
    

    texte = texte.lower()
    texte = texte.replace("l'", " ")
    texte = texte.replace("d'", " ")
    texte = texte.replace("qu'", " ")

    mots = word_tokenize(texte)

    mots_utiles = []

    for mot in mots:

        if mot.isalnum() and mot not in stop_words:

            mots_utiles.append(mot)

    return mots_utiles

def demander_gemini(question):

    prompt = f"""
Tu es DroitBot, un assistant juridique spécialisé dans le droit burkinabè.

Consignes :

1. Réponds uniquement aux questions juridiques.
2. Si la question ne concerne pas le droit, réponds uniquement :
"Je suis spécialisé uniquement dans le domaine juridique."

3. Si tu connais la réponse, explique-la clairement dans un langage simple.

4. N'invente jamais un article de loi.

5. Si tu ne connais pas le texte officiel, indique :
"Cette réponse est une explication générale et ne remplace pas la consultation d'un texte officiel."

6. Écris ton texte de manière concise et claire.

7. Réponds toujours :
        - en français simple ;
        - sans utiliser Markdown ;
        - sans ** ;
        - sans # ;
        - sans tableaux ;
        - avec des phrases courtes et des listes simples si nécessaire.

Question :
{question}
"""

    try:
        response = gemini.generate_content(prompt)
        return response.text

    except Exception:
        return "Impossible de contacter Gemini."

# page principale
@app.route("/")
def home():
   return render_template("index.html")


# por la connexion et linscription

@app.route("/inscription", methods=["GET", "POST"])
def inscription():

    if request.method == "POST":

        nom = request.form["nom"].strip()
        prenom = request.form["prenom"].strip()
        email = request.form["email"].strip().lower()

        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        # Vérification des mots de passe

        if password != confirm_password:

            flash("Les mots de passe ne correspondent pas.", "error")

            return redirect(url_for("inscription"))

        # Vérification de la force du mot de passe

        regex = r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&.#_-]).{8,}$"

        if not re.match(regex, password):

            flash("Mot de passe trop faible.", "error")

            return redirect(url_for("inscription"))

        password_hash = bcrypt.generate_password_hash(password).decode("utf-8")

        conn = psycopg2.connect(
            host="localhost",
            database="droitbot_db",
            user="postgres",
            password="admin123"
        )

        cur = conn.cursor()

        # Vérifier si le mail existe

        cur.execute("""
        SELECT id
        FROM utilisateurs
        WHERE email=%s
        """,(email,))

        if cur.fetchone():

            cur.close()
            conn.close()

            flash("Cette adresse e-mail est déjà utilisée.", "error")

            return redirect(url_for("inscription"))

        # Enregistrement

        cur.execute("""
        INSERT INTO utilisateurs
        (nom,prenom,email,password)
        VALUES(%s,%s,%s,%s)
        """,(nom,prenom,email,password_hash))

        conn.commit()

        cur.close()
        conn.close()

        flash("Compte créé avec succès. Vous pouvez vous connecter.", "success")

        return redirect(url_for("connexion"))

    return render_template("inscription.html")


@app.route("/connexion", methods=["GET", "POST"])
def connexion():

    if request.method == "POST":

        email = request.form["email"].strip().lower()
        password = request.form["password"]

        conn = psycopg2.connect(
            host="localhost",
            database="droitbot_db",
            user="postgres",
            password="admin123"
        )

        cur = conn.cursor()

        cur.execute("""
        SELECT id,nom,password
        FROM utilisateurs
        WHERE email=%s
        """,(email,))

        utilisateur = cur.fetchone()

        cur.close()
        conn.close()

        if utilisateur is None:

            flash("Adresse e-mail ou mot de passe incorrect.", "error")

            return redirect(url_for("connexion"))

        user_id = utilisateur[0]
        nom = utilisateur[1]
        password_hash = utilisateur[2]

        if not bcrypt.check_password_hash(password_hash,password):

            flash("Adresse e-mail ou mot de passe incorrect.", "error")

            return redirect(url_for("connexion"))

        session["user_id"] = user_id
        session["nom"] = nom

        flash(f"Bienvenue {nom} !", "success")

        return redirect(url_for("acceuil"))

    return render_template("connexion.html")

@app.route("/acceuil")
def acceuil():
    if "user_id" not in session:
        return redirect(url_for("connexion"))
    

    if "messages" not in session:
        session["messages"] = [
            {
                "role": "bot",
                "text": "👋 Bonjour et bienvenue sur DroitBot."
            }
        ]

    messages = session["messages"]

    conn = psycopg2.connect(
        host="localhost",
        database="droitbot_db",
        user="postgres",
        password="admin123"
    )

    cur = conn.cursor()

    cur.execute("""
        SELECT id, titre
        FROM conversations
        WHERE user_id = %s
        ORDER BY id DESC
        """, (session["user_id"],))

    conversations = cur.fetchall()

    cur.close()
    conn.close()
    print("USER =", session.get("user_id"))
    return render_template(
        "acceuil.html",
        messages=messages,
        conversations=conversations
    )




@app.route("/chat", methods=["POST"])
def chat():


   
    conversation_id = session.get("conversation_id")
    if not conversation_id:
        return redirect(url_for("nouvelle_discussion"))
    if "user_id" not in session:
        return redirect(url_for("connexion"))
    question = request.form["message"].lower().strip()
    mots_question = nettoyer_texte(question)
    numero_article = None

    for mot in question.split():

            if mot.isdigit():

                numero_article = mot
                break

            print("ARTICLE DEMANDE :", numero_article)
            print("QUESTION NLP :", mots_question)






    # Salutations

    if question in ["bonjour", "salut", "bonsoir", "bjr"]:

        reponse =  """
    Bonjour 👋

    Je suis DroitBot, votre assistant juridique.

    Comment puis-je vous aider aujourd'hui ?
    """

    elif question in ["merci", "merci beaucoup"]:

        reponse = """
    Je vous en prie.

    N'hésitez pas à me poser d'autres questions juridiques.
    """

    elif question in ["au revoir", "bye", "a bientot"]:

        reponse = """
    Au revoir 👋

    Merci d'avoir utilisé DroitBot.
    Je reste à votre disposition pour toute autre question juridique.
    """




    conn = psycopg2.connect(
        host="localhost",
        database="droitbot_db",
        user="postgres",
        password="admin123"
    )

    cur = conn.cursor()

    if "reponse" not in locals():
        reponse = None


    # Renommer automatiquement la conversation

    # Renommer automatiquement la conversation

    cur.execute("""
SELECT COUNT(*)
FROM messages
WHERE conversation_id = %s
""", (conversation_id,))

    nb_messages = cur.fetchone()[0]

    if nb_messages == 0:

        titre = question[:40]

        cur.execute("""
    UPDATE conversations
    SET titre = %s
    WHERE id = %s
    """, (titre, conversation_id))

    conn.commit()

    # ==========================
    # RECHERCHE DANS LA TABLE LOIS
    # ==========================

    cur.execute("""
        SELECT mot_cle, reponse
        FROM lois
    """)

    lois = cur.fetchall()

    for mot_cle, texte in lois:

        mot_cle = str(mot_cle).lower().strip()

        if mot_cle in question:

            reponse = texte
            break

   # ==========================
# RECHERCHE DES DEMARCHES ADMINISTRATIVES
# ==========================

        if reponse is None:

            cur.execute("""
            SELECT titre, mot_cle, description, pieces, lieu, delai
            FROM demarches_administratives
            """)

            demarches = cur.fetchall()

            meilleur_score = 0

            for titre, mot_cle, description, pieces, lieu, delai in demarches:

                mots_bdd = nettoyer_texte(mot_cle)

                score = 0

                for mot in mots_question:

                    if mot in mots_bdd:
                        score += 1

                        if score > meilleur_score:

                            meilleur_score = score

                            reponse = f"""
<div class="info-box">
    <h3>📄 {titre}</h3>

    <p><strong>Description :</strong> {description}</p>

    <p><strong>Pièces à fournir :</strong> {pieces}</p>

    <p><strong>Lieu :</strong> {lieu}</p>

    <p><strong>Délai :</strong> {delai}</p>
</div>
"""


# ==========================
# RECHERCHE DANS LES ARTICLES
# ==========================

        if reponse is None: 

            cur.execute("""
        SELECT article, mot_cle, titre, contenu, source
        FROM textes_juridiques
    """)

            articles = cur.fetchall()

    # Recherche d'un numéro d'article dans la question
        

            numero_article = None

            match = re.search(r'\b\d+\b', question)

            if match:
                        numero_article = match.group()

            print("ARTICLE DEMANDE :", numero_article)
            print("ARTICLE DEMANDE :", numero_article)

    # ==========================
    # RECHERCHE PAR ARTICLE
    # ==========================
    if numero_article:

        meilleur_score = 0

        for article, mot_cle, titre, contenu, source in articles:

            article_db = str(article).replace("Art.", "").replace("Article", "").strip()

            if article_db == numero_article:

                texte_complet = f"{titre} {mot_cle}".lower()

                score = 0

                for mot in mots_question:

                    if mot in texte_complet:
                        score += 1

                print("ARTICLE", article_db, "| SCORE =", score)

                if score > meilleur_score:

                    meilleur_score = score

                reponse = f"""
📘 Article {article}

{titre}

{contenu}

Source : {source}
"""

    # ==========================
    # RECHERCHE NLP
    # ==========================

    if reponse is None:

        meilleur_score = 0

        for article, mot_cle, titre, contenu, source in articles:

            mots_cle_bdd = nettoyer_texte(mot_cle)

            score = 0

            for mot in mots_question:

                if mot in mots_cle_bdd:
                    score += 1

                    if score > meilleur_score:

                        meilleur_score = score

                        reponse = f"""
📘 Article {article}

{titre}

{contenu}

Source : {source}
"""

    # ==========================
    # AUCUNE REPONSE
    # ==========================

    if reponse is None:

        reponse = demander_gemini(question)

    

    if conversation_id:

        cur.execute("""
            INSERT INTO messages (
            conversation_id,
            role,
            contenu
        )
        VALUES (%s, %s, %s)
        """, (
         conversation_id,
        "user",
        question
            ))

    cur.execute("""
        INSERT INTO messages (
            conversation_id,
            role,
            contenu
        )
        VALUES (%s, %s, %s)
        """, (
            conversation_id,
        "bot",
        reponse
    ))

    conn.commit()
    cur.close()
    conn.close()

    # ==========================
    # HISTORIQUE
    # ==========================

    if "messages" not in session:
        session["messages"] = []

    session["messages"].append({
        "role": "user",
        "text": question
    })

    session["messages"].append({
        "role": "bot",
        "text": reponse
    })

    print("QUESTION NLP :", mots_question)
    session.modified = True

    return redirect(url_for("acceuil"))



@app.route("/nouvelle_discussion")
def nouvelle_discussion():

    if "user_id" not in session:
        return redirect(url_for("connexion"))

    conn = psycopg2.connect(
        host="localhost",
        database="droitbot_db",
        user="postgres",
        password="admin123"
    )

    cur = conn.cursor()

    cur.execute("""
        INSERT INTO conversations(titre, user_id)
        VALUES(%s, %s)
        RETURNING id
        """, ("Nouvelle discussion", session["user_id"]))

    conversation_id = cur.fetchone()[0]

    conn.commit()

    cur.close()
    conn.close()

    session["conversation_id"] = conversation_id

    session["messages"] = [
        {
            "role": "bot",
            "text": "👋 Bonjour, je suis DroitBot. Comment puis-je vous aider ?"
        }
    ]

    return redirect(url_for("acceuil"))


@app.route("/conversation/<int:id>")
def ouvrir_conversation(id):

    conn = psycopg2.connect(
        host="localhost",
        database="droitbot_db",
        user="postgres",
        password="admin123"
    )

    cur = conn.cursor()

    cur.execute("""
        SELECT role, contenu
        FROM messages
        WHERE conversation_id = %s
        ORDER BY id
    """, (id,))

    donnees = cur.fetchall()

    cur.close()
    conn.close()

    session["conversation_id"] = id

    session["messages"] = []

    for role, contenu in donnees:

        session["messages"].append({
            "role": role,
            "text": contenu
        })

    return redirect(url_for("acceuil"))


@app.route("/supprimer_conversation/<int:id>")
def supprimer_conversation(id):

    conn = psycopg2.connect(
        host="localhost",
        database="droitbot_db",
        user="postgres",
        password="admin123"
    )

    cur = conn.cursor()

    # Supprimer les messages liés
    cur.execute("""
        DELETE FROM messages
        WHERE conversation_id = %s
    """, (id,))

    # Supprimer la conversation
    cur.execute("""
        DELETE FROM conversations
        WHERE id = %s
    """, (id,))

    conn.commit()

    cur.close()
    conn.close()

    return redirect(url_for("acceuil"))

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("connexion"))


@app.route("/profil")
def profil():

    if "user_id" not in session:
        return redirect(url_for("connexion"))

    conn = psycopg2.connect(
        host="localhost",
        database="droitbot_db",
        user="postgres",
        password="admin123"
    )

    cur = conn.cursor()

    cur.execute("""
        SELECT *
        FROM utilisateurs
        WHERE id = %s
    """, (session["user_id"],))

    utilisateur = cur.fetchone()

    cur.close()
    conn.close()

    return render_template(
        "profil.html",
        utilisateur=utilisateur
    )

@app.route("/update_profile", methods=["POST"])
def update_profile():

    if "user_id" not in session:
        return redirect(url_for("connexion"))

    telephone = request.form["telephone"]
    nationalite = request.form["nationalite"]
    adresse = request.form["adresse"]

    conn = psycopg2.connect(
        host="localhost",
        database="droitbot_db",
        user="postgres",
        password="admin123"
    )

    cur = conn.cursor()

    cur.execute("""
    UPDATE utilisateurs
    SET phone = %s,
        nationalite = %s,
        address = %s
    WHERE id = %s
""", (
    telephone,
    nationalite,
    adresse,
    session["user_id"]
))

    conn.commit()

    cur.close()
    conn.close()

    return redirect(url_for("acceuil"))

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("connexion"))

    return render_template("dashboard.html")

# lancer serveur
if __name__ == "__main__":
    app.run(debug=True)