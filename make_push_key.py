"""Run locally once. Pipe stdout to Set-Clipboard. Never commit the output."""
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, NoEncryption
from base64 import urlsafe_b64encode

if __name__ == '__main__':
    private = ec.generate_private_key(ec.SECP256R1())
    print(urlsafe_b64encode(private.private_bytes(Encoding.DER, PrivateFormat.PKCS8, NoEncryption())).decode())
