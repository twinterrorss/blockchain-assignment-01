from blockchain import load_chain, save_chain
from transactions import (
    PROGRAM_TYPES, build_state, check_transaction, faucet_transaction,
)
from wallet import create_account



def current_state(chain):
    state = build_state(chain["blocks"])
    for tx in chain["pending"]:
        if tx["type"] == "faucet":
            state["names"].setdefault(tx["outputs"][0]["address"], tx["note"])
    return state


def check_name(name, state):
    if name == "" or len(name) > 20:
        raise ValueError("a name must have from 1 to 20 characters")
    if name.lower() in [other.lower() for other in state["names"].values()]:
        raise ValueError(f"the name {name} is already used")


def open_account(chain_file, wallet_file, name):
    chain = load_chain(chain_file)
    check_name(name, current_state(chain))
    address = create_account(wallet_file)
    chain["pending"].append(faucet_transaction(address, name))
    save_chain(chain_file, chain)
    return address


def add_transaction(chain_file, tx):
    chain = load_chain(chain_file)
    if tx["type"] in PROGRAM_TYPES:
        raise ValueError(f"a {tx['type']} can be created only by the program")
    error = check_transaction(tx, current_state(chain), chain["pending"])
    if error is not None:
        raise ValueError(error)
    chain["pending"].append(tx)
    save_chain(chain_file, chain)
