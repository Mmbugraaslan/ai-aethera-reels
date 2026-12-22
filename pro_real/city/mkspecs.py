"""specs for c04-c08 (durations = scene cuts of reels.js)"""
import json, sys
sys.path.insert(0, "scenes")
D = dict(c04=[4.4, 3.8, 6.82, 5.39], c05=[4.08, 4.34, 4.08, 5.27], c06=[4.0, 4.86, 5.88, 5.28], c07=[4.08, 3.74, 7.24, 5.35], c08=[4.64, 4.24, 5.64, 5.26])
def mv(b, a=0.0, z=1.0, zoom=1.05):
    return dict(truck=[b[0] * a, b[0] * z], pedestal=[b[1] * a, b[1] * z], dolly=[b[2] * a, b[2] * z], zoom=[zoom, zoom])
def film(key, scene, plan, fx, grade, **kw):
    import re
    src = open(f"scenes/{scene}.py").read()
    b = {m[0]: tuple(float(x) for x in m[1].split(",")) for m in re.findall(r'"(\w+)": dict\(.*?b=\(([^)]*)\)\)', src)}
    shots = []
    T = 0
    for (sh, a, z, *opt), d in zip(plan, D[key[:3]]):
        m_ = mv(b[sh], a, z)
        if opt:
            m_['zoom'] = [1.04, 1.13]
        f = json.loads(json.dumps({**fx.get("*", {}), **fx.get(sh, {})}))
        shots.append(dict(tag="a", shot=sh, dur=round(d, 3), move=m_, fx=f, **(dict(single=True) if opt else {})))
    json.dump(dict(renders=f"../renders/{scene}", fps=30, size=[1080, 1920], xfade=.4, grain=.024, vignette=.8, grade=grade, shots=shots, **kw), open(f"../specs/{key}.json", "w"), indent=1)

def smoke(scene, x0, x1, y0, y1, n, size, v, a, col, life=7.0):
    import os, random
    f = f"../renders/{scene}/a.json"
    if not os.path.exists(f):
        return []
    c = [q for q in json.load(open(f)).get("chimneys", []) if x0 < q[0] < x1 and y0 < q[1] < y1]
    random.Random(4).shuffle(c)
    return [dict(p=q, n=12, size=size, v=v, life=life, a=a, spread=[.06, .06, .05], color=col) for q in c[:n]]
snow = dict(count=5200, depth=[1.5, 48], wind=.9, fall=1.35, a=1, alpha=.95, size=.0095, focus=9, aperture=20)
film("c04_sarajevo", "sarajevo", [("wide", 0, .6), ("quay", 0, .11, 1), ("front", 0, 1), ("wide", .45, 1)],
 {"*": dict(snow=snow, bloom=.5, haze=dict(vis=430, amount=.85, color=[.33, .39, .52], patch=.5, vx=9)),
  "wide": dict(puffs=smoke("sarajevo", -75, 70, 75, 250, 14, [.4, 5.0], [1.3, .2, 1.0], .3, [.44, .48, .56]), water=dict(flow=[1, .02], gain=5, speed=1.4, spark=.12, spark_col=[1, .8, .5], streaks=.12), hfog=dict(d=.0007, h=90, z0=0, color=[.34, .40, .53], patch=.6, vx=3)),
  "quay": dict(hfog=dict(d=.0022, h=60, z0=0, color=[.36, .41, .52], patch=.6, vx=3))},
 dict(contrast=1.08, sat=1.06, gain=[1.0, 1.0, 1.04]))
def fallp(top, puffs):
    return dict(fall=dict(top=top, amount=.62, contrast=3.6), puffs=puffs, advect=[dict(cls='fall', v=[0, -1.2, -9], period=.42, cap=70), dict(cls='water', v=[.6, -1.1, 0], period=1.1, cap=26)])
spray = [dict(p=[x, -7.5 - abs(x) * .05, .6], n=16, size=[1.6, 7.0], v=[.5, -1.3, 1.5], life=4.2, a=.5, spread=[3.0, 1.0, .5], color=[.86, .9, .91]) for x in (-14, -8, -2, 4, 10, 15)]
far = [dict(p=[0, -12, 3], n=12, size=[5, 13], v=[1.2, -1.6, 1.4], life=8, a=.14, spread=[12, 3, 1], color=[.84, .88, .9])]
wat = dict(flow=[1, -.15], gain=3.2, speed=1.5, spark=.12, streaks=.15)
film("c05_jajce", "jajce", [("wide", 0, .7), ("close", 0, 1), ("air", 0, 1), ("wide", .5, 1)],
 {"*": dict(sky=dict(speed=9), wind=dict(dir=[1, .2], leaf=.05), bloom=.32, cloud_shadow=dict(amount=.14, vx=7, vy=2, scale=1.6), haze=dict(vis=1500, amount=.8, color=[.74, .80, .87]), water=wat),
  "wide": dict(**fallp(22.3, spray + far), birds=dict(count=8, flock=[-4, 26, 70], flock_r=[9, 3, 8], speed=5.5, span=.5, flap=1.5)),
  "close": dict(**fallp(22.3, spray), dust=dict(count=200, alpha=.22, color=[235, 242, 246], v=[1.1, -1.7, -.3], depth=[1.6, 16])),
  "air": dict(**fallp(22.3, spray))},
 dict(contrast=1.1, sat=1.1, gain=[1.03, 1.01, .97]))
fog = lambda **k: dict(dict(d=.011, h=16, z0=0, color=[.74, .765, .80], sun_color=[1.0, .88, .72], sun_pow=4, patch=.9, contrast=3.0, scale=420, vx=2.4, vy=.5), **k)
film("c06_visegrad", "visegrad", [("wide", 0, .6), ("air", 0, 1), ("deck", 0, 1), ("wide", .45, 1)],
 {"*": dict(sky=dict(speed=4), bloom=.4, wind=dict(dir=[1, .1], leaf=.025), haze=dict(vis=1500, amount=.7, color=[.74, .79, .86]), water=dict(flow=[.05, -1], gain=3.2, speed=.6, spark=.08)),
  "wide": dict(hfog=fog(), birds=dict(count=7, flock=[10, 24, 95], flock_r=[12, 3, 9], speed=5, span=.55, flap=1.2)), "air": dict(hfog=fog(d=.010, h=14, patch=1.0, contrast=3.8, color=[.78, .80, .84])), "deck": dict(hfog=fog(d=.012, h=22, patch=.8), dust=dict(count=70, alpha=.3))},
 dict(contrast=1.1, sat=1.08, gain=[1.03, 1.0, .97]))
rain = dict(count=5600, depth=[1.6, 60], wind=[1.6, .3], fall=9.5, shutter=.022, alpha=.23, ripples=560, ripple_far=60, ripple_gain=.8)
film("c07_banjaluka", "banjaluka", [("wide", 0, .65), ("court", 0, 1), ("walk", 0, .14, 1), ("wide", .45, 1)],
 {"*": dict(rain=rain, bloom=.5, sky=dict(speed=10), wind=dict(dir=[1, .3], leaf=.07, max_px=11), haze=dict(vis=420, amount=.85, color=[.42, .47, .54], patch=.7, vx=9)),
  "wide": dict(water=dict(flow=[1, .02], gain=5.5, speed=1.2, spark=.1, spark_col=[1, .8, .5], streaks=.16), hfog=dict(d=.0022, h=30, z0=0, color=[.42, .47, .54], patch=.8, vx=3)),
  "court": {}, "walk": {}},
 dict(contrast=1.1, sat=1.08, gain=[1.02, 1.0, 1.0]))
lv = lambda n=70, **k: dict(dict(count=n, dir=[1, .25], speed=7.5, size=.55, depth=[2.2, 34]), **k)
film("c08_travnik", "travnik", [("wide", 0, .6), ("castle", 0, 1), ("stream", 0, 1), ("wide", .45, 1)],
 {"*": dict(sky=dict(speed=20), wind=dict(dir=[1, .25], leaf=.11, cloth=.1, max_px=12, speed=3.0), bloom=.35, cloud_shadow=dict(amount=.30, vx=26, vy=9, scale=.9, contrast=3.4, warm=.04), haze=dict(vis=1500, amount=.9, color=[.62, .68, .77])),
  "wide": dict(leaves=lv(26, depth=[4, 40], size=.4), shafts=dict(amount=.10, **{"from": 200}), birds=dict(count=12, flock=[-10, 22, 110], flock_r=[14, 5, 14], speed=8, span=.6, flap=1.3),
     puffs=smoke("travnik", -75, 75, -110, 0, 9, [.35, 3.4], [2.2, .5, .7], .42, [.74, .76, .80])),
  "castle": dict(leaves=lv(24, depth=[4, 40], size=.4), birds=dict(count=10, flock=[8, 12, 80], flock_r=[12, 5, 10], speed=8, span=.6, flap=1.3), shafts=dict(amount=.08, **{"from": 120})),
  "stream": dict(advect=[dict(cls="water", v=[0, -2.3, -.9], period=.62, cap=46)], water=dict(flow=[.02, -1], gain=3.5, speed=2.6, spark=.3, streaks=.22, near=8), leaves=lv(75), dust=dict(count=160, alpha=.45))},
 dict(contrast=1.1, sat=1.06, gain=[1.16, 1.14, 1.12]))
