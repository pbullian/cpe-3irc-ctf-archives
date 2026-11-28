"""Vérifie localement une signature détachée ML-DSA-65 avec cryptography 48+."""
import argparse
import hashlib
from pathlib import Path
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PublicKey

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cle", "document", "signature"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    key = serialization.load_pem_public_key(args.cle.read_bytes())
    if not isinstance(key, MLDSA65PublicKey):
        parser.error("Une clé publique ML-DSA-65 est requise.")
    der = key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    print("Empreinte SHA-256 de la clé :", hashlib.sha256(der).hexdigest())
    try:
        key.verify(args.signature.read_bytes(), args.document.read_bytes())
    except InvalidSignature:
        parser.exit(1, "Signature invalide.\n")
    print("Signature valide. Comparez l’empreinte à la référence du greffe.")

if __name__ == "__main__":
    main()
