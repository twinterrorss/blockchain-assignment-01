import copy
import os
import sys

from asymmetric import generate_keys
from blockchain import load_chain, new_block, save_chain
from create_block import next_validator, sign_block
from transactions import (
    SAMPLE_NOTE, build_state, new_output, new_transaction, reward_transaction,
)
from verify import verify_chain, verify_file
from wallet import load_wallet, my_coins



def find_transfer(chain):
    for block in chain["blocks"]:
        for tx in block["transactions"]:
            if tx["type"] == "transfer":
                return tx
    raise ValueError("make a transfer and create a block first")


def add_dishonest_block(chain, wallet, transactions, validator=None):
    last_block = chain["blocks"][-1]
    index = last_block["index"] + 1
    if validator is None:
        validator = next_validator(chain, build_state(chain["blocks"]))
    if validator not in wallet:
        raise ValueError("this wallet does not have the key for the next block")
    transactions = [reward_transaction(validator, index)] + transactions
    block = new_block(index, last_block["hash"], transactions, validator)
    sign_block(block, wallet[validator])
    chain["blocks"].append(block)


def change_amount(chain, wallet):
    find_transfer(chain)["outputs"][0]["amount"] += 1000


def steal_coins(chain, wallet):
    state = build_state(chain["blocks"])
    victim = find_transfer(chain)["outputs"][0]["address"]
    thief = next(address for address in state["names"] if address != victim)
    coins = my_coins(state, victim, [])
    if len(coins) == 0:
        raise ValueError("the victim has no coins to steal")
    amount = state["utxo"][coins[0]]["amount"]
    thief_key = generate_keys()[1]
    tx = new_transaction("transfer", coins[:1], [new_output(thief, amount)], SAMPLE_NOTE, victim, thief_key)
    add_dishonest_block(chain, wallet, [tx])


def spend_twice(chain, wallet):
    old = find_transfer(chain)
    sender = old["inputs"][0]["sender"]
    if sender not in wallet:
        raise ValueError("this wallet does not have the key of the sender")
    coins = [(i["tx_id"], i["output"]) for i in old["inputs"]]
    amount = sum(output["amount"] for output in old["outputs"])
    tx = new_transaction("transfer", coins, [new_output(sender, amount)], SAMPLE_NOTE, sender, wallet[sender])
    add_dishonest_block(chain, wallet, [tx])


def take_the_turn(chain, wallet):
    state = build_state(chain["blocks"])
    chosen = next_validator(chain, state)
    others = [address for address in wallet if address != chosen and address in state["names"]]
    if len(others) == 0:
        raise ValueError("this wallet has no other account")
    add_dishonest_block(chain, wallet, [], others[0])


ATTACKS = [
    ("Changed amount", change_amount),
    ("Forged signature", steal_coins),
    ("Double spend", spend_twice),
    ("Block created by the wrong validator", take_the_turn),
]


def copy_name(number):
    return f"attack_{number}.json"


def run_attacks(chain, wallet, folder="."):
    results = []
    for number, (name, attack) in enumerate(ATTACKS, start=1):
        changed_chain = copy.deepcopy(chain)
        filename = os.path.join(folder, copy_name(number))
        try:
            attack(changed_chain, wallet)
        except ValueError as error:
            results.append((name, f"not started: {error}"))
            continue
        save_chain(filename, changed_chain)
        results.append((name, verify_file(filename)))
    return results


def print_attacks(chain, wallet):
    print(f"Before the attacks: {verify_chain(chain)}")
    for number, (name, result) in enumerate(run_attacks(chain, wallet), start=1):
        if result == "Blockchain is valid":
            status = "NOT DETECTED"
        elif result.startswith("not started"):
            status = "SKIPPED"
        else:
            status = "DETECTED"
        print(f"{number}. {name} ({copy_name(number)})")
        print(f"   {status}: {result}")
    print("The real chain file was not changed.")


if __name__ == "__main__":
    wallet_file = sys.argv[1] if len(sys.argv) > 1 else "wallet.json"
    print_attacks(load_chain("chain2.json"), load_wallet(wallet_file))
