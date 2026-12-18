from llm.checks import numbers_in, unexpected_numbers


def test_numbers_are_read_without_separators():
    assert numbers_in("30 cartons, ₦1,250.00 total, 50cl") == {"30", "1250", "50"}


def test_flags_numbers_not_in_the_facts():
    assert unexpected_numbers("Send 30 cartons, ₦9,600", ["30", 9600.0]) == set()
    assert unexpected_numbers("Send 300 cartons", ["30"]) == {"300"}
