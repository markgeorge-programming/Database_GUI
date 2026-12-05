from database import get_connection

conn = get_connection()
cursor = conn.cursor()
cursor.execute("SELECT COUNT(*) FROM Books;")
print("Books in database:", cursor.fetchone()[0])
cursor.close()
conn.close()