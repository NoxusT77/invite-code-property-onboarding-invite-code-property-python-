from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class MaintenanceRequest:
    request_id: str
    summary: str
    priority: str


@dataclass(frozen=True)
class TenantDocument:
    document_id: str
    kind: str
    verified: bool


@dataclass(frozen=True)
class InspectionReminder:
    reminder_id: str
    due_on: str
    label: str


@dataclass(frozen=True)
class OnboardingPacket:
    email: str
    name: str
    invite_code: str
    maintenance_requests: tuple[MaintenanceRequest, ...]
    tenant_documents: tuple[TenantDocument, ...]
    inspection_reminders: tuple[InspectionReminder, ...]


@dataclass(frozen=True)
class OnboardingDecision:
    accepted: bool
    reason: str
    account_payload: dict[str, Any] | None


def decide_onboarding(
    packet: OnboardingPacket, valid_invites: set[str], *, idempotency_key: str | None = None
) -> OnboardingDecision:
    if packet.invite_code not in valid_invites:
        return OnboardingDecision(False, "invite_code_rejected", None)
    payload = {
        "email": packet.email,
        "password": "temporary-password-from-secret-store",
        "name": packet.name,
        "metadata": {"source": "property-onboarding"},
        "vendor": "in-house",
        "mode": "default_vendor",
        "idempotency_key": idempotency_key if idempotency_key is not None else f"resident:{packet.email}",
    }
    return OnboardingDecision(True, "invite_code_accepted", payload)


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    account_capability = "auth.user.create"

    def __init__(self, api_key: str | None = None, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY", "")
        self.base_url = base_url.rstrip("/")

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required for live onboarding")
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=15) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as response:
                status = response.code
                envelope = json.loads(response.read().decode("utf-8"))
            except urllib.error.URLError as exc:
                raise RuntimeError(f"transport failed: {exc.reason}") from exc
            if not envelope.get("ok"):
                if status == 429 and attempt < 3:
                    retry_after = response.headers.get("Retry-After", "") if hasattr(response, "headers") else ""
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                error = envelope.get("error") or {"code": "UNKNOWN", "message": "request rejected"}
                raise InfraiError(error.get("code", "UNKNOWN"), error, status)
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def create_account_and_session(self, account: dict[str, Any]) -> dict[str, Any]:
        _ = self.account_capability
        account_envelope = self._post("/v1/auth/user/create", account)
        user_id = account_envelope["data"]["user_id"]
        return self._post("/v1/auth/session/create", {"user_id": user_id, "method": "password", "mfa_factor": None, "require_mfa": False})


def sample_packet(email: str = "ava@example.com") -> OnboardingPacket:
    return OnboardingPacket(
        email=email,
        name="Ava Chen",
        invite_code="MAPLE-42",
        maintenance_requests=(MaintenanceRequest("mr-17", "Kitchen tap drips", "normal"),),
        tenant_documents=(TenantDocument("doc-3", "lease", True),),
        inspection_reminders=(InspectionReminder("in-8", "2026-11-15", "annual inspection"),),
    )


def public_summary(packet: OnboardingPacket, decision: OnboardingDecision) -> dict[str, Any]:
    return {"email": packet.email, "accepted": decision.accepted, "reason": decision.reason, "records": asdict(packet)}
