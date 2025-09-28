import secrets
import string

def generate_nonce(length=17):
    # Generate a random string of the specified length using the secrets module
    nonce = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(length))
    
    if not nonce or len(nonce) < 8:
        raise ValueError("Error during nonce creation.")
    
    return nonce

# Example usage
nonce = generate_nonce()
print(nonce)