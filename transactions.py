import json
from datetime import datetime

from sha256 import sha256
from signature import sign, verify
from asymmetric import KEY_BITS

FAUCET = 100
REWARD = 10
GENESIS_STAKE = 50
MAX_NOTE = 100

# This module was generated with an AI tool, so sample transfers carry this note.
SAMPLE_NOTE = "sample"

PROGRAM_TYPES = ["genesis", "faucet", "reward"]
USER_TYPES = ["transfer", "stake", "unstake"]

TX_FIELDS = {"id", "type", "inputs", "outputs", "note", "timestamp"}
INPUT_FIELDS = {"tx_id", "output", "sender", "signature"}
OUTPUT_FIELDS = {"address", "amount", "locked"}


# --- addresses ---

def key_to_address(public_key):
    """The address is the full public key: e and n written in hex."""
    n, e = public_key
    return f"{e:x}:{n:x}"


def address_to_key(address):
    e, n = address.split(":")
    public_key = (int(n, 16), int(e, 16))
    if key_to_address(public_key) != address or public_key[0].bit_length() < KEY_BITS:
        raise ValueError("Wrong address")
    return public_key


def is_address(address):
    try:
        address_to_key(address)
        return True
    except (AttributeError, TypeError, ValueError):
        return False


# --- creating transactions ---

def signing_text(tx):
    """All fields without the id and the signatures. The id and the signature use this text."""
    inputs = [[i["tx_id"], i["output"], i["sender"]] for i in tx["inputs"]]
    outputs = [[o["address"], o["amount"], o["locked"]] for o in tx["outputs"]]
    return json.dumps([tx["type"], inputs, outputs, tx["note"], tx["timestamp"]])


def transaction_id(tx):
    return sha256(signing_text(tx))


def new_output(address, amount, locked=False):
    return {"address": address, "amount": amount, "locked": locked}


def new_transaction(tx_type, coins, outputs, note, sender=None, private_key=None):
    """coins is a list of (transaction id, output number)."""
    tx = {
        "id": "",
        "type": tx_type,
        "inputs": [
            {"tx_id": tx_id, "output": number, "sender": sender, "signature": ""}
            for tx_id, number in coins
        ],
        "outputs": outputs,
        "note": note,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    tx["id"] = transaction_id(tx)
    if private_key is not None:
        sign_transaction(tx, private_key)
    return tx


def sign_transaction(tx, private_key):
    signature = sign(signing_text(tx), private_key)
    for tx_input in tx["inputs"]:
        tx_input["signature"] = signature


def genesis_transaction(address, name):
    return new_transaction("genesis", [], [new_output(address, GENESIS_STAKE, True)], name)


def faucet_transaction(address, name):
    # the note keeps the account name, so every client can show it
    return new_transaction("faucet", [], [new_output(address, FAUCET)], name)


def reward_transaction(address, block_index):
    # the block number makes every reward id different
    return new_transaction("reward", [], [new_output(address, REWARD)], f"block {block_index}")


# --- UTXO set ---

def new_state():
    """utxo: (transaction id, output number) -> output; names: address -> account name."""
    return {"utxo": {}, "names": {}, "tx_ids": set()}


def apply_transaction(tx, state):
    for tx_input in tx["inputs"]:
        state["utxo"].pop((tx_input["tx_id"], tx_input["output"]), None)
    for number, output in enumerate(tx["outputs"]):
        state["utxo"][(tx["id"], number)] = output
    if tx["type"] in ["genesis", "faucet"]:
        state["names"][tx["outputs"][0]["address"]] = tx["note"]
    state["tx_ids"].add(tx["id"])


def build_state(blocks):
    state = new_state()
    for block in blocks:
        for tx in block["transactions"]:
            apply_transaction(tx, state)
    return state


def used_coins(transactions):
    return {(i["tx_id"], i["output"]) for tx in transactions for i in tx["inputs"]}


def locked_total(utxo):
    return sum(output["amount"] for output in utxo.values() if output["locked"])


# --- checking transactions ---

def has_correct_format(tx):
    if not isinstance(tx, dict) or set(tx) != TX_FIELDS:
        return False
    if tx["type"] not in PROGRAM_TYPES + USER_TYPES:
        return False
    if not isinstance(tx["note"], str) or len(tx["note"]) > MAX_NOTE:
        return False
    if not isinstance(tx["inputs"], list) or not isinstance(tx["outputs"], list):
        return False
    for tx_input in tx["inputs"]:
        if not isinstance(tx_input, dict) or set(tx_input) != INPUT_FIELDS:
            return False
        if not isinstance(tx_input["tx_id"], str) or type(tx_input["output"]) is not int:
            return False
    for output in tx["outputs"]:
        if not isinstance(output, dict) or set(output) != OUTPUT_FIELDS:
            return False
        if not is_address(output["address"]) or type(output["locked"]) is not bool:
            return False
    return len(tx["outputs"]) > 0


def check_transaction(tx, state, waiting=()):
    """Return the reason why the transaction is rejected, or None if it is correct."""
    if not has_correct_format(tx):
        return "wrong transaction format"
    if tx["id"] != transaction_id(tx):
        return "transaction id does not match its content"
    if tx["id"] in state["tx_ids"]:
        return "this transaction is already in the chain"
    for output in tx["outputs"]:
        if type(output["amount"]) is not int or output["amount"] <= 0:
            return "an amount is zero, negative or not a whole number"
    if tx["type"] in PROGRAM_TYPES:
        return check_program_transaction(tx, state)
    return check_user_transaction(tx, state, waiting)


def check_program_transaction(tx, state):
    amounts = {"genesis": GENESIS_STAKE, "faucet": FAUCET, "reward": REWARD}
    if len(tx["inputs"]) != 0 or len(tx["outputs"]) != 1:
        return f"a {tx['type']} must have no inputs and one output"
    output = tx["outputs"][0]
    if output["amount"] != amounts[tx["type"]]:
        return f"a {tx['type']} must give {amounts[tx['type']]} coins"
    if output["locked"] != (tx["type"] == "genesis"):
        return f"wrong lock mark in a {tx['type']}"
    if tx["type"] == "faucet" and output["address"] in state["names"]:
        return "this account cannot receive faucet coins again"
    if tx["type"] == "reward" and output["address"] not in state["names"]:
        return "the receiver is not an account"
    return None


def check_user_transaction(tx, state, waiting):
    utxo = state["utxo"]
    used = used_coins(waiting)
    if len(tx["inputs"]) == 0:
        return "the transaction has no inputs"

    sender = tx["inputs"][0]["sender"]
    seen = set()
    total = 0
    for tx_input in tx["inputs"]:
        coin = (tx_input["tx_id"], tx_input["output"])
        if coin in seen:
            return "the same output is used twice in one transaction"
        if coin in used:
            return "the output is already used by a waiting transaction"
        if coin not in utxo:
            return "an input does not exist or is already spent"
        if tx_input["sender"] != sender or utxo[coin]["address"] != sender:
            return "an input does not belong to the sender"
        if not verify(signing_text(tx), tx_input["signature"], address_to_key(sender)):
            return "the signature is wrong"
        if tx["type"] != "unstake" and utxo[coin]["locked"]:
            return "locked coins cannot be spent"
        if tx["type"] == "unstake" and not utxo[coin]["locked"]:
            return "an unstake can use only locked coins"
        seen.add(coin)
        total += utxo[coin]["amount"]

    if total != sum(output["amount"] for output in tx["outputs"]):
        return "the sum of inputs is not equal to the sum of outputs"
    return check_receivers(tx, sender, state) or check_locks(tx, seen, used, utxo)


def check_receivers(tx, sender, state):
    for output in tx["outputs"]:
        if output["address"] not in state["names"]:
            return "the receiver is not an account"
        if tx["type"] != "transfer" and output["address"] != sender:
            return f"a {tx['type']} must return all coins to the sender"
    return None


def check_locks(tx, coins, used, utxo):
    has_locked_output = any(output["locked"] for output in tx["outputs"])
    if has_locked_output != (tx["type"] == "stake"):
        return f"wrong lock mark in a {tx['type']}"
    if tx["type"] == "unstake":
        left = {coin: utxo[coin] for coin in utxo if coin not in coins and coin not in used}
        if locked_total(left) == 0:
            return "this unstake would leave no locked coins, so nobody could create the next block"
    return None
