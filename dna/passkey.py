"""Passkey (WebAuthn) sign-in for the gateway. Only the public key of each passkey is stored here.

First passkey: open a short setup window on the server with
    python3 -m dna.passkey open-setup --dir ~/.local/share/personal-dna/auth
then press "Create passkey" on the secure address. The window closes after 30 minutes or as soon as
the first passkey exists. Later passkeys can be added only from a signed-in session.
"""

import argparse
import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, padding, rsa

SESSION_SECONDS = 12 * 3600
CHALLENGE_SECONDS = 300
COOKIE = "dna_session"


def b64u(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def unb64u(text):
    if not isinstance(text, str) or len(text) > 20_000:
        raise ValueError("Bad encoding.")
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


# ---------------------------------------------------------------- minimal CBOR (definite lengths only)

def cbor_decode(data, offset=0, depth=0):
    if depth > 16 or offset >= len(data):
        raise ValueError("Bad CBOR.")
    first = data[offset]
    major, info = first >> 5, first & 31
    offset += 1
    if info < 24:
        value = info
    elif info in (24, 25, 26, 27):
        size = 1 << (info - 24)
        if offset + size > len(data):
            raise ValueError("Bad CBOR.")
        value = int.from_bytes(data[offset:offset + size], "big")
        offset += size
    else:
        raise ValueError("Unsupported CBOR.")
    if major == 0:
        return value, offset
    if major == 1:
        return -1 - value, offset
    if major in (2, 3):
        if offset + value > len(data):
            raise ValueError("Bad CBOR.")
        chunk = data[offset:offset + value]
        return (bytes(chunk) if major == 2 else chunk.decode("utf-8")), offset + value
    if major == 4:
        items = []
        for _ in range(value):
            item, offset = cbor_decode(data, offset, depth + 1)
            items.append(item)
        return items, offset
    if major == 5:
        result = {}
        for _ in range(value):
            key, offset = cbor_decode(data, offset, depth + 1)
            result[key], offset = cbor_decode(data, offset, depth + 1)
        return result, offset
    if major == 7 and info in (20, 21, 22):
        return {20: False, 21: True, 22: None}[info], offset
    raise ValueError("Unsupported CBOR.")


def cose_to_key(cose):
    kty, alg = cose.get(1), cose.get(3)
    if kty == 2 and alg == -7 and cose.get(-1) == 1:
        x, y = cose[-2], cose[-3]
        return ec.EllipticCurvePublicNumbers(int.from_bytes(x, "big"), int.from_bytes(y, "big"), ec.SECP256R1()).public_key(), alg
    if kty == 3 and alg == -257:
        return rsa.RSAPublicNumbers(int.from_bytes(cose[-2], "big"), int.from_bytes(cose[-1], "big")).public_key(), alg
    if kty == 1 and alg == -8 and cose.get(-1) == 6:
        return ed25519.Ed25519PublicKey.from_public_bytes(cose[-2]), alg
    raise ValueError("This passkey type isn't supported.")


def verify_signature(key_der, alg, signature, message):
    key = serialization.load_der_public_key(key_der)
    try:
        if alg == -7:
            key.verify(signature, message, ec.ECDSA(hashes.SHA256()))
        elif alg == -257:
            key.verify(signature, message, padding.PKCS1v15(), hashes.SHA256())
        elif alg == -8:
            key.verify(signature, message)
        else:
            return False
    except InvalidSignature:
        return False
    return True


def parse_auth_data(data, rp_id, require_credential=False):
    if len(data) < 37 or not hmac.compare_digest(data[:32], hashlib.sha256(rp_id.encode()).digest()):
        raise ValueError("The passkey belongs to a different site.")
    flags = data[32]
    if not flags & 0x01 or not flags & 0x04:
        raise ValueError("The passkey needs Face ID, Touch ID or your device PIN.")
    result = {"flags": flags, "sign_count": int.from_bytes(data[33:37], "big")}
    if require_credential:
        if not flags & 0x40 or len(data) < 55:
            raise ValueError("The passkey didn't return a key.")
        length = int.from_bytes(data[53:55], "big")
        credential_id = data[55:55 + length]
        cose, _ = cbor_decode(data, 55 + length)
        if len(credential_id) != length or not isinstance(cose, dict):
            raise ValueError("The passkey key is malformed.")
        result["credential_id"], result["cose"] = credential_id, cose
    return result


# ---------------------------------------------------------------- store and sessions

class PasskeyStore:
    def __init__(self, directory, origin):
        self.directory = Path(directory)
        self.origin = origin
        self.rp_id = origin.split("://", 1)[1].split(":", 1)[0].split("/", 1)[0]
        self.lock = threading.Lock()
        self.challenges = {}
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not (self.directory / "passkeys.json").exists():
            self._save({"secret": secrets.token_hex(32), "user_id": b64u(secrets.token_bytes(16)), "credentials": []})

    def _load(self):
        return json.loads((self.directory / "passkeys.json").read_text())

    def _save(self, document):
        path = self.directory / "passkeys.json"
        temporary = path.with_suffix(".tmp")
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as handle:
            json.dump(document, handle)
        os.replace(temporary, path)

    def registered(self):
        return bool(self._load()["credentials"])

    # When locked, no passkey can be added from the browser at all, not even while signed in.
    # Only someone with shell access to the server can unlock it.
    def locked(self):
        return bool(self._load().get("locked"))

    def set_locked(self, value):
        with self.lock:
            document = self._load()
            document["locked"] = bool(value)
            self._save(document)
        if value:
            self.close_setup_window()

    # sessions: "expiry.signature", signed with the server secret
    def make_session(self):
        expiry = str(int(time.time()) + SESSION_SECONDS)
        signature = hmac.new(bytes.fromhex(self._load()["secret"]), expiry.encode(), hashlib.sha256).hexdigest()
        return f"{expiry}.{signature}"

    def valid_session(self, token):
        if not token or token.count(".") != 1:
            return False
        expiry, signature = token.split(".")
        if not expiry.isdecimal() or int(expiry) < time.time():
            return False
        expected = hmac.new(bytes.fromhex(self._load()["secret"]), expiry.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(signature, expected)

    def sign_out_everywhere(self):
        with self.lock:
            document = self._load()
            document["secret"] = secrets.token_hex(32)
            self._save(document)

    # challenges are single use and short-lived
    def new_challenge(self, purpose):
        challenge = secrets.token_bytes(32)
        now = time.time()
        with self.lock:
            self.challenges = {key: value for key, value in self.challenges.items() if value[1] > now}
            if len(self.challenges) > 50:
                self.challenges.clear()
            self.challenges[b64u(challenge)] = (purpose, now + CHALLENGE_SECONDS)
        return b64u(challenge)

    def take_challenge(self, client_data, kind, purpose):
        if client_data.get("type") != kind or client_data.get("origin") != self.origin or client_data.get("crossOrigin"):
            raise ValueError("The passkey answer doesn't match this site.")
        with self.lock:
            stored = self.challenges.pop(client_data.get("challenge", ""), None)
        if stored is None or stored[0] != purpose or stored[1] < time.time():
            raise ValueError("The sign-in request expired. Try again.")

    # setup window for the first passkey: opened on the server, closes by itself or once a passkey exists
    def open_setup_window(self, minutes=30):
        record = {"open_until": int(time.time()) + minutes * 60}
        path = self.directory / "setup.json"
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as handle:
            json.dump(record, handle)
        return record["open_until"]

    def setup_open(self):
        path = self.directory / "setup.json"
        try:
            record = json.loads(path.read_text())
        except (OSError, ValueError):
            return False
        if self.registered() or self.locked() or not isinstance(record.get("open_until"), int) or record["open_until"] < time.time():
            path.unlink(missing_ok=True)
            return False
        return True

    def close_setup_window(self):
        (self.directory / "setup.json").unlink(missing_ok=True)

    # WebAuthn ceremonies
    def registration_options(self):
        document = self._load()
        if document.get("locked"):
            raise ValueError("Adding passkeys is locked.")
        return {
            "challenge": self.new_challenge("register"),
            "rp": {"id": self.rp_id, "name": "Personal DNA"},
            "user": {"id": document["user_id"], "name": "personal-dna", "displayName": "Personal DNA owner"},
            "pubKeyCredParams": [{"type": "public-key", "alg": alg} for alg in (-7, -8, -257)],
            "authenticatorSelection": {"residentKey": "required", "requireResidentKey": True, "userVerification": "required"},
            "attestation": "none",
            "excludeCredentials": [{"type": "public-key", "id": item["id"]} for item in document["credentials"]],
            "timeout": CHALLENGE_SECONDS * 1000,
        }

    def register(self, client_data_json, attestation_object, name):
        if self.locked():
            raise ValueError("Adding passkeys is locked.")
        client_data = json.loads(client_data_json)
        self.take_challenge(client_data, "webauthn.create", "register")
        attestation, _ = cbor_decode(attestation_object)
        if not isinstance(attestation, dict) or not isinstance(attestation.get("authData"), bytes):
            raise ValueError("The passkey answer is malformed.")
        parsed = parse_auth_data(attestation["authData"], self.rp_id, require_credential=True)
        key, alg = cose_to_key(parsed["cose"])
        der = key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
        with self.lock:
            document = self._load()
            credential_id = b64u(parsed["credential_id"])
            if any(item["id"] == credential_id for item in document["credentials"]):
                raise ValueError("This passkey is already registered.")
            document["credentials"].append({"id": credential_id, "key": b64u(der), "alg": alg,
                                            "sign_count": parsed["sign_count"], "name": name[:60],
                                            "created": time.strftime("%Y-%m-%d %H:%M")})
            self._save(document)

    def login_options(self):
        return {"challenge": self.new_challenge("login"), "rpId": self.rp_id, "allowCredentials": [],
                "userVerification": "required", "timeout": CHALLENGE_SECONDS * 1000}

    def login(self, credential_id, client_data_json, authenticator_data, signature):
        client_data = json.loads(client_data_json)
        self.take_challenge(client_data, "webauthn.get", "login")
        parsed = parse_auth_data(authenticator_data, self.rp_id)
        with self.lock:
            document = self._load()
            item = next((entry for entry in document["credentials"] if entry["id"] == credential_id), None)
            if item is None:
                raise ValueError("This passkey isn't registered here.")
            message = authenticator_data + hashlib.sha256(client_data_json).digest()
            if not verify_signature(unb64u(item["key"]), item["alg"], signature, message):
                raise ValueError("The passkey signature is invalid.")
            if parsed["sign_count"] and item["sign_count"] and parsed["sign_count"] <= item["sign_count"]:
                raise ValueError("This passkey looks cloned. Sign-in refused.")
            item["sign_count"] = parsed["sign_count"]
            item["last_used"] = time.strftime("%Y-%m-%d %H:%M")
            self._save(document)

    def summary(self):
        return [{"name": item["name"], "created": item["created"], "last_used": item.get("last_used")}
                for item in self._load()["credentials"]]


def main():
    parser = argparse.ArgumentParser(description="Passkey administration for the Personal DNA gateway.")
    parser.add_argument("command", choices=["open-setup", "list", "lock", "unlock", "sign-out-everywhere"])
    parser.add_argument("--minutes", type=int, default=30)
    parser.add_argument("--dir", type=Path, required=True)
    parser.add_argument("--origin", default="https://localhost")
    options = parser.parse_args()
    store = PasskeyStore(options.dir, options.origin)
    if options.command == "open-setup":
        if store.registered() or store.locked():
            parser.error("Locked: adding passkeys is turned off. Run 'unlock' first." if store.locked()
                         else "A passkey already exists. Add more from the Passkeys page while signed in.")
        until = store.open_setup_window(max(1, min(options.minutes, 120)))
        print("Setup open until", time.strftime("%H:%M", time.localtime(until)))
    elif options.command in ("lock", "unlock"):
        store.set_locked(options.command == "lock")
        print("Adding passkeys is", "locked." if options.command == "lock" else "unlocked.")
    elif options.command == "list":
        print(json.dumps(store.summary(), indent=1))
    else:
        store.sign_out_everywhere()
        print("All sessions signed out.")


if __name__ == "__main__":
    main()
