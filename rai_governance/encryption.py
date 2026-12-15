"""Homomorphic encryption so an auditor can total error counts it cannot read.

Scenario: the face verification system runs at several sites. Each site
encrypts its error counts before sending them. The central auditor adds the
encrypted numbers together without ever decrypting them, so no single site's
results are exposed. Only the oversight board, which holds the private key,
decrypts the final totals.

This uses the Paillier cryptosystem, which is additively homomorphic:
multiplying two ciphertexts gives an encryption of the sum of the plaintexts.

EDUCATIONAL IMPLEMENTATION. It is written out to show how the method works.
Real deployments should use a reviewed library such as `phe` (python-paillier)
or OpenFHE, never hand-written cryptography.
"""
import math
import secrets
from dataclasses import dataclass


def _is_probable_prime(n, rounds=40):
    """Miller-Rabin primality test."""
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29):
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for _ in range(rounds):
        a = secrets.randbelow(n - 3) + 2
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def _random_prime(bits):
    while True:
        candidate = secrets.randbits(bits) | (1 << (bits - 1)) | 1
        if _is_probable_prime(candidate):
            return candidate


@dataclass(frozen=True)
class PublicKey:
    n: int

    @property
    def n_squared(self):
        return self.n * self.n

    def encrypt(self, m):
        if not 0 <= m < self.n:
            raise ValueError("plaintext out of range")
        while True:
            r = secrets.randbelow(self.n - 1) + 1
            if math.gcd(r, self.n) == 1:
                break
        # With generator g = n + 1, g^m mod n^2 simplifies to 1 + m*n.
        return ((1 + m * self.n) * pow(r, self.n, self.n_squared)) % self.n_squared

    def add(self, c1, c2):
        """Encrypted addition: returns an encryption of m1 + m2."""
        return (c1 * c2) % self.n_squared


@dataclass(frozen=True)
class PrivateKey:
    public_key: PublicKey
    lam: int
    mu: int

    def decrypt(self, c):
        n = self.public_key.n
        x = pow(c, self.lam, self.public_key.n_squared)
        return ((x - 1) // n * self.mu) % n


def generate_keypair(bits=1024):
    """Return (public_key, private_key). `bits` is the size of n."""
    while True:
        p, q = _random_prime(bits // 2), _random_prime(bits // 2)
        if p != q and math.gcd(p * q, (p - 1) * (q - 1)) == 1:
            break
    n = p * q
    lam = math.lcm(p - 1, q - 1)
    mu = pow(lam, -1, n)
    public = PublicKey(n)
    return public, PrivateKey(public, lam, mu)


def encrypted_total(public_key, ciphertexts):
    """Add a list of ciphertexts without decrypting any of them."""
    total = public_key.encrypt(0)
    for c in ciphertexts:
        total = public_key.add(total, c)
    return total
