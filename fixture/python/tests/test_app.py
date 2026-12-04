from app import greeting


def test_greeting():
    assert greeting("alva") == "hello, alva"
    assert greeting("") == "hello, world"
