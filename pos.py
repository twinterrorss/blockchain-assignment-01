from sha256 import sha256


def get_stakes(state):
    stakes = {}
    for output in state["utxo"].values():
        if output["locked"]:
            stakes[output["address"]] = stakes.get(output["address"], 0) + output["amount"]
    return stakes


def choose_validator(prev_hash, block_index, stakes):
    seed = int(sha256(prev_hash + str(block_index)), 16)
    ticket = seed % sum(stakes.values())
    running_total = 0
    for address in sorted(stakes):
        running_total += stakes[address]
        if running_total > ticket:
            return address
