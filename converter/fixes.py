"""Post-fixes for converted articulated docs: close the spreader loops of the step ladder, and stand the ceiling fan the right way up.
Usage: python3 fixes.py <library p/ dir>   (rewrites 30f0e2718c5e.ckpart and fd0005491463.ckpart in place)"""
import json, sys, os, copy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from art_pose import M, unM
from s3d_joints import add_pin, to_local, dir_local

PIN_L = 1.0


def close_hinge(d, a_id, b_id, origin, axis, name, mid):
    """A loop-closing joint (a coincident of the two pin caps: a hinge or a concentric here is reported as mateConflict, since the loop is planar and the spatial solver sees it as over-constrained) between components a (the 'parent' pin ends at origin) and b (its pin starts there), like make_live's but between two already-joined branches."""
    comps = {f['id']: f for f in d['features'] if f['type'] == 'insertPart'}
    pa, cb = comps[a_id], comps[b_id]
    o = np.array(origin, float); a = np.array(axis, float); a /= np.linalg.norm(a)
    pe = add_pin(pa['part'], 'L', to_local(pa['place'], o - a * PIN_L), dir_local(pa['place'], a), L=PIN_L)
    ce = add_pin(cb['part'], 'L', to_local(cb['place'], o), dir_local(cb['place'], a), L=PIN_L)
    d['features'].append({'type': 'mate', 'id': mid, 'name': name, 'kind': 'coincident',
                          'a': '%s.C0@%s.1' % (ce, b_id), 'b': '%s.C1@%s.1' % (pe, a_id)})
    bn = d.setdefault('bodyNames', {})
    for part, eid, who in ((pa, pe, pa['name']), (cb, ce, cb['name'])):
        bn.setdefault(eid, who + ' / joint pin')


def fix_ladder(d):
    # the two halves of each spreader meet at their free tabs; the pin runs along X at the middle of the two free ends
    ends = {}
    for k in ('F3', 'F4', 'F5', 'F6'):
        f = next(x for x in d['features'] if x['id'] == k)
        ends[k] = (M(f['place']) @ np.array([0, 0, -247.0, 1.0]))[:3]
    for side, (fr, rr, xs, mid) in {'left': ('F3', 'F4', -282.0, 'F116'), 'right': ('F5', 'F6', 282.0, 'F117')}.items():
        mp = (ends[fr] + ends[rr]) / 2
        # the parent pin ends at x = xs, the child's starts there: the pin axis is X for the left side, mirrored for the right
        ax = [1, 0, 0]
        close_hinge(d, fr, rr, [xs, mp[1], mp[2]], ax, side + '_spreader_middle', mid)
    # the loop is now closed: the rear-leg pivot is the one driver; the four spreader hinges just follow
    keep = {'F101'}
    d['motion']['drivers'] = [x for x in d['motion']['drivers'] if x['mate'] in keep]
    d['motion']['studies'] = [{'id': 's1', 'name': 'open and close the ladder', 'duration': 6.0, 'loop': 'pingpong', 'clearance': 0,
                               'tracks': [{'driver': 'F101', 'keys': [{'t': 0, 'v': 0}, {'t': 3, 'v': -25.0, 'ease': 'inOut'}, {'t': 6, 'v': 0, 'ease': 'inOut'}]}]}]
    for j in d['sand3dJoints']:
        if j['name'].endswith('_spreader_hinge') or j['name'].endswith('spreader_hinge'):
            j['note'] = 'follows the rear-leg pivot through the closed spreader loop'
    return d


def fix_fan(d):
    # canopy at z=0 and the hub 296 above it: stood on its canopy. Turn the whole assembly 180 deg about X (ceiling stays at z=0, the fan hangs below it)
    R = np.eye(4); R[1, 1] = -1; R[2, 2] = -1
    for f in d['features']:
        if f['type'] == 'insertPart':
            f['place'] = unM(R @ M(f['place']))
    for j in d['sand3dJoints']:
        fr = j['frame']
        fr['o'] = [float(v) for v in (R[:3, :3] @ np.array(fr['o']))]
        for k in ('x', 'y', 'z'):
            fr[k] = [float(v) for v in (R[:3, :3] @ np.array(fr[k]))]
    return d


if __name__ == '__main__':
    p = sys.argv[1]
    for pid, fn in (('30f0e2718c5e', fix_ladder), ('fd0005491463', fix_fan)):
        path = os.path.join(p, pid + '.ckpart')
        d = fn(json.load(open(path)))
        json.dump(d, open(path, 'w'), separators=(',', ':'))
        print(pid, 'ok')
