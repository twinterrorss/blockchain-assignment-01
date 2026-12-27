import pytest

from asymmetric import generate_keys
from transactions import (
    SAMPLE_NOTE, apply_transaction, check_transaction, faucet_transaction, genesis_transaction,
    key_to_address, new_output, new_state, new_transaction, reward_transaction,
    transaction_id,
)
from wallet import balance, make_stake, make_transfer, make_unstake

KEYS = {}
for person in ["Victor", "Alice", "Bob"]:
    public_key, private_key = generate_keys()
    KEYS[person] = (key_to_address(public_key), private_key)

VICTOR, VICTOR_KEY = KEYS["Victor"]
ALICE, ALICE_KEY = KEYS["Alice"]
BOB, BOB_KEY = KEYS["Bob"]


@pytest.fixture
def state():
    state = new_state()
    apply_transaction(genesis_transaction(VICTOR, "Victor"), state)
    apply_transaction(faucet_transaction(ALICE, "Alice"), state)
    apply_transaction(faucet_transaction(BOB, "Bob"), state)
    return state


def coin_of(state, address):
    return [coin for coin, output in state["utxo"].items() if output["address"] == address][0]


def alice_tx(state, outputs, coins=None, tx_type="transfer"):
    coins = coins or [coin_of(state, ALICE)]
    return new_transaction(tx_type, coins, outputs, SAMPLE_NOTE, ALICE, ALICE_KEY)


def test_transfer_with_change(state):
    tx = make_transfer(state, [], ALICE, ALICE_KEY, BOB, 30, SAMPLE_NOTE)
    assert [output["amount"] for output in tx["outputs"]] == [30, 70]
    assert check_transaction(tx, state) is None
    apply_transaction(tx, state)
    assert balance(state, ALICE) == (70, 0)
    assert balance(state, BOB) == (130, 0)


def test_rule_1_input_does_not_exist_or_is_spent(state):
    tx = make_transfer(state, [], ALICE, ALICE_KEY, BOB, 30, SAMPLE_NOTE)
    unknown = alice_tx(state, [new_output(BOB, 100)], [("0" * 64, 0)])
    assert "does not exist" in check_transaction(unknown, state)
    apply_transaction(tx, state)
    old_coin = (tx["inputs"][0]["tx_id"], tx["inputs"][0]["output"])
    again = alice_tx(state, [new_output(BOB, 100)], [old_coin])
    assert "already spent" in check_transaction(again, state)


def test_rule_2_same_output_twice(state):
    coin = coin_of(state, ALICE)
    twice = alice_tx(state, [new_output(BOB, 200)], [coin, coin])
    assert "twice" in check_transaction(twice, state)
    first = alice_tx(state, [new_output(BOB, 100)])
    second = alice_tx(state, [new_output(VICTOR, 100)])
    assert check_transaction(first, state) is None
    assert "waiting" in check_transaction(second, state, [first])


def test_rule_3_input_of_another_account(state):
    tx = alice_tx(state, [new_output(ALICE, 100)], [coin_of(state, BOB)])
    assert "does not belong" in check_transaction(tx, state)


def test_rule_4_wrong_signature(state):
    # Bob says that he is Alice, but signs with his own key
    tx = new_transaction("transfer", [coin_of(state, ALICE)], [new_output(BOB, 100)],
                         SAMPLE_NOTE, ALICE, BOB_KEY)
    assert check_transaction(tx, state) == "the signature is wrong"


@pytest.mark.parametrize("field, value", [
    ("address", VICTOR), ("amount", 31), ("locked", True),
])
def test_signature_covers_outputs(state, field, value):
    tx = make_transfer(state, [], ALICE, ALICE_KEY, BOB, 30, SAMPLE_NOTE)
    tx["outputs"][0][field] = value
    assert "id does not match" in check_transaction(tx, state)
    tx["id"] = transaction_id(tx)
    assert check_transaction(tx, state) == "the signature is wrong"


def test_signature_covers_type_and_note(state):
    for field, value in [("type", "stake"), ("note", "for lunch")]:
        tx = make_transfer(state, [], ALICE, ALICE_KEY, BOB, 30, SAMPLE_NOTE)
        tx[field] = value
        tx["id"] = transaction_id(tx)
        assert check_transaction(tx, state) == "the signature is wrong"


@pytest.mark.parametrize("amount", [0, -5, 1.5, 30.0, "30", True])
def test_rule_5_wrong_amount(state, amount):
    tx = alice_tx(state, [new_output(BOB, amount), new_output(ALICE, 70)])
    assert "whole number" in check_transaction(tx, state)


def test_rule_6_sums_are_not_equal(state):
    for amount in [99, 101]:
        tx = alice_tx(state, [new_output(BOB, amount)])
        assert "sum of inputs" in check_transaction(tx, state)


def test_rule_7_locked_coins(state):
    for tx_type, locked in [("transfer", False), ("stake", True)]:
        tx = new_transaction(tx_type, [coin_of(state, VICTOR)], [new_output(VICTOR, 50, locked)],
                             SAMPLE_NOTE, VICTOR, VICTOR_KEY)
        assert check_transaction(tx, state) == "locked coins cannot be spent"


def test_rule_8_last_unstake(state):
    unstake = make_unstake(state, [], VICTOR, VICTOR_KEY)
    assert "no locked coins" in check_transaction(unstake, state)
    apply_transaction(make_stake(state, [], BOB, BOB_KEY, 50), state)
    assert balance(state, BOB) == (50, 50)
    assert check_transaction(unstake, state) is None
    # two waiting unstakes together would also leave nothing
    bob_unstake = make_unstake(state, [unstake], BOB, BOB_KEY)
    assert "no locked coins" in check_transaction(bob_unstake, state, [unstake])
    apply_transaction(unstake, state)
    assert balance(state, VICTOR) == (50, 0)


def test_stake_only_for_yourself(state):
    tx = alice_tx(state, [new_output(BOB, 100, True)], tx_type="stake")
    assert "to the sender" in check_transaction(tx, state)
    not_locked = alice_tx(state, [new_output(ALICE, 100)], tx_type="stake")
    assert "lock mark" in check_transaction(not_locked, state)


def test_only_accounts_can_receive(state):
    stranger = key_to_address(generate_keys()[0])
    tx = make_transfer(state, [], ALICE, ALICE_KEY, stranger, 30, SAMPLE_NOTE)
    assert check_transaction(tx, state) == "the receiver is not an account"


def test_program_transactions(state):
    assert check_transaction(reward_transaction(VICTOR, 1), state) is None
    assert "again" in check_transaction(faucet_transaction(ALICE, "Alice again"), state)
    assert "again" in check_transaction(faucet_transaction(VICTOR, "Victor again"), state)
    big = new_transaction("reward", [], [new_output(VICTOR, 1000)], "block 1")
    assert "must give 10" in check_transaction(big, state)


def test_wrong_format(state):
    good = make_transfer(state, [], ALICE, ALICE_KEY, BOB, 30, SAMPLE_NOTE)
    for tx in [None, {}, {**good, "type": "gift"}, {**good, "outputs": []}, {**good, "inputs": ["x"]},
               {**good, "extra": 1}, {**good, "note": "x" * 101}]:
        assert check_transaction(tx, state) == "wrong transaction format"
    no_inputs = {**good, "inputs": []}
    no_inputs["id"] = transaction_id(no_inputs)
    assert "no inputs" in check_transaction(no_inputs, state)
