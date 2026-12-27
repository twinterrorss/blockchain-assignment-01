import sys

from asymmetric import generate_keys
from blockchain import create_genesis
from create_block import add_block
from pos import get_stakes
from transactions import build_state, faucet_transaction, key_to_address
from verify import verify_chain
from wallet import make_stake


def run_experiment(count, others=(("Alice", 30), ("Bob", 20))):
    wallet = {}
    for _ in range(1 + len(others)):
        public_key, private_key = generate_keys()
        wallet[key_to_address(public_key)] = private_key
    victor, *addresses = wallet

    chain = {"blocks": [create_genesis(victor, "Victor")], "pending": []}
    state = build_state(chain["blocks"])

    for address, (name, _) in zip(addresses, others):
        chain["pending"].append(faucet_transaction(address, name))
    add_block(chain, state, wallet)
    for address, (_, stake) in zip(addresses, others):
        chain["pending"].append(make_stake(state, [], address, wallet[address], stake))
    add_block(chain, state, wallet)

    stakes = get_stakes(state)
    counts = {address: 0 for address in wallet}
    for _ in range(count):
        block, _ = add_block(chain, state, wallet)
        counts[block["validator"]] += 1
    return chain, state["names"], stakes, counts


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    chain, names, stakes, counts = run_experiment(count)
    total = sum(stakes.values())
    print(f"Proof of Stake experiment: {count} blocks")
    print()
    print("Validator  Stake  Share of stake  Blocks  Share of blocks  Difference")
    for address, stake in stakes.items():
        stake_share = stake * 100 / total
        block_share = counts[address] * 100 / count
        print(f"{names[address]:9}  {stake:5}  {stake_share:13.1f}%  {counts[address]:6}  "
              f"{block_share:14.1f}%  {block_share - stake_share:+9.1f}%")
    print()
    print(f"Verify: {verify_chain(chain)}")
