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


if __name__ == "__main__":
    unittest.main()
