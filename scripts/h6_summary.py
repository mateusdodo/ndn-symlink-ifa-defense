import csv, statistics as st
H = 'sim/results/dev/act/h6'

def m(tag, p, s):
    d = f'{H}/{tag}_p{p}_s{s}'
    sent = dl = 0
    for r in csv.DictReader(open(f'{d}/isr.csv')):
        if 10 <= int(r['sec']) < 25:
            sent += int(r['sent']); dl += int(r['recvDl'])
    return (dl / sent if sent else float('nan')), dl / 15.0

def row(ref, tag, p):
    d_isr, d_g = [], []
    for s in (1, 2, 3):
        ri, rg = m(ref, p, s)
        xi, xg = m(tag, p, s)
        d_isr.append((xi - ri) * 100)
        d_g.append((xg - rg) / rg * 100 if rg else float('nan'))
    return st.mean(d_isr), min(d_isr), max(d_isr), st.mean(d_g)

grupos = [
    ('usuario sozinho (rho=0), referencia A0', 's_a0',
     ['s_a6_q0', 's_a6_q0.5', 's_a6L_0.25', 's_a6L_0.5', 's_a6L_1.0']),
    ('usuario com atacante (rho=2), referencia A4', 'w_a4',
     ['w_a6_q0.5', 'w_a6s_q0.5', 'w_a6L_0.25', 'w_a6L_0.5', 'w_a6L_1.0']),
]
for label, ref, tags in grupos:
    print('\n== ' + label)
    print(f"{'config':12s}{'pico':>5s}{'CFP p.p.':>10s}{'[min, max]':>18s}{'CFP_G %':>10s}")
    for tag in tags:
        for p in (40, 60, 80):
            a, lo, hi, g = row(ref, tag, p)
            rng = f"[{lo:.1f}, {hi:.1f}]"
            print(f"{tag[2:]:12s}{p:5d}{a:10.1f}{rng:>18s}{g:10.1f}")
