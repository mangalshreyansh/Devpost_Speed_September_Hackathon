#!/usr/bin/env python3
"""
Generate experiment pairs for malrule prediction experiments.

This script creates pre-generated pairs from raw problem data, ensuring
consistent pairs across all model evaluations.

Two types of pairs are generated:
- Same-template: Source and target share the same (malrule_id, template)
- Cross-template: Source and target have different templates (same malrule)

Usage:
    # Generate pairs from raw data
    python datagen_pairs.py --input raw_data.csv --output experiment_pairs.csv

    # Custom pair counts
    python datagen_pairs.py --input raw_data.csv --output pairs.csv \
        --same-template-pairs-per-group 10 \
        --cross-template-pairs-per-malrule 50

    # Generate only same-template pairs
    python datagen_pairs.py --input raw_data.csv --output pairs.csv \
        --experiment-type same_template
"""

import argparse
import csv
import itertools
import random
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Set

def setup_csv_field_limit():
    """Set CSV field size limit to handle large fields."""
    csv.field_size_limit(sys.maxsize)


def load_raw_problems(csv_path: str) -> Dict[str, Dict[str, List[Dict]]]:
    """
    Load raw problems from CSV and group by (malrule_id, template).

    Args:
        csv_path: Path to input CSV (from datagen.py)

    Returns:
        Nested dict: {malrule_id: {template: [list of problem rows]}}
    """
    setup_csv_field_limit()

    grouped = defaultdict(lambda: defaultdict(list))

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            malrule_id = row['malrule_id']
            template = row['template']
            grouped[malrule_id][template].append(row)

    return grouped


def generate_same_template_pairs(
    grouped_data: Dict[str, Dict[str, List[Dict]]],
    pairs_per_group: int = 10,
    seed: int = 42
) -> List[Dict]:
    """
    Generate pairs where source and target share the same (malrule_id, template).

    Args:
        grouped_data: Problems grouped by malrule_id -> template
        pairs_per_group: Maximum pairs per (malrule_id, template) group
        seed: Random seed

    Returns:
        List of pair dictionaries
    """
    random.seed(seed)
    pairs = []
    pair_counter = 0

    for malrule_id, templates in sorted(grouped_data.items()):
        for template, problems in sorted(templates.items()):
            if len(problems) < 2:
                continue

            # Generate all possible pairs using combinations
            all_pairs = list(itertools.combinations(range(len(problems)), 2))

            # Sample if needed
            if len(all_pairs) > pairs_per_group:
                selected = random.sample(all_pairs, pairs_per_group)
            else:
                selected = all_pairs

            for i, j in selected:
                source = problems[i]
                target = problems[j]
                pair_counter += 1

                pairs.append({
                    'pair_id': f'ST_{pair_counter:06d}',
                    'experiment_type': 'same_template',
                    'malrule_id': malrule_id,
                    'source_template': template,
                    'target_template': template,
                    'source_problem': source['problem_text'],
                    'source_malrule_answer': source['malrule_answer'],
                    'source_correct_answer': source['correct_answer'],
                    'source_malrule_steps_concise': source.get('malrule_steps_concise', ''),
                    'source_malrule_steps_verbose': source.get('malrule_steps_verbose', ''),
                    'target_problem': target['problem_text'],
                    'target_malrule_answer': target['malrule_answer'],
                    'target_correct_answer': target['correct_answer'],
                    'target_malrule_steps_concise': target.get('malrule_steps_concise', ''),
                    'target_malrule_steps_verbose': target.get('malrule_steps_verbose', ''),
                    'source_hash': source.get('problem_hash', ''),
                    'target_hash': target.get('problem_hash', ''),
                })

    return pairs


def generate_cross_template_pairs(
    grouped_data: Dict[str, Dict[str, List[Dict]]],
    pairs_per_malrule: int = 50,
    seed: int = 42
) -> List[Dict]:
    """
    Generate pairs where source and target have different templates but same malrule.

    Uses combinations (not permutations), so A->B and B->A are NOT distinct pairs.

    Args:
        grouped_data: Problems grouped by malrule_id -> template
        pairs_per_malrule: Maximum pairs per malrule
        seed: Random seed

    Returns:
        List of pair dictionaries
    """
    random.seed(seed)
    pairs = []
    pair_counter = 0

    for malrule_id, templates in sorted(grouped_data.items()):
        template_names = sorted(templates.keys())

        if len(template_names) < 2:
            continue

        # Generate all candidate cross-template pairs for this malrule
        candidate_pairs = []

        # Use combinations (not permutations) for template pairs
        for template_a, template_b in itertools.combinations(template_names, 2):
            problems_a = templates[template_a]
            problems_b = templates[template_b]

            # Generate all possible cross pairs between these two templates
            for i in range(len(problems_a)):
                for j in range(len(problems_b)):
                    candidate_pairs.append((template_a, i, template_b, j))

        # Sample if we have more candidates than needed
        if len(candidate_pairs) > pairs_per_malrule:
            selected = random.sample(candidate_pairs, pairs_per_malrule)
        else:
            selected = candidate_pairs

        for template_a, i, template_b, j in selected:
            source = templates[template_a][i]
            target = templates[template_b][j]
            pair_counter += 1

            pairs.append({
                'pair_id': f'CT_{pair_counter:06d}',
                'experiment_type': 'cross_template',
                'malrule_id': malrule_id,
                'source_template': template_a,
                'target_template': template_b,
                'source_problem': source['problem_text'],
                'source_malrule_answer': source['malrule_answer'],
                'source_correct_answer': source['correct_answer'],
                'source_malrule_steps_concise': source.get('malrule_steps_concise', ''),
                'source_malrule_steps_verbose': source.get('malrule_steps_verbose', ''),
                'target_problem': target['problem_text'],
                'target_malrule_answer': target['malrule_answer'],
                'target_correct_answer': target['correct_answer'],
                'target_malrule_steps_concise': target.get('malrule_steps_concise', ''),
                'target_malrule_steps_verbose': target.get('malrule_steps_verbose', ''),
                'source_hash': source.get('problem_hash', ''),
                'target_hash': target.get('problem_hash', ''),
            })

    return pairs


def save_pairs(pairs: List[Dict], output_path: str):
    """Save pairs to CSV."""
    setup_csv_field_limit()

    columns = [
        'pair_id',
        'experiment_type',
        'malrule_id',
        'source_template',
        'target_template',
        'source_problem',
        'source_malrule_answer',
        'source_correct_answer',
        'source_malrule_steps_concise',
        'source_malrule_steps_verbose',
        'target_problem',
        'target_malrule_answer',
        'target_correct_answer',
        'target_malrule_steps_concise',
        'target_malrule_steps_verbose',
        'source_hash',
        'target_hash',
    ]

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for pair in pairs:
            writer.writerow({col: pair.get(col, '') for col in columns})


def print_statistics(
    grouped_data: Dict[str, Dict[str, List[Dict]]],
    same_pairs: List[Dict],
    cross_pairs: List[Dict]
):
    """Print statistics about the generated pairs."""
    malrule_count = len(grouped_data)
    template_count = sum(len(templates) for templates in grouped_data.values())
    problem_count = sum(
        len(probs)
        for templates in grouped_data.values()
        for probs in templates.values()
    )

    print(f"\n{'='*60}")
    print("INPUT DATA STATISTICS")
    print(f"{'='*60}")
    print(f"  Malrules:   {malrule_count}")
    print(f"  Templates:  {template_count}")
    print(f"  Problems:   {problem_count}")

    print(f"\n{'='*60}")
    print("GENERATED PAIRS")
    print(f"{'='*60}")

    if same_pairs:
        same_malrules = len(set(p['malrule_id'] for p in same_pairs))
        same_templates = len(set((p['malrule_id'], p['source_template']) for p in same_pairs))
        print(f"\n  Same-template pairs:  {len(same_pairs)}")
        print(f"    Malrules covered:   {same_malrules}")
        print(f"    Templates covered:  {same_templates}")

    if cross_pairs:
        cross_malrules = len(set(p['malrule_id'] for p in cross_pairs))
        print(f"\n  Cross-template pairs: {len(cross_pairs)}")
        print(f"    Malrules covered:   {cross_malrules}")

    total = len(same_pairs) + len(cross_pairs)
    print(f"\n  TOTAL PAIRS:          {total}")
    print(f"{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(
        description='Generate experiment pairs for malrule prediction experiments',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate pairs from raw data
  python datagen_pairs.py --input raw_data.csv --output experiment_pairs.csv

  # Custom pair counts
  python datagen_pairs.py --input raw_data.csv --output pairs.csv \\
      --same-template-pairs-per-group 10 \\
      --cross-template-pairs-per-malrule 50

  # Generate only same-template pairs
  python datagen_pairs.py --input raw_data.csv --output pairs.csv \\
      --experiment-type same_template
        """
    )

    parser.add_argument(
        '--input', required=True,
        help='Input CSV file (generated by datagen.py)'
    )
    parser.add_argument(
        '--output', default='experiment_pairs.csv',
        help='Output CSV file for pairs (default: experiment_pairs.csv)'
    )
    parser.add_argument(
        '--experiment-type', default='both',
        choices=['same_template', 'cross_template', 'both'],
        help='Which experiment type(s) to generate (default: both)'
    )
    parser.add_argument(
        '--same-template-pairs-per-group', type=int, default=10,
        help='Max pairs per (malrule_id, template) group for same-template (default: 10)'
    )
    parser.add_argument(
        '--cross-template-pairs-per-malrule', type=int, default=50,
        help='Max pairs per malrule for cross-template (default: 50)'
    )
    parser.add_argument(
        '--seed', type=int, default=42,
        help='Random seed for reproducibility (default: 42)'
    )
    parser.add_argument(
        '--quiet', '-q', action='store_true',
        help='Minimal output'
    )

    args = parser.parse_args()

    # Verify input exists
    if not Path(args.input).exists():
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)

    if not args.quiet:
        print(f"\n{'='*60}")
        print("MALRULE EXPERIMENT PAIR GENERATION")
        print(f"{'='*60}")
        print(f"\nInput:        {args.input}")
        print(f"Output:       {args.output}")
        print(f"Experiment:   {args.experiment_type}")
        print(f"Seed:         {args.seed}")
        if args.experiment_type in ['same_template', 'both']:
            print(f"Same-template pairs/group: {args.same_template_pairs_per_group}")
        if args.experiment_type in ['cross_template', 'both']:
            print(f"Cross-template pairs/malrule: {args.cross_template_pairs_per_malrule}")

    # Load raw problems
    if not args.quiet:
        print("\nLoading raw problems...")
    grouped_data = load_raw_problems(args.input)

    # Generate pairs
    same_pairs = []
    cross_pairs = []

    if args.experiment_type in ['same_template', 'both']:
        if not args.quiet:
            print("Generating same-template pairs...")
        same_pairs = generate_same_template_pairs(
            grouped_data,
            pairs_per_group=args.same_template_pairs_per_group,
            seed=args.seed
        )

    if args.experiment_type in ['cross_template', 'both']:
        if not args.quiet:
            print("Generating cross-template pairs...")
        cross_pairs = generate_cross_template_pairs(
            grouped_data,
            pairs_per_malrule=args.cross_template_pairs_per_malrule,
            seed=args.seed + 1000  # Different seed for cross-template
        )

    # Combine and save
    all_pairs = same_pairs + cross_pairs

    if not all_pairs:
        print("Error: No pairs generated. Check input data.")
        sys.exit(1)

    if not args.quiet:
        print(f"\nSaving {len(all_pairs)} pairs to {args.output}...")

    save_pairs(all_pairs, args.output)

    # Print statistics
    if not args.quiet:
        print_statistics(grouped_data, same_pairs, cross_pairs)
        print(f"Output saved to: {args.output}")


if __name__ == "__main__":
    main()
