import json
import os
from datetime import datetime

from sha256 import sha256
from merkle import merkle_root

GENESIS_MESSAGE = "Genesis: my first handmade blockchain"


def header_text(block):
    return (
        f"{block['index']}|{block['timestamp']}|{block['prev_hash']}|"
        f"{block['merkle_root']}|{block['miner']}|{block['nonce']}"
    )


def block_hash(block):
    return sha256(header_text(block))


def new_block(index, prev_hash, records, miner):
    block = {
        "index": index,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "prev_hash": prev_hash,
        "merkle_root": merkle_root(records),
        "miner": miner,
        "nonce": 0,
        "records": records,
    }
    block["hash"] = block_hash(block)
    return block


def create_genesis():
    return new_block(0, "0" * 64, [GENESIS_MESSAGE], "genesis")


def save_chain(filename, chain):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(chain, f, indent=2, ensure_ascii=False)


def load_chain(filename):
    if not os.path.exists(filename):
        chain = {"blocks": [create_genesis()], "pending": []}
        save_chain(filename, chain)
        return chain
    with open(filename, encoding="utf-8") as f:
        return json.load(f)


def add_record(filename, record):
    chain = load_chain(filename)
    chain["pending"].append(record)
    save_chain(filename, chain)
