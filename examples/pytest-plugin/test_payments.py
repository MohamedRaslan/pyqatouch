from pytest_qatouch import TR


@TR(1)
def test_checkout_with_a_saved_card():
    assert True


@TR(2)
def test_checkout_with_a_new_card():
    assert True


@TR(11)
def test_full_refund():
    assert 1 + 1 == 3, "refund total is off by one"


@TR(18)
def test_add_a_card():
    assert True
