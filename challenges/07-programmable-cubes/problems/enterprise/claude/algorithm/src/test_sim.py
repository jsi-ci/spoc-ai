import sys, subprocess, numpy as np, time
sys.path.insert(0, '/home/claude/spoc3/src')
from official_eval import official_fitness, get_udp
rng = np.random.default_rng(int(sys.argv[2]))
prob = sys.argv[1]; n = int(sys.argv[3])
N = get_udp(prob).setup['num_cubes']
x = []
for i in range(n):
    x += [int(rng.integers(N)), int(rng.integers(6))]
x.append(-1)
open('/tmp/chrom.txt','w').write(' '.join(map(str,x)))
t=time.time(); f, pos = official_fitness(prob, x); t1=time.time()-t
out = subprocess.run(['/home/claude/spoc3/src/sim', f'/home/claude/spoc3/data/{prob}.txt', '/tmp/chrom.txt'], capture_output=True, text=True).stdout.split('\n')
n_, applied, corr = map(int, out[0].split())
cpos = np.array([list(map(int, l.split())) for l in out[1:] if l.strip()])
print(prob, 'seed', sys.argv[2], 'cmds', n, 'applied', applied, 'match', np.array_equal(cpos, pos), 'official f', f, 'time', round(t1,2))
