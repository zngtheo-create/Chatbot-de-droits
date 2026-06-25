import psycopg2

conn = psycopg2.connect(
    host = "localhost",
    database = "droitbot_db",
    user = "postgres",
    password = " "
)
cursor = conn.cursor()

print("Connexion à la base de données réussie !")