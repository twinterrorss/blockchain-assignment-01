from sha256 import sha256
from asymmetric import generate_keys, public_operation, private_operation


def hash_number(message):
    return int(sha256(message), 16)


def sign(message, private_key):
    return format(private_operation(hash_number(message), private_key), "x")


def verify(message, signature, public_key):
    try:
        number = int(signature, 16)
    except (TypeError, ValueError):
        return False
    # only one way to write a signature is accepted
    if number >= public_key[0] or format(number, "x") != signature:
        return False
    return public_operation(number, public_key) == hash_number(message)


if __name__ == "__main__":
    public_key, private_key = generate_keys()
    other_public_key = generate_keys()[0]
    message = "Alice -> Bob: 30"
    signature = sign(message, private_key)
    print(f"Message:   {message}")
    print(f"Signature: {signature}")
    print(f"1. Valid signature:  {verify(message, signature, public_key)}")
    print(f"2. Changed message:  {verify('Alice -> Bob: 31', signature, public_key)}")
    print(f"3. Wrong public key: {verify(message, signature, other_public_key)}")
