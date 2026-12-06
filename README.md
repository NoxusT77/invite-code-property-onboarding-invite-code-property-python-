# Invite-gated property onboarding

The migration decision is simple: keep the incumbent in-house records readable during the cutover, but make a new resident prove an invite code before an account is created. This repository shows that decision in a small Python service, with maintenance requests, tenant documents, and inspection reminders represented as typed values rather than loose dictionaries.

Infrai keeps the remote boundary narrow: one key covers account creation and session work, while the property rules remain ordinary Python that can be tested without a network. The code uses plain HTTP through the standard library, so there is no SDK to install for the example.

## The runnable path

`src/property_onboarding.py` contains the domain models, invite decision, and a small Infrai client. `src/run_example.py` builds one resident packet and prints the accepted onboarding result. Run it from the repository root:

```bash
python3 src/run_example.py
```

The deterministic result is `accepted=True` for email `ava@example.com` and invite code `MAPLE-42`; the same function returns `accepted=False` for an unknown code without making an account request. This is the business decision the focused test checks:

```bash
python3 -m pytest -q
```

To connect the accepted decision to Infrai, export `INFRAI_API_KEY` and run `python3 src/run_example.py --live --email "$RECIPIENT_EMAIL"`, with `RECIPIENT_EMAIL` set to the intended resident's email address. The client sends `auth.user.create`, then `auth.session.create` with the returned user id. It reads the `{ok, data, error, metadata}` envelope before interpreting the HTTP status, preserves ordinary API rejections as `InfraiError`, and retries rate limiting with exponential backoff while respecting `Retry-After`.

## Migration shape

For a fresh onboarding after deleting an earlier account, pass `--idempotency-key` with a new operation key. Reuse that key when retrying the same operation; omitting it preserves the email-based default.

The `OnboardingPacket` is deliberately the seam between old and new systems. A migration adapter can read a resident, request list, document list, and reminder list from the incumbent and construct this packet; the new service then applies the invite rule and creates the remote identity. Keeping those inputs typed makes the cutover review concrete and gives an agent a small retrieval surface when it later adds RAG over property records.

The cutover checklist is:

1. Export a read-only snapshot from the incumbent into `OnboardingPacket` values.
2. Run the focused test and the local example in the release candidate environment.
3. Set `INFRAI_API_KEY`, create one invited pilot account with a stable `idempotency_key`, and verify the returned session.
4. Compare resident, request, document, and reminder counts before enabling the new onboarding link.
5. Keep the incumbent signup route available for the agreed observation window, then switch the link to this service.

Rollback is a link and write-path decision: point signup back to the incumbent, stop issuing new remote accounts, and retain the exported packet for reconciliation. Existing remote sessions can be revoked with the session id, so the handoff remains explicit rather than relying on an implicit timeout.

## Files and boundaries

The source uses only Python's standard library for the HTTP boundary and dataclasses for the domain values. `tests/test_property_onboarding.py` tests the invite decision and confirms that a rejected code produces no account payload. The live branch is intentionally opt-in because the example's useful local behavior is the admission decision, not a hidden network call.

## License

MIT

## Production notes: Invite Code Property Onboarding Invite Code Property Python

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Invite Code Property Onboarding Invite Code Property Python.

**Account & key**

**Invite Code Property Onboarding Invite Code Property Python:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.
