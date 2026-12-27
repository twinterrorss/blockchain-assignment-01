import pytest

from accounts import add_transaction, current_state, open_account
from blockchain import create_chain, load_chain
from create_block import create_block
from pos import choose_validator, get_stakes
from sha256 import sha256
from signature import verify
from transactions import SAMPLE_NOTE, address_to_key, reward_transaction
from wallet import balance, create_account, load_wallet, make_stake, make_transfer


def test_choice_is_repeatable_and_follows_the_formula():
    stakes = {"b": 30, "a": 50, "c": 20}
    for index in range(50):
        prev_hash = sha256(f"block {index}")
        ticket = int(sha256(prev_hash + str(index)), 16) % 100
        expected = "a" if ticket < 50 else "b" if ticket < 80 else "c"
        assert choose_validator(prev_hash, index, stakes) == expected
        # the order of the dictionary is not important
        assert choose_validator(prev_hash, index, dict(sorted(stakes.items()))) == expected


def test_shares_are_close_to_stakes():
    stakes = {"a": 50, "b": 30, "c": 20}
    chosen = [choose_validator(sha256(str(i)), i, stakes) for i in range(2000)]
    for address, stake in stakes.items():
        assert abs(chosen.count(address) / 2000 - stake / 100) < 0.05


def test_demonstration_scenario(tmp_path):
    chain_file, wallet_file = tmp_path / "chain2.json", tmp_path / "wallet.json"
    victor = create_account(wallet_file)
    create_chain(chain_file, victor, "Victor")

    def balances():
        state = current_state(load_chain(chain_file))
        return [balance(state, address) for address in [victor, alice, bob]]

    def pay(make, sender, *args):
        chain = load_chain(chain_file)
        key = load_wallet(wallet_file)[sender]
        tx = make(current_state(chain), chain["pending"], sender, key, *args)
        add_transaction(chain_file, tx)

    alice = open_account(chain_file, wallet_file, "Alice")
    bob = open_account(chain_file, wallet_file, "Bob")
    wallet = load_wallet(wallet_file)
    block, refused = create_block(chain_file, wallet)
    assert refused == []
    assert block["validator"] == victor
    assert verify(block["hash"], block["signature"], address_to_key(victor))
    assert balances() == [(10, 50), (100, 0), (100, 0)]

    pay(make_transfer, alice, bob, 30, SAMPLE_NOTE)
    create_block(chain_file, wallet)
    assert balances() == [(20, 50), (70, 0), (130, 0)]

    with pytest.raises(ValueError, match="needed 500, available 70"):
        pay(make_transfer, alice, bob, 500, SAMPLE_NOTE)

    pay(make_stake, bob, 50)
    create_block(chain_file, wallet)
    assert balances() == [(30, 50), (70, 0), (80, 50)]
    with pytest.raises(ValueError, match="available 80, locked 50"):
        pay(make_transfer, bob, alice, 130, SAMPLE_NOTE)

    assert get_stakes(current_state(load_chain(chain_file))) == {victor: 50, bob: 50}
    validators = {create_block(chain_file, wallet)[0]["validator"] for _ in range(40)}
    assert validators == {victor, bob}


def test_wallet_without_the_key_cannot_create_a_block(tmp_path):
    victor = create_account(tmp_path / "wallet.json")
    create_chain(tmp_path / "chain2.json", victor, "Victor")
    with pytest.raises(ValueError, match="turn of Victor"):
        create_block(tmp_path / "chain2.json", {})


def test_user_cannot_create_coins(tmp_path):
    victor = create_account(tmp_path / "wallet.json")
    create_chain(tmp_path / "chain2.json", victor, "Victor")
    with pytest.raises(ValueError, match="only by the program"):
        add_transaction(tmp_path / "chain2.json", reward_transaction(victor, 1))
    with pytest.raises(ValueError, match="already used"):
        open_account(tmp_path / "chain2.json", tmp_path / "wallet.json", "victor")
