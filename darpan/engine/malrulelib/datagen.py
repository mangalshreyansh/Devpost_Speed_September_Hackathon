#!/usr/bin/env python3
"""
Comprehensive data generation script for malrule problem sampling.

This script generates n samples per template for specified malrules with extensive
filtering options and outputs to CSV with comprehensive metadata.

Usage Examples:
    # Generate 10 samples per template for all malrules
    python datagen.py --samples 10 --output data.csv

    # Specific categories only
    python datagen.py --categories fractions,decimals --samples 5

    # Filtered generation
    python datagen.py --malrules add_numerators_denominators --samples 20
"""

import argparse
import csv
import hashlib
import importlib
import json
import os
import random
import sys
import traceback
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Tuple, Optional, Set

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from utils import DifficultyLevel, Problem

# Try to import tqdm for progress bars, fallback to simple iteration
try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False
    def tqdm(iterable, **kwargs):
        """Fallback when tqdm is not available"""
        return iterable


def discover_malrules() -> List[Tuple[str, str, Path]]:
    """
    Discover all malrule directories that have __init__.py files.

    Returns:
        List of tuples (category, malrule_name, malrule_path)
    """
    malrules_dir = Path(__file__).parent / "malrules"
    malrules = []

    for category_dir in malrules_dir.iterdir():
        if category_dir.is_dir() and not category_dir.name.startswith('_'):
            category_name = category_dir.name
            for malrule_dir in category_dir.iterdir():
                if malrule_dir.is_dir() and not malrule_dir.name.startswith('_'):
                    init_file = malrule_dir / "__init__.py"
                    if init_file.exists():
                        malrule_name = malrule_dir.name
                        module_path = f"{category_name}.{malrule_name}"
                        malrules.append((category_name, malrule_name, module_path))

    return sorted(malrules)


def load_malrule_classes(module_path: str):
    """
    Load malrule generator, malrule algorithm, and correct algorithm from a module.

    Args:
        module_path: Module path in format "category.malrule_name"

    Returns:
        Tuple of (generator_class, malrule_class, correct_class) or (None, None, None)
    """
    try:
        module = importlib.import_module(f"malrules.{module_path}")

        # Find the classes (they follow a naming pattern)
        malrule_name_parts = module_path.split('.')[-1].split('_')
        class_prefix = ''.join(word.capitalize() for word in malrule_name_parts)

        generator_class = getattr(module, f"{class_prefix}ProblemGenerator", None)
        malrule_class = getattr(module, f"{class_prefix}Malrule", None)

        # Find correct algorithm (various naming patterns)
        correct_class = None

        # Check for any class with "Correct" and "Algorithm" in the name
        for name in dir(module):
            obj = getattr(module, name)
            if isinstance(obj, type) and "Correct" in name and "Algorithm" in name:
                correct_class = obj
                break

        # Fallback: look for any class with "Correct" and a solve method
        if not correct_class:
            for name in dir(module):
                obj = getattr(module, name)
                if isinstance(obj, type) and "Correct" in name and hasattr(obj, 'solve'):
                    correct_class = obj
                    break

        return generator_class, malrule_class, correct_class

    except Exception as e:
        return None, None, None


def generate_problem_hash(problem_text: str, seed: int) -> str:
    """
    Generate a unique 8-character hash for a problem.

    Args:
        problem_text: The problem text
        seed: The random seed used

    Returns:
        8-character hex hash
    """
    content = f"{problem_text}:{seed}"
    return hashlib.md5(content.encode()).hexdigest()[:8]


def generate_sample(generator, malrule, correct_algo, template, seed: int,
                   category: str, malrule_name: str,
                   malrule_path: str,
                   template_idx: int = 0,
                   include_problem_metadata: bool = False) -> Optional[Dict[str, Any]]:
    """
    Generate a single sample with malrule and correct solutions.

    Args:
        generator: Problem generator instance
        malrule: Malrule algorithm instance
        correct_algo: Correct algorithm instance
        template: Template name (or None)
        seed: Random seed
        category: Category name
        malrule_name: Malrule name
        malrule_path: Full folder path (e.g., "malrules/decimals/ignore_decimal_point")
        template_idx: Template index (0-based)
        include_problem_metadata: Whether to include problem-specific metadata (meta_* fields)

    Returns:
        Dictionary with sample data or None on error
    """
    try:
        # Generate problem
        if template is None:
            problem = generator.generate(seed=seed)
        else:
            problem = generator.generate(seed=seed, template=template)

        # Get malrule solution
        malrule_solution_concise = malrule.solve(problem)
        malrule_steps_concise = malrule_solution_concise.steps  # Keep as list for JSON

        malrule_solution_verbose = malrule.solve(problem, verbose=True)
        malrule_steps_verbose = malrule_solution_verbose.steps  # Keep as list for JSON

        # Get correct solution
        correct_solution_concise = correct_algo.solve(problem)
        correct_steps_concise = correct_solution_concise.steps  # Keep as list for JSON

        correct_solution_verbose = correct_algo.solve(problem, verbose=True)
        correct_steps_verbose = correct_solution_verbose.steps  # Keep as list for JSON

        # Generate problem hash
        problem_hash = generate_problem_hash(problem.text, seed)

        # Check if answers differ
        answers_differ = str(malrule_solution_concise.answer) != str(correct_solution_concise.answer)

        # Build sample dictionary
        sample = {
            # Identifiers
            'problem_hash': problem_hash,
            'category': category,
            'malrule_id': f"{category}.{malrule_name}",
            'malrule_name': malrule.get_name() if hasattr(malrule, 'get_name') else malrule.__class__.__name__,
            'malrule_path': malrule_path,
            'seed': seed,
            'timestamp': datetime.now().replace(microsecond=0).isoformat() + 'Z',

            # Problem
            'problem_text': problem.text,
            'operation': problem.operation,
            'operands': json.dumps(problem.operands) if problem.operands else "[]",
            'level': problem.level,
            'difficulty': problem.difficulty.value if hasattr(problem.difficulty, 'value') else str(problem.difficulty),
            'template': template if template else 'default',
            'template_id': template_idx + 1,  # 1-based indexing for easier interpretation

            # Answers
            'correct_answer': str(correct_solution_concise.answer),
            'malrule_answer': str(malrule_solution_concise.answer),
            'answers_differ': str(answers_differ),

            # Steps (as JSON arrays)
            'correct_steps_concise': json.dumps(correct_steps_concise),
            'malrule_steps_concise': json.dumps(malrule_steps_concise),
            'num_correct_steps_concise': len(correct_steps_concise),
            'num_malrule_steps_concise': len(malrule_steps_concise),

            'correct_steps_verbose': json.dumps(correct_steps_verbose),
            'malrule_steps_verbose': json.dumps(malrule_steps_verbose),
            'num_correct_steps_verbose': len(correct_steps_verbose),
            'num_malrule_steps_verbose': len(malrule_steps_verbose),
        }

        # Add problem-specific metadata if requested
        if include_problem_metadata and problem.metadata:
            for key, value in problem.metadata.items():
                sample[f'meta_{key}'] = str(value)

        return sample

    except Exception as e:
        template_str = f"template={template}" if template else "default template"
        print(f"\nError generating sample for {category}/{malrule_name} ({template_str}): {e}")
        if os.getenv('DEBUG'):
            traceback.print_exc()
        return None


def get_templates(generator) -> List[Optional[str]]:
    """
    Get available templates from a generator.

    Args:
        generator: Problem generator instance

    Returns:
        List of template names, or [None] if no template support
    """
    if hasattr(generator, 'get_available_templates'):
        try:
            templates = generator.get_available_templates()
            return templates if templates else [None]
        except:
            return [None]
    else:
        # Generator handles templating internally
        return [None]


def get_malrule_capabilities(generator_class) -> Dict[str, Any]:
    """
    Probe a generator class to detect level/difficulty awareness.

    Determines:
    - Whether the generator responds to different levels (Pattern A)
      or returns static ranges regardless of level (Pattern B)
    - Which levels have unique configurations

    Args:
        generator_class: The problem generator class to probe

    Returns:
        Dictionary with:
        - level_aware: bool - True if responds to level/difficulty
        - supported_levels: List[int] or None - levels with unique configs
        - min_level: int or None
        - max_level: int or None
        - median_level: int or None (ceil for even-length lists)
    """
    try:
        # Probe levels 1-12 with MEDIUM difficulty
        level_ranges = {}
        for lvl in range(1, 13):
            try:
                gen = generator_class(level=lvl, difficulty=DifficultyLevel.MEDIUM)
                ranges = gen.get_value_ranges()
                level_ranges[lvl] = str(ranges)  # Convert to string for comparison
            except Exception:
                level_ranges[lvl] = None

        # Find unique configurations
        seen_configs = {}
        unique_levels = []

        for lvl in range(1, 13):
            config = level_ranges[lvl]
            if config is not None and config not in seen_configs:
                seen_configs[config] = lvl
                unique_levels.append(lvl)

        # Determine if level-aware (more than 1 unique config, or unique config isn't just level 1)
        # Pattern B (static): all levels return same config
        # Pattern A (dynamic): different levels return different configs
        level_aware = len(unique_levels) > 1 or (len(unique_levels) == 1 and unique_levels[0] != 1)

        # For static malrules, treat as if all levels are "supported" equally
        if not level_aware:
            return {
                'level_aware': False,
                'supported_levels': None,
                'min_level': None,
                'max_level': None,
                'median_level': None,
            }

        # For dynamic malrules, exclude level 1 if it's just a fallback
        # (i.e., if there are other unique levels)
        if len(unique_levels) > 1 and 1 in unique_levels:
            # Check if level 1's config is shared with any other level
            level_1_config = level_ranges[1]
            other_levels_with_same = [l for l in range(2, 13) if level_ranges[l] == level_1_config]
            if other_levels_with_same:
                # Level 1 is likely a fallback, remove it
                unique_levels = [l for l in unique_levels if l != 1]

        # Calculate median (ceil for even-length lists)
        sorted_levels = sorted(unique_levels)
        n = len(sorted_levels)
        if n == 0:
            median_level = 5  # fallback
        elif n % 2 == 1:
            median_level = sorted_levels[n // 2]
        else:
            # Ceil: take the upper middle element
            median_level = sorted_levels[n // 2]

        return {
            'level_aware': True,
            'supported_levels': sorted_levels,
            'min_level': min(sorted_levels) if sorted_levels else None,
            'max_level': max(sorted_levels) if sorted_levels else None,
            'median_level': median_level,
        }

    except Exception:
        # If probing fails, assume static
        return {
            'level_aware': False,
            'supported_levels': None,
            'min_level': None,
            'max_level': None,
            'median_level': None,
        }


def select_level_difficulty(capabilities: Dict[str, Any], strategy: str,
                            force_level: Optional[int] = None,
                            force_difficulty: Optional[str] = None) -> Tuple[int, DifficultyLevel]:
    """
    Select level and difficulty based on strategy and capabilities.

    Args:
        capabilities: Result from get_malrule_capabilities()
        strategy: One of 'hard', 'mean', 'mixed'
        force_level: Override level (ignores strategy)
        force_difficulty: Override difficulty (ignores strategy)

    Returns:
        Tuple of (level, difficulty)
    """
    # Handle force overrides
    if force_level is not None and force_difficulty is not None:
        diff_map = {'easy': DifficultyLevel.EASY, 'medium': DifficultyLevel.MEDIUM, 'hard': DifficultyLevel.HARD}
        return (force_level, diff_map.get(force_difficulty.lower(), DifficultyLevel.MEDIUM))

    # For static malrules, level/difficulty don't matter
    if not capabilities['level_aware']:
        lvl = force_level if force_level is not None else 5
        if force_difficulty:
            diff_map = {'easy': DifficultyLevel.EASY, 'medium': DifficultyLevel.MEDIUM, 'hard': DifficultyLevel.HARD}
            diff = diff_map.get(force_difficulty.lower(), DifficultyLevel.MEDIUM)
        else:
            diff = DifficultyLevel.MEDIUM
        return (lvl, diff)

    # Handle force overrides for dynamic malrules
    if force_level is not None:
        lvl = force_level
    elif strategy == 'hard':
        lvl = capabilities['max_level']
    elif strategy == 'mean':
        lvl = capabilities['median_level']
    elif strategy == 'mixed':
        lvl = random.choice(capabilities['supported_levels'])
    else:
        lvl = capabilities['max_level']  # default to hard

    if force_difficulty:
        diff_map = {'easy': DifficultyLevel.EASY, 'medium': DifficultyLevel.MEDIUM, 'hard': DifficultyLevel.HARD}
        diff = diff_map.get(force_difficulty.lower(), DifficultyLevel.MEDIUM)
    elif strategy == 'hard':
        diff = DifficultyLevel.HARD
    elif strategy == 'mean':
        diff = DifficultyLevel.MEDIUM
    elif strategy == 'mixed':
        diff = random.choice([DifficultyLevel.EASY, DifficultyLevel.MEDIUM, DifficultyLevel.HARD])
    else:
        diff = DifficultyLevel.HARD  # default

    return (lvl, diff)


def filter_malrules(malrules: List[Tuple[str, str, str]],
                   categories: Optional[Set[str]] = None,
                   malrule_names: Optional[Set[str]] = None,
                   exclude_categories: Optional[Set[str]] = None,
                   exclude_malrules: Optional[Set[str]] = None) -> List[Tuple[str, str, str]]:
    """
    Filter malrules based on inclusion/exclusion criteria.

    Args:
        malrules: List of (category, malrule_name, module_path) tuples
        categories: Set of categories to include (None = all)
        malrule_names: Set of malrule names to include (None = all)
        exclude_categories: Set of categories to exclude
        exclude_malrules: Set of malrule names to exclude

    Returns:
        Filtered list of malrules
    """
    filtered = []

    for category, malrule_name, module_path in malrules:
        # Check exclusions first
        if exclude_categories and category in exclude_categories:
            continue
        if exclude_malrules and malrule_name in exclude_malrules:
            continue

        # Check inclusions
        if categories and category not in categories:
            continue
        if malrule_names and malrule_name not in malrule_names:
            continue

        filtered.append((category, malrule_name, module_path))

    return filtered


def parse_levels(level_str: str) -> Set[int]:
    """
    Parse level string (e.g., "4-7" or "3,5,7").

    Args:
        level_str: Level specification

    Returns:
        Set of levels
    """
    levels = set()

    parts = level_str.split(',')
    for part in parts:
        part = part.strip()
        if '-' in part:
            # Range like "4-7"
            start, end = part.split('-')
            levels.update(range(int(start), int(end) + 1))
        else:
            # Single level
            levels.add(int(part))

    return levels


def parse_difficulties(diff_str: str) -> Set[str]:
    """
    Parse difficulty string (e.g., "easy,medium").

    Args:
        diff_str: Difficulty specification

    Returns:
        Set of difficulty levels
    """
    return {d.strip().lower() for d in diff_str.split(',')}


def main():
    parser = argparse.ArgumentParser(
        description='Generate n samples per template for malrules with comprehensive filtering',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate 10 samples per template for all malrules
  python datagen.py --samples 10 --output data.csv

  # Specific categories only
  python datagen.py --categories fractions,decimals --samples 5

  # Filtered generation
  python datagen.py --malrules add_numerators_denominators --samples 20

  # Level filtered
  python datagen.py --levels 4-7 --samples 10
        """
    )

    # Sample control
    parser.add_argument('--samples', type=int, default=5,
                       help='Number of samples per template (default: 5)')
    parser.add_argument('--seed', type=int, default=42,
                       help='Base random seed for reproducibility (default: 42)')

    # Malrule selection
    parser.add_argument('--malrules', type=str,
                       help='Comma-separated list of malrule names to include')
    parser.add_argument('--categories', type=str,
                       help='Comma-separated list of categories to include')
    parser.add_argument('--exclude-malrules', type=str,
                       help='Comma-separated list of malrule names to exclude')
    parser.add_argument('--exclude-categories', type=str,
                       help='Comma-separated list of categories to exclude')

    # Filtering
    parser.add_argument('--levels', type=str,
                       help='Levels to generate for (e.g., "4-7" or "3,5,7")')
    parser.add_argument('--difficulties', type=str,
                       help='Comma-separated difficulty levels (easy, medium, hard)')

    # Strategy for level/difficulty selection
    parser.add_argument('--strategy', type=str, default='mean',
                       choices=['hard', 'mean', 'mixed'],
                       help='Level/difficulty selection strategy: '
                            'mean=median level + MEDIUM (default), '
                            'hard=max level + HARD, '
                            'mixed=random level + random difficulty per sample')
    parser.add_argument('--force-level', type=int,
                       help='Force specific level (overrides strategy)')
    parser.add_argument('--force-difficulty', type=str,
                       choices=['easy', 'medium', 'hard'],
                       help='Force specific difficulty (overrides strategy)')

    # Output control
    parser.add_argument('--output', type=str, default='malrule_data.csv',
                       help='Output CSV file path (default: malrule_data.csv)')
    parser.add_argument('--include-problem-metadata', action='store_true',
                       help='Include problem-specific metadata fields (operands, intermediate values, etc.)')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose output')
    parser.add_argument('--quiet', '-q', action='store_true',
                       help='Minimal output')
    parser.add_argument('--oversample-factor', type=float, default=1.5,
                       help='Factor to oversample before filtering (default: 1.5). '
                            'Generates extra samples to compensate for filtering out '
                            'samples where malrule_answer == correct_answer.')

    args = parser.parse_args()

    # Set random seed
    random.seed(args.seed)

    # Parse filters
    categories_filter = set(args.categories.split(',')) if args.categories else None
    malrules_filter = set(args.malrules.split(',')) if args.malrules else None
    exclude_categories_filter = set(args.exclude_categories.split(',')) if args.exclude_categories else None
    exclude_malrules_filter = set(args.exclude_malrules.split(',')) if args.exclude_malrules else None

    levels = parse_levels(args.levels) if args.levels else None
    difficulties = parse_difficulties(args.difficulties) if args.difficulties else None

    if not args.quiet:
        print(f"\n{'='*70}")
        print(f"  MALRULE DATA GENERATION".center(70))
        print(f"{'='*70}\n")

    # Discover all malrules
    all_malrules = discover_malrules()

    # Apply filters
    malrules = filter_malrules(
        all_malrules,
        categories=categories_filter,
        malrule_names=malrules_filter,
        exclude_categories=exclude_categories_filter,
        exclude_malrules=exclude_malrules_filter
    )

    if not args.quiet:
        print(f"Found {len(all_malrules)} total malrules")
        print(f"Generating from {len(malrules)} malrules after filtering")
        print(f"Samples per template: {args.samples}")
        print(f"Oversample factor: {args.oversample_factor}")
        print(f"Base seed: {args.seed}")
        print(f"Strategy: {args.strategy}")
        if args.force_level:
            print(f"Force level: {args.force_level}")
        if args.force_difficulty:
            print(f"Force difficulty: {args.force_difficulty}")
        print(f"Include problem metadata: {args.include_problem_metadata}")
        print(f"Output file: {args.output}\n")

    # Build capability map for all malrules
    if not args.quiet:
        print("Probing malrule capabilities...")
    capabilities_map = {}
    level_aware_count = 0
    static_count = 0

    for category, malrule_name, module_path in malrules:
        generator_class, _, _ = load_malrule_classes(module_path)
        if generator_class:
            caps = get_malrule_capabilities(generator_class)
            capabilities_map[module_path] = caps
            if caps['level_aware']:
                level_aware_count += 1
            else:
                static_count += 1
        else:
            capabilities_map[module_path] = {
                'level_aware': False,
                'supported_levels': None,
                'min_level': None,
                'max_level': None,
                'median_level': None,
            }
            static_count += 1

    if not args.quiet:
        print(f"  Level-aware malrules: {level_aware_count}")
        print(f"  Static malrules: {static_count}\n")

    all_samples = []
    successful_malrules = 0
    failed_malrules = []

    # Statistics
    total_templates = 0
    total_problems = 0
    total_filtered = 0  # Samples filtered where malrule_answer == correct_answer

    # Distribution tracking
    level_distribution = {}
    difficulty_distribution = {}
    category_distribution = {}
    template_set = set()

    # Process each malrule
    iterator = tqdm(malrules, desc="Processing malrules", disable=args.quiet) if HAS_TQDM else malrules

    for idx, (category, malrule_name, module_path) in enumerate(iterator, 1):
        if not HAS_TQDM and not args.quiet:
            print(f"[{idx}/{len(malrules)}] Processing {category}/{malrule_name}...", end=' ')

        # Load classes
        generator_class, malrule_class, correct_class = load_malrule_classes(module_path)

        if not all([generator_class, malrule_class, correct_class]):
            if args.verbose:
                print(f"SKIP (missing classes)")
            failed_malrules.append(f"{category}.{malrule_name}")
            continue

        try:
            # Get capabilities for this malrule
            caps = capabilities_map[module_path]

            # Instantiate malrule and correct algorithm classes
            malrule_algo = malrule_class()
            correct_algo = correct_class()

            # For getting templates, use a default generator instance
            # (templates don't vary by level/difficulty)
            default_level, default_diff = select_level_difficulty(
                caps, args.strategy, args.force_level, args.force_difficulty
            )
            temp_generator = generator_class(level=default_level, difficulty=default_diff)

            # Get available templates
            templates = get_templates(temp_generator)
            total_templates += len(templates)

            samples_generated = 0
            samples_filtered = 0

            # Calculate number of samples to generate (with oversampling)
            samples_to_generate = int(args.samples * args.oversample_factor)

            # Generate samples for each template
            for template_idx, template in enumerate(templates):
                template_samples = []

                for sample_idx in range(samples_to_generate):
                    # Use combination of base seed, malrule index, template index, and sample index
                    sample_seed = args.seed + (idx * 10000) + (template_idx * 1000) + sample_idx

                    # Select level/difficulty based on strategy
                    # For 'mixed' strategy, this varies per sample
                    random.seed(sample_seed)  # Ensure reproducibility for mixed strategy
                    used_level, used_difficulty = select_level_difficulty(
                        caps, args.strategy, args.force_level, args.force_difficulty
                    )

                    # Create generator with selected level/difficulty
                    generator = generator_class(level=used_level, difficulty=used_difficulty)

                    # Construct full malrule path
                    full_malrule_path = f"malrules/{category}/{malrule_name}"

                    sample = generate_sample(
                        generator, malrule_algo, correct_algo,
                        template, sample_seed,
                        category, malrule_name,
                        full_malrule_path,
                        template_idx=template_idx,
                        include_problem_metadata=args.include_problem_metadata
                    )

                    if sample:
                        # Add new columns for level/difficulty tracking
                        sample['used_level'] = used_level
                        sample['used_difficulty'] = used_difficulty.value
                        sample['level_aware'] = str(caps['level_aware'])
                        sample['supported_levels'] = json.dumps(caps['supported_levels']) if caps['supported_levels'] else '[]'
                        template_samples.append(sample)

                # Filter: keep only samples where answers differ
                valid_samples = [s for s in template_samples if s.get('answers_differ') == 'True']
                filtered_count = len(template_samples) - len(valid_samples)
                samples_filtered += filtered_count

                # Truncate to requested number of samples
                valid_samples = valid_samples[:args.samples]

                # Track distributions
                for s in valid_samples:
                    # Level distribution
                    g = s['used_level']
                    level_distribution[g] = level_distribution.get(g, 0) + 1

                    # Difficulty distribution
                    d = s['used_difficulty']
                    difficulty_distribution[d] = difficulty_distribution.get(d, 0) + 1

                    # Category distribution
                    c = s['category']
                    category_distribution[c] = category_distribution.get(c, 0) + 1

                    # Template tracking
                    t = s.get('template', 'default')
                    template_set.add(t)

                # Add to all_samples
                all_samples.extend(valid_samples)
                samples_generated += len(valid_samples)
                total_problems += len(valid_samples)

            total_filtered += samples_filtered

            if not HAS_TQDM and not args.quiet:
                print(f"OK ({samples_generated} samples from {len(templates)} template(s))")

            successful_malrules += 1

        except Exception as e:
            if not HAS_TQDM:
                print(f"ERROR: {e}")
            failed_malrules.append(f"{category}.{malrule_name}")
            if args.verbose:
                traceback.print_exc()

    # Write to CSV
    if all_samples:
        if not args.quiet:
            print(f"\nWriting {len(all_samples)} samples to {args.output}...")

        # Get all unique column names
        all_columns = set()
        for sample in all_samples:
            all_columns.update(sample.keys())

        # Order columns logically
        base_columns = [
            # Identifiers
            'problem_hash', 'category', 'malrule_id', 'malrule_name', 'malrule_path', 'seed', 'timestamp',
            # Problem
            'problem_text', 'operation', 'operands', 'level', 'difficulty', 'template', 'template_id',
            # Generation parameters
            'used_level', 'used_difficulty', 'level_aware', 'supported_levels',
            # Answers
            'correct_answer', 'malrule_answer', 'answers_differ',
            # Steps
            'correct_steps_concise', 'malrule_steps_concise', 'num_correct_steps_concise', 'num_malrule_steps_concise',
            'correct_steps_verbose', 'malrule_steps_verbose', 'num_correct_steps_verbose', 'num_malrule_steps_verbose',
        ]

        # Add problem-specific metadata columns
        meta_columns = sorted([col for col in all_columns if col.startswith('meta_')])
        columns = base_columns + meta_columns

        # Write CSV
        with open(args.output, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=columns)
            writer.writeheader()

            for sample in all_samples:
                # Ensure all columns have values (use empty string for missing)
                row = {col: sample.get(col, '') for col in columns}
                writer.writerow(row)

        if not args.quiet:
            print(f"Successfully wrote {len(all_samples)} samples to {args.output}")

    # Summary and Statistics
    if not args.quiet:
        print(f"\n{'='*70}")
        print(f"  GENERATION STATISTICS".center(70))
        print(f"{'='*70}")
        print(f"\n  Total samples generated: {len(all_samples)}")
        print(f"  Samples filtered (same answer): {total_filtered}")
        print(f"  Successful malrules: {successful_malrules}/{len(malrules)}")
        print(f"  Total templates processed: {total_templates}")

        if successful_malrules > 0:
            avg_per_malrule = len(all_samples) / successful_malrules
            print(f"  Average samples per malrule: {avg_per_malrule:.1f}")

        # Category distribution
        if category_distribution:
            print(f"\n  --- By Category ---")
            total = len(all_samples)
            for cat in sorted(category_distribution.keys()):
                count = category_distribution[cat]
                pct = 100 * count / total if total > 0 else 0
                print(f"    {cat}: {count} ({pct:.1f}%)")

        # Level distribution
        if level_distribution:
            print(f"\n  --- By Level ---")
            total = len(all_samples)
            for lvl in sorted(level_distribution.keys()):
                count = level_distribution[lvl]
                pct = 100 * count / total if total > 0 else 0
                print(f"    Level {lvl:2d}: {count:5d} ({pct:5.1f}%)")

        # Difficulty distribution
        if difficulty_distribution:
            print(f"\n  --- By Difficulty ---")
            total = len(all_samples)
            for diff in ['easy', 'medium', 'hard']:
                if diff in difficulty_distribution:
                    count = difficulty_distribution[diff]
                    pct = 100 * count / total if total > 0 else 0
                    print(f"    {diff.upper():8s}: {count:5d} ({pct:5.1f}%)")

        # Pattern distribution
        if all_samples:
            level_aware_samples = sum(1 for s in all_samples if s.get('level_aware') == 'True')
            static_samples = len(all_samples) - level_aware_samples
            total = len(all_samples)
            print(f"\n  --- By Pattern ---")
            print(f"    Level-aware (dynamic): {level_aware_samples:5d} ({100*level_aware_samples/total:.1f}%)")
            print(f"    Static:                {static_samples:5d} ({100*static_samples/total:.1f}%)")

        # Template stats
        if template_set:
            print(f"\n  --- Templates ---")
            print(f"    Unique templates used: {len(template_set)}")
            if successful_malrules > 0:
                avg_templates = total_templates / successful_malrules
                print(f"    Avg templates per malrule: {avg_templates:.1f}")

        # Failed malrules
        if failed_malrules:
            print(f"\n  --- Failed Malrules ({len(failed_malrules)}) ---")
            for malrule in failed_malrules[:10]:  # Show first 10
                print(f"    - {malrule}")
            if len(failed_malrules) > 10:
                print(f"    ... and {len(failed_malrules) - 10} more")

        print(f"\n{'='*70}\n")


if __name__ == "__main__":
    main()
