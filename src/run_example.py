import argparse
import json

from property_onboarding import InfraiClient, decide_onboarding, public_summary, sample_packet


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the property onboarding example")
    parser.add_argument("--live", action="store_true", help="create the accepted account through Infrai")
    parser.add_argument("--email", help="recipient email for a live account")
    parser.add_argument("--idempotency-key", help="account creation key; reuse for retries, change for a fresh onboarding")
    args = parser.parse_args()
    if args.live and not args.email:
        parser.error("--email is required with --live")
    packet = sample_packet(args.email or "ava@example.com")
    decision = decide_onboarding(packet, {"MAPLE-42"}, idempotency_key=args.idempotency_key)
    if args.live and decision.accepted and decision.account_payload is not None:
        session = InfraiClient().create_account_and_session(decision.account_payload)
        print(json.dumps({"onboarding": public_summary(packet, decision), "session": session}, indent=2))
        return
    print(json.dumps(public_summary(packet, decision), indent=2))


if __name__ == "__main__":
    main()
