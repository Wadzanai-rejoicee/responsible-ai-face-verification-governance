"""Run the full governance audit and write results to results/.

    python main.py
    python main.py --epsilon 0.5 --sites 5
"""
import argparse
from pathlib import Path

import numpy as np

from rai_governance.data import simulate_verification_trials
from rai_governance.encryption import encrypted_total, generate_keypair
from rai_governance.fairness import FairnessPolicy, check_policy, error_counts, error_rates
from rai_governance.mitigation import calibrate_group_thresholds
from rai_governance.privacy import epsilon_tradeoff, privatize_counts
from rai_governance.report import plot_error_rates, plot_privacy_tradeoff, write_audit_report

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def print_findings(title, rates, findings):
    print(f"\n=== {title} ===")
    print((rates[["threshold", "FMR", "FNMR"]] * [1, 100, 100]).round(3)
          .rename(columns={"FMR": "FMR %", "FNMR": "FNMR %"}).to_string())
    for status, message in findings:
        print(f"  [{status}] {message}")


def encrypted_site_check(trials, thresholds, n_sites, seed):
    """Split trials across sites, encrypt each site's counts, and total them blind."""
    rng = np.random.default_rng(seed)
    site_of_trial = rng.integers(0, n_sites, len(trials))
    public_key, private_key = generate_keypair(bits=1024)

    central = error_counts(trials, thresholds)
    lines = ["| Group | Decrypted false matches | Direct count | Match |", "|---|---|---|---|"]
    all_match = True
    for group in central.index:
        ciphertexts = []
        for site in range(n_sites):
            site_trials = trials[(site_of_trial == site) & (trials["group"] == group)]
            count = error_counts(site_trials, thresholds).loc[group, "false_matches"]
            ciphertexts.append(public_key.encrypt(int(count)))  # done at each site
        total = private_key.decrypt(encrypted_total(public_key, ciphertexts))  # oversight board
        expected = int(central.loc[group, "false_matches"])
        all_match &= total == expected
        lines.append(f"| {group} | {total} | {expected} | {'yes' if total == expected else 'NO'} |")

    summary = (f"{n_sites} sites each encrypted their false match counts with a 1024-bit Paillier key. "
               f"The auditor added the ciphertexts without decrypting them, and only the totals were decrypted. "
               f"{'All decrypted totals equal the direct counts.' if all_match else 'MISMATCH found.'}")
    print(f"\n=== Encrypted aggregation ===\n  {summary}")
    return summary + "\n\n" + "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n-per-group", type=int, default=20000, help="trials per demographic group")
    parser.add_argument("--epsilon", type=float, default=1.0, help="differential privacy budget")
    parser.add_argument("--sites", type=int, default=3, help="number of sites for encrypted aggregation")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    RESULTS_DIR.mkdir(exist_ok=True)
    policy = FairnessPolicy()
    trials = simulate_verification_trials(args.n_per_group, args.seed)

    # 1. Bias audit: one threshold for everyone, set to meet the FMR limit overall
    impostor_scores = trials.loc[~trials["is_genuine"], "score"]
    shared = float(np.nextafter(np.quantile(impostor_scores, 1 - policy.max_fmr, method="higher"), np.inf))
    before_counts = error_counts(trials, shared)
    before = error_rates(before_counts)
    before_findings = check_policy(before, policy)
    print_findings(f"Bias audit, shared threshold {shared:.3f}", before, before_findings)

    # 2. Mitigation: each group gets a threshold that meets the FMR limit
    group_thresholds = calibrate_group_thresholds(trials, policy.max_fmr)
    after_counts = error_counts(trials, group_thresholds)
    after = error_rates(after_counts)
    after_findings = check_policy(after, policy)
    print_findings("After mitigation, per-group thresholds", after, after_findings)

    # 3. Differential privacy for the published numbers
    rng = np.random.default_rng(args.seed)
    published = error_rates(privatize_counts(after_counts, args.epsilon, rng))
    print(f"\n=== Published with differential privacy (epsilon = {args.epsilon}) ===")
    print((published[["FMR", "FNMR"]] * 100).round(3).rename(columns=lambda c: c + " %").to_string())

    epsilons = [0.05, 0.1, 0.25, 0.5, 1, 2, 5]
    tradeoffs = {
        "FNMR": epsilon_tradeoff(after_counts, epsilons, lambda c: error_rates(c)["FNMR"]),
        "FMR": epsilon_tradeoff(after_counts, epsilons, lambda c: error_rates(c)["FMR"]),
    }

    # 4. Homomorphic encryption across sites
    he_check = encrypted_site_check(trials, group_thresholds, args.sites, args.seed)

    plot_error_rates(before, after, RESULTS_DIR / "error_rates_by_group.png")
    plot_privacy_tradeoff(tradeoffs, RESULTS_DIR / "privacy_tradeoff.png")
    write_audit_report(
        RESULTS_DIR / "audit_report.md", policy=policy, shared_threshold=shared,
        before=before, before_findings=before_findings, after=after, after_findings=after_findings,
        epsilon=args.epsilon, published=published, he_check=he_check,
    )
    print(f"\nSaved charts and audit_report.md to {RESULTS_DIR}/")


if __name__ == "__main__":
    main()
