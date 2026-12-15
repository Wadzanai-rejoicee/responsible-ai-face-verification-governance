# Responsible AI Governance for Face Verification

A governance framework for face verification systems, aligned with the NIST AI Risk Management Framework, together with a Python toolkit that puts its key safeguards into practice: a **bias audit** across demographic groups, **bias mitigation**, **differential privacy** for published results, and **homomorphic encryption** so audit totals can be computed without exposing any site's data.

The framework is in [`docs/governance_framework.md`](docs/governance_framework.md). The code runs the audit end to end and writes a report to `results/`.

> **Note on data:** the face verification results are **simulated**, with group differences modeled on patterns reported in published audits (Buolamwini and Gebru, *Gender Shades*, 2018; NIST FRVT Part 3: *Demographic Effects*, NISTIR 8280, 2019). The toolkit works on any system's results that have the columns `group`, `is_genuine` and `score`.

## Why this project

Face verification can work well on average while failing badly for some groups of people. A good governance process has to catch that, decide what to do about it, and still protect the privacy of the people whose data is being audited. This project builds that process, with a human-first rule at its center: **a face match is evidence, not a decision**, and a person reviews every match before it affects anyone.

## What it does and what it found

### 1. Bias audit

One shared threshold, set to meet the 0.1% false match limit overall, hides large gaps between groups:

| Group | False match rate | False non-match rate |
|---|---|---|
| darker_female | **0.28%** | **6.32%** |
| darker_male | 0.06% | 2.60% |
| lighter_female | 0.04% | 2.14% |
| lighter_male | 0.01% | 1.22% |

The audit fails policy: darker-skinned women are falsely matched **28 times** as often as lighter-skinned men, and are also wrongly rejected most often.

### 2. Mitigation, and its limits

Giving each group its own threshold brings every group's false match rate under the limit and equalizes it (disparity ratio 1.00). But to get there, darker-skinned women's false non-match rate rises to **11.43%**, more than double the 5% limit.

![Error rates by group](results/error_rates_by_group.png)

This is the most important result. **Adjusting thresholds moves the error around; it cannot remove it.** When the model separates faces less well for one group, the fix is better training data or a better model, and the governance decision is **not to deploy** for that use until the system passes. The framework makes that decision explicit instead of leaving it to whoever sets the threshold.

### 3. Differential privacy for published results

Exact per-group counts stay internal. Published numbers get Laplace noise calibrated to a privacy budget epsilon (sensitivity 2 per trial, with parallel composition across groups).

![Privacy trade-off](results/privacy_tradeoff.png)

At epsilon = 1 the published rates are off by about 0.02 percentage points on average, accurate enough to report. At epsilon = 0.1 the noise in the false match rate (about 0.14 points) is larger than the 0.1% limit itself, so a reader could no longer tell whether a group passes. Choosing epsilon is a governance decision, and this chart gives the board the evidence to make it.

### 4. Encrypted aggregation across sites

Three deployment sites each encrypt their error counts with a 1024-bit Paillier key. The auditor adds the encrypted numbers without decrypting them, and only the oversight board decrypts the totals. The decrypted totals match the direct counts exactly, so the audit loses nothing while no single site's results are exposed.

## Project structure

```
├── main.py                       runs the full audit
├── rai_governance/
│   ├── data.py                   simulated face verification results
│   ├── fairness.py               error rates per group, disparity, policy checks
│   ├── mitigation.py             per-group threshold calibration
│   ├── privacy.py                Laplace mechanism for published counts
│   ├── encryption.py             Paillier homomorphic encryption
│   └── report.py                 charts and the written audit report
├── tests/                        unit tests for each safeguard
├── docs/
│   └── governance_framework.md   the framework, mapped to NIST AI RMF
├── results/                      charts and audit_report.md
└── .vscode/                      run and test settings for VS Code
```

## How to run

```bash
git clone https://github.com/Wadzanai-rejoicee/responsible-ai-face-verification-governance.git
cd responsible-ai-face-verification-governance
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Options: `python main.py --epsilon 0.25 --sites 5 --seed 7`. Run the tests with `pytest`.

In **VS Code**, open the folder, choose the `.venv` interpreter, then use **Run and Debug** and pick **Run governance audit**. Tests appear in the **Testing** panel.

## Limitations

- The data is simulated, so the numbers show how the framework behaves, not how any real product performs. Running it on a real system's results is the next step.
- Demographic labels are a simplification. Real audits need careful, consented labeling and groups suited to the population served.
- The privacy unit is one trial. If one person contributes many trials, the noise must be scaled up.
- The Paillier code is written out for learning. Production systems should use a reviewed library such as `phe` or OpenFHE.

## Tools

Python, NumPy, pandas, matplotlib, pytest
