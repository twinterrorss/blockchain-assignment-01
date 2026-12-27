import pytest

from asymmetric import (
    generate_keys, encrypt, decrypt, public_operation, private_operation,
    mod_pow, mod_inverse, greatest_common_divisor, is_prime,
)


def test_small_example_from_assignment():
    assert mod_inverse(17, 60 * 52) == 2753
    assert public_operation(65, (3233, 17)) == 2790
    assert private_operation(2790, (3233, 2753)) == 65


def test_maths():
    for base in range(12):
        for exponent in range(12):
            assert mod_pow(base, exponent, 13) == base ** exponent % 13
    assert greatest_common_divisor(48, 36) == 12
    with pytest.raises(ValueError):
        mod_inverse(6, 9)


def test_is_prime():
    primes = [n for n in range(100) if is_prime(n)]
    assert primes == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47,
                      53, 59, 61, 67, 71, 73, 79, 83, 89, 97]
    assert is_prime(2 ** 127 - 1)
    # Carmichael numbers and a product of two big primes
    assert not is_prime(561)
    assert not is_prime(3215031751)
    assert not is_prime((2 ** 127 - 1) * (2 ** 89 - 1))


def test_every_key_pair_is_new():
    public1, private1 = generate_keys()
    public2, private2 = generate_keys()
    assert public1 != public2
    assert private1 != private2
    assert public1[0].bit_length() == 512


@pytest.mark.parametrize("message", [
    "", "A", "Alice -> Bob: 30", "\x00\x00zeros first", "Привет, Алиса! 🙂", "long text " * 50,
])
def test_encrypt_and_decrypt(message):
    public_key, private_key = generate_keys()
    ciphertext = encrypt(message, public_key)
    assert all(number < public_key[0] for number in ciphertext)
    assert decrypt(ciphertext, private_key) == message


def test_wrong_key_does_not_decrypt():
    public_key, private_key = generate_keys()
    wrong_key = generate_keys()[1]
    for message in ["secret", "secret " * 30]:
        assert decrypt(encrypt(message, public_key), wrong_key) != message
