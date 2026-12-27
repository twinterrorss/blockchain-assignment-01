import copy

import pytest

from asymmetric import generate_keys
from attacks import add_dishonest_block, run_attacks
from blockchain import block_hash, create_genesis, transaction_ids
from create_block import add_block, sign_block
from experiment import run_experiment
from merkle import merkle_root
from transactions import (
    SAMPLE_NOTE, build_state, faucet_transaction, key_to_address, new_output, new_transaction,
    reward_transaction, transaction_id,
)
from verify import verify_chain
from wallet import make_stake, make_transfer, make_unstake


def new_key(wallet):
    public_key, private_key = generate_keys()
    address = key_to_address(public_key)
    wallet[address] = private_key
    return address


@pytest.fixture(scope="module")
def sample():
    wallet = {}
    victor, alice, bob = new_key(wallet), new_key(wallet), new_key(wallet)
    chain = {"blocks": [create_genesis(victor, "Victor")], "pending": []}
    state = build_state(chain["blocks"])
    chain["pending"] = [faucet_transaction(alice, "Alice"), faucet_transaction(bob, "Bob")]
    add_block(chain, state, wallet)
    chain["pending"] = [make_transfer(state, [], alice, wallet[alice], bob, 30, SAMPLE_NOTE)]
    add_block(chain, state, wallet)
    chain["pending"] = [make_stake(state, [], bob, wallet[bob], 50)]
    add_block(chain, state, wallet)
    return chain, wallet, [victor, alice, bob]


@pytest.fixture
def chain(sample):
    return copy.deepcopy(sample[0])


@pytest.fixture
def wallet(sample):
    return sample[1]


@pytest.fixture
def people(sample):
    return sample[2]


def seal(block, wallet):
    block["merkle_root"] = merkle_root(transaction_ids(block))
    block["hash"] = block_hash(block)
    sign_block(block, wallet[block["validator"]])


def test_valid_chain(chain):
    assert verify_chain(chain) == "Blockchain is valid"


def test_assignment_1_checks(chain):
    for field, value, reason in [
        ("index", 5, "wrong block number"),
        ("prev_hash", "0" * 64, "wrong previous block hash"),
        ("merkle_root", "0" * 64, "wrong Merkle root"),
        ("timestamp", "2020-01-01 00:00:00", "wrong block hash"),
        ("signature", "123", "wrong validator signature"),
    ]:
        changed = copy.deepcopy(chain)
        changed["blocks"][2][field] = value
        assert verify_chain(changed) == f"Block 2: {reason}"


def test_changed_amount_with_new_hashes(chain, wallet):
    chain["blocks"].pop()
    block = chain["blocks"][-1]
    tx = block["transactions"][1]
    tx["outputs"][0]["amount"], tx["outputs"][1]["amount"] = 90, 10
    assert verify_chain(chain) == "Block 2: transaction 1: transaction id does not match its content"
    tx["id"] = transaction_id(tx)
    assert verify_chain(chain) == "Block 2: wrong Merkle root"
    seal(block, wallet)
    assert verify_chain(chain) == "Block 2: transaction 1: the signature is wrong"


def test_four_attacks_are_detected(chain, wallet, tmp_path):
    before = copy.deepcopy(chain)
    results = [result for _, result in run_attacks(chain, wallet, tmp_path)]
    assert len(list(tmp_path.glob("attack_*.json"))) == 4
    assert "id does not match" in results[0]
    assert "signature is wrong" in results[1]
    assert "already spent" in results[2]
    assert "wrong validator, it was the turn of" in results[3]
    assert chain == before


def test_locked_coins_are_not_spent(chain, wallet, people):
    victor = people[0]
    genesis_coin = (chain["blocks"][0]["transactions"][0]["id"], 0)
    tx = new_transaction("transfer", [genesis_coin], [new_output(victor, 50)], SAMPLE_NOTE,
                         victor, wallet[victor])
    add_dishonest_block(chain, wallet, [tx])
    assert "locked coins cannot be spent" in verify_chain(chain)


def test_faucet_only_once_and_not_for_starting_validator(chain, wallet, people):
    for address in people[:2]:
        changed = copy.deepcopy(chain)
        add_dishonest_block(changed, wallet, [faucet_transaction(address, "again")])
        assert "cannot receive faucet coins again" in verify_chain(changed)


def test_account_without_faucet(chain, wallet, people):
    alice = people[1]
    stranger = new_key({})
    state = build_state(chain["blocks"])
    tx = make_transfer(state, [], alice, wallet[alice], stranger, 10, SAMPLE_NOTE)
    add_dishonest_block(chain, wallet, [tx])
    assert "the receiver is not an account" in verify_chain(chain)


def test_rewards(chain, wallet, people):
    two = copy.deepcopy(chain)
    add_dishonest_block(two, wallet, [reward_transaction(people[1], 99)])
    assert "exactly one reward, found 2" in verify_chain(two)

    block = chain["blocks"][-1]
    other = next(address for address in people if address != block["validator"])
    block["transactions"][0] = reward_transaction(other, 3)
    seal(block, wallet)
    assert "reward does not belong to the validator" in verify_chain(chain)
    del block["transactions"][0]
    seal(block, wallet)
    assert "exactly one reward, found 0" in verify_chain(chain)


def test_second_genesis(chain, wallet):
    stranger = new_key({})
    add_dishonest_block(chain, wallet, create_genesis(stranger, "Mallory")["transactions"])
    assert "allowed only in the first block" in verify_chain(chain)


def test_stakes_are_taken_from_before_the_block(chain, wallet, people):
    assert chain["blocks"][3]["validator"] == people[0]


def test_unstake_returns_coins(chain, wallet, people):
    bob = people[2]
    state = build_state(chain["blocks"])
    chain["pending"] = [make_unstake(state, [], bob, wallet[bob])]
    add_block(chain, state, wallet)
    assert verify_chain(chain) == "Blockchain is valid"


def test_wrong_waiting_transaction_is_not_added(chain, wallet, people):
    state = build_state(chain["blocks"])
    good = make_transfer(state, [], people[1], wallet[people[1]], people[2], 5, SAMPLE_NOTE)
    chain["pending"] = [good, copy.deepcopy(good)]
    block, refused = add_block(chain, state, wallet)
    assert len(block["transactions"]) == 2
    assert len(refused) == 1
    assert verify_chain(chain) == "Blockchain is valid"


def test_broken_file_does_not_stop_the_program(chain):
    assert verify_chain({"blocks": [], "pending": []}) == "Block 0: there is no genesis block"
    del chain["blocks"][1]["transactions"][0]["id"]
    assert verify_chain(chain) == "Block 1: wrong block format"


def test_experiment():
    chain, names, stakes, counts = run_experiment(100)
    assert sorted(stakes.values()) == [20, 30, 50]
    assert sum(counts.values()) == 100
    assert verify_chain(chain) == "Blockchain is valid"
