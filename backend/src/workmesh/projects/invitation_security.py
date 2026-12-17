from __future__ import annotations

import hmac
from dataclasses import dataclass

from workmesh.core.security import (
    generate_invitation_code,
    hash_invitation_code,
    invitation_code_prefix,
)


@dataclass(frozen=True)
class InvitationCodePair:
    plaintext_code: str
    code_hash: str
    code_prefix: str


def create_invitation_code() -> InvitationCodePair:
    code = generate_invitation_code()
    return InvitationCodePair(
        plaintext_code=code,
        code_hash=hash_invitation_code(code),
        code_prefix=invitation_code_prefix(code),
    )


def matches_invitation_code(plaintext_code: str, stored_hash: str) -> bool:
    # Constant-time compare; never compare plaintext directly.
    return hmac.compare_digest(hash_invitation_code(plaintext_code), stored_hash)
