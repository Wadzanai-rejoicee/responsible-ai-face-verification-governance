# Governance Framework for Face Verification Systems

This framework sets out how a face verification system should be governed across its life cycle. It is organized around the four functions of the NIST AI Risk Management Framework (AI RMF 1.0, 2023): **Govern, Map, Measure and Manage**. The code in this repository implements the parts of the framework that can be automated; the rest are decisions and duties for people.

## Guiding principle: human first

A face match is evidence, not a decision. No action that affects a person (denying access, flagging for investigation, refusing a service) is taken on a match alone. A trained person reviews every match before it has consequences, and every person affected has a way to challenge the outcome.

## 1. GOVERN: roles, accountability and policy

| Role | Responsibility |
|---|---|
| Oversight board | Sets the fairness and privacy limits below, approves deployment, holds the decryption key for audit totals |
| System owner | Runs the system, triggers audits, fixes failures |
| Independent auditor | Runs `main.py` on each release, aggregates encrypted site results, publishes the privatized report |
| Human reviewers | Confirm or reject every match before action is taken |

Policy limits, encoded in `FairnessPolicy` in `rai_governance/fairness.py`:

| Limit | Value | Why |
|---|---|---|
| Maximum false match rate per group | 0.1% | A false match can attach the wrong identity to a person |
| Maximum false non-match rate per group | 5% | Repeated rejection denies people a service they are entitled to |
| Maximum disparity ratio (worst group / best group) | 2.0 | No group should carry more than twice the error of another |

Limits apply **per demographic group**, not only on average, because a good average can hide a group that fails badly.

## 2. MAP: context and risk

- **Intended use:** one-to-one verification (is this person who they claim to be?), with consent, such as unlocking an account.
- **Out of scope:** one-to-many identification of unknown people in public spaces. This framework does not approve that use.
- **Main harms:** misidentification (false match), exclusion (false non-match), privacy loss from biometric data, and uneven error rates across groups.
- **Affected groups:** audit groups are defined by skin type and gender, following the categories used in published audits. Groups must be reviewed for each deployment population.

## 3. MEASURE: bias audit

Implemented in `rai_governance/fairness.py`.

- Measure FMR and FNMR **separately for each group** at the operating threshold.
- Compare each group against the absolute limits and the disparity ratio.
- Re-run the audit on every model update, threshold change, or change in the population served.

## 4. MANAGE: mitigation and deployment decisions

Implemented in `rai_governance/mitigation.py`.

1. **Threshold calibration** gives each group the threshold that meets the FMR limit. It requires using demographic group at decision time, which needs legal review and written approval from the oversight board.
2. **If calibration cannot meet every limit** (as in this repository's results, where equalizing false matches pushes one group's false non-match rate to over 11%), the model itself is the problem. The required action is to retrain or replace the model with more representative data, and **not to deploy** for the affected use until it passes.
3. **Incident response:** any reported misidentification is logged, reviewed by a person within a set time, and fed back into the next audit.

## 5. Privacy safeguards

**Differential privacy** (`rai_governance/privacy.py`). Exact per-group counts stay internal. Published audit numbers have Laplace noise added with a privacy budget epsilon set by the oversight board (default 1.0). The privacy unit is one verification trial; if one person contributes many trials, the noise scale must grow accordingly.

**Homomorphic encryption** (`rai_governance/encryption.py`). Each deployment site encrypts its error counts before sending them. The auditor adds the encrypted counts without being able to read them, and only the oversight board decrypts the totals. No party except the board sees any site's results. The repository's implementation of Paillier encryption is for teaching; production systems must use a reviewed library.

**Biometric data handling.** Face images and templates are collected only with consent, encrypted at rest, kept no longer than needed, and never used for purposes beyond the stated intended use.

## 6. Documentation and transparency

Each release publishes: the privatized audit report (`results/audit_report.md`), the policy limits in force, known limitations, and how affected people can challenge a decision.
