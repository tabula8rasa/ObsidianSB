from scripts.relationships_demo import compare


def test_select_counts():
    assert compare() == [7, 3, 1]
