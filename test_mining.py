from blockchain import load_chain, add_record, block_hash
from mining import mine_block


def test_mined_block_has_valid_hash(tmp_path):
    block = mine_block(tmp_path / "chain.json", "Miner1")
    assert block["hash"].startswith("00")
    assert block["hash"] == block_hash(block)


def test_mining_takes_pending_records(tmp_path):
    filename = tmp_path / "chain.json"
    add_record(filename, "Alice -> Bob: 30")
    block = mine_block(filename, "Miner1")
    chain = load_chain(filename)
    assert block["records"] == ["reward -> Miner1: 50", "Alice -> Bob: 30"]
    assert block["prev_hash"] == chain["blocks"][0]["hash"]
    assert chain["pending"] == []
