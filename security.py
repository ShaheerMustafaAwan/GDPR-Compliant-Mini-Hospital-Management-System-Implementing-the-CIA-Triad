import hashlib
from msilib import text
import token
from cryptography.fernet import Fernet

# NOTE: In production, store the key safely (env var). For assignment, we generate and keep it here.
KEY = Fernet.generate_key()
fernet = Fernet(KEY)

def hash_data(text: str) -> str:
  """Create a deterministic anonymized identifier for a name."""
  return "ANON_" + hashlib.sha256(text.encode()).hexdigest()[:8]

def mask_contact(contact: str) -> str:
  if not contact:
    return contact
  # Keep last 4 digits
  last4 = contact[-4:]
  return "XXX-XXX-" + last4

def encrypt_data(text: str) -> str:
  return fernet.encrypt(text.encode()).decode()

def decrypt_data(token: str) -> str:
  return fernet.decrypt(token.encode()).decode()