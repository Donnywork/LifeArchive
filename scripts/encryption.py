"""Protect the entire ZIP, including its filenames and manifest, with AES-256-GCM."""

from contextlib import contextmanager
import getpass
import os
import tempfile
import warnings

# Version 1 fixes the KDF parameters and layout: magic, salt, nonce, tag, ciphertext.
MAGIC = b"LifeArchive\x00\x01"
SALT_SIZE, NONCE_SIZE, TAG_SIZE = 16, 12, 16
HEADER_SIZE = len(MAGIC) + SALT_SIZE + NONCE_SIZE


def password(confirm=False):
    """Never fall back to visible input when the terminal cannot hide a password."""
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            value = getpass.getpass("Backup password: ")
            if not value.strip():
                raise SystemExit("A backup password is required.")
            if confirm and getpass.getpass("Confirm password: ") != value:
                raise SystemExit("Passwords do not match. No backup was created.")
        except (getpass.GetPassWarning, EOFError) as error:
            raise SystemExit("Use an interactive terminal for hidden password input.") from error
        except KeyboardInterrupt as error:
            raise SystemExit("Backup operation cancelled.") from error
    return value.encode("utf-8")


def cipher(header, secret, tag=None):
    # Only encrypted backups need the optional cryptography package.
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

    salt = header[len(MAGIC):-NONCE_SIZE]
    nonce = header[-NONCE_SIZE:]
    # RFC 9106, second recommended profile (64 MiB). Never accept costs from the file.
    key = Argon2id(salt=salt, length=32, iterations=3, lanes=4, memory_cost=65536).derive(secret)
    return Cipher(algorithms.AES256(key), modes.GCM(nonce, tag))


class EncryptedWriter:
    """A non-seekable ZIP destination keeps a plaintext ZIP out of dist/."""

    def __init__(self, target, encryptor):
        self.target = target
        self.encryptor = encryptor

    def write(self, data):
        self.target.write(self.encryptor.update(data))
        return len(data)

    def flush(self):
        self.target.flush()


@contextmanager
def output(path, encrypt):
    if not encrypt:
        yield path
        return
    header = MAGIC + os.urandom(SALT_SIZE + NONCE_SIZE)
    encryptor = cipher(header, password(confirm=True)).encryptor()
    encryptor.authenticate_additional_data(header)
    with path.open("xb") as target:
        target.write(header + bytes(TAG_SIZE))
        yield EncryptedWriter(target, encryptor)
        target.write(encryptor.finalize())
        target.seek(HEADER_SIZE)
        target.write(encryptor.tag)


def is_encrypted(source):
    """Detect the format by its header and leave the stream at the beginning."""
    prefix = source.read(len(MAGIC))
    source.seek(0)
    if prefix == MAGIC:
        return True
    if str(source.name).lower().endswith(".enc") or not prefix.startswith(b"PK\x03\x04"):
        raise SystemExit("Invalid or unsupported backup header.")
    return False


@contextmanager
def verified_input(source, directory):
    if not is_encrypted(source):
        yield source
        return
    from cryptography.exceptions import InvalidTag

    with tempfile.TemporaryFile(dir=directory) as temp:
        header = source.read(HEADER_SIZE)
        tag = source.read(TAG_SIZE)
        if not header.startswith(MAGIC) or len(tag) != TAG_SIZE:
            raise SystemExit("Invalid encrypted backup header.")
        decryptor = cipher(header, password(), tag).decryptor()
        decryptor.authenticate_additional_data(header)
        # Never parse or extract unauthenticated data. This temporary file is private.
        try:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                temp.write(decryptor.update(block))
            temp.write(decryptor.finalize())
        except InvalidTag as error:
            raise SystemExit("Incorrect password or damaged encrypted backup.") from error
        temp.seek(0)
        yield temp
