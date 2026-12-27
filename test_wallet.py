import pytest

from signature import sign, verify
from transactions import address_to_key, apply_transaction, faucet_transaction, genesis_transaction, new_state
from wallet import balance, choose_coins, create_account, load_wallet, short_name


def test_account_is_saved_in_wallet(tmp_path):
    filename = tmp_path / "wallet.json"
    alice = create_account(filename)
    bob = create_account(filename)
    wallet = load_wallet(filename)
    assert alice != bob
    assert list(wallet) == [alice, bob]
    # the address is the public key of the saved private key
    assert verify("test", sign("test", wallet[alice]), address_to_key(alice))
    assert not verify("test", sign("test", wallet[alice]), address_to_key(bob))


def test_balance_is_sum_of_unspent_outputs(tmp_path):
    victor = create_account(tmp_path / "wallet.json")
    alice = create_account(tmp_path / "wallet.json")
    state = new_state()
    apply_transaction(genesis_transaction(victor, "Victor"), state)
    apply_transaction(faucet_transaction(alice, "Alice"), state)
    assert balance(state, victor) == (0, 50)
    assert balance(state, alice) == (100, 0)
    assert short_name(alice, state["names"]).startswith("Alice (")
    with pytest.raises(ValueError, match="needed 500, available 100"):
        choose_coins(state, alice, 500, [])
