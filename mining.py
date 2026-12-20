from blockchain import load_chain, save_chain, new_block, block_hash

DIFFICULTY = "00"
REWARD = 50


def proof_of_work(block):
    block["nonce"] = 0
    block["hash"] = block_hash(block)
    while not block["hash"].startswith(DIFFICULTY):
        block["nonce"] += 1
        block["hash"] = block_hash(block)
    return block


def mine_block(filename, miner):
    chain = load_chain(filename)
    records = [f"reward -> {miner}: {REWARD}"] + chain["pending"]
    last_block = chain["blocks"][-1]
    block = new_block(last_block["index"] + 1, last_block["hash"], records, miner)
    proof_of_work(block)
    chain["blocks"].append(block)
    chain["pending"] = []
    save_chain(filename, chain)
    return block
