"""Run the shared full-flow auth cases in the normal pytest suite."""

from scripts.auth_integration_cases import (
    configured_event,
    test_anonymous_real_business_routes_cannot_use_submitted_identity,
    test_real_registration_login_entry_booking_and_logout,
    test_two_real_accounts_cannot_access_or_replace_each_others_records,
)
