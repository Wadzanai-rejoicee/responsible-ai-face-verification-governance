from rai_governance.encryption import encrypted_total, generate_keypair

PUBLIC, PRIVATE = generate_keypair(bits=512)  # small key keeps tests fast


def test_encrypt_decrypt_roundtrip():
    for m in (0, 1, 42, 123456789):
        assert PRIVATE.decrypt(PUBLIC.encrypt(m)) == m


def test_same_value_encrypts_differently():
    assert PUBLIC.encrypt(7) != PUBLIC.encrypt(7)


def test_homomorphic_addition():
    values = [3, 10, 250, 0, 17]
    total = encrypted_total(PUBLIC, [PUBLIC.encrypt(v) for v in values])
    assert PRIVATE.decrypt(total) == sum(values)
