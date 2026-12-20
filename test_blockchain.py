from blockchain import load_chain, add_record, block_hash, GENESIS_MESSAGE


def test_new_file_has_genesis(tmp_path):
    chain = load_chain(tmp_path / "chain.json")
    genesis = chain["blocks"][0]
    assert len(chain["blocks"]) == 1
    assert genesis["records"] == [GENESIS_MESSAGE]
    assert genesis["prev_hash"] == "0" * 64
    assert genesis["hash"] == block_hash(genesis)


def test_record_is_saved_to_file(tmp_path):
    filename = tmp_path / "chain.json"
    add_record(filename, "Alice -> Bob: 30")
    assert load_chain(filename)["pending"] == ["Alice -> Bob: 30"]


def test_changed_header_changes_hash(tmp_path):
    block = load_chain(tmp_path / "chain.json")["blocks"][0]
    old_hash = block_hash(block)
    block["nonce"] = 1
    assert block_hash(block) != old_hash
