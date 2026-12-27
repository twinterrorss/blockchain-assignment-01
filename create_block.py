from blockchain import load_chain, save_chain, new_block
from pos import choose_validator, get_stakes
from signature import sign
from transactions import apply_transaction, build_state, check_transaction, reward_transaction
from verify import verify_chain
from wallet import short_name


def next_validator(chain, state):
    last_block = chain["blocks"][-1]
    return choose_validator(last_block["hash"], last_block["index"] + 1, get_stakes(state))


def sign_block(block, private_key):
    block["signature"] = sign(block["hash"], private_key)


def add_block(chain, state, wallet):
    last_block = chain["blocks"][-1]
    index = last_block["index"] + 1
    validator = next_validator(chain, state)
    if validator not in wallet:
        raise ValueError(f"it is the turn of {short_name(validator, state['names'])}, "
                         "and this wallet does not have the key")

    transactions = []
    refused = []
    for tx in [reward_transaction(validator, index)] + chain["pending"]:
        error = check_transaction(tx, state)
        if error is None:
            apply_transaction(tx, state)
            transactions.append(tx)
        else:
            refused.append(error)

    block = new_block(index, last_block["hash"], transactions, validator)
    sign_block(block, wallet[validator])
    chain["blocks"].append(block)
    chain["pending"] = []
    return block, refused


def create_block(filename, wallet):
    chain = load_chain(filename)
    result = verify_chain(chain)
    if result != "Blockchain is valid":
        raise ValueError(f"the chain is broken. {result}")
    block, refused = add_block(chain, build_state(chain["blocks"]), wallet)
    save_chain(filename, chain)
    return block, refused
