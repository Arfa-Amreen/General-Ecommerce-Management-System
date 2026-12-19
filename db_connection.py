
import os
import oracledb
from dotenv import load_dotenv
from pathlib import Path

# Find the project directory
BASE_DIR = Path(__file__).resolve().parent

# Load the .env file from the project directory
load_dotenv(BASE_DIR / ".env", override=True)


def get_db_connection():

    # Read database credentials
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")
    db_dsn = os.getenv("DB_DSN")

    # Check whether credentials are available
    if not db_user or not db_password or not db_dsn:
        raise ValueError(
            "Database credentials are missing. "
            "Please check your .env file."
        )

    # Connect to Oracle
    connection = oracledb.connect(
        user=db_user,
        password=db_password,
        dsn=db_dsn
    )

    return connection
