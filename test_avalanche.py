from avalanche import count_different_bits, avalanche


def test_count_different_bits():
    assert count_different_bits("00", "00") == 0
    assert count_different_bits("00", "ff") == 8


def test_one_character_changes_many_bits():
    hash1, hash2, bits = avalanche("abc", "abd")
    assert hash1 != hash2
    assert 64 < bits < 192
