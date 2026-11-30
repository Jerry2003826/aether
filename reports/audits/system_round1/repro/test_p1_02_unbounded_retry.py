"""P1-02 audit regression, delegated to the maintained round-1 retry tests.

Deleting a succeeded task answer is now intentionally rejected as retained
evidence, so the original repro trigger is obsolete. The maintained tests cover
both the legacy tombstone path and an injected deterministic ArtifactError.
"""

from __future__ import annotations

from tests.integration.test_system_p1_retry import (
    test_artifact_error_is_not_retried_forever as _artifact_error,
    test_poisoned_execute_activity_is_not_retried_forever as _poisoned_activity,
)


def test_poisoned_execute_activity_is_not_retried_forever(client, role_urls) -> None:
    _poisoned_activity(client, role_urls)


def test_artifact_error_is_not_retried_forever(client, role_urls, monkeypatch) -> None:
    _artifact_error(client, role_urls, monkeypatch)
