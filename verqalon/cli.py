"""Command-line interface for Verqalon (https://verqalon.com)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .client import VerqalonClient, verify_kill_ledger_sha256


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="verqalon",
        description="Verqalon GC-5 Pre-Synthesis Computational Falsification CLI (https://verqalon.com)",
    )
    parser.add_argument("--base-url", default="https://verqalon.com", help="Verqalon API base URL")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("health", help="Check live Verqalon GC-5 operational status")
    sub.add_parser("benchmarks", help="Fetch the 15 DOI calibration benchmarks (512 controls)")
    sub.add_parser("vault", help="List Blind Vault (BV-NDA) anonymized out-licensing assets")

    p_prov = sub.add_parser("provision", help="Provision an Evaluation Sandbox API key (15 runs/mo)")
    p_prov.add_argument("--name", default="CLI Sandbox Workspace", help="Workspace display name")
    p_prov.add_argument("--zero-retention", action="store_true", help="Enable ephemeral Zero-Retention mode")

    p_fal = sub.add_parser("falsify", help="Run 5-Gate GC-5 falsification on a SMILES structure")
    p_fal.add_argument("--smiles", required=True, help="Candidate SMILES string")
    p_fal.add_argument("--name", default="CLI-CAND-01", help="Candidate identifier")
    p_fal.add_argument(
        "--modality",
        default="small_molecule",
        choices=["small_molecule", "cns_lead", "protac_degrader"],
    )
    p_fal.add_argument("--api-key", default=None, help="vq_live_... key (or set VERQALON_API_KEY)")

    p_ver = sub.add_parser("verify-ledger", help="Verify SHA-256 integrity of a KL-SHA256 JSON file")
    p_ver.add_argument("path", help="Path to KL-SHA256-*.json file")

    args = parser.parse_args(argv)

    if args.cmd == "verify-ledger":
        doc = json.loads(Path(args.path).read_text(encoding="utf-8"))
        ledger = doc.get("kill_ledger", doc)
        ok = verify_kill_ledger_sha256(ledger)
        print(json.dumps({"path": args.path, "sha256_integrity_verified": ok}, indent=2))
        return 0 if ok else 1

    if args.cmd == "provision":
        _, data = VerqalonClient.provision_sandbox(
            workspace_name=args.name,
            zero_retention=args.zero_retention,
            base_url=args.base_url,
        )
        print(json.dumps(data, indent=2))
        return 0

    client = VerqalonClient(api_key=getattr(args, "api_key", None), base_url=args.base_url)
    if args.cmd == "health":
        print(json.dumps(client.health(), indent=2))
    elif args.cmd == "benchmarks":
        print(json.dumps(client.benchmarks(), indent=2))
    elif args.cmd == "vault":
        print(json.dumps(client.list_blind_vault(), indent=2))
    elif args.cmd == "falsify":
        res = client.falsify(smiles=args.smiles, candidate_name=args.name, modality=args.modality)
        print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
