#!/usr/bin/env python3
"""Articulated Sand3D programs -> CivilKit assembly: one ck-part per group, an assembly placing them at rest, and the joints listed.

Builds on s3d2ck2 (the single-part converter). Never executes the program: the ast is interpreted, as there.
"""
import ast, json, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s3d2ck2 as m
from s3d2ck2 import C, E, asE, isE, Frame, Frames, Solid, Revolve, Unsupported, solid_frame, WORLD, add, sub, mul, div, neg


class Group:
    kind = 'group'

    def __init__(self, name, members):
        self.name, self.members = name, members
        self.tr = [C(0), C(0), C(0)]
        self.rot = [0.0, 0.0, 0.0]
        self.base = WORLD()
        self.fid = 'group'     # not a solid: at() must not refuse it as already built


DEFAULT_COLOR = {'steel': '#8b939c', 'brushed_steel': '#a3a8ad', 'aluminium': '#c9ccd0', 'chrome': '#d9dde0', 'painted_metal': '#6e7378', 'plastic': '#2b2d31', 'glossy_plastic': '#2b2d31',
                 'rubber': '#1c1c1e', 'glass': '#9fb4c4', 'oak': '#8a5a2b', 'walnut': '#5a3a24', 'pine': '#c9a26b', 'birch': '#d7c08f', 'brass': '#b8923f', 'copper': '#b46a3c', 'ceramic': '#e8e6df',
                 'fabric': '#6f6a63', 'leather': '#5b3a29', 'concrete': '#9a9a96', 'marble': '#d8d6d0'}
FINISH = {'steel': 'brushed', 'brushed_steel': 'brushed', 'aluminium': 'brushed', 'chrome': 'chrome', 'painted_metal': 'matte', 'plastic': 'plastic', 'glossy_plastic': 'plastic', 'rubber': 'matte', 'glass': 'glass'}


class Compound(Group):
    """A solid built with join/cut: its own placement, and its members (solid, op) in the compound's own coordinates."""
    kind = 'compound'

    def __init__(self, name, ops):
        Group.__init__(self, name, [s for s, _ in ops])
        self.ops = ops


class ArtConv(m.Conv):
    def __init__(self, src, name, entry):
        super().__init__(src, name)
        self.entry = entry
        self.joints = []
        self.asm = None
        self.groups = []

    # --- the calls this layer adds
    def s3d(self, verb, args, kw, env):
        if verb in ('group', 'assembly', 'material', 'local', 'joint'):
            A = self.evargs(args, env)
            K = {k: self.ev(v, env) for k, v in kw.items()}
            return getattr(self, 'v_' + verb)(A, K)
        if verb in ('join', 'cut'):
            A = self.evargs(args, env)
            return self.v_bool(verb, A)
        if verb == 'transform':
            A = self.evargs(args, env); K = {k: self.ev(v, env) for k, v in kw.items()}
            return self.v_transform(A, K)
        if verb == 'sphere':
            A = self.evargs(args, env)
            return m.SphereSolid(A[0] if isinstance(A[0], str) else 'sphere', A[1])
        if verb in ('hole', 'pocket', 'fillet', 'chamfer', 'soften'):
            A = self.evargs(args, env); K = {k: self.ev(v, env) for k, v in kw.items()}
            tgt = A[0]
            if not isinstance(tgt, Solid):
                raise Unsupported('%s of this' % verb)
            if not hasattr(tgt, 'attached'):
                tgt.attached = []
            tgt.attached.append(('op', verb, A, K))
            return tgt
        if verb in ('intersect', 'torus', 'wire', 'spline', 'loft', 'sweep', 'shell'):
            raise Unsupported('verb %s inside an articulated program' % verb)
        return super().s3d(verb, args, kw, env)

    def flatten(self, xs):
        out = []
        for x in xs:
            if isinstance(x, list):
                out += self.flatten(x)
            elif x is not None:
                out.append(x)
        return out

    def v_group(self, A, K):
        name = A[0] if A and isinstance(A[0], str) else 'group'
        items = self.flatten(A[1:])
        for it in items:
            if not isinstance(it, (Solid, Group)):
                raise Unsupported('group member %s' % type(it).__name__)
        return Group(name, items)

    def v_bool(self, verb, A):
        tgt = A[0]
        if isinstance(tgt, Group) and not isinstance(tgt, Compound):
            raise Unsupported('%s of a group' % verb)
        op = 'add' if verb == 'join' else 'cut'
        if isinstance(tgt, Compound):
            raise Unsupported('%s of a compound' % verb)
        if not isinstance(tgt, Solid):
            raise Unsupported('%s of this' % verb)
        Ft_inv = finv(solid_frame(tgt))
        if not hasattr(tgt, 'attached'):
            tgt.attached = []
        for o in self.flatten(A[1:]):
            if not isinstance(o, Solid):
                raise Unsupported('%s operand' % verb)
            for c, mop in world_members(o):
                kind = op if mop == 'add' else 'cut'
                if op == 'cut' and mop != 'add':
                    continue
                tgt.attached.append((c, kind, fmul(Ft_inv, c.base)))
        return tgt

    def v_transform(self, A, K):
        ob = A[0]
        if K.get('mirror') is not None:
            raise Unsupported('transform mirror')
        if isinstance(ob, list):
            return [self.v_transform([o], K) for o in ob]
        if not isinstance(ob, (Solid, Group)):
            raise Unsupported('transform of this')
        rx, ry, rz = (asE(K.get(k, C(0))).v for k in ('rx', 'ry', 'rz'))
        if rx or ry or rz:
            R = m.rotmat(rx, ry, rz)
            b = ob.base
            o2 = tuple(m.lin(R[i], b.o) for i in range(3))
            ax = m.matmul(R, b.axes_matrix())
            ob.base = Frame(o2, (ax[0][2], ax[1][2], ax[2][2]), (ax[0][1], ax[1][1], ax[2][1]))
        for i, k in enumerate('xyz'):
            if K.get(k) is not None:
                ob.base = Frame(tuple(add(ob.base.o[j], asE(K[k])) if j == i else ob.base.o[j] for j in range(3)), ob.base.z, ob.base.y)
        return ob

    def v_material(self, A, K):
        ob = A[0]
        kind = A[1] if len(A) > 1 and isinstance(A[1], str) else None
        col = K.get('color')
        if not isinstance(col, str):
            col = DEFAULT_COLOR.get(kind)
        fin = FINISH.get(kind)
        def paint(x):
            if isinstance(x, Group):
                for mm in x.members:
                    paint(mm)
            elif isinstance(x, Solid):
                if getattr(x, 'color', None) is None:
                    x.color, x.finish = col, fin
        if isinstance(ob, list):
            for x in ob:
                paint(x)
        else:
            paint(ob)
        return ob

    def v_assembly(self, A, K):
        name = A[0] if A and isinstance(A[0], str) else 'assembly'
        items = self.flatten(A[1:])
        self.asm = (name, items)
        return Group(name, items)

    def v_local(self, A, K):
        part = A[0]
        if not isinstance(part, (Solid, Group)):
            raise Unsupported('local() of this')
        f = solid_frame(part)
        x, y, z = (A[1:4] + [C(0), C(0), C(0)])[:3]
        fr = Frame(f.point(x, y, z), f.z, f.y)
        rx, ry, rz = (A[4:7] + [C(0), C(0), C(0)])[:3] if len(A) > 4 else (C(0), C(0), C(0))
        rx, ry, rz = K.get('rx', rx), K.get('ry', ry), K.get('rz', rz)
        if any(asE(v).v for v in (rx, ry, rz)):
            fr = fr.turn(rx, ry, rz)
        fr.part = part
        return fr

    def v_joint(self, A, K):
        name, child, on = A[0], A[1], A[2]
        kind = K.get('kind', A[3] if len(A) > 3 else 'revolute')
        axis = K.get('axis', 'normal')
        rng = K.get('range')
        if K.get('follows') is not None:
            raise Unsupported('joint follows')
        self.joints.append(dict(name=name, child=child, frame=on, kind=kind, axis=axis, range=rng))
        return child

    # at() on a group, and with the group's members placed relative to it
    def at(self, ob, K, rest):
        if isinstance(ob, Group):
            if K.get('anchor') is not None or K.get('scale') is not None:
                raise Unsupported('at anchor/scale')
            on = K.get('on')
            self.place(ob, K, self.one_frame(on) if on is not None else None)
            return ob
        if isinstance(ob, list):
            return [self.at(o, K, rest) for o in ob]
        return super().at(ob, K, rest)

    # --- running
    def run_entry(self):
        for s in self.tree.body:
            self.stmt(s)
        fn = self.env.get(self.entry)
        if not isinstance(fn, ast.FunctionDef):
            raise Unsupported('entry %s not found' % self.entry)
        self.user_call(fn, [], {})
        if self.asm is None:
            raise Unsupported('no assembly')

    def top_parts(self):
        out = []
        for it in self.asm[1]:
            out.append(it if isinstance(it, Group) else Group(it.name or 'part', [it]))
        return out


def fmul(F1, F2):
    o = F1.point(F2.o[0], F2.o[1], F2.o[2])
    ax = m.matmul(F1.axes_matrix(), F2.axes_matrix())
    return Frame(o, (ax[0][2], ax[1][2], ax[2][2]), (ax[0][1], ax[1][1], ax[2][1]))


def finv(F):
    A = F.axes_matrix()
    o = tuple(m.lin((-A[0][i], -A[1][i], -A[2][i]), F.o) for i in range(3))
    return Frame(o, (A[2][0], A[2][1], A[2][2]), (A[1][0], A[1][1], A[1][2]))


def world_members(s):
    """[(solid clone with base = its full world frame and no own tr/rot, op)] of a solid and whatever was joined into it."""
    out = []
    F = solid_frame(s)
    c = m.Conv('', 'x').clone(s); c.base = F; c.tr = [C(0), C(0), C(0)]; c.rot = [0.0, 0.0, 0.0]; c.fid = None
    c.color = getattr(s, 'color', None); c.finish = getattr(s, 'finish', None)
    out.append((c, 'add'))
    for entry in getattr(s, 'attached', []):
        if entry[0] == 'op':
            raise Unsupported('joining a solid that has holes or bevels')
        rel_c, op, rel = entry
        c2 = m.Conv('', 'x').clone(rel_c); c2.base = fmul(F, rel); c2.tr = [C(0), C(0), C(0)]; c2.rot = [0.0, 0.0, 0.0]; c2.fid = None
        c2.color = getattr(rel_c, 'color', None); c2.finish = getattr(rel_c, 'finish', None)
        out.append((c2, op))
    return out


def frame_numbers(f):
    return {'o': [round(c.v, 6) for c in f.o], 'x': [round(c, 9) for c in f.x], 'y': [round(c, 9) for c in f.y], 'z': [round(c, 9) for c in f.z]}


def leaves(g, op='add'):
    """(solid, op) pairs of a group, nested groups flattened and joined-in solids expanded: each member keeps its place, the enclosing frame becomes its base."""
    out = []
    for mbr in g.members:
        if isinstance(mbr, Group):
            inner = solid_frame(mbr)
            for it in leaves(mbr):
                if it[0] == 'op':
                    raise Unsupported('holes or bevels on a solid inside a nested group')
                s, o2 = it
                out.append((_compose(inner, s), o2))
        else:
            out.append((mbr, 'add'))
            F = solid_frame(mbr)
            for entry in getattr(mbr, 'attached', []):
                if entry[0] == 'op':
                    out.append(entry)
                    continue
                rel_c, kind, rel = entry
                c = m.Conv('', 'x').clone(rel_c); c.base = fmul(F, rel); c.tr = [C(0), C(0), C(0)]; c.rot = [0.0, 0.0, 0.0]; c.fid = None
                c.color = getattr(rel_c, 'color', None); c.finish = getattr(rel_c, 'finish', None)
                out.append((c, kind))
    return out


def _compose(inner, s):
    # member s seen from the outer group: the inner frame is applied on top of the member's own base
    c = m.Conv('', 'x').clone(s)
    if s.base is not None and not _is_world(s.base):
        b = s.base
        o = inner.point(b.o[0], b.o[1], b.o[2])
        ax = m.matmul(inner.axes_matrix(), b.axes_matrix())
        c.base = Frame(o, (ax[0][2], ax[1][2], ax[2][2]), (ax[0][1], ax[1][1], ax[2][1]))
    else:
        c.base = inner
    c.fid = None
    c.color = getattr(s, 'color', None); c.finish = getattr(s, 'finish', None)
    return c


def _is_world(f):
    return all(abs(c.v) < 1e-12 for c in f.o) and f.z == (0.0, 0.0, 1.0) and f.y == (0.0, 1.0, 0.0)


part_members = {}
part_colors = {}
part_names = {}


def part_doc(group, name, base=0):
    sub = m.Conv('', name)
    sub.idbase = base
    colors = {}
    names = {}
    mem = []
    for item in leaves(group):
        if item[0] == 'op':
            _, verb, A, K = item
            n0 = len(sub.feats)
            if verb == 'soften':
                sub.bevel('fillet', [A[0], A[1]], {'edges': 'sharp'})
            elif verb in ('fillet', 'chamfer'):
                sub.bevel(verb, A, K)
            elif verb == 'hole':
                sub.hole(A, K)
            else:
                sub.pocket(A, K)
            for ft in sub.feats[n0:]:
                if '_pick' in ft:
                    ft['_body'] = A[0].fid
            continue
        s, op = item
        if s.kind == 'extrude' and abs(s.h.v) < 1e-12:
            continue
        sub.emit(s, op)
        if op == 'add' and s.fid:
            names[s.fid] = s.name or 'body'
        if op == 'add' and getattr(s, 'color', None):
            colors[s.fid] = (s.color, getattr(s, 'finish', None))
        if s.bb is not None:
            mem.append({'name': s.name, 'op': op, 'bb': [[round(v, 4) for v in s.bb[0]], [round(v, 4) for v in s.bb[1]]]})
    part_members[name] = mem
    part_colors[name] = colors
    part_names[name] = names
    if not sub.feats:
        raise Unsupported('empty part %s' % name)
    return {'format': 'ck-part', 'version': 1, 'name': name, 'upAxis': 'z', 'material': 'steel', 'rollback': None, 'counters': {},
            'variables': [], 'features': sub.feats, 'seq': sub.n + 1}


def convert_articulated(src, name, entry):
    part_members.clear()
    part_colors.clear()
    part_names.clear()
    c = ArtConv(src, name, entry)
    c.run_entry()
    parts = c.top_parts()
    child_ids = {id(j['child']) for j in c.joints}
    feats, comp_of = [], {}
    used = {}
    for i, g in enumerate(parts):
        pname = g.name
        used[pname] = used.get(pname, 0) + 1
        label = pname if used[pname] == 1 else '%s_%d' % (pname, used[pname])
        pdoc = part_doc(g, label, 1000 * (i + 1))
        f = solid_frame(g)
        fid = 'F%d' % (i + 1)
        comp_of[id(g)] = fid
        stack = [g]
        while stack:                       # a joint may hang off a part nested inside this one (a crank inside the spindle group)
            x = stack.pop()
            for mm in x.members:
                if isinstance(mm, Group):
                    comp_of.setdefault(id(mm), fid); stack.append(mm)
                else:
                    comp_of.setdefault(id(mm), fid)
        feats.append({'type': 'insertPart', 'id': fid, 'name': label, 'part': pdoc, 'place': frame_numbers(f), 'fixed': id(g) not in child_ids})
    joints = []
    for j in c.joints:
        par = getattr(j['frame'], 'part', None)
        ax = j['axis']
        joints.append({'name': j['name'], 'kind': j['kind'], 'child': comp_of.get(id(j['child'])), 'parent': comp_of.get(id(par)) if par is not None else None,
                       'frame': frame_numbers(j['frame']), 'axis': ax, 'range': [round(asE(v).v, 6) for v in j['range']] if j['range'] else None})
    body_names = {}
    for lbl, nm in part_names.items():
        for fid_, nme in nm.items():
            body_names[fid_] = '%s / %s' % (lbl, nme)
    face_app = {}
    for lbl, cols in part_colors.items():
        for fid_, (col, fin) in cols.items():
            e = {'color': col}
            if fin:
                e['finish'] = fin
            face_app[fid_ + '.*'] = e
    return {'bodyNames': body_names, 'faceAppearance': face_app, 'format': 'ck-part', 'version': 1, 'kind': 'assembly', 'name': name, 'upAxis': 'z', 'rollback': None, 'counters': {}, 'variables': [],
            'features': feats, 'seq': len(feats) + 1, 'sand3dJoints': joints, 'sand3dMembers': dict(part_members)}, c


if __name__ == '__main__':
    rows = json.load(open(sys.argv[1]))
    ok = 0
    for r in rows:
        try:
            doc, c = convert_articulated(r['program'], r['name'], r['entry'])
            json.dump(doc, open(sys.argv[2] + '/%s.ckpart' % r['name'], 'w'))
            print('OK  ', r['name'], len(doc['features']), 'components', len(doc['sand3dJoints']), 'joints'); ok += 1
        except Unsupported as e:
            ln = getattr(e, 'line', 0)
            print('--  ', r['name'], e, '| line', ln, '|', r['program'].split(chr(10))[ln - 1].strip()[:110] if ln else '')
        except Exception as e:
            import traceback
            print('CRASH', r['name'], type(e).__name__, e, traceback.extract_tb(e.__traceback__)[-1].lineno)
    print(ok, 'of', len(rows))
