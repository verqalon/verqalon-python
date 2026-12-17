# `verqalon-python` — Official Python SDK & CLI for Verqalon (`GC-5` & `GC-5H`)

[![Verify SDK](https://github.com/verqalon/verqalon-python/actions/workflows/ci.yml/badge.svg)](https://github.com/verqalon/verqalon-python/actions/workflows/ci.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25309148.svg)](https://doi.org/10.5281/zenodo.25309148)
[![Hugging Face Dataset](https://img.shields.io/badge/🤗%20Dataset-gc5--falsification--benchmarks-FFD21E)](https://huggingface.co/datasets/Verqalon/gc5-falsification-benchmarks)
[![Platform](https://img.shields.io/badge/Platform-verqalon.com-18D2A6)](https://verqalon.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Official zero-dependency Python 3.10+ SDK, CLI, and offline **`KL-SHA256` Kill Ledger** verifier for **[Verqalon](https://verqalon.com)** — the Pre-Synthesis & Pre-Hardware Computational Falsification Platform.

Verqalon eliminates **90–98%** of dead-end therapeutic molecules (`GC-5`) and precision mechanical/cryogenic hardware designs (`GC-5H`) before wet-lab CRO synthesis or 5-axis CNC fabrication:

### Molecular Engine (`GC-5/1.1` — `client.falsify`, `client.falsify_batch`)
1. **`G1` — 2D Structural, Reactivity & Multiparameter Triage:** RDKit valence/MW guard (`<= 110` HA), Baell PAINS A/B/C, Brenk electrophile & arylamine CYP filters (strict ortho-dihydroxy catechol SMARTS), Delaney ESOL solubility, and Wager CNS-MPO blood-brain triage.
2. **`G2` — 3D Conformer Strain, 310 K Boltzmann Ensemble & Spatial Ceiling:** Seeded `ETKDGv3` + `MMFF94s` 12-conformer internal strain (`ΔE ≤ 5.0 kcal/mol`), physiological `310 K` Boltzmann population & conformational entropy (`-T ΔS_conf`), 3D pharmacophore burial, and hard Kuntz Ligand Efficiency ceiling (`LE ≤ 0.50 kcal/mol/HA`).
3. **`G3` — Paralog & Vital-Organ Safety Margins:** Homologous paralog isoform selectivity alongside cardiac `hERG`, platelet `BCL-xL`, and hepatic DILI occupancy bounds.
4. **`G4` — Stiff `Radau` PK/PD & Ternary Hook-Effect Kinetics:** Implicit Runge-Kutta (`Radau`) 24-hour target engagement ODEs and heterobifunctional PROTAC hook-effect reversal margins.
5. **`G5` — 500-Draw Coupled Monte Carlo Perturbation:** Gaussian free-energy perturbation (`σ = 0.45 kcal/mol`) requiring `≥ 75%` survival before issuing **`SD-ECHO`** (`384`-well `2.5 nL` Beckman Echo CSV + AlphaFold 3 JSON + Boltz-2 YAML).

### Pre-Hardware Engine (`GC-5H/1.0` — `client.falsify_hardware`)
1. **`H1` — 5-Axis CNC / Wire-EDM DFM & Notch `Kt`:** Chatter/burn-through wall floor, datum tolerance floor, slenderness `L/t ≤ 85`, and Peterson fillet `Kt ≤ 2.25`.
2. **`H2` — Cryogenic / Thermal Differential CTE Drift:** Mating-substrate CTE drift (`µm`) over `ΔT` (up to `296 K`) and interface thermal stress ceiling (`≤ 35%` yield).
3. **`H3` — Static Von Mises Yield, Euler Buckling & Goodman Fatigue:** Yield SF `≥ 2.0x`, buckling SF `≥ 3.0x`, and `10⁷`-cycle Goodman fatigue SF `≥ 1.5x`.
4. **`H4` — 20-DOF Consistent-Mass Matrix FEA & Stiff `Radau` Shock ODE:** 10-element Euler-Bernoulli stiffness `[K]` / consistent mass `[M]` generalized eigensolver (`scipy.linalg.eigh`) yielding exact Modes `f₁, f₂, f₃` Hz and tip deflection, paired with a well-conditioned `50 ms` half-step mechanical shock transient ODE via SciPy `Radau`.
5. **`H5` — 500-Draw CNC Tolerance Stack-Up Monte Carlo:** Coupled `2σ` machining tolerance + modulus/CTE perturbation requiring `≥ 90%` pre-billet yield before issuing **`SD-CNC`** (ISO-2768 CMM inspection CSV + CalculiX FEA `.inp` + ISO-10303-21 STEP AP242).

---

## Quickstart (`v1.6.0`)

```bash
pip install "git+https://github.com/verqalon/verqalon-python.git@v1.6.0"
```

### Python API (Molecular `GC-5`, Batch Screening & Pre-Hardware `GC-5H`)

```python
from verqalon import VerqalonClient, verify_kill_ledger_sha256

# Provision an isolated Evaluation Sandbox workspace (15 free runs/month)
client, workspace = VerqalonClient.provision_sandbox(
    workspace_name="MedChem & Hardware Pipeline",
    zero_retention=True,
)

# 1. Single molecular falsification (GC-5)
mol_res = client.falsify(
    candidate_name="CNS-SERIES-014",
    modality="cns_lead",
    smiles="COc1ccc(-c2nc(C3CC3)c(C(=O)N4CCOCC4)o2)cc1F",
)
print("GC-5 Verdict:", mol_res["verdict"], "KL-SHA256 OK:", verify_kill_ledger_sha256(mol_res["kill_ledger"]))

# 2. Batch screening (up to 25 SMILES per call)
batch_res = client.falsify_batch([
    {"candidate_name": "LEAD-01", "modality": "cns_lead", "smiles": "COc1ccc(-c2nc(C3CC3)c(C(=O)N4CCOCC4)o2)cc1F"},
    {"candidate_name": "PAINS-02", "modality": "small_molecule", "smiles": "O=C1NC(=S)S/C1=C/c1ccc(O)c(O)c1"},
])
print("Batch Rejection Rate:", batch_res["rejection_rate_pct"], "%")

# 3. Pre-Hardware CNC / Cryogenic Thermo-Mechanical falsification (GC-5H)
hw_res = client.falsify_hardware(
    design_name="VQ-HW-CRYO-01",
    material="invar_36",
    mating_substrate="fused_silica",
    process="wire_edm_5axis",
    span_mm=38.0,
    web_thickness_mm=2.60,
    width_mm=18.0,
    fillet_radius_mm=2.20,
    applied_load_n=12.0,
    delta_temp_k=296.0,
)
print("GC-5H Verdict:", hw_res["verdict"], "MC Yield:", hw_res["gates"][4]["metrics"]["mc_survival_pct"], "%")
if hw_res["verdict"] == "PASSED":
    calculix_deck = hw_res["survivor_dossier"]["calculix_fea_inp"]
    step_cad = hw_res["survivor_dossier"]["step_ap242_cad"]

# 4. 6-Alloy Pareto Material Trade Study (Invar-36, Ti-6Al-4V, Al-6061, Al-7075, SS-316L, CVD SiC)
trade_res = client.hardware_trade_study(
    design_name="VQ-HW-CRYO-TRADE",
    mating_substrate="fused_silica",
    delta_temp_k=296.0,
)
print("Pareto Survivors:", trade_res["survivor_count"], "Recommended:", trade_res["recommended_material"])

# 5. External 24-Drug FDA Clinical Holdout Validation (12 withdrawn/black-box vs. 12 approved)
holdout = client.fda_holdout()
print("FDA Holdout MCC:", holdout["metrics"]["matthews_corrcoef"], "Toxic Kill Sensitivity:", holdout["metrics"]["kill_sensitivity_pct"], "%")
celecoxib_run = client.demo_fda_drug("celecoxib")
print("Celecoxib live verdict:", celecoxib_run["verdict"], "310K Bio Pop:", celecoxib_run["gates"][1]["metrics"]["boltzmann_pop_bioactive_pct"], "%")
```

### Command-Line Interface (`verqalon`)

```bash
verqalon health
verqalon status
verqalon benchmarks
verqalon hardware-benchmarks
verqalon fda-holdout
verqalon fda-holdout --drug celecoxib
verqalon changelog
verqalon vault
verqalon vault-asset VQ-CNS-101
verqalon falsify --name CNS-01 --modality cns_lead --smiles "COc1ccc(-c2nc(C3CC3)c(C(=O)N4CCOCC4)o2)cc1F"
verqalon falsify-hardware --name VQ-HW-CRYO-01 --material invar_36 --substrate fused_silica --dt 296
verqalon falsify-batch --file candidates.json
verqalon compare --name-a PARA --smiles-a "Cc1ccc(S(=O)(=O)Nc2ccc(C(=O)N3CCCC3)cc2)cc1" --name-b ORTHO --smiles-b "Cc1ccc(S(=O)(=O)Nc2ccccc2C(=O)N2CCCC2)cc1"
verqalon trade-study --demo-preset hw_cryo_invar_survivor
verqalon verify-ledger KL-SHA256-job_abc123.json
```

---

## Verifiable Technical Proof & Platform Links

- **Permanent Zenodo DOI Technical Whitepaper (`GC-5 v1.1.0`):** [https://doi.org/10.5281/zenodo.25309148](https://doi.org/10.5281/zenodo.25309148)
- **Pre-Hardware Technical Whitepaper PDF (`GC-5H v1.0`):** [https://verqalon.com/brand/Verqalon_GC5H_PreHardware_Whitepaper_v1.0.pdf](https://verqalon.com/brand/Verqalon_GC5H_PreHardware_Whitepaper_v1.0.pdf)
- **Open Hugging Face Parquet Dataset (`CC-BY-4.0`):** [https://huggingface.co/datasets/Verqalon/gc5-falsification-benchmarks](https://huggingface.co/datasets/Verqalon/gc5-falsification-benchmarks)
- **Interactive Gate Cascade™ Studio (`GC-5` & `GC-5H`):** [https://verqalon.com/studio](https://verqalon.com/studio)
- **Pre-CRO & Pre-CNC Falsification Audits:** [https://verqalon.com/audits](https://verqalon.com/audits)
- **Blind Vault™ (`BV-NDA`, 8 Pre-Cleared Assets):** [https://verqalon.com/vault](https://verqalon.com/vault)
- **15 DOI Calibration Benchmarks & Web Crypto Verifier:** [https://verqalon.com/benchmarks](https://verqalon.com/benchmarks)
- **Governance & Pharma IT Compliance:** [Terms](https://verqalon.com/terms) · [Privacy](https://verqalon.com/privacy) · [Security](https://verqalon.com/security) · [Compliance Dossier](https://verqalon.com/compliance)
