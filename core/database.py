import pyodbc
# from models.models import Connection

def create_db_config(connection):
    print("create_db_config: begin")
    # if not isinstance(connection, Connection):
    #     raise ValueError("connection doit être une instance de Connection")
    return {
        "DRIVER": "{ODBC Driver 18 for SQL Server}",
        "SERVER": str(connection.host),
        "DATABASE": str(connection.database_name),
        "Trusted_Connection": "yes" if connection.trusted_connection else "no",
        "TrustServerCertificate": "yes" if connection.trust_Server_certificate else "no",
        "UID": connection.username if connection.username else "",
        "PWD": connection.password if connection.password else "",
    }

def get_connection(connection):
    db_config = create_db_config(connection)
    conn_str = ";".join([f"{key}={value}" for key, value in db_config.items()])
    return pyodbc.connect(conn_str)

def get_database_schema(connection):
    try:
        with get_connection(connection) as conn, conn.cursor() as cursor:
            schema_info = {}

            cursor.execute("""
                SELECT TABLE_SCHEMA, TABLE_NAME 
                FROM INFORMATION_SCHEMA.TABLES 
                WHERE TABLE_TYPE = 'BASE TABLE'
            """)
            tables = cursor.fetchall()

            if not tables:
                return "Aucune table trouvée dans la base de données."

            for table in tables:
                table_schema, table_name = table[0], table[1]
                cursor.execute(
                    "SELECT COLUMN_NAME, DATA_TYPE FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?", 
                    (table_schema, table_name)
                )
                columns = cursor.fetchall()

                full_table_name = f"{table_schema}.{table_name}"
                schema_info[full_table_name] = {col[0]: col[1] for col in columns}

            return schema_info

    except pyodbc.Error as e:
        return f"Erreur de connexion ou d'exécution SQL : {str(e)}"

def execute_sql_query(sql_query, connection):
    try:
        with get_connection(connection) as conn, conn.cursor() as cursor:
            cursor.execute(sql_query)
            rows = cursor.fetchall()

            if not rows:
                return "Aucune donnée trouvée."
            
            if len(rows) == 1 and len(rows[0]) == 1:
                return rows[0][0]

            results = [dict(zip([column[0] for column in cursor.description], row)) for row in rows]
            return results

    except pyodbc.Error as e:
        return f"Erreur SQL : {str(e)}"


  