from sha256 import sha256
from merkle import merkle_root, merkle_proof, verify_proof


def test_known_roots():
    assert merkle_root(["a", "b"]) == "62af5c3cb8da3e4f25061e829ebeea5c7513c54949115b1acc225930a90154da"
    assert merkle_root(["a", "b", "c"]) == "0bdf27bf7ec894ca7cadfe491ec1a3ece840f117989e8c5e9bd7086467bf6c38"


def test_one_record_root_is_its_hash():
    assert merkle_root(["a"]) == sha256("a")


def test_proof_for_every_record():
    records = ["a", "b", "c", "d", "e"]
    root = merkle_root(records)
    for i in range(len(records)):
        proof = merkle_proof(records, i)
        assert verify_proof(records[i], proof, root)
    assert not verify_proof("x", merkle_proof(records, 0), root)
