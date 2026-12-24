"""Render sound effects -> game/audio/sfx/<key>_<n>.ogg, python sfx_build.py [group|key ...]; `python sfx_build.py json` then writes sfx.json + docs/SOUNDS.md"""
import sys, os, json, time, importlib, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx_dsp as D, sfx_kit as Q
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUTD = ROOT + '/game/audio/sfx'; META = D.OUT + '/meta'
GROUPS = ['sfx_combat', 'sfx_boss', 'sfx_world', 'voice_fx']
def allkeys(groups=GROUPS):
    r = {}
    for g in groups:
        if os.path.exists(f'{ROOT}/pipeline/{g}.py'): r.update({k: dict(v, group=g) for k, v in importlib.import_module(g).K.items()})
    return r
def build(k, e):
    t = time.time(); X = e['fn'](); fl = max(e['file_l'], min(e['mix'], -11)); lv = [Q.level(x, fl, -1.5, e['loop'], e['red']) for x in X]
    if len(lv) > 1:                      # variants of one key must sit at the same loudness
        m = [D.st_max(x) for x in lv]; tgt = min(np.median(m), min(m) + 1.5); lv = [x * D.db(min(0, tgt - a)) for x, a in zip(lv, m)]
    os.makedirs(OUTD, exist_ok=True); os.makedirs(META, exist_ok=True); files = []
    for i, x in enumerate(lv):
        f = f'{k}_{i + 1}.ogg' if len(lv) > 1 else f'{k}.ogg'; assert len(f) <= 28 and f == f.lower(), f; D.save_ogg(f'{OUTD}/{f}', x, 6 if x.ndim == 2 or e['loop'] else 5); files.append(f)
    M = float(np.median([D.st_max(x) for x in lv])); json.dump(dict(files=files, db=round(float(np.clip(e['mix'] - M, -30, 8)), 1), pitch_var=e['pitch_var'], is3d=e['is3d'], max_dist=e['max_dist'], loop=e['loop'],
        len=[round(len(x) / D.SR, 2) for x in lv], lufs=round(M, 1), mix=e['mix'], note=e['note'], group=e['group']), open(f'{META}/{k}.json', 'w', encoding='utf8'), ensure_ascii=False)
    print(f'{k:18s} n={len(lv)} len={[round(len(x) / D.SR, 2) for x in lv]} M={M:.1f} pk={max(20 * np.log10(np.abs(x).max()) for x in lv):.1f} db={e["mix"] - M:+.1f}  {time.time() - t:.1f}s', flush=True)
EVENTS = '''| Moment | Key |
|---|---|
| bones: `strings_cut`, `bones_clatter`, `bones_rattle`, `assemble`, `head_snap`, `shield_rap` | `skeleton_die`, `skeleton_rattle`, `skeleton_rattle`, `skeleton_rise`, `skeleton_rattle`, `block_wood` (-6 dB) |
| bones attack / hurt | `skeleton_attack` / `skeleton_rattle` |
| cantor: `gather`, `bolt`, `rain_call`, `rain_fall` | `necro_cast` (its release sits 0.8 s after the start), `necro_loop` on the bolt then `necro_impact`, `necro_voice`, `necro_impact` |
| cantor: `ash_out` / `ash_in`, `ash_dissolve`, `staff_fall`, `body_fall`, hurt | `necro_vanish`, `necro_death`, `break_wood` (-8 dB), `cloth`, `necro_hurt` |
| vigil: `ground_slam`, `blade_scrape`, `butt_strike`, `kneel`, `last_breath`, `fist_chest` | `halberd_impact`, `sword_drag` (-8 dB, pitch 1.3), `halberd_impact` (-6 dB), `foley`, `player_death` (pitch .8), `block_metal` (-8 dB) |
| vigil attack / hurt / alert | `vigil_attack` / `vigil_hurt` / `vigil_alert` |
| player / shared: `body_fall`, `knees`, `kick`, `tear_out`, `twist`, `chiburi`, `rip`, `ignite` | `death_fall`, `foley`, `hit_armour` (-6 dB), `riposte` (-6 dB), `hit_flesh` (-8 dB), `whoosh_katana` (-6 dB), `slam_player` (-4 dB), `blade_ignite` (-6 dB) |
| critical hit, backstab, visceral | `riposte` at the wound + `critical` (2D) on the same frame |
| player dies | `player_death` at the body, `death_fall` at impact, `death_sting` (2D) when YOU DIED fades in |
| boss swing effort / hurt / stance break | `boss_effort` (skip it on about half the swings), `boss_hurt`, `boss_stagger` |
| boss phase 2 | `boss_burst` + `blade_ignite`, then loop `boss_fire_loop` on Requiem; `boss_roar2` replaces `boss_roar` |
| boss blinks (`boss_dash`), dives (`boss_dive`, impact 1.25 s later at pitch 1) and lands | `boss_slam` |
| spectral blades | `sword_summon`, loop `sword_hum` while hovering, `sword_launch`, `sword_impact` |
| Oathflame | `oath_ignite` once, loop `oath_loop`, `oath_rest`, `level_up` |
| fog gate | loop `fog_loop`, `fog_traverse` |
| shortcut gate | `lever`, then `gate_open` (slams home 4.4 s in); `gate_close` slams at 1.35 s; `door_heavy` closes at 3.5 s |
| title | `title_start` on PRESS ANY BUTTON |
| own ash recovered | `ash_retrieve` |
| world, random every 25-90 s, 15-60 m away | `bell_far`, `crow`, `wood_creak`, `chain_sway`, `wind_gust`, `pebbles` |'''
ORDER = dict(sfx_combat='Player, foley, blades, impacts', sfx_boss='Valzein', sfx_world='Interface, world, small enemies, ambience one-shots', voice_fx='Non-verbal voices')
# ---- balance found by recording real play (pipeline/qa_sound.py): dB added to the wanted mix level of a key, first match wins
LIFT = [('step_ mail', 3.5), ('foley cloth roll land sheathe whoosh_light whoosh_katana whoosh_heavy whoosh_halberd iai charge_ready', 3.0), ('boss_step wing_flap', 1.0), ('tell_leap tell_wings', 3.0), ('tell_nova tell_flurry boss_dive', 2.0),
        ('bell_far crow wood_creak chain_sway wind_gust pebbles', 3.5), ('player_attack player_roll boss_effort boss_growl', 1.5), ('ash_gain flask_drink menu_ necro_cast necro_loop oath_loop fog_loop', 2.0)]
DUCK = dict(parry=(-5, .6), guard_break=(-4, .6), critical=(-6, .9), boss_stagger=(-6, 1.0), boss_nova=(-6, 1.3), boss_burst=(-9, 1.6), boss_death=(-5, 1.2), player_death=(-6, 1.2), blade_ignite=(-3, .8))      # the music steps back (dB, s)
FROM = dict(whoosh_light=.045, whoosh_heavy=.04, whoosh_halberd=.02, boss_whoosh=.05, fire_whoosh=.09)      # start inside the file, so that the air is loudest in the middle of the hit window
MOUTHS = 'boss_effort boss_growl boss_hurt boss_roar boss_roar2 boss_death player_roll player_attack player_hurt player_death vigil_attack vigil_alert vigil_hurt necro_voice necro_hurt necro_death'.split()
def lift(k):
    for w, v in LIFT:
        if any(k == q or (q.endswith('_') and k.startswith(q)) for q in w.split()): return v
    return 0.0
def own_room(e):
    """True when the recipe has printed a nave, hall or yard into the file: the game adds no second one."""
    import inspect; t = inspect.getsource(e['fn']); return any(q in t for q in ('nave(', 'wet(', 'far('))
def voiced(files):
    """Seconds until a cry has fallen 20 dB below its loudest moment."""
    r = 0
    for f in files:
        x, sr = Q.D.sf.read(f'{OUTD}/{f}', always_2d=True); w = int(.03 * sr); e = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(w) / w, 'same')); r = max(r, np.nonzero(e > e.max() * .1)[0][-1] / sr)
    return round(float(r), 2)
def ref_dist(k, a):
    """Distance (m) from the camera at which the wanted loudness must be true."""
    if not a['is3d']: return 0
    if a['mix'] <= -31 and a['max_dist'] >= 26 and a['group'] == 'sfx_world' and not a['loop']: return .3 * a['max_dist']      # ambience one-shots
    return 8 if a['group'] == 'sfx_boss' or k.startswith('boss') else 5
def engine_gain(a, d):
    """dB that core/sfx.gd + AudioStreamPlayer3D add at distance d (inverse distance, linear roll-off to max_dist)."""
    if not d: return 3.0 if a.get('mono2d') else 0.0      # a mono file played in 2D feeds both channels
    m = a['max_dist']; u = max(3.0 if a['loop'] else 4.0, m * .14); return 20 * np.log10(u / d) + 20 * np.log10(1 - d / m)
def finalise():
    """sfx.json (read by core/sfx.gd) and docs/SOUNDS.md from the per-key measurements."""
    A = allkeys(); J = {k: json.load(open(f'{META}/{k}.json', encoding='utf8')) for k in A}; keep = {f for j in J.values() for f in j['files']}
    for f in os.listdir(OUTD):
        if f.endswith('.ogg') and f not in keep: os.remove(f'{OUTD}/{f}'); print('stale removed', f)
    for k, j in J.items():
        for q in ('mix', 'max_dist', 'pitch_var', 'is3d', 'note'): j[q] = A[k][q]
        j['mix'] += lift(k)
        j['ref'] = ref_dist(k, A[k]); A[k]['mono2d'] = not A[k]['is3d'] and Q.D.sf.info(f"{OUTD}/{j['files'][0]}").channels == 1; j['db'] = round(float(np.clip(j['mix'] - j['lufs'] - engine_gain(A[k], j['ref']), -30, 9)), 1)
    T = {k: {q: j[q] for q in ('files', 'db', 'pitch_var', 'is3d', 'max_dist', 'loop', 'len')} for k, j in J.items()}
    for k, t in T.items():
        if t['is3d'] and own_room(A[k]): t['bus'] = 'Hall'
        if k in DUCK: t['duck'] = list(DUCK[k])
        if k in FROM: t['from'] = FROM[k]
        if k in MOUTHS: t['voc'] = voiced(t['files'])
    open(OUTD + '/sfx.json', 'w', encoding='utf8', newline='\n').write('{\n' + ',\n'.join(f'  {json.dumps(k)}: {json.dumps(v)}' for k, v in T.items()) + '\n}\n')
    o = ['# Sounds', '', f'{len(J)} keys, {len(keep)} Ogg Vorbis files at 48 kHz in `game/audio/sfx/`. Table: `game/audio/sfx/sfx.json`, read by `core/sfx.gd`.', '',
         '- `Sfx.play(key)` for 2D, `Sfx.play_at(key, pos)` for 3D, `Sfx.loop_on(key, node)` for loops. Variants rotate at random without repeats.',
         '- **dB** is already applied by `Sfx` from the json: call with 0 and add only what the moment needs. It places the sound at **Mix**, the loudest 400 ms in LUFS heard at **Ref m** from the camera (5 m player and enemies, 8 m boss); dialogue sits at -18.',
         '- All 3D sounds are mono. 2D sounds are stereo or mono. Boss, bell and magic sounds carry their own nave reverb, so they go to the bus `Hall` (`bus` in the json); every dry 3D sound goes to `World`, which carries the reverb of the place (`ROOMS` in `core/sfx.gd`), 2D sounds go to `UI`. All three run into `SFX`.',
         '- `duck` = the music steps back by so many dB for so many seconds; `from` = start inside the file (whooshes peak inside the hit window); `voc` = voiced seconds of a cry: a mouth utters one thing at a time.',
         '- Loops have no gap at the seam: `loop_on` switches looping on. `len` in the json is the length of each file in seconds.',
         '- Rebuild: `python pipeline/sfx_build.py [group or key ...]`, then `python pipeline/sfx_build.py json`. The voice group needs the dry takes from `python pipeline/voice_fx.py synth` (VOICEVOX engine on port 50021).', '']
    for g, t in ORDER.items():
        o += [f'## {t}', '', '| Key | Files | Length s | dB | Mix | 2D/3D | Ref m | Max m | Loop | Notes |', '|---|---|---|---|---|---|---|---|---|---|']
        for k, j in J.items():
            if A[k]['group'] != g: continue
            f = f"`{j['files'][0]}`" if len(j['files']) == 1 else f"`{k}_1..{len(j['files'])}.ogg`"; a, b = min(j['len']), max(j['len'])
            o.append(f"| `{k}` | {f} | {a:.2f}" + (f"-{b:.2f}" if b > a else '') + f" | {j['db']:+.1f} | {j['mix']} | {'3D' if j['is3d'] else '2D'} | {round(j['ref']) or '-'} | {j['max_dist'] or '-'} | {'yes' if j['loop'] else ''} | {j['note']} |")
        o.append('')
    o += ['## Suggested keys for animation events and moments', '', EVENTS, '']
    open(ROOT + '/docs/SOUNDS.md', 'w', encoding='utf8', newline='\n').write('\n'.join(o)); print(len(J), 'keys', len(keep), 'files -> sfx.json, SOUNDS.md')
if __name__ == '__main__':
    if sys.argv[1:] == ['json']: finalise(); sys.exit()
    a = sys.argv[1:]; A = allkeys([g for g in GROUPS if g in a] or GROUPS); w = [k for k in a if k not in GROUPS]
    for k, e in A.items():
        if w and k not in w: continue
        try: build(k, e)
        except Exception as x:
            import traceback; print('FAIL', k, traceback.format_exc(limit=-3), flush=True)
