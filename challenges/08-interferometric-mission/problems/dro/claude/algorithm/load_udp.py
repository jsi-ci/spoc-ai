"""Load the three official UDPs (unmodified official files) by exec'ing them in isolated namespaces."""
import os, types
HERE = os.path.dirname(os.path.abspath(__file__))
OFFICIAL = os.path.join(HERE, '..', 'official')
FILES = {'tiny': 'tiny_dro.py', 'dro': 'large_dro.py', 'halo': 'large_halo.py'}
PROBLEM_IDS = {'tiny': 'tiny-observatory-in-dro', 'dro': 'large-observatory-in-dro', 'halo': 'large-observatory-in-halo'}
_cache = {}
def load(name):
    if name not in _cache:
        ns = {'__name__': 'udp_' + name}
        src = open(os.path.join(OFFICIAL, FILES[name])).read()
        exec(compile(src, FILES[name], 'exec'), ns)
        _cache[name] = ns['udp']
    return _cache[name]
