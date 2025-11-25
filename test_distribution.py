import random

print('Multiple runs of weighted distribution (100 samples):')
for run in range(3):
    operators = ['op1', 'op2', 'op3']
    weights = [30, 50, 20]
    dist = {op: 0 for op in operators}
    for _ in range(100):
        selected = random.choices(operators, weights=weights, k=1)[0]
        dist[selected] += 1
    print(f"Run {run+1}: op1={dist['op1']}%, op2={dist['op2']}%, op3={dist['op3']}%")
