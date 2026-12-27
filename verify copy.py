from blockchain import load_chain, block_hash, transaction_ids
from merkle import merkle_root
from pos import choose_validator, get_stakes
from signature import verify
from transactions import (
    FAUCET, GENESIS_STAKE, REWARD,
    address_to_key, apply_transaction, check_transaction, new_state,
)


def check_header(block, i, blocks):
    if block["index"] != i:
        return "wrong block number"
    expected_prev_hash = "0" * 64 if i == 0 else blocks[i - 1]["hash"]
    if block["prev_hash"] != expected_prev_hash:
        return "wrong previous block hash"
    if merkle_root(transaction_ids(block)) != block["merkle_root"]:
        return "wrong Merkle root"
    if block_hash(block) != block["hash"]:
        return "wrong block hash"
    return None


def check_validator(block, state):
    expected = choose_validator(block["prev_hash"], block["index"], get_stakes(state))
    if block["validator"] != expected:
        return f"wrong validator, it was the turn of {state['names'][expected]}"
    if not verify(block["hash"], block["signature"], address_to_key(expected)):
        return "wrong validator signature"
    return None


def check_program_transactions(block):
    types = [tx["type"] for tx in block["transactions"]]
    if block["index"] == 0:
        return None if types == ["genesis"] else "the first block must have only one genesis"
    if "genesis" in types:
        return "a genesis is allowed only in the first block"
    rewards = [tx for tx in block["transactions"] if tx["type"] == "reward"]
    if len(rewards) != 1:
        return f"there must be exactly one reward, found {len(rewards)}"
    if rewards[0]["outputs"][0]["address"] != block["validator"]:
        return "the reward does not belong to the validator"
    return None


def check_total(state, block_index):
    total = sum(output["amount"] for output in state["utxo"].values())
    created_accounts = len(state["names"]) - 1
    expected = GENESIS_STAKE + FAUCET * created_accounts + REWARD * block_index
    if total != expected:
        return f"there are {total} coins, but there must be {expected}"
    return None


def check_block(block, i, blocks, state):
    error = check_header(block, i, blocks)
    if error is None and i > 0:
        error = check_validator(block, state)
    if error is not None:
        return error

    for number, tx in enumerate(block["transactions"]):
        error = check_transaction(tx, state)
        if error is not None:
            return f"transaction {number}: {error}"
        apply_transaction(tx, state)
    return check_program_transactions(block) or check_total(state, i)


def verify_chain(chain):
    blocks = chain["blocks"]
    if len(blocks) == 0:
        return "Block 0: there is no genesis block"
    state = new_state()
    for i in range(len(blocks)):
        try:
            error = check_block(blocks[i], i, blocks, state)
        except (AttributeError, IndexError, KeyError, TypeError, ValueError):
            error = "wrong block format"
        if error is not None:
            return f"Block {i}: {error}"
    return "Blockchain is valid"


def verify_file(filename):
    return verify_chain(load_chain(filename))
