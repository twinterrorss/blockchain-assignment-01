import json
from datetime import datetime

from sha256 import sha256
from merkle import merkle_root
from transactions import genesis_transaction


def header_text(block):
    return (
        f"{block['index']}|{block['timestamp']}|{block['prev_hash']}|"
        f"{block['merkle_root']}|{block['validator']}"
    )


def block_hash(block):
    return sha256(header_text(block))


def transaction_ids(block):
    return [tx["id"] for tx in block["transactions"]]


def new_block(index, prev_hash, transactions, validator):
    block = {
        "index": index,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "prev_hash": prev_hash,
        "merkle_root": "",
        "validator": validator,
        "signature": "",
        "transactions": transactions,
    }
    block["merkle_root"] = merkle_root(transaction_ids(block))
    block["hash"] = block_hash(block)
    return block


def create_genesis(address, name):
    return new_block(0, "0" * 64, [genesis_transaction(address, name)], "genesis")


def save_chain(filename, chain):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(chain, f, indent=2, ensure_ascii=False)


def create_chain(filename, address, name):
    chain = {"blocks": [create_genesis(address, name)], "pending": []}
    save_chain(filename, chain)
    return chain


def load_chain(filename):
    with open(filename, encoding="utf-8") as f:
        return json.load(f)
