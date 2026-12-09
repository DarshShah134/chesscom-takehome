import pytest

from ttpredict.labels import CLASSES, white_outcome


def test_class_order():
    assert CLASSES == ("W", "D", "L")


@pytest.mark.parametrize(
    "white,black,expected",
    [
        ("win", "checkmated", "W"),
        ("win", "resigned", "W"),
        ("win", "timeout", "W"),
        ("win", "abandoned", "W"),
        ("checkmated", "win", "L"),
        ("resigned", "win", "L"),
        ("timeout", "win", "L"),
        ("agreed", "agreed", "D"),
        ("repetition", "repetition", "D"),
        ("stalemate", "stalemate", "D"),
        ("insufficient", "insufficient", "D"),
        ("50move", "50move", "D"),
        ("timevsinsufficient", "timevsinsufficient", "D"),
    ],
)
def test_outcome_from_white(white, black, expected):
    assert white_outcome(white, black) == expected


def test_unknown_code_raises():
    with pytest.raises(ValueError):
        white_outcome("bughousepartnerlose", "win_maybe")
