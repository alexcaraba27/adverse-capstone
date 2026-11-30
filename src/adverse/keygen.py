"""Print a new Ed25519 signing key for your .env file.

Usage: python -m adverse.keygen
"""

from adverse.seal import generate_key_seed

if __name__ == "__main__":
    print(f"ADVERSE_SIGNING_KEY={generate_key_seed()}")
