
from db_connection import get_db_connection

def test_connection():
    connection = None
    cursor = None

    try:
        print("Connecting to Oracle Database...")

        connection = get_db_connection()

        print("SUCCESS: Connected to Oracle Database!")

        cursor = connection.cursor()

        # Check the number of tables
        cursor.execute("""
            SELECT COUNT(*)
            FROM USER_TABLES
        """)

        table_count = cursor.fetchone()[0]

        print("Number of tables:", table_count)

        # Display project table names
        cursor.execute("""
            SELECT TABLE_NAME
            FROM USER_TABLES
            ORDER BY TABLE_NAME
        """)

        print("\nYour database tables:")

        for row in cursor.fetchall():
            print("-", row[0])

        print("\nOracle connection test completed!")

    except Exception as error:
        print("CONNECTION FAILED!")
        print("Error:", error)

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


if __name__ == "__main__":
    test_connection()
