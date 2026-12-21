"""Run SA jobs (v1 'sa' or v2 'sa2') on N workers; append to work/batch_results.csv"""
import sys, json, csv, os
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/claude/spoc3/code')
import driver2
jobs = json.loads(open(sys.argv[1]).read()); tag = sys.argv[2]
res_path = '/home/claude/spoc3/work/batch_results.csv'
def one(ij):
    i, j = ij
    t = f"{tag}_j{i}_"
    exe = j.get('exe', 'sa2')
    import time; t_start = time.time()
    if exe == 'sa':
        import driver; out, trace, err = driver.run_sa(j['name'], j['seed'], j['secs'], j['T0'], j['T1'], j['lam'], init=j.get('init', '-'), tag=t)
    else:
        out, trace, err = driver2.run_sa(j['name'], j['seed'], j['secs'], j['T0'], j['T1'], j['lam'], init=j.get('init', '-'), tag=t, probs=j.get('probs'), exe=exe, extra=j.get('extra', ()))
    best = int(err.split('best_min ')[1].split(' ')[0])
    row = [tag, i, exe, j['name'], j['seed'], j['secs'], j['T0'], j['T1'], j['lam'], j.get('probs', ''), j.get('init', '-'), best, out, '%.3f' % t_start, '%.3f' % time.time()]
    with open(res_path, 'a') as f: csv.writer(f).writerow(row)
    print(row, flush=True); return row
with ThreadPoolExecutor(int(os.environ.get('WORKERS', 2))) as ex:
    list(ex.map(one, list(enumerate(jobs))))
