"""Cuts the trailer from the filmed frames to the menu music. Dissolves and fades are computed in 10 bit (no green tint in the dark), the file is plain 8 bit 4:2:0 that every editor opens.
    TITLE_WAV=<title.wav> python trailer_cut.py <frames dir>[,<newer dir>...] <out.mp4> [--h=1080|2160] [--crf=] [--preset=] [--jobs=3] [--threads=4]
Every line of CUT: shot, first frame, second in title.wav where it starts, dissolve into it (frames). Bars and beats come from the tempo map of the score.
The film is rendered in a few parts at the same time (split only at hard cuts), joined without a second encoding, then the music is laid under it."""
import sys, os, subprocess
A = dict(a[2:].split('=') for a in sys.argv[1:] if a.startswith('--')); pos = [a for a in sys.argv[1:] if not a.startswith('--')]
DIRS = pos[0].split(','); OUT = pos[1]; H = int(A.get('h', 1080)); W = H * 16 // 9; FPS = 60
MUSIC = os.environ['TITLE_WAV']; S0 = 71.9; END = 104.2
# name@0 = take it from the first folder given (an older take); without it, from the newest folder that has the frame
CUT = [('hill', 20, S0, 0), ('descent', 30, 75.395, 0), ('bridge', 18, 78.28, 0), ('ward', 14, 81.154, 0), ('rampart', 112, 82.66, 0), ('oath', 0, 84.162, 0), ('steps', 14, 85.71, 0),
       ('meet', 690, 87.259, 0), ('meet', 1281, 88.54, 0), ('sweep', 28, 90.36, 0), ('leap', 27, 91.40, 0), ('burn', 720, 93.45, 0), ('dash', 80, 95.62, 0), ('spin@0', 62, 96.695, 0), ('air', 64, 97.77, 0), ('card', 1, 99.926, 18)]
# small light corrections: shot -> (contrast around middle grey, shift of all levels, colour), in 10 bit so that the night sky does not band
GRADE = {'ward': (1.16, -0.035, 1.10)}
at = [round((c[2] - S0) * FPS) for c in CUT] + [round((END - S0) * FPS)]; T = at[-1] / FPS
def grade(n):
    if n not in GRADE: return ''
    c, b, s = GRADE[n]; return f"format=yuv420p10le,lutyuv=y='clip((val-502)*{c}+502+{b}*876,64,940)':u='(val-512)*{s}+512':v='(val-512)*{s}+512',"
def where(n, f):
    n, _, k = n.partition('@')
    for d in [DIRS[int(k)]] if k else DIRS[::-1]:
        if os.path.exists(f'{d}/{n}/{f:05d}.jpg'): return f'{d}/{n}/%05d.jpg'
    raise SystemExit(f'missing {n} {f}')
def part(a, b, out):  # shots a..b-1
    cmd = ['ffmpeg', '-v', 'error', '-y']; flt = []
    for i in range(a, b):
        n, f, s, x = CUT[i]; L = at[i + 1] - at[i] + (CUT[i + 1][3] if i + 1 < b else 0); p = where(n, f)
        for k in range(f, f + L):
            if not os.path.exists(p % k): raise SystemExit(f'{n}: frame {k} is missing (needs {f}..{f + L - 1})')
        if H <= 1080: cmd += ['-lowres', '1']
        cmd += ['-framerate', str(FPS), '-start_number', str(f), '-t', f'{L / FPS:.5f}', '-i', p]
        flt.append(f'[{i - a}:v]trim=end_frame={L},setpts=PTS-STARTPTS,scale={W}:{H}:in_range=full:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,{grade(n)}format=yuv420p10le,settb=1/{FPS},setsar=1[v{i}]')
    cur = f'v{a}'
    for i in range(a + 1, b):
        x = CUT[i][3]
        if x: flt.append(f'[{cur}][v{i}]xfade=transition=fade:duration={x / FPS:.5f}:offset={(at[i] - at[a]) / FPS:.5f}[c{i}]')
        else: flt.append(f'[{cur}][v{i}]concat=n=2:v=1:a=0,settb=1/{FPS}[c{i}]')
        cur = f'c{i}'
    end = []
    if a == 0: end.append('fade=t=in:st=0:d=0.7')
    if b == len(CUT): end.append(f'fade=t=out:st={T - at[a] / FPS - 0.8:.3f}:d=0.75')
    flt.append(f'[{cur}]{",".join(end + ["format=yuv420p", "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"])}[v]')
    return cmd + ['-filter_complex_threads', '2', '-filter_complex', ';'.join(flt), '-map', '[v]', '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-profile:v', 'high', '-preset', A.get('preset', 'veryfast'), '-crf', A.get('crf', '20'), '-threads', A.get('threads', '4'),
        '-g', '60', '-video_track_timescale', '15360', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-frames:v', str(at[b] - at[a]), out]
n = max(1, int(A.get('jobs', 3))); cuts = [0]
for j in range(1, n):  # nearest hard cut to an even split
    cuts.append(min((i for i in range(cuts[-1] + 1, len(CUT)) if not CUT[i][3]), key=lambda i: abs(at[i] - at[-1] * j / n)))
cuts.append(len(CUT)); names = [f'{OUT}.part{j}.mp4' for j in range(n)]
print('cuts at', [round(a / FPS, 2) for a in at], '| parts start with', [CUT[c][0] for c in cuts[:-1]], flush=True)
cmds = [part(cuts[j], cuts[j + 1], names[j]) for j in range(n)]; run = [subprocess.Popen(c) for c in cmds]
if any([p.wait() for p in run]): raise SystemExit('a part failed')
with open(OUT + '.txt', 'w') as f: f.writelines(f"file '{os.path.basename(x)}'\n" for x in names)
r = subprocess.call(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', OUT + '.txt', '-ss', str(S0), '-t', f'{T:.4f}', '-i', MUSIC, '-filter_complex', f'[1:a]afade=t=in:st=0:d=0.6,afade=t=out:st={T - 1.9:.3f}:d=1.88,volume={A.get("gain", "0")}dB,apad,atrim=end={T:.4f}[a]',
    '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', OUT])
for x in names + [OUT + '.txt']: os.remove(x)
sys.exit(r)
