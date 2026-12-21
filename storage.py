import os
import sqlite3
from pathlib import Path

path = os.getenv("DB", str(Path(__file__).with_name("match.db")))
# The local test suite always requests an isolated in-memory DB.
url = None if path == ":memory:" else os.getenv("DATABASE_URL")
if url:
    import psycopg
    IntegrityError = psycopg.IntegrityError
else:
    IntegrityError = sqlite3.IntegrityError


def connect():
    if url:
        return psycopg.connect(url, autocommit=True, connect_timeout=10, prepare_threshold=None)
    return sqlite3.connect(path, isolation_level=None)


db = connect()


def q(sql, args=()):
    if url:
        sql = sql.replace("?", "%s").replace("BEGIN IMMEDIATE", "BEGIN")
    return db.execute(sql, args)


def initialize():
    if not url:
        q("pragma journal_mode=WAL")
    q("create table if not exists users(email text primary key,name text,password text,role text)")
    q("create table if not exists sessions(token text primary key,email text,expiry double precision)")
    q("create table if not exists balls(seq integer primary key,data text)")
    q('create table if not exists bets(game integer,innings integer,"over" integer,email text,bucket text,points integer default 0,primary key(game,innings,"over",email))')
    ident = ", rowid bigserial primary key" if url else ""
    q(f"create table if not exists chat(name text,text text{ident})")
