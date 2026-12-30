from database.connection import get_connection

try:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
        AND table_type = 'BASE TABLE'
        ORDER BY table_name;
    """)

    rows = cur.fetchall()

    print("\nTotal tables:", len(rows))
    print("\nTables in Neon database:")

    for row in rows:
        print("-", row[0])

    cur.close()
    conn.close()

except Exception as e:
    print("Error:", e)