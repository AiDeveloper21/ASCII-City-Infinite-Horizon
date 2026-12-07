"""Local accounts and progress; standard library only."""
import hashlib
import hmac
import os
from pathlib import Path
import re
import secrets
import sqlite3
import json

ITERATIONS = 600_000


def default_path():
    base = Path(os.environ.get('LOCALAPPDATA', Path.home() / '.local' / 'share'))
    return base / 'ASCII City Infinite Horizon' / 'profiles.sqlite3'


class Store:
    def __init__(self, path=None):
        self.path = Path(path or default_path())
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.execute('PRAGMA foreign_keys = ON')
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY, username TEXT NOT NULL COLLATE NOCASE UNIQUE,
            salt BLOB NOT NULL, digest BLOB NOT NULL, iterations INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS progress (
            account_id INTEGER PRIMARY KEY REFERENCES accounts(id),
            data TEXT NOT NULL, updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        ''')

    @staticmethod
    def hash_password(password, salt, iterations=ITERATIONS):
        return hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, iterations)

    def register(self, username, password):
        username = username.strip()
        if not re.fullmatch(r'[A-Za-z0-9_]{3,24}', username):
            raise ValueError('Use 3–24 letters, numbers or underscores for your username.')
        if not 8 <= len(password) <= 128:
            raise ValueError('Your password must have 8–128 characters.')
        salt = secrets.token_bytes(16)
        digest = self.hash_password(password, salt)
        try:
            with self.db:
                cur = self.db.execute('INSERT INTO accounts(username,salt,digest,iterations) VALUES (?,?,?,?)',
                                      (username, salt, digest, ITERATIONS))
            return cur.lastrowid, username
        except sqlite3.IntegrityError:
            raise ValueError('That username is already registered.') from None

    def login(self, username, password):
        row = self.db.execute('SELECT id,username,salt,digest,iterations FROM accounts WHERE username=?',
                              (username.strip(),)).fetchone()
        if row and len(password) <= 128 and hmac.compare_digest(row[3], self.hash_password(password,row[2],row[4])):
            return row[0], row[1]
        raise ValueError('Incorrect username or password.')

    def load(self, account_id):
        row = self.db.execute('SELECT data FROM progress WHERE account_id=?', (account_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def save(self, account_id, data):
        with self.db:
            self.db.execute('''INSERT INTO progress(account_id,data) VALUES (?,?)
                ON CONFLICT(account_id) DO UPDATE SET data=excluded.data, updated=CURRENT_TIMESTAMP''',
                (account_id, json.dumps(data, allow_nan=False)))

    def close(self):
        self.db.close()
