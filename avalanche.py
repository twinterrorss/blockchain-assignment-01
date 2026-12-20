from sha256 import sha256


def count_different_bits(hash1, hash2):
    diff = int(hash1, 16) ^ int(hash2, 16)
    return bin(diff).count("1")


def avalanche(text1, text2):
    hash1 = sha256(text1)
    hash2 = sha256(text2)
    bits = count_different_bits(hash1, hash2)
    return hash1, hash2, bits


if __name__ == "__main__":
    text1 = "Alice -> Bob: 30"
    text2 = "Alice -> Bob: 31"
    hash1, hash2, bits = avalanche(text1, text2)
    print(f"{text1!r}: {hash1}")
    print(f"{text2!r}: {hash2}")
    print(f"Changed bits: {bits} of 256 ({bits * 100 / 256:.1f}%)")
