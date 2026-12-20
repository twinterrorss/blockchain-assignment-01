from sha256 import sha256


def next_level(level):
    if len(level) % 2 == 1:
        level = level + [level[-1]]
    result = []
    for i in range(0, len(level), 2):
        result.append(sha256(level[i] + level[i + 1]))
    return result


def merkle_root(records):
    level = [sha256(record) for record in records]
    while len(level) > 1:
        level = next_level(level)
    return level[0]


def merkle_proof(records, index):
    level = [sha256(record) for record in records]
    proof = []
    while len(level) > 1:
        if len(level) % 2 == 1:
            level = level + [level[-1]]
        if index % 2 == 0:
            proof.append(["right", level[index + 1]])
        else:
            proof.append(["left", level[index - 1]])
        level = next_level(level)
        index = index // 2
    return proof


def verify_proof(record, proof, root):
    current = sha256(record)
    for side, neighbour in proof:
        if side == "left":
            current = sha256(neighbour + current)
        else:
            current = sha256(current + neighbour)
    return current == root
