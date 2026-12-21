import csv
H = 'sim/results/dev/act/h6'

def tot(d):
    sent = dl = 0
    for r in csv.DictReader(open(f'{d}/isr.csv')):
        if 10 <= int(r['sec']) < 25:
            sent += int(r['sent']); dl += int(r['recvDl'])
    return sent, dl

for p in (40, 60, 80):
    for s in (1, 2, 3):
        a = f'{H}/w_a6s_q0.5_p{p}_s{s}'
        b = f'{H}/w_a6L_0.5_p{p}_s{s}'
        same = open(a + '/isr.csv').read() == open(b + '/isr.csv').read()
        print(f'pico {p} semente {s}:', 'igual' if same else f'difere  A6s (enviados, no prazo)={tot(a)}  A6L={tot(b)}')
