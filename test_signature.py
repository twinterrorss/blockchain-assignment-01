from asymmetric import generate_keys
from signature import sign, verify

PUBLIC_KEY, PRIVATE_KEY = generate_keys()
MESSAGE = "Alice -> Bob: 30"
SIGNATURE = sign(MESSAGE, PRIVATE_KEY)


def test_valid_signature():
    assert verify(MESSAGE, SIGNATURE, PUBLIC_KEY)


def test_changed_message():
    assert not verify("Alice -> Bob: 31", SIGNATURE, PUBLIC_KEY)


def test_wrong_public_key():
    assert not verify(MESSAGE, SIGNATURE, generate_keys()[0])


def test_broken_signatures():
    bigger = format(int(SIGNATURE, 16) + PUBLIC_KEY[0], "x")
    for signature in ["", "xyz", None, "0" + SIGNATURE, SIGNATURE.upper() + "0", bigger]:
        assert not verify(MESSAGE, signature, PUBLIC_KEY)
