"""Live joints for an articulated assembly doc (from s3d_art.convert_articulated): marker pins in both parts of every joint, a hinge or slide mate
between them, driver ranges and one stored motion study in `doc.motion`. Pure dict work on the doc; the kernel does the solving."""
import copy, json, math, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from art_pose import M, axis_world

MODE = 'hinge'
PRISMATIC = False      # the kernel's distance driver does not move a component yet (see the kernel brief)
PIN_R = 1.0      # mm: the marker pins are tiny
PIN_L = 1.0


import re


def next_ids(part, k):
    nums = [int(m.group(1)) for f in part['features'] for m in [re.match(r'^F(\d+)$', f['id'])] if m]
    b = (max(nums) if nums else 0)
    return ['F%d' % (b + i + 1) for i in range(k)]


def perp(a):
    a = np.array(a, float); a /= np.linalg.norm(a)
    t = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
    x = np.cross(t, a); x /= np.linalg.norm(x)
    return x, np.cross(a, x)


def to_local(place, p):
    m = M(place); R = m[:3, :3]; o = m[:3, 3]
    return R.T @ (np.array(p, float) - o)


def dir_local(place, v):
    return M(place)[:3, :3].T @ np.array(v, float)


def add_pin(part, tag, start_l, axis_l, r=None, L=None):
    r = r or PIN_R; L = L or PIN_L
    """Append plane + circle sketch + newBody extrude (a short pin along axis_l from start_l) to a part doc. Returns the extrude's id."""
    x, y = perp(axis_l)
    pid, sid, eid = next_ids(part, 3)
    part['features'] += [
        {'type': 'plane', 'id': pid, 'mode': 'frame', 'origin': [round(float(v), 6) for v in start_l], 'xDir': [round(float(v), 9) for v in x], 'yDir': [round(float(v), 9) for v in y], 'visible': False},
        {'type': 'sketch', 'id': sid, 'plane': {'kind': 'feature', 'id': pid}, 'points': [{'id': 'O', 'x': 0, 'y': 0, 'fixed': True}, {'id': 'c', 'x': 0, 'y': 0}],
         'entities': [{'type': 'circle', 'id': 'e1', 'c': 'c', 'r': r}], 'constraints': []},
        {'type': 'extrude', 'id': eid, 'name': 'joint pin', 'op': 'newBody', 'sketch': sid, 'end': 'blind', 'depth': L},
    ]
    return eid


def add_tab(part, tag, origin_l, axis_l, side_l, L=None):
    L = L or PIN_L
    """A thin box beside the axis, one face of which is a plane containing the axis direction: its normal is `side_l` (used to fix the turn of a slide)."""
    a = np.array(axis_l, float); a /= np.linalg.norm(a)
    n = np.array(side_l, float); n -= a * (n @ a); n /= np.linalg.norm(n)
    w = np.cross(a, n)
    pid, sid, eid = next_ids(part, 3)
    # sketch plane normal = a; rectangle spans 0.5 mm along n and w around a point offset 3 mm from the axis along n
    c = np.array(origin_l, float) + n * 3.0
    pts = [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]
    x, y = n, w   # x = n, y = w, z = x cross y = a?  n x w = n x (a x n) = a (n.n) - n (n.a) = a
    part['features'] += [
        {'type': 'plane', 'id': pid, 'mode': 'frame', 'origin': [round(float(v), 6) for v in c], 'xDir': [round(float(v), 9) for v in x], 'yDir': [round(float(v), 9) for v in y], 'visible': False},
        {'type': 'sketch', 'id': sid, 'plane': {'kind': 'feature', 'id': pid},
         'points': [{'id': 'O', 'x': 0, 'y': 0, 'fixed': True}] + [{'id': 'p%d' % (i + 1), 'x': u, 'y': v} for i, (u, v) in enumerate(pts)],
         'entities': [{'type': 'line', 'id': 'e%d' % (i + 1), 'p1': 'p%d' % (i + 1), 'p2': 'p%d' % (i % 4 + 2 if i < 3 else 1)} for i in range(4)], 'constraints': []},
        {'type': 'extrude', 'id': eid, 'name': 'joint tab', 'op': 'newBody', 'sketch': sid, 'end': 'blind', 'depth': L},
    ]
    return eid


def make_live(doc, pin_r=None, pin_l=None):
    global PIN_R, PIN_L
    if pin_r: PIN_R = pin_r
    if pin_l: PIN_L = pin_l
    d = copy.deepcopy(doc)
    comps = {f['id']: f for f in d['features'] if f['type'] == 'insertPart'}
    J = d['sand3dJoints']
    mates, drivers = [], []
    # parents first
    order, seen = [], set()
    def depth(j):
        k = 0; cur = j
        while cur['parent'] is not None:
            nxt = [x for x in J if x['child'] == cur['parent']]
            if not nxt: break
            cur = nxt[0]; k += 1
        return k
    for j in sorted(J, key=depth):
        order.append(j)
    for n, j in enumerate(order):
        ch, pa = comps.get(j['child']), comps.get(j['parent']) if j['parent'] else None
        if ch is None or pa is None:
            j['live'] = False
            continue
        o = np.array(j['frame']['o'], float); a = np.array(axis_world(j), float); a /= np.linalg.norm(a)
        tag = 'j%d' % n
        # parent pin ends at the joint origin, child pin starts there
        pe = add_pin(pa['part'], tag + 'p', to_local(pa['place'], o - a * PIN_L), dir_local(pa['place'], a))
        ce = add_pin(ch['part'], tag + 'c', to_local(ch['place'], o), dir_local(ch['place'], a))
        pid, cid = pa['id'], ch['id']
        mid = 'F%d' % (101 + 3 * n)
        mida, midb = 'F%d' % (102 + 3 * n), 'F%d' % (103 + 3 * n)
        kind = j['kind']
        if kind in ('revolute', 'continuous') and MODE == 'angle':
            side = perp(a)[0]
            te_p = add_tab(pa['part'], tag + 'p', to_local(pa['place'], o), dir_local(pa['place'], a), dir_local(pa['place'], side))
            te_c = add_tab(ch['part'], tag + 'c', to_local(ch['place'], o), dir_local(ch['place'], a), dir_local(ch['place'], side))
            mates.append({'type': 'mate', 'id': mida, 'name': j['name'] + ' (axis)', 'kind': 'concentric', 'a': '%s.S.e1@%s.1' % (ce, cid), 'b': '%s.S.e1@%s.1' % (pe, pid)})
            mates.append({'type': 'mate', 'id': midb, 'name': j['name'] + ' (stop)', 'kind': 'coincident', 'a': '%s.C0@%s.1' % (ce, cid), 'b': '%s.C1@%s.1' % (pe, pid)})
            mates.append({'type': 'mate', 'id': mid, 'name': j['name'], 'kind': 'angle', 'angle': 0, 'a': '%s.S.e2@%s.1' % (te_c, cid), 'b': '%s.S.e2@%s.1' % (te_p, pid)})
            rng = j['range'] if (kind == 'revolute' and j['range']) else [-180.0, 180.0]
            drivers.append({'mate': mid, 'min': rng[0], 'max': rng[1], 'value': 0.0})
            j['mate'] = mid
        elif kind in ('revolute', 'continuous'):
            mates.append({'type': 'mate', 'id': mid, 'name': j['name'], 'kind': 'hinge', 'a': '%s.S.e1@%s.1' % (ce, cid), 'b': '%s.S.e1@%s.1' % (pe, pid),
                          'a2': '%s.C0@%s.1' % (ce, cid), 'b2': '%s.C1@%s.1' % (pe, pid)})
            rng = j['range'] if (kind == 'revolute' and j['range']) else [-180.0, 180.0]
            drivers.append({'mate': mid, 'min': rng[0], 'max': rng[1], 'value': 0.0})
            j['mate'] = mid
        elif kind == 'prismatic' and PRISMATIC:
            # slide: axes together, caps at a distance (the driver), turn fixed by two tabs
            side = perp(a)[0]
            te_p = add_tab(pa['part'], tag + 'p', to_local(pa['place'], o), dir_local(pa['place'], a), dir_local(pa['place'], side))
            te_c = add_tab(ch['part'], tag + 'c', to_local(ch['place'], o), dir_local(ch['place'], a), dir_local(ch['place'], side))
            mates.append({'type': 'mate', 'id': mida, 'name': j['name'] + ' (axis)', 'kind': 'concentric', 'a': '%s.S.e1@%s.1' % (ce, cid), 'b': '%s.S.e1@%s.1' % (pe, pid)})
            mates.append({'type': 'mate', 'id': midb, 'name': j['name'] + ' (turn)', 'kind': 'parallel', 'a': '%s.S.e2@%s.1' % (te_c, cid), 'b': '%s.S.e2@%s.1' % (te_p, pid)})
            mates.append({'type': 'mate', 'id': mid, 'name': j['name'], 'kind': 'distance', 'distance': 0, 'a': '%s.C0@%s.1' % (ce, cid), 'b': '%s.C1@%s.1' % (pe, pid)})
            rng = j['range'] or [0.0, 0.0]
            drivers.append({'mate': mid, 'min': rng[0], 'max': rng[1], 'value': 0.0})
            j['mate'] = mid
        else:
            j['live'] = False
            j['note'] = 'slide joint: not mated (kernel distance driver does not move yet)' if kind == 'prismatic' else 'not mated'
            continue
        j['live'] = True
    d['features'] += mates
    bn = d.setdefault('bodyNames', {})
    for f_ in d['features']:
        if f_['type'] == 'insertPart':
            for x in f_['part']['features']:
                if x.get('name') in ('joint pin', 'joint tab') and x['id'] not in bn:
                    bn[x['id']] = f_['name'] + ' / ' + x['name']
    d['motion'] = {'version': 1, 'drivers': drivers, 'studies': []}
    return d


def _tracks(d, drivers, duration):
    tracks = []
    for dr in drivers:
        lo, hi = dr['min'], dr['max']
        peak = lo + (hi - lo) * 0.6
        if abs(hi - lo) >= 359:      # continuous: half a turn
            tracks.append({'driver': dr['mate'], 'keys': [{'t': 0, 'v': 0}, {'t': duration, 'v': 180, 'ease': 'inOut'}]})
        else:
            tracks.append({'driver': dr['mate'], 'keys': [{'t': 0, 'v': 0}, {'t': duration / 2, 'v': round(peak, 4), 'ease': 'inOut'}, {'t': duration, 'v': 0, 'ease': 'inOut'}]})
    return tracks


def add_study(d, name='Move all joints', duration=6.0):
    """Studies stored in doc.motion. The kernel places each driven hinge on its own, so a joint behind another driven joint cannot be driven in
    the same pose: where joints are chained, one study per joint (a single track each); where all are independent, one study moves them all."""
    J = [j for j in d['sand3dJoints'] if j.get('mate')]
    by_mate = {dr['mate']: dr for dr in d['motion']['drivers']}
    child_comps = {j['child'] for j in J}
    chained = any(j['parent'] in child_comps for j in J)
    studies = []
    if not chained:
        studies.append({'id': 's1', 'name': name, 'duration': duration, 'loop': 'pingpong', 'clearance': 0, 'tracks': _tracks(d, [by_mate[j['mate']] for j in J], duration)})
    else:
        for n, j in enumerate(J, 1):
            studies.append({'id': 's%d' % n, 'name': j['name'].replace('_', ' '), 'duration': duration, 'loop': 'pingpong', 'clearance': 0, 'tracks': _tracks(d, [by_mate[j['mate']]], duration)})
    d['motion']['studies'] = studies
    return d


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    d = add_study(make_live(json.load(open(src))))
    json.dump(d, open(dst, 'w'))
    print(dst, 'live joints:', sum(1 for j in d['sand3dJoints'] if j.get('live')), 'of', len(d['sand3dJoints']))
