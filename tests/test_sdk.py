"""Unit and cryptographic verification tests for verqalon-python."""

from __future__ import annotations

import hashlib
import json
import unittest

from verqalon import VerqalonClient, verify_kill_ledger_sha256


class TestVerqalonSDK(unittest.TestCase):
    def test_verify_kill_ledger_sha256_roundtrip(self) -> None:
        unsigned = {
            "ledger_version": "KL-SHA256/1.0",
            "job_id": "job_test_001",
            "candidate_name": "CTRL-PAINS-RHODANINE",
            "verdict": "FALSIFIED",
            "failed_gates": ["G1"],
        }
        canonical = json.dumps(unsigned, sort_keys=True, separators=(",", ":")).encode("utf-8")
        content_sha = hashlib.sha256(canonical).hexdigest()
        ledger = dict(unsigned)
        ledger["cryptographic_attestation"] = {
            "content_sha256": content_sha,
            "hmac_sha256_signature": "a" * 64,
        }
        self.assertTrue(verify_kill_ledger_sha256(ledger))

        tampered = dict(ledger)
        tampered["verdict"] = "PASSED"
        self.assertFalse(verify_kill_ledger_sha256(tampered))

    def test_client_requires_api_key_for_falsify(self) -> None:
        client = VerqalonClient(api_key="", base_url="https://verqalon.com")
        with self.assertRaises(ValueError):
            client.falsify(smiles="CCO", candidate_name="EtOH")
        with self.assertRaises(ValueError):
            client.falsify_hardware(design_name="VQ-HW-CRYO-01")
        with self.assertRaises(ValueError):
            client.falsify_batch([{"smiles": "CCO", "candidate_name": "EtOH"}])
        with self.assertRaises(ValueError):
            client.compare(smiles_a="CCO", smiles_b="CCCO")
        with self.assertRaises(ValueError):
            client.hardware_trade_study(design_name="VQ-HW-TRADE-01")

    def test_batch_size_bounds_validation(self) -> None:
        client = VerqalonClient(api_key="vq_live_dummy_key_for_unit_test", base_url="https://verqalon.com")
        with self.assertRaises(ValueError):
            client.falsify_batch([])
        with self.assertRaises(ValueError):
            client.falsify_batch([{"smiles": "CCO"} for _ in range(26)])

    def test_verify_hardware_kill_ledger_with_unicode_delta(self) -> None:
        unsigned = {
            "schema": "KL-SHA256/1.0",
            "issuer": "Verqalon Pre-Hardware Gate Cascade Engine (GC-5H)",
            "candidate_name": "VQ-HW-KILL-CTE-03",
            "verdict": "FALSIFIED",
            "failed_gates": ["H2"],
            "failure_modes": [
                {"gate": "H2", "reason": "Thermal drift over ΔT=296 K exceeds budget"}
            ],
            "summary_metrics": {"thermal_drift_um": 474.01, "mc_survival_pct": 0.0},
        }
        canonical = json.dumps(unsigned, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ledger = dict(unsigned)
        ledger["cryptographic_attestation"] = {
            "content_sha256": hashlib.sha256(canonical).hexdigest(),
            "hmac_sha256_signature": "b" * 64,
        }
        self.assertTrue(verify_kill_ledger_sha256(ledger))

    def test_v160_fda_holdout_and_changelog_surface(self) -> None:
        from verqalon import __version__

        self.assertEqual(__version__, "1.6.0")
        client = VerqalonClient(api_key="", base_url="https://verqalon.com")
        self.assertTrue(callable(client.fda_holdout))
        self.assertTrue(callable(client.demo_fda_drug))
        self.assertTrue(callable(client.changelog))


if __name__ == "__main__":
    unittest.main()
