from blockchain import load_chain, add_record
from merkle import merkle_root
from mining import mine_block
from verify import verify_chain


def make_chain(filename):
    add_record(filename, "Alice -> Bob: 30")
    mine_block(filename, "Miner1")
    add_record(filename, "Bob -> Carol: 10")
    mine_block(filename, "Miner2")
    return load_chain(filename)


def test_valid_chain(tmp_path):
    chain = make_chain(tmp_path / "chain.json")
    assert verify_chain(chain) == "Blockchain is valid"


def test_changed_record_is_found(tmp_path):
    chain = make_chain(tmp_path / "chain.json")
    chain["blocks"][1]["records"][1] = "Alice -> Bob: 3000"
    assert verify_chain(chain) == "Block 1: wrong Merkle root"


def test_changed_record_and_root_is_found(tmp_path):
    chain = make_chain(tmp_path / "chain.json")
    block = chain["blocks"][1]
    block["records"][1] = "Alice -> Bob: 3000"
    block["merkle_root"] = merkle_root(block["records"])
    assert verify_chain(chain) == "Block 1: wrong block hash"
