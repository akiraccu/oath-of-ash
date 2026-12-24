"""Builds game/ui/credits.json from every docs/CREDITS_*.md table. Re-run whenever a credit file changes:  python pipeline/ui_credits.py"""
import glob, json, os, re, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); HEAD = [("rig", "Characters"), ("anim", "Animation"), ("weapon", "Arms"), ("env", "World"), ("world", "World"), ("vfx", "Fire and Ash"), ("music", "Music and Ambience"), ("sfx", "Sound"), ("voice", "Voices"), ("ui", "Lettering")]
OK = re.compile(r"CC0|OFL|MIT|public domain|Apache|BSD|CC[- ]BY", re.I); sec = {}; bad = []; usc = False
clean = lambda s: re.sub(r"\s+", " ", re.sub(r"\(`[^`]*`\)|`|\*\*", "", s)).strip()
def lic(s):
    m = re.search(r"CC0|OFL|MIT|CC[- ]BY(?:[- ][A-Z]+)*|Apache|BSD|public domain", s, re.I); return m.group(0) if m else ""
for f in sorted(glob.glob(os.path.join(R, "docs", "CREDITS_*.md"))):
    key = os.path.basename(f)[8:-3].lower(); h = next((v for k, v in HEAD if key.startswith(k)), key.replace("_", " ").replace("-", " ").title()); cols = None
    for ln in open(f, encoding="utf8"):
        if not ln.startswith("|"): cols = None; continue
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if cols is None: cols = [x.lower() for x in c]; continue
        if set(ln.strip()) <= set("|-: "): continue
        if key == "vfx": continue # all made for this game: one line below says so
        if "VOICEVOX:" in c[0]: sec.setdefault("Voices", {}).setdefault("", []).append((c[1].split(";")[0].strip()[:1].upper() + c[1].split(";")[0].strip()[1:], clean(c[0]), "")); continue # the credit line exactly as asked for
        if "archive.org/details" in c[0]: usc = True; continue # one line for the whole collection, CC0 1.0 (docs/CREDITS_voice-sfx.md)
        d = dict(zip(cols, c)); name = clean(d.get("asset") or d.get("source") or c[0]); who = clean(d.get("author") or d.get("publisher") or "")
        L = d.get("licence") or d.get("license") or ""; url = d.get("url", "")
        if not OK.search(L) or "not verified" in L.lower(): bad.append("%s: %s (%s)" % (os.path.basename(f), name, who))
        site = "Poly Haven" if "polyhaven.com" in url else ("Mint" if "mint.gg" in url else "")
        sec.setdefault(h, {}).setdefault(site, []).append((name, re.sub(r"\s*\(.*", "", who) if site else who, "" if "not verified" in L.lower() else lic(L)))
out = [{"h": "Oath of Ash", "l": ["灰の誓い"]}]
def fold(s, w=74): # wrap a long line at spaces
    o = [""]
    for x in s.split(" "):
        if o[-1] and len(o[-1]) + len(x) > w: o.append(x)
        else: o[-1] = (o[-1] + " " + x).strip()
    return o
def pack(xs, w=74): # names run together in centred lines
    o, cur = [], ""
    for x in xs:
        t = x if not cur else cur + ",  " + x
        if len(t) > w and cur: o.append(cur + ","); cur = x
        else: cur = t
    return o + ([cur] if cur else [])
for h in dict.fromkeys([v for _, v in HEAD] + list(sec)):
    if h not in sec: continue
    l = []; seen = set()
    for n, w, q in sec[h].get("", []):
        n = re.sub(r"\s*\([^)]*\)", "", n).replace('"', "").replace("_", " "); w = re.sub(r"\s*\([^)]*\)", "", w); w += "  (%s)" % q if q else ""
        if len(n) > 74: n = n.split(":")[0]
        if n in seen: continue
        seen.add(n)
        if len(n) <= 52 and len(w) <= 52: l.append([n, w]) # two columns
        else: l += [n] + fold(w)
    for site, url in (("Poly Haven", "polyhaven.com"), ("Mint", "mint.gg")):
        e = sec[h].get(site, [])
        if not e: continue
        if l: l.append("")
        l.append("%s, %s  (CC0)" % (site, url)); names = [n.replace("-", " ").replace("_", " ") for n, _, _ in e]; l += pack([n[0].upper() + n[1:] for n in dict.fromkeys(names)])
        if site == "Poly Haven": l.append("made by"); l += pack(sorted({a.strip() for _, w, _ in e for a in w.split(",") if a.strip()}))
    out.append({"h": h, "l": l})
if usc: out.append({"h": "Sound", "l": ["Recordings from the sound effects collections of the", "USC School of Cinematic Arts,", "Sunset Editorial and Red libraries, Internet Archive  (CC0)", "", "Bells, blades, impacts and echoes synthesised for this game"]})
out.append({"h": "Fire and Ash", "l": ["Every flame, ember, spark and shader was made for this game"]})
out.append({"h": "Notices", "l": ["Built with Godot Engine, godotengine.org", "Copyright (c) 2014-present Godot Engine contributors", "Copyright (c) 2007-2014 Juan Linietsky, Ariel Manzur", "Distributed under the MIT licence", "", "Portions of this software are copyright The FreeType Project,", "www.freetype.org. All rights reserved."] + (["", "FluidR3 by Frank Wen, copyright (c) 2000-02", "Mono conversion by Michael Cowgill, copyright (c) 2014-17", "MuseScore_General by S. Christian Collins, copyright (c) 2018-19", "Used under the MIT licence"] if "Music and Ambience" in sec else [])})
out.append({"h": "", "l": ["Thank you for playing."]})
json.dump(out, open(os.path.join(R, "game", "ui", "credits.json"), "w", encoding="utf8", newline="\n"), ensure_ascii=False, indent=1)
print("credits:", len(out), "sections,", sum(len(s["l"]) for s in out), "lines; longest", max((len(x), x) for s in out for x in s["l"] if isinstance(x, str)))
for b in bad: print("LICENCE NOT CONFIRMED ->", b)
