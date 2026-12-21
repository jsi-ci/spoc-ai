"""Separate original model claims from independent official evaluations."""
from decimal import Decimal
from common import problem_path, load_json

# Absolute tolerances used by the existing independent evaluator comparisons.
# No relative tolerance, especially for large-magnitude scores.
TOLERANCES = {
    '01': '0', '02': '0.001', '03': '0.0000001', '04': '0.00001',
    '05': '0.000001', '06': '0', '07': '0.00000000000001',
    '08': '0.00000000000001', '09': '0', '10': '0',
    '11': '0', '12': '0.00000001',
}


def agreement(value, reported, precision='full_precision', decimal_places=None, tolerance='0'):
    """Compare using printed precision first, numerical tolerance separately."""
    if value is None or reported is None:
        return 'unavailable'
    observed, original = Decimal(str(value)), Decimal(str(reported))
    if not observed.is_finite() or not original.is_finite():
        return 'different'
    delta = abs(observed - original)
    if delta == 0:
        return 'exact'
    if precision == 'rounded_decimal' and delta <= Decimal('0.5').scaleb(-decimal_places):
        return 'within_reported_precision'
    if delta <= Decimal(tolerance):
        return 'within_evaluator_tolerance'
    return 'different'


def matches(status):
    return None if status == 'unavailable' else status != 'different'


def load_claim(challenge, pid, model):
    path = problem_path(challenge, pid)/model/'reported-result.json'
    return load_json(path) if path.is_file() else None


def comparison_fields(challenge, pid, model, observed, replacement=False):
    """Report all three fitness values; a replacement is not an archived validation."""
    c = problem_path(challenge, pid)/model
    meta = load_json(c/'metadata.json') if (c/'metadata.json').is_file() else {}
    baseline = meta.get('result', {}).get('official_fitness')
    claim = load_claim(challenge, pid, model)
    original = claim['reported_fitness'] if claim else None
    tol = TOLERANCES[challenge[:2]]
    precision = claim['precision'] if claim else None
    places = claim.get('decimal_places') if claim else None
    status = agreement(observed, original, precision, places, tol)
    independent = agreement(observed, baseline, tolerance=tol)
    if replacement:
        status = independent = 'unavailable'
    return {
        'verification_scope': 'replacement_vector' if replacement else 'archived_solution',
        'reported_fitness': float(original) if original is not None else None,
        'reported_fitness_text': original,
        'reported_fitness_source': claim['source'] if claim else None,
        'reported_fitness_precision': precision,
        'reported_fitness_rounding_absolute_tolerance': float(Decimal('0.5').scaleb(-places)) if precision == 'rounded_decimal' else None,
        'independently_verified_fitness': baseline,
        'recomputed_fitness': observed,
        'reported_fitness_agreement': status,
        'matches_reported_fitness': matches(status),
        'reported_fitness_difference': float(Decimal(str(observed))-Decimal(original)) if original is not None and observed is not None and not replacement else None,
        'matches_independently_verified_fitness': matches(independent),
        'independent_fitness_absolute_tolerance': float(tol),
    }
