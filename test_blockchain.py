from blockchain import block_hash, create_chain, load_chain
from wallet import create_account


def make_chain(tmp_path):
    victor = create_account(tmp_path / "wallet.json")
    create_chain(tmp_path / "chain2.json", victor, "Victor")
    return victor, load_chain(tmp_path / "chain2.json")


def test_new_file_has_genesis(tmp_path):
    victor, chain = make_chain(tmp_path)
    genesis = chain["blocks"][0]
    assert len(chain["blocks"]) == 1
    assert genesis["prev_hash"] == "0" * 64
    assert genesis["hash"] == block_hash(genesis)
    assert genesis["signature"] == ""
    assert len(genesis["transactions"]) == 1
    assert genesis["transactions"][0]["type"] == "genesis"
    assert genesis["transactions"][0]["outputs"] == [{"address": victor, "amount": 50, "locked": True}]


def test_changed_header_changes_hash(tmp_path):
    block = make_chain(tmp_path)[1]["blocks"][0]
    old_hash = block_hash(block)
    block["signature"] = "123"
    assert block_hash(block) == old_hash
    block["validator"] = "someone"
    assert block_hash(block) != old_hash
