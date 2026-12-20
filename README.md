# My handmade blockchain

A small Bitcoin-style blockchain written in plain Python for the course
**Blockchain Technologies 1, Assignment 1**.

Everything here is built by hand: the SHA-256 hash function, the Merkle tree,
the blocks, the mining and the verification. No `hashlib` and no blockchain
libraries are used. The goal was to understand how these pieces work, not to
build something fast or secure.

> ⚠️ **This is a learning project.** The code is simplified and has never been
> audited. Please don't use it for real data or real money.

## What it can do

- hash any text with my own SHA-256;
- show the avalanche effect (change one character and see how many bits change);
- collect records like `Alice -> Bob: 30` and mine them into blocks;
- mine blocks with a simple Proof of Work: the block hash must start with `00`;
- prove that a record belongs to a block with a Merkle proof;
- check the whole chain and point to the first broken block;
- run several clients in different terminal windows on the same chain file.

## How to run

You only need Python 3. There is nothing to install for the program itself.

Start a client and give it a miner name:

```
python client.py Miner1
```

Open a second terminal in the same folder and start another one:

```
python client.py Miner2
```

Both clients work with the same file, `chain.json`. It is created
automatically, together with the genesis block, the first time you run the
program. Each client reads the file again before every command, so it sees
blocks mined in the other window.

The menu:

```
1. Add a record
2. Show waiting records
3. Mine
4. Verify
5. Show blocks and block details
6. Check a record with a Merkle proof
0. Exit
```

To see the avalanche effect:

```
python avalanche.py
```

To start over with a fresh chain, just delete `chain.json`.

## How to run the tests

The tests use `pytest`:

```
pip install pytest
pytest -v
```

They check SHA-256 against the official test values, the Merkle roots from the
assignment, the padding, mining and verification (including a chain that was
changed by hand).

## How the project is organised

| File | What it does |
|---|---|
| `sha256.py` | SHA-256 written from scratch. It is a separate module, and the rest of the project imports it with `from sha256 import sha256` |
| `avalanche.py` | Counts how many of the 256 bits change between two hashes |
| `merkle.py` | Merkle root, Merkle proof and proof checking |
| `blockchain.py` | Block structure, genesis block, saving and loading `chain.json` |
| `mining.py` | Proof of Work: increases the nonce until the hash starts with `00` |
| `verify.py` | Checks the whole chain from the genesis block |
| `client.py` | The console menu |
| `test_*.py` | Tests for each part |

The flow is the same as in Bitcoin, just much simpler:

```
hash → Merkle tree → block → mining → verification
```

## Which hash function and why

I chose **SHA-256**, because Bitcoin uses it. The round constants and the
initial values are copied from the official standard (FIPS 180-4). The rest
(padding, bit rotations, message schedule and all 64 rounds) is written by hand.

It gives the expected results for the official test values, for example:

- `""` → `e3b0c442...7852b855`
- `"abc"` → `ba7816bf...f20015ad`

## Known limits

This is a toy, so a lot is missing on purpose:

- **No signatures, keys or balances.** A record is just text, and anyone can
  write `Alice -> Bob: 1000000`. That is planned for Assignment 2.
- **No network.** The "network" is one shared file on one computer.
- **Mining at the same moment is not handled.** If two clients mine at exactly
  the same time, one block can overwrite the other.
- **Very easy difficulty.** Only two zeros (`00`), so a block takes about 256
  attempts. Bitcoin needs far more.
- **Re-mining is not detected.** If someone changes an old record and then
  mines that block and all blocks after it again, Verify will say the chain is
  valid. In real Bitcoin this is protected by the work of the whole network,
  not by the code alone.
- **Slow.** Pure Python SHA-256 is much slower than `hashlib`. That is fine for
  this project, but it would not be fine for real mining.