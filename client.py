import sys

from blockchain import load_chain, add_record
from merkle import merkle_proof, verify_proof
from mining import mine_block
from verify import verify_file

AUTHOR = "twinterrors"
FILENAME = "chain.json"


def ask_number(prompt, count):
    text = input(prompt).strip()
    if not text.isdigit() or int(text) >= count:
        print("Wrong number")
        return None
    return int(text)


def print_header(miner):
    chain = load_chain(FILENAME)
    print()
    print("=== My Blockchain ===")
    print(f"author: {AUTHOR}")
    print("interface: handmade")
    print(f"Miner: {miner}")
    print(f"file: {FILENAME}")
    print(f"blocks: {len(chain['blocks'])}")
    print()
    print("1. Add a record")
    print("2. Show waiting records")
    print("3. Mine")
    print("4. Verify")
    print("5. Show blocks and block details")
    print("6. Check a record with a Merkle proof")
    print("0. Exit")


def add_record_menu():
    record = input("Record (for example Alice -> Bob: 30): ").strip()
    if record == "":
        print("Empty record, nothing added")
        return
    add_record(FILENAME, record)
    print("Record added")


def show_waiting():
    pending = load_chain(FILENAME)["pending"]
    if len(pending) == 0:
        print("No waiting records")
    for record in pending:
        print(f"- {record}")


def mine_menu(miner):
    print("Mining...")
    block = mine_block(FILENAME, miner)
    print(f"Block number: {block['index']}")
    print(f"Records:      {len(block['records'])}")
    print(f"Merkle root:  {block['merkle_root']}")
    print(f"Nonce found:  {block['nonce']}")
    print(f"Block hash:   {block['hash']}")


def show_block(block):
    print(f"Block number: {block['index']}")
    print(f"Time:         {block['timestamp']}")
    print(f"Prev hash:    {block['prev_hash']}")
    print(f"Merkle root:  {block['merkle_root']}")
    print(f"Miner:        {block['miner']}")
    print(f"Nonce:        {block['nonce']}")
    print(f"Block hash:   {block['hash']}")
    print("Records:")
    for i in range(len(block["records"])):
        print(f"  {i}. {block['records'][i]}")


def show_blocks():
    blocks = load_chain(FILENAME)["blocks"]
    for block in blocks:
        print(f"#{block['index']}  {block['miner']:10}  records: {len(block['records'])}  hash: {block['hash']}")
    number = ask_number("Block number for details: ", len(blocks))
    if number is not None:
        show_block(blocks[number])


def merkle_proof_menu():
    blocks = load_chain(FILENAME)["blocks"]
    number = ask_number(f"Block number (0-{len(blocks) - 1}): ", len(blocks))
    if number is None:
        return
    block = blocks[number]
    records = block["records"]
    for i in range(len(records)):
        print(f"  {i}. {records[i]}")
    index = ask_number("Record number: ", len(records))
    if index is None:
        return

    record = records[index]
    proof = merkle_proof(records, index)
    print(f"Record: {record}")
    print("Proof (neighbour hashes on the way to the root):")
    for side, neighbour in proof:
        print(f"  {side:5}  {neighbour}")
    print(f"Merkle root in header: {block['merkle_root']}")
    if verify_proof(record, proof, block["merkle_root"]):
        print("The record belongs to the block")
    else:
        print("The record does NOT belong to the block")


def main():
    if len(sys.argv) > 1:
        miner = sys.argv[1]
    else:
        miner = input("Miner name: ").strip()

    while True:
        print_header(miner)
        choice = input("> ").strip()
        if choice == "1":
            add_record_menu()
        elif choice == "2":
            show_waiting()
        elif choice == "3":
            mine_menu(miner)
        elif choice == "4":
            print(verify_file(FILENAME))
        elif choice == "5":
            show_blocks()
        elif choice == "6":
            merkle_proof_menu()
        elif choice == "0":
            break
        else:
            print("Unknown command")


if __name__ == "__main__":
    main()
