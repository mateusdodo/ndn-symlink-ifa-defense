import csv, sys

def janela(d, f='isr.csv'):
    sent = dl = anyr = 0
    dsum = 0.0
    for r in csv.DictReader(open(f'{d}/{f}')):
        if 10 <= int(r['sec']) < 25:
            sent += int(r['sent']); dl += int(r['recvDl']); anyr += int(r['recvAny']); dsum += float(r['delaySum'])
    return (dl / sent if sent else float('nan')), dl / 15.0, (dsum / anyr if anyr else float('nan'))

for d in sys.argv[1:]:
    meta = dict(l.strip().split('=', 1) for l in open(f'{d}/meta.txt') if '=' in l)
    i, g, a = janela(d)
    s = f"{d.split('/')[-1]:8s} A: ISR={i:.3f} G={g:5.1f}/s atraso={a:.3f}s"
    try:
        ib, gb, ab = janela(d, 'isrB.csv')
        s += f" | B: ISR={ib:.3f} G={gb:5.1f}/s atraso={ab:.3f}s"
    except FileNotFoundError:
        pass
    s += f" | hint={meta.get('hintSent')} prod={meta.get('blackhole_prod')} Q={meta.get('blackhole_q')} det={meta.get('detFirst')}"
    print(s)
