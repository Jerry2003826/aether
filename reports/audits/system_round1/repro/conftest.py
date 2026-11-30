"""System round 1 audit regression suite.

These cases failed on the audited baseline d6ed382 and assert the repaired invariants.
They run in the Linux integration job with the real PostgreSQL, Temporal and Docker fixtures.
"""

from tests.integration.conftest import (  # noqa: F401
    admin_url,
    aether_admin,
    api_db,
    clean_db,
    client,
    role_urls,
)
