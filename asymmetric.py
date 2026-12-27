from random import SystemRandom

KEY_BITS = 512
E = 65537
ROUNDS = 20

random = SystemRandom()

SMALL_PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]


def mod_pow(base, exponent, modulus):
    result = 1 % modulus
    base = base % modulus
    while exponent > 0:
        if exponent % 2 == 1:
            result = result * base % modulus
        base = base * base % modulus
        exponent = exponent // 2
    return result


def greatest_common_divisor(a, b):
    while b != 0:
        a, b = b, a % b
    return a


def mod_inverse(a, modulus):
    old_r, r = a, modulus
    old_s, s = 1, 0
    while r != 0:
        quotient = old_r // r
        old_r, r = r, old_r - quotient * r
        old_s, s = s, old_s - quotient * s
    if old_r != 1:
        raise ValueError("The inverse does not exist")
    return old_s % modulus


def is_prime(n):
    """Miller-Rabin check."""
    if n < 2:
        return False
    for prime in SMALL_PRIMES:
        if n % prime == 0:
            return n == prime

    # n - 1 = d * 2^r, where d is odd
    d = n - 1
    r = 0
    while d % 2 == 0:
        d = d // 2
        r += 1

    for _ in range(ROUNDS):
        a = random.randrange(2, n - 1)
        x = mod_pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def generate_prime(bits):
    while True:
        number = random.getrandbits(bits)
        # two highest bits: p * q has exactly KEY_BITS bits; lowest bit: odd
        number |= (1 << (bits - 1)) | (1 << (bits - 2)) | 1
        if is_prime(number):
            return number


def generate_keys():
    """Return (public_key, private_key) = ((n, e), (n, d))."""
    while True:
        p = generate_prime(KEY_BITS // 2)
        q = generate_prime(KEY_BITS // 2)
        phi = (p - 1) * (q - 1)
        if p != q and greatest_common_divisor(E, phi) == 1:
            break
    n = p * q
    d = mod_inverse(E, phi)
    return (n, E), (n, d)


def public_operation(number, public_key):
    n, e = public_key
    return mod_pow(number, e, n)


def private_operation(number, private_key):
    n, d = private_key
    return mod_pow(number, d, n)


def encrypt(message, public_key):
    """Encrypt a text. Returns a list of numbers, one for every part."""
    data = message.encode("utf-8")
    # one byte is kept for the marker 0x01, which saves leading zero bytes
    size = (public_key[0].bit_length() - 1) // 8 - 1
    if size < 1:
        raise ValueError("The key is too small for text")
    ciphertext = []
    for i in range(0, max(len(data), 1), size):
        part = b"\x01" + data[i:i + size]
        ciphertext.append(public_operation(int.from_bytes(part, "big"), public_key))
    return ciphertext


def decrypt(ciphertext, private_key):
    data = b""
    for number in ciphertext:
        number = private_operation(number, private_key)
        part = number.to_bytes((number.bit_length() + 7) // 8, "big")
        data += part[1:]
    # a wrong key gives random bytes, which are often not a correct text
    return data.decode("utf-8", errors="replace")


if __name__ == "__main__":
    print("Small example: p = 61, q = 53, n = 3233, e = 17")
    print(f"d = {mod_inverse(17, 60 * 52)}")
    print(f"65 encrypts to {public_operation(65, (3233, 17))}")
    print(f"2790 decrypts to {private_operation(2790, (3233, 2753))}")
    print()
    text = "Hello from my own RSA! " * 4
    public_key, private_key = generate_keys()
    wrong_key = generate_keys()[1]
    ciphertext = encrypt(text, public_key)
    print(f"Modulus: {public_key[0].bit_length()} bits, parts: {len(ciphertext)}")
    print(f"Correct key gives the message back: {decrypt(ciphertext, private_key) == text}")
    print(f"Wrong key gives the message back:   {decrypt(ciphertext, wrong_key) == text}")
