"""Re-posed README GIFs for the ceiling fan (hub spin) and the step ladder (rear-leg pivot, spreader loops solved as planar four-bars).
Usage: KIT=<kit checkout> CK_WASM=<ck_wasm.wasm> python3 converter/gallery_gifs.py [fan|ladder|both]
Reads libraries/sand3d-articulated/p/*.ckpart, renders 24 frames per part with the kit's tools/snapshot.mjs, assembles gallery/<name>.gif with ffmpeg."""
import copy, json, math, os, subprocess, sys, tempfile
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
from art_pose import M, unM, rot_about, axis_world

ROOT = os.path.dirname(H)
P = os.path.join(ROOT, 'libraries/sand3d-articulated/p')
KIT = os.environ['KIT']
N, BG, SIZE = 24, '#eef1f8', '360x270'
X = [1, 0, 0]


def load(pid):
    return json.load(open(os.path.join(P, pid + '.ckpart')))


def pose_tree(doc, values):
    """Pose by the joint tree (fan). Only insertPart features move; mates have no placement."""
    d = copy.deepcopy(doc); J = d['sand3dJoints']
    comp = {f['id']: f for f in d['features'] if f['type'] == 'insertPart'}
    A = {k: np.eye(4) for k in comp}; done = set()
    def apply(j):
        if j['child'] in done: return
        if j['parent'] is not None:
            for pj in J:
                if pj['child'] == j['parent']: apply(pj)
        T = rot_about(j['frame']['o'], axis_world(j), values.get(j['name'], 0.0))
        A[j['child']] = (A[j['parent']] if j['parent'] else np.eye(4)) @ T; done.add(j['child'])
    for j in J: apply(j)
    for k, f in comp.items(): f['place'] = unM(A[k] @ M(f['place']))
    return d


def circ(c0, r0, c1, r1, near):
    d = np.linalg.norm(c1 - c0); a = (r0 * r0 - r1 * r1 + d * d) / (2 * d); h = math.sqrt(max(r0 * r0 - a * a, 0))
    m = c0 + a * (c1 - c0) / d; p = np.array([-(c1 - c0)[1], (c1 - c0)[0]]) / d
    return min([m + h * p, m - h * p], key=lambda q: np.linalg.norm(q - near))


def pose_ladder(doc, theta_deg):
    """Rear leg turned theta about X; each spreader's two halves meet at a pin P found as the intersection of the two circles about their leg pivots."""
    d = copy.deepcopy(doc)
    comp = {f['id']: f for f in d['features'] if f['type'] == 'insertPart'}
    pl = {k: M(f['place']) for k, f in comp.items()}; newM = dict(pl)
    th = math.radians(theta_deg)
    end = lambda k: (pl[k] @ np.array([0, 0, -247.0, 1.0]))[:3]
    ang = lambda v: math.atan2(v[1], v[0])      # (y, z); +X is right-handed y -> z
    newM['F2'] = rot_about([0, 0, 0], X, theta_deg) @ pl['F2']
    for fr, rr in (('F3', 'F4'), ('F5', 'F6')):
        A = np.array(comp[fr]['place']['o'][1:]); B = np.array(comp[rr]['place']['o'][1:])
        P0 = ((end(fr) + end(rr)) / 2)[1:]
        l1, l2 = np.linalg.norm(P0 - A), np.linalg.norm(P0 - B)
        c, s = math.cos(th), math.sin(th); B1 = np.array([c * B[0] - s * B[1], s * B[0] + c * B[1]])
        Pn = circ(A, l1, B1, l2, P0)
        a1 = ang(Pn - A) - ang(P0 - A); a2 = ang(Pn - B1) - ang(P0 - B)
        newM[fr] = rot_about([0, A[0], A[1]], X, math.degrees(a1)) @ pl[fr]
        newM[rr] = rot_about([0, B1[0], B1[1]], X, math.degrees(a2 - th)) @ rot_about([0, 0, 0], X, theta_deg) @ pl[rr]
    for f in d['features']:
        if f['type'] == 'insertPart': f['place'] = unM(newM[f['id']])
    return d


def render(name, docs, frame):
    tmp = tempfile.mkdtemp(prefix=name + '_')
    for i, d in enumerate(docs):
        src = os.path.join(tmp, 'f%02d.ckpart' % i); json.dump(d, open(src, 'w'))
        subprocess.run(['node', os.path.join(KIT, 'tools/snapshot.mjs'), src, '--view', '35,30', '--up', 'z', '--size', SIZE, '--bg', BG,
                        '--frame', frame, '--out', os.path.join(tmp, 'f%02d.png' % i)], check=True, stdout=subprocess.DEVNULL)
    out = os.path.join(ROOT, 'gallery', name + '.gif')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '16.67', '-i', os.path.join(tmp, 'f%02d.png'),
                    '-vf', 'split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=none', '-loop', '0', out], check=True)
    print(out)


if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'both'
    if which in ('fan', 'both'):
        d = load('fd0005491463')
        render('ceiling-fan', [pose_tree(d, {'housing_to_hub_spin': 360.0 / N * i}) for i in range(N)], '61,0,-177,440')
    if which in ('ladder', 'both'):
        d = load('30f0e2718c5e')
        render('step-ladder', [pose_ladder(d, -25.0 * (1 - math.cos(2 * math.pi * i / N)) / 2) for i in range(N)], '0,60,-480,760')
