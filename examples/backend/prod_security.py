# Password hashing, API key checks and JWT tokens.
# Standard library: hashlib, hmac, secrets. Plus PyJWT.
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt

# Read the secret from an environment variable. If it is not
# set, this demo makes a random one, so tokens stop working
# when the program restarts. A real app should refuse to start.
# HS256 needs a long key: 32 random bytes is plenty.
JWT_SECRET = os.environ.get("JWT_SECRET") or secrets.token_hex(32)
JWT_ALGORITHM = "HS256"

# Settings for scrypt. Bigger numbers are slower to guess,
# and slower for us too.
SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1


def _scrypt(password, salt):
    # Turn a password and a salt into a fixed-length key.
    # It is slow on purpose.
    return hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=32,
    )


def hash_password(password):
    # Make a new random salt for every password.
    salt = secrets.token_bytes(16)
    key = _scrypt(password, salt)
    # Store the salt and the key together.
    # Never store the password itself.
    return salt.hex() + "$" + key.hex()


def verify_password(password, stored):
    # Split the stored text back into the salt and the old key.
    salt_hex, key_hex = stored.split("$")
    new_key = _scrypt(password, bytes.fromhex(salt_hex))
    # compare_digest takes the same time whether or not the
    # start matches. Attackers learn nothing from the timing.
    return hmac.compare_digest(new_key, bytes.fromhex(key_hex))


def _sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# Store only a hash of each API key. The owner keeps the key.
# Keys are long random strings, so a fast hash such as SHA-256
# is enough for them.
API_KEY_HASHES = {
    _sha256("key-alice-demo"): "alice",
    _sha256("key-bob-demo"): "bob",
}


def owner_for_api_key(api_key):
    # Returns the owner's name, or None if the key is unknown.
    return API_KEY_HASHES.get(_sha256(api_key))


def make_token(username, role, lifetime_seconds=1800):
    # A token is a signed package of facts about the user.
    now = datetime.now(timezone.utc)
    payload = {
        "sub": username,  # sub means "subject": who this is for
        "role": role,
        "exp": now + timedelta(seconds=lifetime_seconds),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def read_token(token):
    # Checks the signature and the expiry time.
    # Raises an error if either one is bad.
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])


if __name__ == "__main__":
    stored = hash_password("correct horse")
    print("Stored text has a salt part:", "$" in stored)
    print("Password is visible in stored text:",
          "correct horse" in stored)
    print("Right password accepted:",
          verify_password("correct horse", stored))
    wrong = verify_password("wrong", stored)
    print("Wrong password accepted:", wrong)
    same = hash_password("correct horse")
    print("Same password, two different hashes:", stored != same)

    token = make_token("alice", "user")
    payload = read_token(token)
    print("Token says:", payload["sub"], payload["role"])

    # A token that expired one minute ago.
    past = datetime.now(timezone.utc) - timedelta(seconds=60)
    old = {"sub": "alice", "role": "user", "exp": past}
    old_token = jwt.encode(old, JWT_SECRET, algorithm=JWT_ALGORITHM)
    try:
        read_token(old_token)
        print("Expired token accepted: yes (bug)")
    except jwt.ExpiredSignatureError:
        print("Expired token: rejected")

    # A token signed with someone else's secret key.
    fake_secret = "someone-elses-secret-key-32-chars-long"
    fake = {"sub": "admin", "role": "admin",
            "exp": past + timedelta(days=9)}
    forged = jwt.encode(fake, fake_secret, algorithm=JWT_ALGORITHM)
    try:
        read_token(forged)
        print("Forged token accepted: yes (bug)")
    except jwt.InvalidTokenError as error:
        print("Forged token rejected by:", type(error).__name__)

    print("API key owner:", owner_for_api_key("key-alice-demo"))
    print("Unknown key owner:", owner_for_api_key("no-such-key"))
