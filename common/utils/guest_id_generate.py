import hashlib
import hmac
import secrets
import string

from django.conf import settings

def generate_guest_id():
    chars = string.ascii_letters + string.digits  # A-Z, a-z, 0-9
    return ''.join(secrets.choice(chars) for _ in range(32))

def verify_guest_id(guest_id):
    if not guest_id or ':' not in guest_id:
        return False
        
    random_data, received_hash = guest_id.split(':', 1)
    secret_key = getattr(settings, 'GUEST_SECRET_KEY', 'default-secret-key').encode('utf-8')
    raw_value = random_data.encode('utf-8')
    hmac_obj = hmac.new(secret_key, raw_value, hashlib.sha256)
    expected_hash = hmac_obj.hexdigest()[:32]
    
    return hmac.compare_digest(expected_hash, received_hash)