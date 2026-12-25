"""Takes the cheapest grip of each hand from the log of grip.py and writes it into GRIP of pose.py. The line before is kept in scripts/blend/log/grip_before.txt.
python scripts/build/apply_grip.py scripts/blend/log/grip.txt [limit]        a grip dearer than the limit, or one with a pad off the wall by more than .0015, is refused"""
import sys, re, ast
log = open(sys.argv[1], encoding='utf8', errors='replace').read(); limit = float(sys.argv[2]) if len(sys.argv) > 2 else 6.; best = {}
for S, g, cost, gaps in re.findall(r"^GRIP (\w) (\{.*?\}) cost ([\d.]+) gaps (\{.*?\})", log, re.M):
    g, gaps, cost = ast.literal_eval(g), ast.literal_eval(gaps), float(cost)
    if S not in best or cost < best[S][0]: best[S] = cost, g, gaps
p = 'scripts/build/pose.py'; s = open(p, encoding='utf8').read(); line = re.search(r"^GRIP = .*$", s, re.M).group(0); old = eval(line[7:], {'dict': dict}); bad = []
for S in 'LR':
    if S not in best: bad.append(f'{S}: no result'); continue
    cost, g, gaps = best[S]; off = max(v for k, v in gaps.items() if k in ('palm', 'f1', 'f2', 'f4')); print('BEST', S, 'cost', cost, 'gaps', gaps, 'az', g['az'])
    if cost > limit or off > .0015: bad.append(f'{S}: cost {cost}, widest gap {off}'); continue
    old[S] = {k: round(v, 4) for k, v in g.items() if k in old[S]}
if bad: print('REFUSED', bad); sys.exit(1)
open('scripts/blend/log/grip_before.txt', 'w', encoding='utf8').write(line + '\n'); new = 'GRIP = dict(' + ', '.join(f"{S}=dict({', '.join(f'{k}={v:g}' for k, v in old[S].items())})" for S in 'LR') + ')'
open(p, 'w', encoding='utf8', newline='\n').write(s.replace(line, new)); print('APPLIED', new)
