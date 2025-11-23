

import hashlib
from cryptography.fernet import Fernet
import base64

# Generate and store key (in production, use environment variables)
KEY = Fernet.generate_key()
fernet = Fernet(KEY)

def hash_data(text: str) -> str:
    """Create a deterministic anonymized identifier for a name."""
    if not text:
        return "ANON_UNKNOWN"
    return "ANON_" + hashlib.sha256(text.encode()).hexdigest()[:8]

def mask_contact(contact: str) -> str:
    if not contact:
        return "XXX-XXX-XXXX"
    # Remove any non-digit characters and keep last 4 digits
    digits = ''.join(filter(str.isdigit, contact))
    if len(digits) >= 4:
        last4 = digits[-4:]
        return "XXX-XXX-" + last4
    return "XXX-XXX-XXXX"

def encrypt_data(text: str) -> str:
    """Encrypt data using Fernet symmetric encryption."""
    if not text:
        return ""
    return fernet.encrypt(text.encode()).decode()

def decrypt_data(encrypted_text: str) -> str:
    """Decrypt data using Fernet symmetric encryption."""
    if not encrypted_text:
        return ""
    try:
        return fernet.decrypt(encrypted_text.encode()).decode()
    except Exception:
        return "[DECRYPTION_FAILED]"

def get_encryption_key() -> str:
    """Get the base64 encoded key for demonstration purposes."""
    return base64.urlsafe_b64encode(KEY).decode()