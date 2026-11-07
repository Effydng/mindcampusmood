"""Configuration for the Peer Support module.

Development and tests use SQLite so the module runs with no setup.
For the real project set DATABASE_URL to the shared MySQL database, e.g.

    mysql+pymysql://user:password@localhost:3306/mindcampus
"""
import os


class Config:
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///peer_support.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False

    # Stress Session Mode: how many days before an exam period starts the
    # mode switches on (can be overridden per exam period in the database).
    DEFAULT_STRESS_LEAD_DAYS = 14

    # Secret used to derive display pseudonyms from anonymous tokens.
    # Change this in production; it is NOT the login secret.
    PSEUDONYM_SALT = os.environ.get("PSEUDONYM_SALT", "dev-only-change-me")


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
