import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from property_onboarding import OnboardingPacket, decide_onboarding, sample_packet


def test_invite_code_controls_account_creation_payload() -> None:
    accepted = decide_onboarding(sample_packet(), {"MAPLE-42"})
    assert accepted.accepted is True
    assert accepted.account_payload is not None
    assert accepted.account_payload["email"] == "ava@example.com"

    rejected_packet = OnboardingPacket("ava@example.com", "Ava Chen", "WRONG", (), (), ())
    rejected = decide_onboarding(rejected_packet, {"MAPLE-42"})
    assert rejected.accepted is False
    assert rejected.account_payload is None


def test_account_idempotency_key_can_identify_a_fresh_onboarding() -> None:
    packet = sample_packet()
    default = decide_onboarding(packet, {"MAPLE-42"})
    first = decide_onboarding(packet, {"MAPLE-42"}, idempotency_key="onboarding:first")
    fresh = decide_onboarding(packet, {"MAPLE-42"}, idempotency_key="onboarding:fresh")
    retry = decide_onboarding(packet, {"MAPLE-42"}, idempotency_key="onboarding:fresh")
    assert default.account_payload["idempotency_key"] == f"resident:{packet.email}"
    assert first.account_payload["idempotency_key"] != fresh.account_payload["idempotency_key"]
    assert fresh.account_payload == retry.account_payload
