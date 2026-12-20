from blockchain import load_chain, block_hash
from merkle import merkle_root
from mining import DIFFICULTY


def verify_chain(chain):
    blocks = chain["blocks"]
    for i in range(len(blocks)):
        block = blocks[i]

        if block["index"] != i:
            return f"Block {i}: wrong block number"

        if i == 0:
            expected_prev_hash = "0" * 64
        else:
            expected_prev_hash = blocks[i - 1]["hash"]
        if block["prev_hash"] != expected_prev_hash:
            return f"Block {i}: wrong previous block hash"

        if merkle_root(block["records"]) != block["merkle_root"]:
            return f"Block {i}: wrong Merkle root"

        if block_hash(block) != block["hash"]:
            return f"Block {i}: wrong block hash"

        if i > 0 and not block["hash"].startswith(DIFFICULTY):
            return f"Block {i}: hash does not start with {DIFFICULTY}"

    return "Blockchain is valid"


def verify_file(filename):
    return verify_chain(load_chain(filename))
