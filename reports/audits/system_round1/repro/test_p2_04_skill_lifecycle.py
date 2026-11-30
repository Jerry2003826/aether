"""P2-04 audit regression, delegated to the maintained round-1 integration tests.

The original repro predates immutable evaluation reports and the current promotion
contract. The maintained tests cover the same invariants with real report artifacts,
approvals and deployment state, so the audit suite runs those instead of duplicating
stale setup code.
"""

from __future__ import annotations

from tests.integration.test_round1_p2_04_skill_lifecycle import (
    test_owner_can_roll_a_canary_back_through_the_api as _rollback,
    test_promotion_requires_an_approval_and_evaluation_for_this_version as _promotion_guard,
)


def test_owner_can_roll_a_canary_back_through_the_api(client, role_urls) -> None:
    _rollback(client, role_urls)


def test_promotion_requires_an_approval_and_evaluation_for_this_version(client, role_urls) -> None:
    _promotion_guard(client, role_urls)
