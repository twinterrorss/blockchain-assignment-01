# My handmade blockchain

A small Bitcoin-style blockchain written in plain Python for the course
**Blockchain Technologies 1**.

- **Assignment 1** (branch `assignment-1`): SHA-256, Merkle tree, blocks, mining
  with Proof of Work, verification.
- **Assignment 2** (branch `assignment-2`, this version): RSA, digital signatures,
  accounts and wallets, UTXO transactions, Proof of Stake, full verification.

No cryptographic or blockchain libraries are used. `sha256.py` and `merkle.py`
come from Assignment 1 without changes and are imported as libraries.


> ⚠️ **This is a learning project.** The code is simplified and has never been
> audited. Please don't use it for real data or real money.

## How to run

You only need Python 3.9 or newer. There is nothing to install for the program itself.

```
python client.py
```

The first start asks for the name of the starting validator (Victor by default),
creates its keys and the genesis block with 50 locked coins.

Open a second terminal in the same folder and start the second client:

```
python client.py
```

Both clients use the same blockchain file, `chain2.json`, and read it again before
every command. By default they also use the same wallet file, `wallet.json`. To give
a client its own wallet, write another file name:

```
python client.py wallet_bob.json
```

If it is the turn of a validator whose key is not in this wallet, **Create block**
shows whose turn it is.

The menu:

```
 1. Create an account              8. Create block
 2. Show accounts and balances     9. Verify
 3. Show one account              10. Show blocks and block details
 4. Send coins                    11. Find a transaction by ID
 5. Stake (lock coins)            12. Check a transaction with a Merkle proof
 6. Unstake (unlock coins)        13. Run the four attacks
 7. Show waiting transactions      0. Exit
```

Other programs:

```
python asymmetric.py       # small RSA example and encryption of a long text
python signature.py        # valid signature, changed message, wrong public key
python experiment.py       # 100 blocks with stakes 50, 30 and 20
python experiment.py 1000  # the same with 1000 blocks
python attacks.py          # four attacks on a copy of chain2.json
```

To start over, delete `chain2.json` and `wallet.json`.

## How to run the tests

```
pip install pytest
pytest -v
```

The tests cover the encryption, the signature, every transaction rule, Proof of
Stake, the demonstration scenario, full verification and the four attacks. The
tests of the hash function and the Merkle tree from Assignment 1 are still there.

## How the project is organised

| File | What it does |
|---|---|
| `sha256.py`, `merkle.py`, `avalanche.py` | From Assignment 1, not changed |
| `asymmetric.py` | RSA: Miller–Rabin, key generation, encrypt, decrypt |
| `signature.py` | Signature: my hash + my RSA |
| `transactions.py` | Transactions, UTXO set, rejection rules |
| `wallet.py` | Private keys file, balance, choosing coins, signing |
| `accounts.py` | Adds new accounts and checked transactions to the waiting list |
| `blockchain.py` | Block structure, genesis block, chain file |
| `pos.py` | Stakes and the choice of the validator |
| `create_block.py` | Creates and signs the next block |
| `verify.py` | Repeats and checks the whole chain |
| `attacks.py` | Four attacks on a copy of the chain |
| `experiment.py` | Compares the share of blocks with the share of the stake |
| `client.py` | The console menu and the explorer |

## Which asymmetric algorithm and why

I chose **RSA**, because the same key pair works for encryption and for the
signature. The modulus `n` has 512 bits and `e = 65537`. The primes are checked with
Miller–Rabin (20 rounds). Fast power, greatest common divisor and modular inverse
are written by hand. The only outside help is `random.SystemRandom`, which takes
random numbers from the operating system.

A text is split into parts of 62 bytes. Every part gets the byte `01` in front, so
that zero bytes at the beginning are not lost, and becomes a number smaller than `n`.

**Signature.** `sign` is the private-key operation on the hash. The hash has 256
bits, so it is always smaller than `n` and `h mod n` is not needed. In a 64-bit
version `h mod n` would be weaker: only about 32 bits of the hash would be left, so
it would be easy to find another message with the same number and the same signature.

## Main rules

- The address is the full public key: `e:n` in hex. The console shows a short form,
  such as `Alice (3f9a…c21e)`.
- There is no balance field. The balance is the sum of unspent outputs.
- The transaction id is the hash of all fields without the signatures. Every input
  also has the public key of the sender, as in Bitcoin. The signature covers the
  type, the inputs, the outputs, the note and the time.
- The Merkle tree is built from the transaction ids.
- The account name is saved in the note of its faucet (or genesis) transaction, so
  every client can show it.
- A new transaction can spend only confirmed outputs. The change can be spent after
  the next block.
- Unstake unlocks all locked coins of the account.
- Every account must have a faucet transaction before it can receive coins.

## Four attacks

| Attack | What Verify finds |
|---|---|
| Change the amount of a confirmed transfer | The transaction id does not match its content |
| Spend coins of another account | The signature is wrong |
| Spend the same output twice | The input is already spent |
| Create a block when it is not your turn | Wrong validator |

In attacks 2 and 3 the dishonest block has a correct hash and a real signature of the
chosen validator, so only the transaction checks can find the problem.

## Changes to Assignment 1

Nothing in Assignment 1 had to be fixed. `mining.py` was removed from this branch,
because Proof of Stake replaces mining. It stays in the branch `assignment-1`.

## Known limits

- **RSA is simplified.** 512 bits is too small today and can be factored. There is no
  random padding, so the same text always gives the same ciphertext.
- **The wallet is not encrypted.** Anyone who gets the wallet file gets the coins.
- **Anyone can create accounts**, and every account gets 100 free coins. A real
  network cannot allow this.
- **The validator can influence the choice.** The next validator depends on the block
  hash, and the hash changes with the time or the set of transactions. A dishonest
  validator can try several versions of a block and keep the one it likes.
- **No punishment.** A dishonest validator does not lose its stake, and if the chosen
  validator is away, the chain waits for it.
- **The history can be written again by old validators.** If somebody has the keys of
  the validators, he can build another valid chain. Verify checks one chain and cannot
  know which of two valid chains is the real one.
- **No network.** The "network" is one shared file. If two clients write at exactly the
  same time, one change can be lost.
- **Slow.** The hash function is pure Python, and every check repeats the whole chain.