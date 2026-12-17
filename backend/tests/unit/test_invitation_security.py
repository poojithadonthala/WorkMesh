from __future__ import annotations

from workmesh.core.security import (
    generate_invitation_code,
    hash_invitation_code,
    invitation_code_prefix,
)
from workmesh.projects.invitation_service import matches_invitation_code


def test_invitation_code_generation_is_random_and_prefixed() -> None:
    c1 = generate_invitation_code()
    c2 = generate_invitation_code()
    assert c1 != c2
    assert len(c1) >= 20
    assert invitation_code_prefix(c1) == c1[:8]


def test_invitation_hash_is_stable_and_not_plaintext() -> None:
    code = "sample-code-ABC123"
    h1 = hash_invitation_code(code)
    h2 = hash_invitation_code(code)
    assert h1 == h2
    assert h1 != code
    assert code not in h1


def test_invitation_hash_comparison_uses_hash_not_plaintext() -> None:
    code = generate_invitation_code()
    stored_hash = hash_invitation_code(code)
    assert matches_invitation_code(code, stored_hash) is True
    assert matches_invitation_code(code + "x", stored_hash) is False
