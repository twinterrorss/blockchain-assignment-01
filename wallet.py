import json
import os

from asymmetric import generate_keys
from transactions import key_to_address, new_output, new_transaction, used_coins

# The wallet file keeps private keys. It is never committed and never shared.


def load_wallet(filename):
    """Return a dictionary: address -> private key."""
    if not os.path.exists(filename):
        return {}
    with open(filename, encoding="utf-8") as f:
        accounts = json.load(f)
    return {a["address"]: (int(a["n"], 16), int(a["d"], 16)) for a in accounts}


def save_wallet(filename, wallet):
    accounts = [
        {"address": address, "n": f"{n:x}", "d": f"{d:x}"}
        for address, (n, d) in wallet.items()
    ]
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(accounts, f, indent=2)


def create_account(filename):
    """Generate a key pair, save the private key and return the address."""
    public_key, private_key = generate_keys()
    address = key_to_address(public_key)
    wallet = load_wallet(filename)
    wallet[address] = private_key
    save_wallet(filename, wallet)
    return address


def short_name(address, names):
    n = address.split(":")[-1]
    return f"{names.get(address, 'unknown')} ({n[:4]}…{n[-4:]})"


# --- coins of one account ---

def balance(state, address):
    """Available and locked coins: the sums of the unspent outputs of this address."""
    available = 0
    locked = 0
    for output in state["utxo"].values():
        if output["address"] == address and output["locked"]:
            locked += output["amount"]
        elif output["address"] == address:
            available += output["amount"]
    return available, locked


def my_coins(state, address, waiting, locked=False):
    used = used_coins(waiting)
    return [
        coin for coin, output in state["utxo"].items()
        if output["address"] == address and output["locked"] == locked and coin not in used
    ]


def choose_coins(state, address, amount, waiting):
    """Take unspent outputs until there is enough. Return the outputs and their sum."""
    coins = []
    total = 0
    for coin in my_coins(state, address, waiting):
        if total >= amount and len(coins) > 0:
            break
        coins.append(coin)
        total += state["utxo"][coin]["amount"]
    if total < amount:
        available, locked = balance(state, address)
        reason = f"not enough coins: needed {amount}, available {available}, locked {locked}"
        if total != available:
            reason += f", {available - total} of the available coins are in waiting transactions"
        raise ValueError(reason)
    return coins, total


# --- transactions signed by the wallet ---

def make_payment(tx_type, state, waiting, sender, private_key, receiver, amount, note):
    coins, total = choose_coins(state, sender, amount, waiting)
    outputs = [new_output(receiver, amount, tx_type == "stake")]
    if total != amount:
        outputs.append(new_output(sender, total - amount))
    return new_transaction(tx_type, coins, outputs, note, sender, private_key)


def make_transfer(state, waiting, sender, private_key, receiver, amount, note):
    return make_payment("transfer", state, waiting, sender, private_key, receiver, amount, note)


def make_stake(state, waiting, sender, private_key, amount):
    return make_payment("stake", state, waiting, sender, private_key, sender, amount, "stake")


def make_unstake(state, waiting, sender, private_key):
    """Unlock all locked outputs of the sender."""
    coins = my_coins(state, sender, waiting, locked=True)
    if len(coins) == 0:
        raise ValueError("this account has no locked coins to unlock")
    total = sum(state["utxo"][coin]["amount"] for coin in coins)
    return new_transaction("unstake", coins, [new_output(sender, total)], "unstake", sender, private_key)
