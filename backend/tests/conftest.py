"""
Shared test setup.

The automated suite must never touch a real database. Environment variables
take precedence over backend/.env, so pointing DATABASE_URL at an unreachable
placeholder *before* app.config is imported makes any accidental query fail
fast instead of reaching Neon.
"""
import os

os.environ["DATABASE_URL"] = "postgresql://test:test@127.0.0.1:1/ctrack_test"
os.environ["SECRET_KEY"] = "test-secret-key-" + "x" * 32
