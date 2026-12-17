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
        description="Verqalon GC-5 (Molecular) & GC-5H (Pre-Hardware) Computational Falsification CLI (https://verqalon.com)",
    )
    parser.add_argument("--base-url", default="https://verqalon.com", help="Verqalon API base URL")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("health", help="Check live Verqalon GC-5 operational status")
    sub.add_parser("status", help="Fetch public operational & calibration telemetry (702 controls, 8 vault assets)")
    sub.add_parser("benchmarks", help="Fetch the 15 DOI calibration benchmarks (512 controls)")
    sub.add_parser("hardware-benchmarks", help="Fetch the 5 Pre-Hardware engineering standards cohorts (190 designs)")
    p_fda = sub.add_parser("fda-holdout", help="Fetch External 24-Drug FDA Clinical Holdout validation & MCC")
    p_fda.add_argument("--drug", default=None, help="Optional single FDA drug slug (e.g. celecoxib, terfenadine)")
    sub.add_parser("changelog", help="Fetch machine-readable engine release & calibration audit trail")
    sub.add_parser("vault", help="List Blind Vault (BV-NDA) anonymized out-licensing assets")
    p_va = sub.add_parser("vault-asset", help="Fetch single Blind Vault (BV-NDA) asset JSON permalink")
    p_va.add_argument("code", help="Asset code (e.g. VQ-CNS-101 or VQ-MAT-605)")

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

    p_hw = sub.add_parser("falsify-hardware", help="Run 5-Gate GC-5H pre-CNC/cryo hardware falsification")
    p_hw.add_argument("--name", default="VQ-HW-CRYO-01", help="Hardware design identifier")
    p_hw.add_argument("--material", default="invar_36", choices=["invar_36", "ti_6al_4v", "al_6061_t6", "al_7075_t6", "ss_316l", "sic_sintered"])
    p_hw.add_argument("--substrate", default="fused_silica", choices=["fused_silica", "zerodur", "invar_36", "ti_6al_4v", "silicon_wafer", "al_6061_t6"])
    p_hw.add_argument("--process", default="wire_edm_5axis", choices=["wire_edm_5axis", "cnc_5axis", "diamond_turning"])
    p_hw.add_argument("--span", type=float, default=38.0, help="Flexure span L (mm)")
    p_hw.add_argument("--web", type=float, default=2.60, help="Minimum web thickness t (mm)")
    p_hw.add_argument("--width", type=float, default=18.0, help="Section width b (mm)")
    p_hw.add_argument("--fillet", type=float, default=2.20, help="Fillet radius R (mm)")
    p_hw.add_argument("--load", type=float, default=12.0, help="Applied load F (N)")
    p_hw.add_argument("--dt", type=float, default=296.0, help="Thermal excursion Delta T (K)")
    p_hw.add_argument("--tol", type=float, default=1.5, help="Datum tolerance +/- (um)")
    p_hw.add_argument("--max-drift", type=float, default=12.0, help="Thermal drift budget (um)")
    p_hw.add_argument("--min-freq", type=float, default=220.0, help="Minimum natural frequency f1 (Hz)")
    p_hw.add_argument("--api-key", default=None, help="vq_live_... key (or set VERQALON_API_KEY)")

    p_bat = sub.add_parser("falsify-batch", help="Screen up to 25 SMILES candidates from a JSON list file")
    p_bat.add_argument("--file", required=True, help="JSON file containing a list of candidate objects")
    p_bat.add_argument("--api-key", default=None, help="vq_live_... key (or set VERQALON_API_KEY)")

    p_cmp = sub.add_parser("compare", help="Head-to-head A/B GC-5 comparison of two SMILES analogs")
    p_cmp.add_argument("--smiles-a", required=True, help="Candidate A SMILES")
    p_cmp.add_argument("--smiles-b", required=True, help="Candidate B SMILES")
    p_cmp.add_argument("--name-a", default="CANDIDATE-A")
    p_cmp.add_argument("--name-b", default="CANDIDATE-B")
    p_cmp.add_argument("--modality-a", default="small_molecule", choices=["small_molecule", "cns_lead", "protac_degrader"])
    p_cmp.add_argument("--modality-b", default="small_molecule", choices=["small_molecule", "cns_lead", "protac_degrader"])
    p_cmp.add_argument("--api-key", default=None, help="vq_live_... key (or set VERQALON_API_KEY)")

    p_ts = sub.add_parser("trade-study", help="Run 6-Alloy Pareto material sweep across Gates H1-H5")
    p_ts.add_argument("--demo-preset", default=None, help="Optional cached public preset ID (e.g. hw_cryo_invar_survivor) requiring no API key")
    p_ts.add_argument("--name", default="VQ-HW-TRADE-01", help="Trade study identifier")
    p_ts.add_argument("--substrate", default="fused_silica", choices=["fused_silica", "zerodur", "invar_36", "ti_6al_4v", "silicon_wafer", "al_6061_t6"])
    p_ts.add_argument("--process", default="wire_edm_5axis", choices=["wire_edm_5axis", "cnc_5axis", "diamond_turning"])
    p_ts.add_argument("--span", type=float, default=38.0)
    p_ts.add_argument("--web", type=float, default=2.60)
    p_ts.add_argument("--width", type=float, default=18.0)
    p_ts.add_argument("--fillet", type=float, default=2.20)
    p_ts.add_argument("--load", type=float, default=12.0)
    p_ts.add_argument("--dt", type=float, default=296.0)
    p_ts.add_argument("--tol", type=float, default=1.5)
    p_ts.add_argument("--max-drift", type=float, default=12.0)
    p_ts.add_argument("--min-freq", type=float, default=220.0)
    p_ts.add_argument("--api-key", default=None, help="vq_live_... key (or set VERQALON_API_KEY)")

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
    elif args.cmd == "status":
        print(json.dumps(client.status_metrics(), indent=2))
    elif args.cmd == "benchmarks":
        print(json.dumps(client.benchmarks(), indent=2))
    elif args.cmd == "hardware-benchmarks":
        print(json.dumps(client.hardware_benchmarks(), indent=2))
    elif args.cmd == "fda-holdout":
        if args.drug:
            print(json.dumps(client.demo_fda_drug(args.drug), indent=2))
        else:
            print(json.dumps(client.fda_holdout(), indent=2))
    elif args.cmd == "changelog":
        print(json.dumps(client.changelog(), indent=2))
    elif args.cmd == "vault":
        print(json.dumps(client.list_blind_vault(), indent=2))
    elif args.cmd == "vault-asset":
        print(json.dumps(client.get_vault_asset(args.code), indent=2))
    elif args.cmd == "falsify":
        res = client.falsify(smiles=args.smiles, candidate_name=args.name, modality=args.modality)
        print(json.dumps(res, indent=2))
    elif args.cmd == "falsify-hardware":
        res = client.falsify_hardware(
            design_name=args.name,
            material=args.material,
            mating_substrate=args.substrate,
            process=args.process,
            span_mm=args.span,
            web_thickness_mm=args.web,
            width_mm=args.width,
            fillet_radius_mm=args.fillet,
            applied_load_n=args.load,
            delta_temp_k=args.dt,
            tolerance_um=args.tol,
            max_drift_um=args.max_drift,
            min_freq_hz=args.min_freq,
        )
        print(json.dumps(res, indent=2))
    elif args.cmd == "falsify-batch":
        candidates = json.loads(Path(args.file).read_text(encoding="utf-8"))
        res = client.falsify_batch(candidates=candidates)
        print(json.dumps(res, indent=2))
    elif args.cmd == "compare":
        res = client.compare(
            smiles_a=args.smiles_a,
            smiles_b=args.smiles_b,
            name_a=args.name_a,
            name_b=args.name_b,
            modality_a=args.modality_a,
            modality_b=args.modality_b,
        )
        print(json.dumps(res, indent=2))
    elif args.cmd == "trade-study":
        if args.demo_preset:
            res = client.demo_hardware_trade_study(preset_id=args.demo_preset)
        else:
            res = client.hardware_trade_study(
                design_name=args.name,
                mating_substrate=args.substrate,
                process=args.process,
                span_mm=args.span,
                web_thickness_mm=args.web,
                width_mm=args.width,
                fillet_radius_mm=args.fillet,
                applied_load_n=args.load,
                delta_temp_k=args.dt,
                tolerance_um=args.tol,
                max_drift_um=args.max_drift,
                min_freq_hz=args.min_freq,
            )
        print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
