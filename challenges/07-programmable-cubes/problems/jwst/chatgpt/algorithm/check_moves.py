"""Check individual transition return values using ESA's official simulator."""
import os, sys, json, importlib
from pathlib import Path
import numpy as np

def main():
    root=Path(__file__).resolve().parent
    os.chdir(root/'official')
    sys.path.insert(0,str(root/'official'))
    for name in ['ISS','JWST','Enterprise']:
        module=importlib.import_module(name.lower())
        udp=module.udp
        pos=np.load(udp.setup['path']+'/Initial_Config.npy')
        state=module.ProgrammableCubes(pos)
        vector=json.loads((root/'results'/f'{name}.json').read_text())
        end=vector.index(-1)
        for t in range(0,end,2):
            ok=state.apply_single_update_step(vector[t],vector[t+1])
            if ok!=1:raise ValueError((name,t//2,vector[t:t+2]))
        print(name,end//2,'legal commands',flush=True)
if __name__=='__main__':main()
