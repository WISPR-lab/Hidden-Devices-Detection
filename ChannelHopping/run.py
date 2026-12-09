"""Recompute descriptive camera-packet yields for the live hopping pilot."""
from pathlib import Path
import csv,os,sys,tempfile,atexit
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
_plot_state=tempfile.TemporaryDirectory(prefix='.plot-',dir=HERE)
os.environ['MPLCONFIGDIR']=_plot_state.name
atexit.register(_plot_state.cleanup)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def packets(name):
    with (HERE/'data'/(name+'.csv')).open(newline='',encoding='utf-8') as f:
        rows=list(csv.DictReader(f))
    if not all(0<=int(r['elapsed_ns'])<462_000_000_000 for r in rows):
        raise ValueError('Packet outside the common playback window')
    return len(rows),sum(int(r['mac_bytes']) for r in rows)


def main():
    baseline,baseline_bytes=packets('fixed');rows=[]
    for dwell in (50,10):
        for group,channels,expected in [('13ch','1-13',{50:7.69,10:6.16}),('3ch','1/6/11',{50:30.58,10:17.07})]:
            count,byte_count=packets(f'{group}_{dwell}ms');rate=100*count/baseline
            rows.append(dict(dwell_ms=dwell,channels=channels,packets=count,fixed_packets=baseline,
                mac_bytes=byte_count,fixed_mac_bytes=baseline_bytes,yield_percent=rate,
                expected_percent=expected[dwell],matches_expected=round(rate,2)==expected[dwell]))
    with (HERE/'results.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    fig,ax=plt.subplots(figsize=(6.8,4.1),layout='constrained')
    for offset,dwell,color in [(-.18,50,'#245f9a'),(.18,10,'#df8f30')]:
        values=[r['yield_percent'] for r in rows if r['dwell_ms']==dwell]
        bars=ax.bar([offset,1+offset],values,width=.34,label=f'{dwell} ms',color=color)
        ax.bar_label(bars,labels=[f'{v:.2f}%' for v in values],padding=4)
    ax.set_xticks([0,1],['Channels 1-13','Channels 1/6/11']);ax.set_ylim(0,37)
    ax.set_ylabel('Camera packets / earlier fixed-channel capture (%)')
    ax.set_title('Detection-mode live pilot: one replay per setting')
    ax.legend(title='Dwell');ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    fig.savefig(HERE/'yield.png',dpi=180,metadata={'Software':None});plt.close(fig)
    print('Fixed-channel packets:',baseline)
    for r in rows:print(f"{r['dwell_ms']} ms, channels {r['channels']}: {r['packets']}/{baseline} = {r['yield_percent']:.2f}%")
    if not all(r['matches_expected'] for r in rows):raise SystemExit('MISMATCH: yields differ; no values were adjusted')


if __name__=='__main__':main()
