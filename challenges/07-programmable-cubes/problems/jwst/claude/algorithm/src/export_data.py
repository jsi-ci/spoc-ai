"""Convert the official .npy data into the plain-text problem files read by the C code.
usage: python3 export_data.py <official_dir> <out_dir>"""
import sys, os, numpy as np
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
for p in ['ISS', 'JWST', 'Enterprise']:
    d = os.path.join(src, 'data', p)
    I = np.load(d + '/Initial_Config.npy'); IT = np.load(d + '/Initial_Cube_Types.npy')
    T = np.load(d + '/Target_Config.npy'); TT = np.load(d + '/Target_Cube_Types.npy')
    with open(os.path.join(out, f'{p}.txt'), 'w') as f:
        f.write(f'{len(I)}\n')
        for x, t in zip(I, IT): f.write(f'{x[0]} {x[1]} {x[2]} {t}\n')
        for x, t in zip(T, TT): f.write(f'{x[0]} {x[1]} {x[2]} {t}\n')
