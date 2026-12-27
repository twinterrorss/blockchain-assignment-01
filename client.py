import json
import os
import sys

from accounts import add_transaction, check_name, current_state, open_account
from attacks import print_attacks
from blockchain import create_chain, load_chain, transaction_ids
from create_block import create_block
from merkle import merkle_proof, verify_proof
from transactions import SAMPLE_NOTE, new_state
from verify import verify_file
from wallet import (
    balance, create_account, load_wallet, make_stake, make_transfer, make_unstake, short_name,
)

AUTHOR = "twinterrors"
FILENAME = "chain2.json"



def ask_number(prompt, count):
    text = input(prompt).strip()
    if not text.isdigit() or int(text) >= count:
        print("Wrong number")
        return None
    return int(text)


def ask_amount(prompt):
    text = input(prompt).strip()
    try:
        return int(text)
    except ValueError:
        raise ValueError("an amount is zero, negative or not a whole number") from None


def ask_account(prompt, names, only=None):
    name = input(prompt).strip().lower()
    for address in names:
        if names[address].lower() == name:
            if only is not None and address not in only:
                raise ValueError(f"this wallet does not have the private key of {names[address]}")
            return address
    raise ValueError("there is no account with this name")


def all_transactions(chain):
    result = [(block["index"], tx) for block in chain["blocks"] for tx in block["transactions"]]
    return result + [(None, tx) for tx in chain["pending"]]



def create_account_menu(wallet_file):
    name = input("Account name: ").strip()
    address = open_account(FILENAME, wallet_file, name)
    print(f"Account created: {short_name(address, {address: name})}")
    print(f"Address: {address}")
    print("The faucet transaction of 100 coins is waiting for the next block")


def show_accounts(wallet_file):
    chain = load_chain(FILENAME)
    state = current_state(chain)
    wallet = load_wallet(wallet_file)
    print(f"{'Account':32} {'Available':>9} {'Locked':>7}  Key in this wallet")
    for address in state["names"]:
        available, locked = balance(state, address)
        has_key = "yes" if address in wallet else "no"
        print(f"{short_name(address, state['names']):32} {available:9} {locked:7}  {has_key}")


def history_line(tx, address, coins, names):
    spent = sum(coins[(i["tx_id"], i["output"])]["amount"]
                for i in tx["inputs"] if i["sender"] == address)
    received = sum(o["amount"] for o in tx["outputs"] if o["address"] == address)
    if spent == 0 and received == 0:
        return None
    if tx["type"] in ["stake", "genesis"]:
        locked = sum(o["amount"] for o in tx["outputs"] if o["locked"])
        return "-", f"{locked} locked"
    if tx["type"] == "unstake":
        return "-", f"{received} unlocked"
    if tx["type"] != "transfer":
        return "-", f"+{received}"
    if spent == 0:
        return f"from {names[tx['inputs'][0]['sender']]}", f"+{received}"
    receivers = [names[o["address"]] for o in tx["outputs"] if o["address"] != address]
    if len(receivers) == 0:
        return "to itself", "0"
    return f"to {', '.join(receivers)}", f"{received - spent}"


def show_account():
    chain = load_chain(FILENAME)
    state = current_state(chain)
    address = ask_account("Account name: ", state["names"])
    available, locked = balance(state, address)
    print()
    print(f"Account: {short_name(address, state['names'])}    Available: {available}    Locked: {locked}")
    print(f"Address: {address}")
    print()
    print(f"{'Block':8} {'Type':9} {'From / To':16} {'Amount':>12}  Transaction id")
    transactions = all_transactions(chain)
    coins = {(tx["id"], n): o for _, tx in transactions for n, o in enumerate(tx["outputs"])}
    for block_index, tx in transactions:
        line = history_line(tx, address, coins, state["names"])
        if line is not None:
            place = "waiting" if block_index is None else str(block_index)
            print(f"{place:8} {tx['type']:9} {line[0]:16} {line[1]:>12}  {tx['id'][:16]}")



def send_transaction(wallet_file, tx_type):
    chain = load_chain(FILENAME)
    state = current_state(chain)
    names = state["names"]
    wallet = load_wallet(wallet_file)
    waiting = chain["pending"]

    if tx_type == "transfer":
        sender = ask_account("From: ", names, wallet)
        receiver = ask_account("To: ", names)
        amount = ask_amount("Amount: ")
        note = input(f"Note (Enter for {SAMPLE_NOTE}): ").strip() or SAMPLE_NOTE
        tx = make_transfer(state, waiting, sender, wallet[sender], receiver, amount, note)
    elif tx_type == "stake":
        sender = ask_account("Account: ", names, wallet)
        amount = ask_amount("How many coins to lock: ")
        tx = make_stake(state, waiting, sender, wallet[sender], amount)
    else:
        sender = ask_account("Account: ", names, wallet)
        tx = make_unstake(state, waiting, sender, wallet[sender])

    add_transaction(FILENAME, tx)
    print("Transaction is signed, checked and waiting for the next block")
    print(f"ID: {tx['id']}")


def show_transaction(tx, chain):
    names = current_state(chain)["names"]
    transactions = all_transactions(chain)
    coins = {(t["id"], n): o for _, t in transactions for n, o in enumerate(t["outputs"])}
    print(f"Transaction: {tx['id']}")
    print(f"Type:        {tx['type']}")
    print(f"Time:        {tx['timestamp']}")
    print(f"Note:        {tx['note']}")
    print("Inputs:")
    if len(tx["inputs"]) == 0:
        print("  no inputs")
    for tx_input in tx["inputs"]:
        amount = coins[(tx_input["tx_id"], tx_input["output"])]["amount"]
        print(f"  {amount} from {short_name(tx_input['sender'], names)}, "
              f"output {tx_input['output']} of {tx_input['tx_id'][:16]}…")
        print(f"  signature {tx_input['signature'][:32]}…")
    print("Outputs:")
    for number, output in enumerate(tx["outputs"]):
        locked = " (locked)" if output["locked"] else ""
        print(f"  {number}. {output['amount']} -> {short_name(output['address'], names)}{locked}")


def show_waiting():
    chain = load_chain(FILENAME)
    if len(chain["pending"]) == 0:
        print("No waiting transactions")
    for tx in chain["pending"]:
        print()
        show_transaction(tx, chain)


def find_transaction():
    chain = load_chain(FILENAME)
    text = input("Transaction id (or its beginning): ").strip().lower()
    found = [(i, tx) for i, tx in all_transactions(chain) if text != "" and tx["id"].startswith(text)]
    if len(found) == 0:
        print("Transaction not found")
    elif len(found) > 1:
        print(f"Found {len(found)} transactions, write more characters")
    else:
        block_index, tx = found[0]
        show_transaction(tx, chain)
        print(f"Block:       {'-' if block_index is None else block_index}")
        print(f"Status:      {'waiting' if block_index is None else 'confirmed'}")



def validator_name(block, names):
    if block["index"] == 0:
        return "genesis"
    return short_name(block["validator"], names)


def create_block_menu(wallet_file):
    block, refused = create_block(FILENAME, load_wallet(wallet_file))
    names = current_state(load_chain(FILENAME))["names"]
    print(f"Block number: {block['index']}")
    print(f"Validator:    {validator_name(block, names)}")
    print(f"Transactions: {len(block['transactions'])}")
    print(f"Merkle root:  {block['merkle_root']}")
    print(f"Block hash:   {block['hash']}")
    for reason in refused:
        print(f"A waiting transaction was refused: {reason}")


def show_block(block, names):
    print(f"Block number: {block['index']}")
    print(f"Time:         {block['timestamp']}")
    print(f"Block hash:   {block['hash']}")
    print(f"Prev hash:    {block['prev_hash']}")
    print(f"Merkle root:  {block['merkle_root']}")
    print(f"Validator:    {validator_name(block, names)}")
    print(f"Signature:    {block['signature'][:64] or 'not needed'}")
    print("Transactions:")
    for i, tx in enumerate(block["transactions"]):
        outputs = ", ".join(
            f"{o['amount']} -> {names[o['address']]}{' (locked)' if o['locked'] else ''}"
            for o in tx["outputs"]
        )
        print(f"  {i}. {tx['type']:9} {outputs}")
        print(f"     id {tx['id']}")


def show_blocks():
    chain = load_chain(FILENAME)
    names = current_state(chain)["names"]
    for block in chain["blocks"]:
        print(f"#{block['index']:<4} {validator_name(block, names):24} "
              f"transactions: {len(block['transactions'])}  hash: {block['hash'][:32]}…")
    number = ask_number("Block number for details: ", len(chain["blocks"]))
    if number is not None:
        show_block(chain["blocks"][number], names)


def merkle_proof_menu():
    blocks = load_chain(FILENAME)["blocks"]
    number = ask_number(f"Block number (0-{len(blocks) - 1}): ", len(blocks))
    if number is None:
        return
    block = blocks[number]
    ids = transaction_ids(block)
    for i, tx in enumerate(block["transactions"]):
        print(f"  {i}. {tx['type']:9} {tx['id']}")
    index = ask_number("Transaction number: ", len(ids))
    if index is None:
        return

    proof = merkle_proof(ids, index)
    print("Proof (neighbour hashes on the way to the root):")
    for side, neighbour in proof:
        print(f"  {side:5}  {neighbour}")
    print(f"Merkle root in header: {block['merkle_root']}")
    if verify_proof(ids[index], proof, block["merkle_root"]):
        print("The transaction belongs to the block")
    else:
        print("The transaction does NOT belong to the block")



def start_chain(wallet_file):
    print("There is no chain yet. Starting a new one.")
    name = input("Name of the starting validator (Enter for Victor): ").strip() or "Victor"
    check_name(name, new_state())
    address = create_account(wallet_file)
    create_chain(FILENAME, address, name)
    print(f"{short_name(address, {address: name})} has 50 locked coins")


def print_header(wallet_file):
    chain = load_chain(FILENAME)
    print()
    print("=== My Blockchain: Proof of Stake ===")
    print(f"author: {AUTHOR}")
    print(f"file: {FILENAME}   wallet: {wallet_file}")
    print(f"blocks: {len(chain['blocks'])}   waiting transactions: {len(chain['pending'])}")
    print()
    print(" 1. Create an account              8. Create block")
    print(" 2. Show accounts and balances     9. Verify")
    print(" 3. Show one account              10. Show blocks and block details")
    print(" 4. Send coins                    11. Find a transaction by ID")
    print(" 5. Stake (lock coins)            12. Check a transaction with a Merkle proof")
    print(" 6. Unstake (unlock coins)        13. Run the four attacks")
    print(" 7. Show waiting transactions      0. Exit")


def run_command(choice, wallet_file):
    if choice == "1":
        create_account_menu(wallet_file)
    elif choice == "2":
        show_accounts(wallet_file)
    elif choice == "3":
        show_account()
    elif choice == "4":
        send_transaction(wallet_file, "transfer")
    elif choice == "5":
        send_transaction(wallet_file, "stake")
    elif choice == "6":
        send_transaction(wallet_file, "unstake")
    elif choice == "7":
        show_waiting()
    elif choice == "8":
        create_block_menu(wallet_file)
    elif choice == "9":
        print(verify_file(FILENAME))
    elif choice == "10":
        show_blocks()
    elif choice == "11":
        find_transaction()
    elif choice == "12":
        merkle_proof_menu()
    elif choice == "13":
        print_attacks(load_chain(FILENAME), load_wallet(wallet_file))
    else:
        print("Unknown command")


def main():
    wallet_file = sys.argv[1] if len(sys.argv) > 1 else "wallet.json"
    try:
        while not os.path.exists(FILENAME):
            try:
                start_chain(wallet_file)
            except ValueError as error:
                print(f"Rejected: {error}")
        while True:
            print_header(wallet_file)
            choice = input("> ").strip()
            if choice == "0":
                break
            try:
                run_command(choice, wallet_file)
            except json.JSONDecodeError:
                print("The file is damaged and cannot be read")
            except ValueError as error:
                print(f"Rejected: {error}")
            except (KeyError, IndexError, TypeError):
                print("The chain file has wrong data. Use Verify to find the broken block")
    except (EOFError, KeyboardInterrupt):
        print()


if __name__ == "__main__":
    main()
