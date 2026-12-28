"""Constructed controls; not a public defect dataset."""
def test_pass():
    assert 2 + 2 == 4

def test_expected_failure():
    assert False, 'intentional assertion failure for exit-preservation control'
