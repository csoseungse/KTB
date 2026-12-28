"""Provision a local administrator from the operator's terminal only."""
import sqlite3
from contextlib import closing
from getpass import getpass

from pydantic import ValidationError

from .auth import Credentials, add_user
from .repositories.db import DEFAULT_DB, initialize


def main():
    initialize(DEFAULT_DB)
    with closing(sqlite3.connect(DEFAULT_DB)) as db:
        if db.execute("SELECT 1 FROM users WHERE role='admin'").fetchone():
            return
        print("KTB 관리자 설정 / Create local administrator")
        while True:
            name = input("ID (3-64, A-Z a-z 0-9 _ . @ -): ").strip()
            password = getpass("Password (12-128): ")
            if password != getpass("Confirm password: "):
                print("Passwords do not match.")
                continue
            try:
                data = Credentials(username=name, password=password)
                with db:
                    add_user(db, data, role="admin")
                return
            except (ValidationError, sqlite3.IntegrityError):
                print("Invalid credentials or ID already taken.")


if __name__ == "__main__":
    main()
