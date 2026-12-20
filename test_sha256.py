import pytest
from sha256 import sha256, pad, rotr

@pytest.mark.parametrize("message, expected", [
    ("", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
    ("abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
    ("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
     "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"),
])
def test_known_vectors(message, expected):
    assert sha256(message) == expected

def test_output_and_determinism():
    assert len(sha256("x" * 1000)) == 64
    assert sha256("Alice -> Bob: 30") == sha256("Alice -> Bob: 30")
    assert sha256("abc") == sha256(b"abc")

def test_abc_padding_bytes():
    padded = pad(b"abc")
    assert padded == b"abc\x80" + b"\x00" * 52 + b"\x00" * 7 + b"\x18"


@pytest.mark.parametrize("length, expected", [
    (55, 64),    
    (56, 128),   
    (64, 128),   
])

def test_padding_lengths(length, expected):
    assert len(pad(b"a" * length)) == expected

def test_rotr():
    assert rotr(1, 1) == 0x80000000
    assert rotr(0x12345678, 8) == 0x78123456