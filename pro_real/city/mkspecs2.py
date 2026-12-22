"""specs for c09-c12 (durations = scene cuts of reels.js); run in scripts/ after the renders"""
import json
import sys

sys.path.insert(0, "scenes")
D = json.load(open("../durs.json"))  # = pro_real/city/durs_c09_c12.json if len(sys.argv) < 2 else json.loads(sys.argv[1])


def mv(b, a=0.0, z=1.0, zoom=1.05):
    return dict(truck=[b[0] * a, b[0] * z], pedestal=[b[1] * a, b[1] * z], dolly=[b[2] * a, b[2] * z], zoom=[zoom, zoom])


def film(key, scene, plan, fx, grade, **kw):
    import re
    src = open(f"scenes/{scene}.py").read()
    b = {m[0]: tuple(float(x) for x in m[1].split(",")) for m in re.findall(r'"(\w+)": dict\(.*?b=\(([^)]*)\)\)', src)}
    shots = []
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


# c09 Blagaj: morning mist on the spring, spray at the cave mouth
mist = lambda **k: dict(dict(d=.02, h=7, z0=0, color=[.80, .84, .86], sun_color=[1.0, .92, .8], sun_pow=4, patch=.9, contrast=3.0, scale=160, vx=1.2, vy=-.6), **k)
spray = [dict(p=[x, -3.0, .5], n=14, size=[1.0, 4.5], v=[.2, -1.0, .8], life=4.5, a=.32, spread=[2.0, 1.0, .4], color=[.86, .9, .91]) for x in (-9, -5, -1, 3)]
film("c09_blagaj", "blagaj", [("wide", 0, .6), ("tekija", 0, 1), ("air", 0, 1), ("wide", .45, 1)],
     {"*": dict(sky=dict(speed=6), wind=dict(dir=[1, .1], leaf=.04), bloom=.4, haze=dict(vis=1400, amount=.7, color=[.76, .80, .86]),
                water=dict(flow=[0, -1], gain=3.2, speed=1.0, spark=.12, streaks=.1)),
      "wide": dict(hfog=mist(), puffs=spray, shafts=dict(amount=.08, **{"from": 160}), birds=dict(count=7, flock=[-10, -20, 70], flock_r=[12, 4, 10], speed=5, span=.5, flap=1.3)),
      "tekija": dict(hfog=mist(d=.03, h=5), dust=dict(count=120, alpha=.25)),
      "air": dict(hfog=mist(d=.012, h=10, patch=1.0), puffs=spray, birds=dict(count=6, flock=[0, -40, 60], flock_r=[12, 4, 8], speed=5, span=.5, flap=1.3))},
     dict(contrast=1.08, sat=1.06, gain=[1.02, 1.01, .99]))

# c10 Konjic: snow at blue hour
snow = dict(count=5200, depth=[1.5, 60], wind=.7, fall=1.3, a=1, alpha=.95, size=.0095, focus=10, aperture=20)
film("c10_konjic", "konjic", [("wide", 0, .6), ("deck", 0, 1), ("bank", 0, 1), ("wide", .45, 1)],
     {"*": dict(snow=snow, bloom=.55, haze=dict(vis=520, amount=.85, color=[.35, .41, .54], patch=.5, vx=8),
                water=dict(flow=[0, -1], gain=4.5, speed=1.2, spark=.12, spark_col=[1, .8, .5], streaks=.14)),
      "wide": dict(puffs=smoke("konjic", -300, 300, -150, 300, 12, [.4, 4.0], [1.0, .2, 1.0], .28, [.44, .48, .56]), hfog=dict(d=.001, h=60, z0=0, color=[.36, .42, .55], patch=.6, vx=3)),
      "deck": {}, "bank": dict(hfog=dict(d=.0015, h=40, z0=0, color=[.36, .42, .55], patch=.6, vx=3))},
     dict(contrast=1.08, sat=1.05, gain=[1.0, 1.0, 1.04]))

# c11 Neum: bura, whitecaps, spray, gulls, clouds racing
film("c11_neum", "neum", [("wide", 0, .6), ("town", 0, 1), ("air", 0, 1), ("wide", .45, 1)],
     {"*": dict(sky=dict(speed=26), wind=dict(dir=[-.3, -1], leaf=.12, max_px=12, speed=3.2), bloom=.3,
                cloud_shadow=dict(amount=.22, vx=-6, vy=-24, scale=.9, contrast=3.2),
                water=dict(flow=[-.3, -1], gain=5.0, speed=3.0, spark=.35, streaks=.3),
                haze=dict(vis=2600, amount=.6, color=[.70, .78, .88])),
      "wide": dict(birds=dict(count=9, flock=[-20, 0, 30], flock_r=[20, 10, 8], speed=9, span=.9, flap=.7),
                   dust=dict(count=260, alpha=.3, color=[235, 242, 246], v=[-.6, -3.0, .4], depth=[1.6, 20])),
      "town": dict(birds=dict(count=6, flock=[40, 30, 40], flock_r=[15, 8, 8], speed=9, span=.9, flap=.7)),
      "air": dict(birds=dict(count=8, flock=[-30, -40, 40], flock_r=[20, 10, 8], speed=9, span=.9, flap=.7))},
     dict(contrast=1.1, sat=1.12, gain=[.99, 1.0, 1.03]))

# c12 Pocitelj: sunset, warm haze, swallows, dust in the light
film("c12_pocitelj", "pocitelj", [("wide", 0, .6), ("kula", 0, 1), ("air", 0, 1), ("wide", .45, 1)],
     {"*": dict(sky=dict(speed=7), wind=dict(dir=[1, .2], leaf=.05), bloom=.55, haze=dict(vis=1300, amount=.8, color=[.95, .74, .55]),
                water=dict(flow=[0, -1], gain=3.0, speed=.9, spark=.3, spark_col=[1, .75, .45], streaks=.1)),
      "wide": dict(birds=dict(count=14, flock=[0, 0, 70], flock_r=[30, 10, 14], speed=8, span=.45, flap=1.8), dust=dict(count=120, alpha=.3, color=[255, 214, 160])),
      "kula": dict(birds=dict(count=10, flock=[30, 0, 60], flock_r=[20, 10, 10], speed=8, span=.45, flap=1.8), dust=dict(count=160, alpha=.35, color=[255, 214, 160])),
      "air": dict(birds=dict(count=12, flock=[20, 0, 70], flock_r=[30, 10, 14], speed=8, span=.45, flap=1.8))},
     dict(contrast=1.1, sat=1.1, gain=[1.12, 1.0, .86]))
