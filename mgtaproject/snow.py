import snowflake.connector

conn = snowflake.connector.connect(
    user="BEN26MSH",
    password="your_password_here",
    account="MAB06935",
)

cur = conn.cursor()
cur.execute("SELECT CURRENT_ACCOUNT(), CURRENT_REGION(), CURRENT_VERSION()")
print(cur.fetchall())
cur.close()
conn.close()
