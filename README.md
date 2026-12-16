# `verqalon-python` — Official Python SDK & CLI for Verqalon (`GC-5`)

[![Verify SDK](https://github.com/verqalon/verqalon-python/actions/workflows/ci.yml/badge.svg)](https://github.com/verqalon/verqalon-python/actions/workflows/ci.yml)
[![Platform](https://img.shields.io/badge/Platform-verqalon.com-18D2A6)](https://verqalon.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Official zero-dependency Python 3.10+ SDK, CLI, and offline **`KL-SHA256` Kill Ledger** verifier for **[Verqalon](https://verqalon.com)** — the Pre-Synthesis & Pre-Hardware Computational Falsification Platform.

Verqalon eliminates **90–98%** of dead-end therapeutic molecules (`cns_lead`, `small_molecule`, `protac_degrader`) before wet-lab CRO synthesis via the deterministic 5-stage **Gate Cascade™ (`GC-5`)**:

1. **`G1` — 2D Structural, Reactivity & Multiparameter Triage:** RDKit valence/MW guard, Baell PAINS A/B/C, Brenk electrophile & arylamine CYP filters, Delaney ESOL solubility, and Wager CNS-MPO blood-brain triage.
2. **`G2` — 3D Conformer Strain & Spatial Ceiling:** Seeded `ETKDGv3` + `MMFF94s` 3D conformer internal strain (`ΔE ≤ 5.0 kcal/mol`), 3D pharmacophore burial, and hard Kuntz Ligand Efficiency ceiling (`LE ≤ 0.50 kcal/mol/HA`).
3. **`G3` — Paralog & Vital-Organ Safety Margins:** Homologous paralog isoform selectivity alongside cardiac `hERG`, platelet `BCL-xL`, and hepatic DILI occupancy bounds.
4. **`G4` — Stiff `Radau` PK/PD & Ternary Hook-Effect Kinetics:** Implicit Runge-Kutta (`Radau`) 24-hour target engagement ODEs and heterobifunctional PROTAC hook-effect reversal margins.
5. **`G5` — 500-Draw Coupled Monte Carlo Perturbation:** Gaussian free-energy perturbation (`σ = 0.45 kcal/mol`) requiring `≥ 75%` multi-gate survival before issuing a 384-well **`SD-ECHO` Survivor Dossier** (`2.5 nL` Beckman Echo CSV + AlphaFold 3 JSON + Boltz-2 YAML).

---

## Quickstart

```bash
git clone https://github.com/verqalon/verqalon-python.git
cd verqalon-python
pip install -e .
```

### Python API

```python
from verqalon import VerqalonClient, verify_kill_ledger_sha256

# Provision an isolated Evaluation Sandbox workspace (15 free GC-5 runs/month)
client, workspace = VerqalonClient.provision_sandbox(
    workspace_name="MedChem Triage Pipeline",
    zero_retention=True,  # Ephemeral in-memory evaluation; zero structures persisted
)

result = client.falsify(
    candidate_name="CNS-SERIES-014",
    modality="cns_lead",
    smiles="COc1ccc(-c2nc(C3CC3)c(C(=O)N4CCOCC4)o2)cc1F",
)

print("Verdict:", result["verdict"])
print("KL-SHA256 Verified:", verify_kill_ledger_sha256(result["kill_ledger"]))

if result["verdict"] == "PASSED":
    echo_csv = result["survivor_dossier"]["echo_384_csv"]
    af3_input = result["survivor_dossier"]["af3_json"]
```

### Command-Line Interface (`verqalon`)

```bash
# Check live GC-5 engine health
verqalon health

# Inspect the 15 DOI-calibrated pre-wet-lab falsification benchmarks (512 controls)
verqalon benchmarks

# Browse anonymized pre-cleared assets in the Blind Vault (BV-NDA) data room
verqalon vault

# Verify offline SHA-256 integrity of a downloaded KL-SHA256 Kill Ledger JSON
verqalon verify-ledger KL-SHA256-job_abc123.json
```

---

## Platform Links

- **Interactive Gate Cascade™ Studio:** [https://verqalon.com/studio](https://verqalon.com/studio)
- **Pre-CRO & Pre-CNC Falsification Audits:** [https://verqalon.com/audits](https://verqalon.com/audits)
- **Blind Vault™ (`BV-NDA`) Out-Licensing Data Room:** [https://verqalon.com/vault](https://verqalon.com/vault)
- **15 DOI Calibration Benchmarks & REST API Reference:** [https://verqalon.com/benchmarks](https://verqalon.com/benchmarks)
- **Machine-Readable LLM Specification:** [https://verqalon.com/llms.txt](https://verqalon.com/llms.txt)
