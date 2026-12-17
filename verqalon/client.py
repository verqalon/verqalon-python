"""Zero-dependency Python client for the Verqalon GC-5 & GC-5H REST API (https://verqalon.com)."""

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
            "User-Agent": "verqalon-python/1.6.0 (+https://verqalon.com)",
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
        """Check live Verqalon GC-5 + GC-5H engine status."""
        return self._request("GET", "/api/v1/health")

    def catalog(self) -> Dict[str, Any]:
        """Fetch commercial catalog, molecular/hardware calibration presets, and material tables."""
        return self._request("GET", "/api/v1/catalog")

    def benchmarks(self) -> Dict[str, Any]:
        """Retrieve the 15 DOI-calibrated molecular benchmarks (512 controls) + hardware calibration summary."""
        return self._request("GET", "/api/v1/benchmarks")

    def hardware_benchmarks(self) -> Dict[str, Any]:
        """Retrieve the 5 engineering-standards Pre-Hardware calibration cohorts (HM-01..HM-05, 190 designs)."""
        return self._request("GET", "/api/v1/benchmarks/hardware")

    def fda_holdout(self) -> Dict[str, Any]:
        """Retrieve the External 24-Drug FDA Clinical Holdout validation (Sens 100%, NPV 100%, MCC +0.775)."""
        return self._request("GET", "/api/v1/benchmarks/fda-holdout")

    def demo_fda_drug(self, drug_slug: str) -> Dict[str, Any]:
        """Fetch cached full GC-5 run for any of the 24 public FDA holdout drugs (e.g. 'terfenadine', 'celecoxib')."""
        return self._request("GET", f"/api/v1/demo/fda/{drug_slug.strip().lower()}")

    def changelog(self) -> Dict[str, Any]:
        """Retrieve machine-readable engine release & calibration audit trail."""
        return self._request("GET", "/api/v1/catalog/changelog")

    def status_metrics(self) -> Dict[str, Any]:
        """Retrieve public operational & calibration telemetry (zero PII, zero customer structures)."""
        return self._request("GET", "/api/v1/status/metrics")

    def openapi_spec(self) -> Dict[str, Any]:
        """Fetch Verqalon's sanitized machine-readable OpenAPI 3.1 schema JSON."""
        return self._request("GET", "/api/v1/openapi-spec")

    def list_blind_vault(self) -> List[Dict[str, Any]]:
        """List anonymized pre-cleared assets in the Blind Vault (BV-NDA) data room."""
        res = self._request("GET", "/api/v1/vault/assets")
        return list(res.get("assets", []))

    def get_vault_asset(self, asset_code: str) -> Dict[str, Any]:
        """Fetch zero-leak single-asset Blind Vault (BV-NDA) permalink JSON by asset code (e.g. 'VQ-CNS-101')."""
        return self._request("GET", f"/api/v1/vault/assets/{asset_code.strip().upper()}")

    def vault_feed_xml(self) -> str:
        """Fetch Verqalon's machine-readable Atom 1.0 XML feed of Blind Vault (BV-NDA) assets."""
        url = f"{self.base_url}/api/v1/vault/feed.xml"
        req = urllib.request.Request(
            url,
            method="GET",
            headers={
                "Accept": "application/atom+xml, application/xml",
                "User-Agent": "verqalon-python/1.6.0 (+https://verqalon.com)",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            raise VerqalonAPIError(exc.code, exc.read().decode("utf-8", errors="ignore")) from exc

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
        body: Dict[str, Any] = {
            "candidate_name": candidate_name,
            "modality": modality,
            "smiles": smiles,
        }
        if zero_retention is not None:
            body["zero_retention"] = bool(zero_retention)
        return self._request("POST", "/api/v1/falsify", body=body, require_auth=True)

    def falsify_batch(
        self,
        candidates: List[Dict[str, str]],
        zero_retention: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Screen 1 to 25 SMILES candidates in a single authenticated batch call.

        Each candidate dict must contain ``smiles`` and optionally ``candidate_name``
        and ``modality`` (``"small_molecule"``, ``"cns_lead"``, or ``"protac_degrader"``).
        """
        if not candidates or len(candidates) > 25:
            raise ValueError("candidates must contain between 1 and 25 molecular entries.")
        normalized = [
            {
                "candidate_name": str(c.get("candidate_name") or f"BATCH-{idx + 1:02d}"),
                "modality": str(c.get("modality") or "small_molecule"),
                "smiles": str(c["smiles"]),
            }
            for idx, c in enumerate(candidates)
        ]
        body: Dict[str, Any] = {"candidates": normalized}
        if zero_retention is not None:
            body["zero_retention"] = bool(zero_retention)
        return self._request("POST", "/api/v1/falsify/batch", body=body, require_auth=True)

    def compare(
        self,
        smiles_a: str,
        smiles_b: str,
        name_a: str = "CANDIDATE-A",
        name_b: str = "CANDIDATE-B",
        modality_a: str = "small_molecule",
        modality_b: str = "small_molecule",
        zero_retention: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Execute head-to-head 5-Gate (GC-5) A/B physical comparison between two molecules
        (e.g., constitutional 3D regioisomers or bioisostere rescue pairs). Meters 2 runs.
        """
        body: Dict[str, Any] = {
            "candidate_a": {"candidate_name": name_a, "modality": modality_a, "smiles": smiles_a},
            "candidate_b": {"candidate_name": name_b, "modality": modality_b, "smiles": smiles_b},
        }
        if zero_retention is not None:
            body["zero_retention"] = bool(zero_retention)
        return self._request("POST", "/api/v1/falsify/compare", body=body, require_auth=True)

    def falsify_hardware(
        self,
        design_name: str = "VQ-HW-DESIGN",
        material: str = "invar_36",
        mating_substrate: str = "fused_silica",
        process: str = "wire_edm_5axis",
        span_mm: float = 38.0,
        web_thickness_mm: float = 2.60,
        width_mm: float = 18.0,
        fillet_radius_mm: float = 2.20,
        applied_load_n: float = 12.0,
        delta_temp_k: float = 296.0,
        tolerance_um: float = 1.5,
        max_drift_um: float = 12.0,
        min_freq_hz: float = 220.0,
        zero_retention: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Execute deterministic 5-Gate Pre-Hardware Computational Falsification (GC-5H).

        Evaluates 5-axis CNC/Wire-EDM DFM & notch Kt (H1), cryogenic/thermal differential
        CTE drift (H2), Von Mises yield / Euler buckling / Goodman fatigue (H3), modal
        resonance + 50 ms stiff SciPy Radau shock ODE (H4), and 500-draw CNC tolerance
        stack-up Monte Carlo (H5), emitting KL-SHA256 + SD-CNC (CMM CSV, CalculiX .inp, STEP AP242).
        """
        body: Dict[str, Any] = {
            "design_name": design_name,
            "material": material,
            "mating_substrate": mating_substrate,
            "process": process,
            "span_mm": float(span_mm),
            "web_thickness_mm": float(web_thickness_mm),
            "width_mm": float(width_mm),
            "fillet_radius_mm": float(fillet_radius_mm),
            "applied_load_n": float(applied_load_n),
            "delta_temp_k": float(delta_temp_k),
            "tolerance_um": float(tolerance_um),
            "max_drift_um": float(max_drift_um),
            "min_freq_hz": float(min_freq_hz),
        }
        if zero_retention is not None:
            body["zero_retention"] = bool(zero_retention)
        return self._request("POST", "/api/v1/falsify/hardware", body=body, require_auth=True)

    def hardware_trade_study(
        self,
        design_name: str = "VQ-HW-TRADE-01",
        mating_substrate: str = "fused_silica",
        process: str = "wire_edm_5axis",
        span_mm: float = 38.0,
        web_thickness_mm: float = 2.60,
        width_mm: float = 18.0,
        fillet_radius_mm: float = 2.20,
        applied_load_n: float = 12.0,
        delta_temp_k: float = 296.0,
        tolerance_um: float = 1.5,
        max_drift_um: float = 12.0,
        min_freq_hz: float = 220.0,
    ) -> Dict[str, Any]:
        """
        Sweep all 6 structural aerospace/cryogenic alloys (Invar-36, Ti-6Al-4V, Al-6061-T6,
        Al-7075-T651, SS-316L, CVD SiC) across Gates H1-H5 under identical geometry, load,
        substrate, and Delta T to identify Pareto-optimal surviving alloys. Meters 1 run.
        """
        body: Dict[str, Any] = {
            "design_name": design_name,
            "material": "invar_36",
            "mating_substrate": mating_substrate,
            "process": process,
            "span_mm": float(span_mm),
            "web_thickness_mm": float(web_thickness_mm),
            "width_mm": float(width_mm),
            "fillet_radius_mm": float(fillet_radius_mm),
            "applied_load_n": float(applied_load_n),
            "delta_temp_k": float(delta_temp_k),
            "tolerance_um": float(tolerance_um),
            "max_drift_um": float(max_drift_um),
            "min_freq_hz": float(min_freq_hz),
        }
        return self._request("POST", "/api/v1/falsify/hardware/trade-study", body=body, require_auth=True)

    def demo_hardware_trade_study(self, preset_id: str = "hw_cryo_invar_survivor") -> Dict[str, Any]:
        """Fetch a cached read-only 6-Alloy Pareto Trade Study for a public calibration preset (no API key required)."""
        return self._request("GET", f"/api/v1/demo/hardware/trade-study/{preset_id}")

    def export_job_artifact(self, job_id: str, export_format: str) -> str:
        """
        Download a persisted artifact as raw UTF-8 text.

        Supported formats: ``kill_ledger``, ``echo_csv``, ``af3_json``, ``boltz2_yaml`` (GC-5),
        or ``cmm_csv``, ``calculix_inp``, ``step_ap242`` (GC-5H).
        """
        if not self.api_key:
            raise ValueError("VERQALON_API_KEY is required to download job exports.")
        url = f"{self.base_url}/api/v1/jobs/{job_id}/export/{export_format}"
        req = urllib.request.Request(
            url,
            method="GET",
            headers={
                "X-API-Key": self.api_key,
                "User-Agent": "verqalon-python/1.6.0 (+https://verqalon.com)",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="ignore")
            raise VerqalonAPIError(exc.code, err_body) from exc

    def set_zero_retention(self, enabled: bool) -> Dict[str, Any]:
        """Toggle ephemeral Zero-Retention mode on the active tenant workspace."""
        return self._request(
            "PATCH",
            "/api/v1/workspace/settings",
            body={"zero_retention": bool(enabled)},
            require_auth=True,
        )
