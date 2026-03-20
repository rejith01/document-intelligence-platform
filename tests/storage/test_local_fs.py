# tests/storage/test_local_fs.py

import os
import tempfile
from pathlib import Path

import pytest

from app.storage.local_fs import LocalFileStorage, StorageIntegrityError


@pytest.fixture()
def storage_dir():
    with tempfile.TemporaryDirectory() as tmp:
        yield tmp


@pytest.fixture()
def storage(storage_dir):
    os.environ["BLOB_STORAGE_PATH"] = storage_dir
    return LocalFileStorage()


def test_same_bytes_same_hash_and_uri(storage):
    data = b"hello world"

    uri1, hash1 = storage.store_bytes(data)
    uri2, hash2 = storage.store_bytes(data)

    assert hash1 == hash2
    assert uri1 == uri2


def test_different_bytes_different_hash(storage):
    data1 = b"hello world"
    data2 = b"hello WORLD"

    uri1, hash1 = storage.store_bytes(data1)
    uri2, hash2 = storage.store_bytes(data2)

    assert hash1 != hash2
    assert uri1 != uri2


def test_blob_written_to_disk(storage, storage_dir):
    data = b"persist me"

    uri, content_hash = storage.store_bytes(data)

    path = Path(storage_dir) / content_hash
    assert path.exists()
    assert path.read_bytes() == data


def test_resolve_uri(storage, storage_dir):
    data = b"resolve me"

    uri, content_hash = storage.store_bytes(data)
    path = storage.resolve_uri(uri)

    assert path == Path(storage_dir) / content_hash
    assert path.read_bytes() == data


def test_integrity_violation_raises(storage, storage_dir):
    data = b"original"

    uri, content_hash = storage.store_bytes(data)
    path = Path(storage_dir) / content_hash

    # Corrupt the blob manually
    path.write_bytes(b"evil mutation")

    with pytest.raises(StorageIntegrityError):
        storage.store_bytes(data)
