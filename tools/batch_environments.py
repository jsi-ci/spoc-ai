"""Conda recipes for the batch reproduction runner; no changes to solver settings."""
from dataclasses import dataclass
from pathlib import Path
from common import ROOT

@dataclass(frozen=True)
class Recipe:
    name: str
    python: str = '3.12'
    yaml: str = ''
    requirements: tuple = ()
    packages: tuple = ()
    conda_packages: tuple = ()
    special: str = ''
    linux_only: bool = False

def recipes(cid, pid, model, phase, linux=True):
    """Use the documented model execution and evaluator environments separately."""
    n=cid[:2]; c=f'challenges/{cid}'; a=f'{c}/problems/{pid}/{model}/algorithm'
    verify=phase=='verify'
    if n=='01':
        return Recipe('delivery-verify' if verify else f'delivery-{model}',
                      requirements=('requirements.txt',) if verify else ('requirements.txt',f'requirements-{model}.txt'))
    if n=='02':
        if verify:
            return Recipe('trappist-verify',yaml=f'{c}/environment-verify.yml')
        return Recipe('trappist',yaml=f'{c}/environment.yml')
    if n in ('03','04','05'):
        key='verify' if verify else model
        name={'03':'mining','04':'qcc','05':'rovers'}[n]+'-'+key
        if n=='04' and verify and not linux:
            # Conda's 2.19.7 was available in the user's native Trappist setup.
            # Use this separate evaluator-only compatibility recipe; Linux
            # reference and original execution recipes retain pygmo 2.20.0.
            return Recipe('qcc-verify-native',yaml=f'{c}/environment-verify-native.yml')
        if n=='05' and verify and not linux:
            return Recipe(name+'-native',packages=('torch==2.6.0','torchvision==0.21.0','numpy==1.26.4','imageio==2.38.2','matplotlib==3.10.8','pillow==13.0.0'))
        return Recipe(name,yaml=f'{c}/environment-{key}.yml',
                      linux_only=(n=='05' or (n in ('03','04') and key=='chatgpt')))
    if n=='06':
        if verify:
            # Both saved fleets use the same official graph evaluator, not either MILP solver.
            return Recipe('wormhole-verify',packages=('numpy==2.3.5','networkx==3.7','matplotlib==3.10.8','loguru==0.8.0'))
        return Recipe(f'wormhole-{model}',python='3.13' if model=='claude' else '3.12',
                      requirements=(f'{a}/requirements.txt',))
    if n=='07':
        if verify:
            # Official evaluator compiles its moves with Numba, not the C++ planner.
            return Recipe('cubes-verify',packages=('numpy==2.3.5','numba==0.68.1','llvmlite==0.50.0','matplotlib==3.10.8'))
        return Recipe('cubes',requirements=(f'{c}/problems/iss/chatgpt/algorithm/requirements.txt',))
    if n=='08':
        # The SHA-pinned heyoka binaries depend on the oneTBB ABI (libtbb.so.12).
        # Supply this runtime explicitly, rather than relying on host packages.
        return Recipe('interferometric',conda_packages=('tbb=2021.*',),special='interferometric',linux_only=True)
    if n=='09':
        if verify and not linux:
            return Recipe('torso-verify-native',conda_packages=('numpy=2.3.5','scipy=1.17.0','matplotlib-base=3.10.8','pygmo=2.19.7'),
                          packages=('torch==2.6.0','loguru==0.8.0'))
        return Recipe('torso-verify' if verify else 'torso',requirements=('requirements-torso-verify.txt' if verify else 'requirements-torso.txt',),linux_only=True)
    if n=='10':
        # The same official evaluator is used for both models. The Claude pipeline
        # has its own Python/Numba pins but they are not needed to evaluate a vector.
        if verify or model=='chatgpt':
            if linux:
                # The documented SHA-pinned minimal installation was the
                # environment used for the previous independent KTTSP tests.
                return Recipe('kttsp-verify-minimal' if verify else 'kttsp-minimal',packages=('zstandard==0.25.0',),
                              conda_packages=('numpy=2.3.5','scipy=1.17.0','matplotlib=3.10.8','curl')+(() if verify else ('make',)),
                              special='kttsp',linux_only=True)
            if verify:
                return Recipe('kttsp-verify-native',yaml=f'{c}/environment-verify.yml')
            return Recipe('kttsp',yaml=f'{c}/problems/small/chatgpt/algorithm/environment.yml')
        return Recipe('kttsp-claude',yaml=f'{c}/environment-claude.yml')
    if n=='11':
        if verify and not linux:
            # Conda supplies the C++ runtime as well. If the exact binding
            # version is unavailable, fail explicitly and use the Linux recipe.
            return Recipe('advertising-verify-native',conda_packages=('numpy=2.3.5','scipy=1.17.0','matplotlib-base=3.10.8','heyoka.py=7.15.0','cloudpickle=3.1.3'))
        if verify or model=='chatgpt':
            return Recipe('advertising',requirements=(f'{c}/problems/main/chatgpt/algorithm/requirements.txt',))
        return Recipe('advertising-claude',python='3.13',requirements=('requirements-advertising-claude.txt',))
    if n=='12':
        if verify and pid!='trajectory-matching':
            # Both original matching evaluators use only NumPy through the audit adapter.
            return Recipe('logistics-matching-verify',packages=('numpy==2.3.5',))
        if model=='claude' and not verify:
            if pid!='trajectory-matching':
                return Recipe('logistics-claude-matching',requirements=(f'{a}/matching/requirements.txt',),linux_only=True)
            return Recipe('logistics-claude-trajectory',requirements=(f'{c}/problems/trajectory-matching/chatgpt/algorithm/requirements.txt',),conda_packages=('eigen',),special='logistics',linux_only=True)
        if pid!='trajectory-matching':
            return Recipe('logistics-matching',requirements=(f'{c}/problems/{pid}/chatgpt/algorithm/matching/requirements.txt',))
        return Recipe('logistics-trajectory',requirements=(f'{c}/problems/trajectory-matching/chatgpt/algorithm/requirements.txt',),special='logistics',linux_only=True)
    raise ValueError(f'No batch environment for {cid}/{pid}/{model}')

INTERFEROMETRIC=Path('challenges/08-interferometric-mission/problems/tiny/chatgpt/algorithm/repro')
LOGISTICS=Path('challenges/12-luna-tomato-logistics/problems/trajectory-matching/chatgpt/algorithm')

KTTSP_INSTALLER=Path('challenges/10-keplerian-tomato-traveling-salesperson/problems/small/official/setup_pk.py')
