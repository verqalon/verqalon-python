"""Zero-dependency Python client for the Verqalon GC-5 REST API (https://verqalon.com)."""

from __future__ import annotations

import hashlib
import json
import os
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

DEFAULT_BASE_URL = "https://verqalon.com"


class VerqalonAPIError(RuntimeError):
    """Raised when the Verqalon API returns a non-2xx HTTP status."""

    def __init__(self, status_code: int, detail: Any) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"Verqalon API HTTP {status_code}: {detail}")


def verify_kill_ledger_sha256(kill_ledger: Dict[str, Any]) -> bool:
    """
    Verify the deterministic SHA-256 content hash of a Verqalon KL-SHA256 Kill Ledger.

    Recomputes canonical JSON SHA-256 over the unsigned ledger payload and checks
    exact parity against ``cryptographic_attestation.content_sha256``.
    """
    att = kill_ledger.get("cryptographic_attestation") or {}
    expected_sha = str(att.get("content_sha256") or "").strip().lower()
    hmac_sig = str(att.get("hmac_sha256_signature") or "").strip().lower()
    if len(expected_sha) != 64 or len(hmac_sig) != 64:
        return False

    unsigned = {k: v for k, v in kill_ledger.items() if k != "cryptographic_attestation"}
    canonical = json.dumps(unsigned, sort_keys=True, separators=(",", ":")).encode("utf-8")
    computed_sha = hashlib.sha256(canonical).hexdigest().lower()
    return computed_sha == expected_sha


class VerqalonClient:
    """Authenticated client for the Verqalon 5-Gate Computational Falsification API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
    ) -> None:
        self.api_key = (api_key or os.getenv("VERQALON_API_KEY") or "").strip()
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _request(
        self,
        method: str,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        require_auth: bool = False,
    ) -> Any:
        if require_auth and not self.api_key:
            raise ValueError(
                "VERQALON_API_KEY is required. Pass api_key=... or call VerqalonClient.provision_sandbox()."
            )
        url = f"{self.base_url}{path}"
        headers = {
            "Accept": "application/json",
            "User-Agent": "verqalon-python/1.0.0 (+https://verqalon.com)",
        }
        data: Optional[bytes] = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode("utf-8")
        if self.api_key:
            headers["X-API-Key"] = self.api_key

        req = urllib.request.Request(url, data=data, method=method.upper(), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="ignore")
            try:
                parsed = json.loads(err_body)
                detail = parsed.get("detail", parsed)
            except Exception:
                detail = err_body
            raise VerqalonAPIError(exc.code, detail) from exc

    @classmethod
    def provision_sandbox(
        cls,
        workspace_name: str = "Python SDK Evaluation Workspace",
        zero_retention: bool = False,
        base_url: str = DEFAULT_BASE_URL,
    ) -> tuple["VerqalonClient", Dict[str, Any]]:
        """Provision an isolated Evaluation Sandbox workspace (15 free GC-5 runs/month)."""
        anon = cls(api_key="", base_url=base_url)
        resp = anon._request(
            "POST",
            "/api/v1/workspaces/provision",
            body={"workspace_name": workspace_name, "zero_retention": zero_retention},
        )
        return cls(api_key=resp["api_key"], base_url=base_url), resp

    def health(self) -> Dict[str, Any]:
        """Check live Verqalon GC-5 engine status."""
        return self._request("GET", "/api/v1/health")

    def benchmarks(self) -> Dict[str, Any]:
        """Retrieve the 15 DOI-calibrated pre-wet-lab falsification benchmarks (512 controls)."""
        return self._request("GET", "/api/v1/benchmarks")

    def list_blind_vault(self) -> List[Dict[str, Any]]:
        """List anonymized pre-cleared assets in the Blind Vault (BV-NDA) data room."""
        res = self._request("GET", "/api/v1/vault/assets")
        return list(res.get("assets", []))

    def falsify(
        self,
        smiles: str,
        candidate_name: str = "CANDIDATE-001",
        modality: str = "small_molecule",
        zero_retention: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Execute deterministic 5-Gate (GC-5) computational falsification on a SMILES string.

        Parameters
        ----------
        smiles:
            Input molecular SMILES (`<= 110` heavy atoms, `<= 1,400 Da`).
        candidate_name:
            Identifier recorded on the signed KL-SHA256 Kill Ledger and SD-ECHO dossier.
        modality:
            One of ``"small_molecule"``, ``"cns_lead"``, or ``"protac_degrader"``.
        zero_retention:
            Optional per-workspace override; enable Zero-Retention via ``set_zero_retention(True)``.
        """
        if zero_retention is not None:
            self.set_zero_retention(bool(zero_retention))
        return self._request(
            "POST",
            "/api/v1/falsify",
            body={
                "candidate_name": candidate_name,
                "modality": modality,
                "smiles": smiles,
            },
            require_auth=True,
        )

    def set_zero_retention(self, enabled: bool) -> Dict[str, Any]:
        """Toggle ephemeral Zero-Retention mode on the active tenant workspace."""
        return self._request(
            "PATCH",
            "/api/v1/workspace/settings",
            body={"zero_retention": bool(enabled)},
            require_auth=True,
        )
