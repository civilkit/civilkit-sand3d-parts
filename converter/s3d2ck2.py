#!/usr/bin/env python3
"""Sand3D program (dataset CAD set) -> CivilKit ck-part with VARIABLES and a feature history. Version 2.

The program is parsed with `ast` and INTERPRETED here (never exec'd): numbers are symbolic (E: kernel expression text + value),
so top-level constants become document variables and dimensions stay "=expression". Anything outside the supported subset raises
Unsupported(reason) so coverage is counted honestly.
"""
import ast, json, math, sys

AX = {(1, 0, 0): 'x', (-1, 0, 0): 'x', (0, 1, 0): 'y', (0, -1, 0): 'y', (0, 0, 1): 'z', (0, 0, -1): 'z'}
# std planes: id, x axis, y axis, normal
PLANES = {'z': ('front', (1, 0, 0), (0, 1, 0), (0, 0, 1)), 'y': ('top', (1, 0, 0), (0, 0, -1), (0, 1, 0)), 'x': ('right', (0, 0, -1), (0, 1, 0), (1, 0, 0))}


class Unsupported(Exception):
    pass


# ---------------------------------------------------------------------------------------------------------------- numbers
class E:
    def __init__(self, t, v):
        self.t, self.v = t, float(v)

    def __repr__(self):
        return 'E(%s=%g)' % (self.t, self.v)


def C(v):
    v = float(v)
    if abs(v) < 1e-12:
        v = 0.0
    return E(str(int(v)) if v.is_integer() else repr(round(v, 9)), v)


def isE(x):
    return isinstance(x, E)


def asE(x):
    if isE(x):
        return x
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return C(x)
    raise Unsupported('not a number: %s' % type(x).__name__)


def add(a, b):
    a, b = asE(a), asE(b)
    if b.v == 0 and b.t in ('0',):
        return a
    if a.v == 0 and a.t in ('0',):
        return b
    return E('(%s)+(%s)' % (a.t, b.t), a.v + b.v)


def sub(a, b):
    a, b = asE(a), asE(b)
    if b.t == '0':
        return a
    return E('(%s)-(%s)' % (a.t, b.t), a.v - b.v)


def mul(a, b):
    a, b = asE(a), asE(b)
    if a.t == '1':
        return b
    if b.t == '1':
        return a
    if a.t == '0' or b.t == '0':
        return C(0)
    return E('(%s)*(%s)' % (a.t, b.t), a.v * b.v)


def div(a, b):
    a, b = asE(a), asE(b)
    if b.v == 0:
        raise Unsupported('division by zero')
    if b.t == '1':
        return a
    return E('(%s)/(%s)' % (a.t, b.t), a.v / b.v)


def neg(a):
    a = asE(a)
    return E('-(%s)' % a.t, -a.v) if a.t != '0' else a


def lin(coefs, vals):
    """sum of numeric coefficients times E values -> E."""
    out = None
    for c, x in zip(coefs, vals):
        if abs(c) < 1e-12:
            continue
        t = x if abs(c - 1) < 1e-12 else mul(C(c), x)
        out = t if out is None else add(out, t)
    return out if out is not None else C(0)


def vecnum(v):
    return tuple(float(x.v if isE(x) else x) for x in v)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def norm(a):
    n = math.sqrt(dot(a, a))
    return tuple(x / n for x in a)


def clean(v):
    return tuple(0.0 if abs(x) < 1e-9 else (round(x, 12)) for x in v)


def axisof(v):
    v = clean(v)
    for k in AX:
        if all(abs(a - b) < 1e-6 for a, b in zip(v, k)):
            return AX[k], (1 if sum(k) > 0 else -1)
    return None, 0


# ---------------------------------------------------------------------------------------------------------------- frames
class Frame:
    def __init__(self, origin, normal=(0, 0, 1), up=None):
        self.o = tuple(asE(c) for c in origin)
        z = norm(clean(vecnum(normal)))
        if up is None:
            x = cross((0, 0, 1), z)
            x = norm(x) if math.sqrt(dot(x, x)) > 1e-6 else (1.0, 0.0, 0.0)
            y = cross(z, x)
        else:
            y = clean(vecnum(up))
            d = dot(y, z)
            y = tuple(a - d * b for a, b in zip(y, z))
            y = norm(y)
        self.z, self.y = clean(z), clean(y)
        self.x = clean(cross(self.y, self.z))

    def point(self, x=0, y=0, z=0):
        return tuple(lin((self.x[i], self.y[i], self.z[i], 1), (asE(x), asE(y), asE(z), self.o[i])) for i in range(3))

    def move(self, x=0, y=0, z=0):
        return Frame(self.point(x, y, z), self.z, self.y)

    def offset(self, d):
        return self.move(0, 0, d)

    def turn(self, rx=0, ry=0, rz=0):
        R = rotmat(rx, ry, rz)
        ax = [matvec(self.cols(), R[i]) for i in range(3)]       # (x, y, z) after
        # columns of (self.axes @ R): new x = x*R00 + y*R10 + z*R20 ...
        M = self.axes_matrix()
        N = matmul(M, R)
        return Frame(self.o, (N[0][2], N[1][2], N[2][2]), (N[0][1], N[1][1], N[2][1]))

    def axes_matrix(self):
        return [[self.x[r], self.y[r], self.z[r]] for r in range(3)]

    def cols(self):
        return (self.x, self.y, self.z)


def matmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def matvec(cols, row):
    return row


def rotmat(rx, ry, rz):
    rx, ry, rz = (math.radians(float(a.v if isE(a) else a)) for a in (rx, ry, rz))
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    Ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    Rz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    return matmul(matmul(Rz, Ry), Rx)


WORLD = lambda: Frame((0, 0, 0))


class Frames(list):
    pass


def trig(fn, a):
    a = asE(a)
    if a.t.lstrip('-').replace('.', '', 1).isdigit():
        v = getattr(math, fn)(math.radians(a.v))
        return C(round(v, 12))
    return E('%s(%s)' % (fn, a.t), getattr(math, fn)(math.radians(a.v)))


class ArcRun:
    def __init__(self, c, r, start, end):
        self.c, self.r, self.start, self.end = (asE(c[0]), asE(c[1])), asE(r), asE(start), asE(end)
        self.ccw = self.end.v > self.start.v

    def pt(self, a):
        return (add(self.c[0], mul(self.r, trig('cos', a))), add(self.c[1], mul(self.r, trig('sin', a))))

    def ends(self):
        return self.pt(self.start), self.pt(self.end)


# ---------------------------------------------------------------------------------------------------------------- profiles
class Loop:
    """A closed outline in a profile's own plane: ents = [('line', a, b) | ('arc', c, a, b, ccw_from_a_to_b) | ('circle', c, r)], points are (E, E)."""
    def __init__(self, kind, ents, info=None):
        self.kind, self.ents, self.info = kind, ents, info or {}


class Profile:
    def __init__(self, loops, sub=None):
        self.loops = loops      # outer first; later loops are holes


def rect_loop(w, d, r=None, ch=None):
    w, d = asE(w), asE(d)
    hw, hd = div(w, C(2)), div(d, C(2))
    corners = [(neg(hw), neg(hd)), (hw, neg(hd)), (hw, hd), (neg(hw), hd)]
    rv = float(r.v if isE(r) else (r or 0))
    cv = float(ch.v if isE(ch) else (ch or 0))
    if rv <= 0 and cv <= 0:
        ents = [('line', corners[i], corners[(i + 1) % 4]) for i in range(4)]
        return Loop('rect', ents, {'w': w, 'd': d, 'corners': corners})
    return poly_loop([(c[0], c[1]) for c in corners], r, ch)


def poly_loop(pts, fillet=0, chamfer=0):
    """pts: list of (E,E). fillet/chamfer: E/number or list per point. Corners between two lines are rounded or cut."""
    n = len(pts)
    fil = fillet if isinstance(fillet, list) else [fillet] * n
    cha = chamfer if isinstance(chamfer, list) else [chamfer] * n
    P = [(asE(a).v, asE(b).v) for a, b in pts]
    out = []   # list of corner treatment: (kind, p_in(E,E), p_out(E,E), centre|None)
    for i in range(n):
        p, a, b = P[i], P[i - 1], P[(i + 1) % n]
        f = float(fil[i].v if isE(fil[i]) else fil[i] or 0)
        c = float(cha[i].v if isE(cha[i]) else cha[i] or 0)
        if f <= 0 and c <= 0:
            out.append(('pt', pts[i], pts[i], None, None))
            continue
        va, vb = (a[0] - p[0], a[1] - p[1]), (b[0] - p[0], b[1] - p[1])
        la, lb = math.hypot(*va), math.hypot(*vb)
        ua, ub = (va[0] / la, va[1] / la), (vb[0] / lb, vb[1] / lb)
        cosang = max(-1.0, min(1.0, ua[0] * ub[0] + ua[1] * ub[1]))
        ang = math.acos(cosang)
        if ang < 1e-6 or abs(ang - math.pi) < 1e-6:
            out.append(('pt', pts[i], pts[i], None, None))
            continue
        if f > 0:
            t = f / math.tan(ang / 2)
            t = min(t, la / 2, lb / 2) if t > min(la, lb) / 2 + 1e-9 else t   # clamp to fit
            r = t * math.tan(ang / 2)
            pin = (p[0] + ua[0] * t, p[1] + ua[1] * t)
            pout = (p[0] + ub[0] * t, p[1] + ub[1] * t)
            bis = (ua[0] + ub[0], ua[1] + ub[1])
            bl = math.hypot(*bis)
            dist = r / math.sin(ang / 2)
            cen = (p[0] + bis[0] / bl * dist, p[1] + bis[1] / bl * dist)
            out.append(('arc', (C(pin[0]), C(pin[1])), (C(pout[0]), C(pout[1])), (C(cen[0]), C(cen[1])), None))
        else:
            t = min(c, la / 2, lb / 2)
            pin = (p[0] + ua[0] * t, p[1] + ua[1] * t)
            pout = (p[0] + ub[0] * t, p[1] + ub[1] * t)
            out.append(('cut', (C(pin[0]), C(pin[1])), (C(pout[0]), C(pout[1])), None, None))
    ents = []
    for i in range(n):
        kind, pin, pout, cen, _ = out[i]
        nxt = out[(i + 1) % n]
        # the straight run from this corner's out point to the next corner's in point
        ents_corner = None
        if kind == 'arc':
            ents.append(('arc', cen, pin, pout))
        elif kind == 'cut':
            ents.append(('line', pin, pout))
        ents.append(('line', pout, nxt[1]))
    # drop zero-length runs
    ents = [e for e in ents if not (e[0] == 'line' and abs(e[1][0].v - e[2][0].v) < 1e-9 and abs(e[1][1].v - e[2][1].v) < 1e-9)]
    return Loop('poly', ents, {'pts': pts})


def circle_loop(d):
    d = asE(d)
    return Loop('circle', [('circle', (C(0), C(0)), div(d, C(2)))], {'d': d})


def slot_loop(l, d):
    l, d = asE(l), asE(d)
    if l.v <= d.v:
        return circle_loop(d)
    c = div(sub(l, d), C(2))
    r = div(d, C(2))
    top, bot = (c, r), (neg(c), r)
    ents = [('line', (neg(c), neg(r)), (c, neg(r))), ('arc', (c, C(0)), (c, neg(r)), (c, r)), ('line', (c, r), (neg(c), r)), ('arc', (neg(c), C(0)), (neg(c), r), (neg(c), neg(r)))]
    return Loop('slot', ents, {'l': l, 'd': d})


# ---------------------------------------------------------------------------------------------------------------- solids
class Solid:
    def __init__(self, name, profile, h, both=False, h2=None, taper=None):
        self.name, self.profile, self.h, self.both, self.h2, self.taper = name, profile, asE(h), both, h2, taper
        self.kind = 'extrude'
        self.frame = WORLD()
        self.tr = [C(0), C(0), C(0)]          # translation set by at()
        self.rot = [0.0, 0.0, 0.0]
        self.base = WORLD()                   # frame given by on=
        self.fid = None
        self.bb = None                        # world AABB of what is built (lo, hi) of E-less floats

    def lo_hi_local(self):
        zlo = -self.h.v / 2 if self.both else -(self.h2.v if self.h2 is not None else 0)
        zhi = self.h.v / 2 if self.both else self.h.v
        return zlo, zhi


def solid_frame(s):
    b = s.base
    o = b.point(s.tr[0], s.tr[1], s.tr[2])
    R = rotmat(*s.rot)
    M = matmul(b.axes_matrix(), R)
    return Frame(o, (M[0][2], M[1][2], M[2][2]), (M[0][1], M[1][1], M[2][1]))


class SphereSolid(Solid):
    def __init__(self, name, d):
        Solid.__init__(self, name, Profile([]), C(0))
        self.kind = 'sphere'
        self.d = asE(d)


class Revolve(Solid):
    def __init__(self, name, profile, angle=360):
        Solid.__init__(self, name, profile, C(0))
        self.kind = 'revolve'
        self.angle = angle


# ---------------------------------------------------------------------------------------------------------------- converter
class Conv:
    def __init__(self, src, name='sand3d program'):
        self.tree = ast.parse(src)
        self.name = name
        self.env = {}
        self.vars = []
        self.feats = []
        self.n = 0
        self.cache_planes = {}
        self.units_ok = True
        self.root = None
        self.local = None
        self.join_shift = None
        self.idpre = ''
        self.idbase = 0
        self.names = {}

    def set_root(self, s):
        pass

    def sh(self, p):
        if self.local is None:
            return tuple(asE(c) for c in p)
        o, ax = self.local            # world -> target-local: R^T (p - o)
        d = tuple(sub(p[i], o[i]) for i in range(3))
        return tuple(lin(ax[k], d) for k in range(3))

    def shv(self, v):
        if self.local is None:
            return v
        ax = self.local[1]
        return tuple(sum(ax[k][i] * v[i] for i in range(3)) for k in range(3))

    def shf(self, fr):
        if self.local is None:
            return fr
        return Frame(self.sh(fr.o), self.shv(fr.z), self.shv(fr.y))

    def want_place(self, target):
        if self.join_shift is None and isinstance(target, Solid):
            f = solid_frame(target)
            ident = all(abs(f.o[i].v) < 1e-9 for i in range(3)) and f.z == (0.0, 0.0, 1.0) and f.y == (0.0, 1.0, 0.0)
            if not ident:
                self.join_shift = (tuple(f.o), (f.x, f.y, f.z))

    def fid(self):
        self.n += 1
        if self.idbase:
            return 'F%d' % (self.idbase + self.n)
        return '%sF%d' % (self.idpre, self.n)

    # ---------------------------------------------------------------------- expression evaluation
    def ev(self, node, env=None):
        try:
            return self._ev(node, env)
        except Unsupported as e:
            if not hasattr(e, 'line'):
                e.line = getattr(node, 'lineno', 0)
            raise

    def _ev(self, node, env=None):
        env = self.env if env is None else env
        if isinstance(node, ast.Constant):
            v = node.value
            if isinstance(v, bool) or v is None or isinstance(v, str):
                return v
            return C(v)
        if isinstance(node, ast.Name):
            if node.id in env:
                return env[node.id]
            raise Unsupported('unknown name %s' % node.id)
        if isinstance(node, (ast.Tuple, ast.List)):
            return [self.ev(e, env) for e in node.elts]
        if isinstance(node, ast.UnaryOp):
            a = self.ev(node.operand, env)
            if isinstance(node.op, ast.USub):
                return neg(a) if isE(a) else [neg(x) for x in a]
            if isinstance(node.op, ast.UAdd):
                return a
            raise Unsupported('unary op')
        if isinstance(node, ast.BinOp):
            a, b = self.ev(node.left, env), self.ev(node.right, env)
            if isinstance(a, str) or isinstance(b, str):
                if isinstance(node.op, ast.Add):
                    return self.sfmt(a) + self.sfmt(b)
                if isinstance(node.op, ast.Mod) and isinstance(a, str):
                    vals = b if isinstance(b, list) else [b]
                    out, k = '', 0
                    import re as _re
                    for part in _re.split(r'(%[sd])', a):
                        if part in ('%s', '%d'):
                            v = vals[k]; k += 1
                            out += self.sfmt(C(int(asE(v).v)) if part == '%d' and not isinstance(v, str) else v)
                        else:
                            out += part
                    return out
                raise Unsupported('string operator')
            if isinstance(a, list) and isinstance(node.op, ast.Mult) and isE(b):
                return [mul(x, b) for x in a]
            if isinstance(a, list) and isinstance(b, list) and isinstance(node.op, (ast.Add, ast.Sub)):
                f = add if isinstance(node.op, ast.Add) else sub
                return [f(x, y) for x, y in zip(a, b)]
            if isinstance(a, list) and isinstance(node.op, ast.Add):
                return a + b
            if isinstance(a, list) and isinstance(node.op, ast.Mult) and isinstance(node.right, ast.Constant):
                return a * int(b.v)
            op = type(node.op)
            if isinstance(a, Profile) and isinstance(b, Profile):
                if op is ast.Sub:
                    return Profile(list(a.loops) + list(b.loops))      # b becomes holes of a (outer loop first)
                raise Unsupported('profile operator')
            if op is ast.Add: return add(a, b)
            if op is ast.Sub: return sub(a, b)
            if op is ast.Mult: return mul(a, b)
            if op is ast.Div: return div(a, b)
            if op is ast.FloorDiv: return C(math.floor(asE(a).v / asE(b).v))
            if op is ast.Mod: return E('mod(%s,%s)' % (asE(a).t, asE(b).t), asE(a).v % asE(b).v)
            if op is ast.Pow:
                return E('(%s)^(%s)' % (asE(a).t, asE(b).t), asE(a).v ** asE(b).v)
            raise Unsupported('operator %s' % op.__name__)
        if isinstance(node, ast.Attribute):
            return self.attr(node, env)
        if isinstance(node, ast.Subscript):
            base = self.ev(node.value, env)
            if isinstance(node.slice, ast.Slice):
                lo = int(asE(self.ev(node.slice.lower, env)).v) if node.slice.lower is not None else None
                hi = int(asE(self.ev(node.slice.upper, env)).v) if node.slice.upper is not None else None
                return list(base)[lo:hi]
            idx = self.ev(node.slice, env)
            if isinstance(base, (list, tuple)) and isE(idx):
                return base[int(idx.v)]
            raise Unsupported('subscript')
        if isinstance(node, ast.Call):
            return self.call(node, env)
        if isinstance(node, ast.JoinedStr):
            out = ''
            for v in node.values:
                out += v.value if isinstance(v, ast.Constant) else self.sfmt(self.ev(v.value, env))
            return out
        if isinstance(node, ast.Lambda):
            return ('lambda', node, dict(env))
        if isinstance(node, ast.IfExp):
            c = self.cond(node.test, env)
            return self.ev(node.body if c else node.orelse, env)
        if isinstance(node, ast.ListComp):
            out = []
            def gen(i, e2):
                if i == len(node.generators):
                    out.append(self.ev(node.elt, e2)); return
                g = node.generators[i]
                for item in self.ev(g.iter, e2):
                    e3 = dict(e2); self.bind(g.target, item, e3)
                    if all(self.cond(c, e3) for c in g.ifs):
                        gen(i + 1, e3)
            gen(0, dict(env))
            return out
        raise Unsupported('expression %s' % type(node).__name__)

    def evargs(self, args, env):
        out = []
        for a in args:
            if isinstance(a, ast.Starred):
                out.extend(self.ev(a.value, env))
            else:
                out.append(self.ev(a, env))
        return out

    def sfmt(self, v):
        if isinstance(v, str):
            return v
        v = asE(v).v
        return str(int(v)) if float(v).is_integer() else repr(v)

    def cond(self, node, env):
        if isinstance(node, ast.BoolOp):
            vals = [self.cond(v, env) for v in node.values]
            return all(vals) if isinstance(node.op, ast.And) else any(vals)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return not self.cond(node.operand, env)
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            a0, b0 = self.ev(node.left, env), self.ev(node.comparators[0], env)
            if isinstance(node.ops[0], (ast.In, ast.NotIn)):
                inn = any((x == a0) if isinstance(a0, str) else (not isinstance(x, str) and abs(asE(x).v - asE(a0).v) < 1e-12) for x in b0)
                return inn if isinstance(node.ops[0], ast.In) else not inn
            if isinstance(a0, str) or isinstance(b0, str):
                return (a0 == b0) if isinstance(node.ops[0], ast.Eq) else (a0 != b0)
            a, b = asE(a0).v, asE(b0).v
            return {ast.Lt: a < b, ast.Gt: a > b, ast.LtE: a <= b, ast.GtE: a >= b, ast.Eq: a == b, ast.NotEq: a != b}[type(node.ops[0])]
        v = self.ev(node, env)
        return bool(asE(v).v) if isE(v) else bool(v)

    def bind(self, target, val, env):
        if isinstance(target, ast.Name):
            env[target.id] = val
        elif isinstance(target, (ast.Tuple, ast.List)):
            for t, v in zip(target.elts, val):
                self.bind(t, v, env)
        else:
            raise Unsupported('assignment target')

    def attr(self, node, env):
        if isinstance(node.value, ast.Name) and node.value.id == 'math':
            if node.attr == 'pi':
                return E('pi', math.pi)
            raise Unsupported('math.%s' % node.attr)
        base = self.ev(node.value, env)
        a = node.attr
        if isinstance(base, Frame):
            if a == 'origin':
                return list(base.o)
            if a in ('x', 'y', 'z', 'normal'):
                return [C(c) for c in getattr(base, 'z' if a == 'normal' else a)]
        raise Unsupported('attribute .%s' % a)

    # ---------------------------------------------------------------------- calls
    def call(self, node, env):
        f = node.func
        kw = {k.arg: k.value for k in node.keywords}
        if isinstance(f, ast.Attribute):
            if isinstance(f.value, ast.Name) and f.value.id == 'math':
                return self.mathcall(f.attr, self.evargs(node.args, env))
            if isinstance(f.value, ast.Name) and f.value.id == 's3d':
                return self.s3d(f.attr, node.args, kw, env)
            base = self.ev(f.value, env)
            return self.method(base, f.attr, self.evargs(node.args, env), {k: self.ev(v, env) for k, v in kw.items()})
        if isinstance(f, ast.Name):
            if f.id in env and isinstance(env[f.id], tuple) and env[f.id][0] == 'lambda':
                _, lam, cenv = env[f.id]
                e2 = dict(cenv); e2.update(env)
                for n_, a_ in zip([x.arg for x in lam.args.args], self.evargs(node.args, env)):
                    e2[n_] = a_
                return self.ev(lam.body, e2)
            if f.id in env and isinstance(env[f.id], tuple) and env[f.id][0] == 'fn':
                return self.user_call(env[f.id][1], self.evargs(node.args, env), {k: self.ev(v, env) for k, v in kw.items()}, env[f.id][2])
            if f.id in env and isinstance(env[f.id], ast.FunctionDef):
                return self.user_call(env[f.id], self.evargs(node.args, env), {k: self.ev(v, env) for k, v in kw.items()})
            args = self.evargs(node.args, env)
            if f.id == 'int': return C(int(asE(args[0]).v))
            if f.id == 'float': return args[0]
            if f.id == 'abs': return E('abs(%s)' % asE(args[0]).t, abs(asE(args[0]).v))
            if f.id in ('min', 'max'):
                vals = args if len(args) > 1 else args[0]
                best = (min if f.id == 'min' else max)(vals, key=lambda x: asE(x).v)
                return E('%s(%s)' % (f.id, ','.join(asE(x).t for x in vals)), asE(best).v)
            if f.id == 'enumerate': return [[C(i), x] for i, x in enumerate(args[0])]
            if f.id == 'zip': return [list(z) for z in zip(*args)]
            if f.id == 'reversed': return list(reversed(args[0]))
            if f.id == 'str': return self.sfmt(args[0])
            if f.id == 'range':
                a = [int(asE(x).v) for x in args]
                return [C(i) for i in range(*a)]
            if f.id == 'len': return C(len(args[0]))
            if f.id == 'round': return C(round(asE(args[0]).v))
            if f.id in ('list', 'tuple'): return list(args[0])
            if f.id == 'sum':
                t = C(0)
                for x in args[0]: t = add(t, x)
                return t
            raise Unsupported('builtin %s' % f.id)
        raise Unsupported('call form')

    def mathcall(self, name, a):
        x = asE(a[0]) if a and not isinstance(a[0], list) else None
        if name == 'sqrt': return E('sqrt(%s)' % x.t, math.sqrt(x.v))
        if name == 'radians': return E('(%s)*pi/180' % x.t, math.radians(x.v))
        if name == 'degrees': return E('(%s)*180/pi' % x.t, math.degrees(x.v))
        if name in ('sin', 'cos', 'tan'):
            return E('%s((%s)*180/pi)' % (name, x.t), getattr(math, name)(x.v))
        if name == 'dist':
            p, q = a[0], a[1]
            v = math.sqrt(sum((asE(x).v - asE(y).v) ** 2 for x, y in zip(p, q)))
            return E('sqrt(%s)' % '+'.join('((%s)-(%s))^2' % (asE(x).t, asE(y).t) for x, y in zip(p, q)), v)
        if name == 'hypot': return E('hypot(%s,%s)' % (x.t, asE(a[1]).t), math.hypot(x.v, asE(a[1]).v))
        if name == 'atan2': return E('atan2(%s,%s)*pi/180' % (x.t, asE(a[1]).t), math.atan2(x.v, asE(a[1]).v))
        if name in ('floor', 'ceil'): return C(getattr(math, name)(x.v))
        if name in ('asin', 'acos', 'atan'): return E('%s(%s)*pi/180' % (name, x.t), getattr(math, name)(x.v))
        raise Unsupported('math.%s' % name)

    def method(self, base, name, args, kw):
        if isinstance(base, Frame):
            if name == 'move': return base.move(kw.get('x', args[0] if len(args) > 0 else 0), kw.get('y', args[1] if len(args) > 1 else 0), kw.get('z', args[2] if len(args) > 2 else 0))
            if name == 'offset': return base.offset(args[0])
            if name == 'turn': return base.turn(kw.get('rx', args[0] if args else 0), kw.get('ry', args[1] if len(args) > 1 else 0), kw.get('rz', args[2] if len(args) > 2 else 0))
            if name == 'point':
                return list(base.point(*(args + [0, 0, 0])[:3]))
        if isinstance(base, Frames):
            if name == 'move': return Frames([f.move(kw.get('x', 0), kw.get('y', 0), kw.get('z', 0)) for f in base])
            if name == 'turn': return Frames([f.turn(kw.get('rx', 0), kw.get('ry', 0), kw.get('rz', 0)) for f in base])
            if name == 'offset': return Frames([f.offset(args[0]) for f in base])
        if isinstance(base, Solid):
            if name == 'face':
                return self.face(base, args[0])
        if isinstance(base, list) and name == 'append':
            base.append(args[0]); return None
        if isinstance(base, list) and name == 'extend':
            base.extend(args[0]); return None
        raise Unsupported('method %s' % name)

    def user_call(self, fn, args, kw, cenv=None):
        e2 = dict(self.env)
        if cenv:
            e2.update(cenv)
        names = [a.arg for a in fn.args.args]
        for n_, v in zip(names, args):
            e2[n_] = v
        for k, v in kw.items():
            e2[k] = v
        defaults = fn.args.defaults
        for n_, d in zip(names[len(names) - len(defaults):], defaults):
            if n_ not in e2:
                e2[n_] = self.ev(d, e2)
        ret = self.run_body(fn.body, e2)
        return ret

    def run_body(self, body, env):
        for s in body:
            if isinstance(s, ast.Return):
                return self.ev(s.value, env) if s.value is not None else None
            r = self.stmt(s, env)
            if r is not None:
                return r
        return None

    # ---------------------------------------------------------------------- s3d verbs
    def s3d(self, verb, args, kw, env):
        A = self.evargs(args, env)
        K = {k: self.ev(v, env) for k, v in kw.items()}
        g = lambda i, k, d=None: A[i] if len(A) > i else K.get(k, d)
        s = lambda x: x if isinstance(x, str) else None
        if verb == 'box':
            return Solid(s(A[0]), Profile([rect_loop(A[1], A[2])]), A[3])
        if verb == 'cylinder':
            return Solid(s(A[0]), Profile([circle_loop(A[1])]), A[2])
        if verb == 'tube':
            return Solid(s(A[0]), Profile([circle_loop(A[1]), circle_loop(A[2])]), A[3])
        if verb == 'cone':
            d, h, d2 = A[1], A[2], g(3, 'd2', C(0))
            pts = [(C(0), C(0)), (div(d, C(2)), C(0))]
            if asE(d2).v != 0:
                pts.append((div(d2, C(2)), h))
            pts.append((C(0), h))
            return Revolve(s(A[0]), Profile([poly_loop(pts)]))
        if verb == 'rect':
            return Profile([rect_loop(A[0], A[1], g(2, 'r', C(0)), K.get('chamfer', C(0)))])
        if verb == 'circle':
            return Profile([circle_loop(A[0])])
        if verb == 'slot':
            return Profile([slot_loop(A[0], A[1])])
        if verb == 'polygon':
            n, d = int(asE(A[0]).v), asE(A[1])
            pts = [(mul(div(d, C(2)), C(math.cos(2 * math.pi * i / n))), mul(div(d, C(2)), C(math.sin(2 * math.pi * i / n)))) for i in range(n)]
            return Profile([poly_loop(pts)])
        if verb == 'arc':
            if 'through' in K or 'to' in K:
                raise Unsupported('arc through/to')
            return ArcRun(K.get('center', A[0] if A else [C(0), C(0)]), K.get('r', A[1] if len(A) > 1 else C(1)), K.get('start', A[2] if len(A) > 2 else C(0)), K.get('end', A[3] if len(A) > 3 else C(360)))
        if verb == 'delete':
            return None
        if verb == 'transform':
            return self.transform(A[0], K)
        if verb == 'copy':
            if isinstance(A[0], Solid):
                return self.clone(A[0])
            raise Unsupported('copy of this')
        if verb == 'poly':
            return Profile([self.poly_profile(A[0], g(1, 'fillet', C(0)), K.get('chamfer', C(0)))])
        if verb == 'extrude':
            prof = A[1]
            if not isinstance(prof, Profile):
                raise Unsupported('extrude of a non-profile')
            if 'until' in K:
                raise Unsupported('extrude until')
            sol = Solid(s(A[0]), prof, g(2, 'h'), both=bool(K.get('both')), h2=K.get('h2'), taper=K.get('taper'))
            if K.get('twist') is not None and asE(K['twist']).v:
                raise Unsupported('extrude twist')
            if K.get('on') is not None:
                sol.base = self.one_frame(K['on'])
            return sol
        if verb == 'revolve':
            prof = A[1]
            if isinstance(prof, list):
                prof = Profile([self.poly_with_arcs(prof)]) if any(isinstance(q, ArcRun) for q in prof) else Profile([poly_loop([(asE(q[0]), asE(q[1])) for q in prof])])
            return Revolve(s(A[0]), prof, g(2, 'angle', C(360)))
        if verb == 'Frame':
            o = K.get('origin', A[0] if A else [C(0), C(0), C(0)])
            return Frame(o, K.get('normal', A[1] if len(A) > 1 else (0, 0, 1)), K.get('up', A[2] if len(A) > 2 else None))
        if verb == 'grid':
            nx = int(asE(A[0]).v)
            ny = int(asE(g(1, 'ny', C(1))).v)
            px, py = g(2, 'px', C(0)), g(3, 'py', C(0))
            if K.get('stagger'):
                raise Unsupported('grid stagger')
            base = self.one_frame(K['on']) if K.get('on') is not None else WORLD()
            out = Frames()
            for j in range(ny):
                for i in range(nx):
                    out.append(base.move(mul(C(i - (nx - 1) / 2), px), mul(C(j - (ny - 1) / 2), py), 0))
            return out
        if verb == 'ring':
            n, r = int(asE(A[0]).v), A[1]
            start = g(2, 'start', C(0))
            angle = g(3, 'angle', C(360))
            base = self.one_frame(K['on']) if K.get('on') is not None else WORLD()
            step = asE(angle).v / n if abs(asE(angle).v - 360) < 1e-9 else (asE(angle).v / (n - 1) if n > 1 else 0)
            out = Frames()
            for k in range(n):
                a = math.radians(asE(start).v + step * k)
                radial = tuple(base.x[i] * math.cos(a) + base.y[i] * math.sin(a) for i in range(3))
                org = tuple(add(base.o[i], mul(C(radial[i]), asE(r))) for i in range(3))
                out.append(Frame(org, base.z, cross(base.z, radial)))
            return out
        if verb == 'at':
            return self.at(A[0], K, A[1:])
        if verb in ('join', 'cut', 'intersect'):
            return self.boolean(verb, A)
        if verb == 'hole':
            return self.hole(A, K)
        if verb == 'pocket':
            return self.pocket(A, K)
        if verb in ('chamfer', 'fillet'):
            return self.bevel(verb, A, K)
        if verb == 'soften':
            if K.get('angle') is not None and asE(K['angle']).v < 5:
                raise Unsupported('soften with a tiny angle')
            return self.bevel('fillet', [A[0], A[1]], {'edges': 'sharp'})
        raise Unsupported('verb %s' % verb)

    def poly_profile(self, pts, fillet, chamfer):
        if any(isinstance(p, ArcRun) for p in pts):
            return self.poly_with_arcs(pts)
        P = []
        for p in pts:
            if not isinstance(p, list) or len(p) != 2:
                raise Unsupported('poly with splines')
            P.append((asE(p[0]), asE(p[1])))
        return poly_loop(P, fillet, chamfer)

    def poly_with_arcs(self, items):
        ents, cur, first = [], None, None
        def same(a, b):
            return abs(a[0].v - b[0].v) < 1e-9 and abs(a[1].v - b[1].v) < 1e-9
        for it in items:
            if isinstance(it, ArcRun):
                a, b = it.ends()
                if cur is not None and not same(cur, a):
                    ents.append(('line', cur, a))
                if first is None:
                    first = a
                ents.append(('arc', it.c, a, b) if it.ccw else ('arc', it.c, b, a))
                cur = b
            else:
                p = (asE(it[0]), asE(it[1]))
                if cur is not None and not same(cur, p):
                    ents.append(('line', cur, p))
                if first is None:
                    first = p
                cur = p
        if not same(cur, first):
            ents.append(('line', cur, first))
        return Loop('poly', ents, {})

    def one_frame(self, x):
        if isinstance(x, Frame):
            return x
        if isinstance(x, Frames) and len(x) == 1:
            return x[0]
        raise Unsupported('frame expected')

    def face(self, s, which):
        if not isinstance(s, Solid) or s.kind != 'extrude':
            raise Unsupported('face of this solid')
        f = solid_frame(s)
        zlo, zhi = s.lo_hi_local()
        if which == 'top':
            return Frame(f.point(0, 0, add(s.h, C(0)) if not s.both else div(s.h, C(2))), f.z, f.y)
        if which == 'bottom':
            base = C(0) if not s.both else neg(div(s.h, C(2)))
            return Frame(f.point(0, 0, base), tuple(-c for c in f.z), f.y if False else cross(f.z, f.x) and tuple(-c for c in f.y) if False else f.y)
        raise Unsupported('face %s' % which)

    # ---------------------------------------------------------------------- placement
    def at(self, ob, K, rest):
        if isinstance(ob, list):
            return [self.at(o, K, rest) for o in ob]
        if not isinstance(ob, Solid):
            raise Unsupported('at on %s' % type(ob).__name__)
        if ob.fid is not None:
            raise Unsupported('at on something already built')
        if K.get('anchor') is not None or K.get('scale') is not None:
            raise Unsupported('at anchor/scale')
        on = K.get('on')
        if isinstance(on, (list, tuple)) and not isinstance(on, Frames):
            on = Frames([self.as_frame(x) for x in on])
        if isinstance(on, Frames):
            out = []
            for f in on:
                c = self.clone(ob)
                self.place(c, K, f)
                out.append(c)
            return out
        self.place(ob, K, self.one_frame(on) if on is not None else None)
        return ob

    def transform(self, ob, K):
        if K.get('mirror') is not None:
            raise Unsupported('transform mirror')
        if isinstance(ob, list):
            return [self.transform(o, K) for o in ob]
        if not isinstance(ob, Solid):
            raise Unsupported('transform of this')
        if ob.fid is not None:
            raise Unsupported('transform of something already built')
        rx, ry, rz = (asE(K.get(k, C(0))).v for k in ('rx', 'ry', 'rz'))
        if rx or ry or rz:
            R = rotmat(rx, ry, rz)
            b = ob.base
            o2 = tuple(lin(R[i], b.o) for i in range(3))
            ax = matmul(R, b.axes_matrix())
            ob.base = Frame(o2, (ax[0][2], ax[1][2], ax[2][2]), (ax[0][1], ax[1][1], ax[2][1]))
        for i, k in enumerate('xyz'):
            if K.get(k) is not None:
                ob.base = Frame(tuple(add(ob.base.o[j], asE(K[k])) if j == i else ob.base.o[j] for j in range(3)), ob.base.z, ob.base.y)
        return ob

    def clone(self, s):
        c = SphereSolid(s.name, s.d) if s.kind == 'sphere' else Revolve(s.name, s.profile, s.angle) if s.kind == 'revolve' else Solid(s.name, s.profile, s.h, s.both, s.h2, s.taper)
        c.tr, c.rot, c.base = list(s.tr), list(s.rot), s.base
        return c

    def place(self, ob, K, on):
        if on is not None:
            ob.base = on
        for i, k in enumerate('xyz'):
            if K.get(k) is not None:
                ob.tr[i] = asE(K[k])
        for i, k in enumerate(('rx', 'ry', 'rz')):
            if K.get(k) is not None:
                ob.rot[i] = asE(K[k]).v

    def as_frame(self, x):
        if isinstance(x, Frame):
            return x
        if isinstance(x, list) and len(x) in (2, 3):
            return Frame((x[0], x[1], x[2] if len(x) == 3 else C(0)))
        raise Unsupported('not a frame or point')

    # ---------------------------------------------------------------------- planes and sketches
    def plane_for(self, frame):
        """(plane ref, axis letter, sign, xP, yP) for an axis-aligned frame; builds an offset plane feature when needed."""
        a, sg = axisof(frame.z)
        self._plane_org = None
        if a is None or axisof(frame.y)[0] is None or axisof(frame.x)[0] is None:
            key = ('frame', tuple(round(c.v, 6) for c in frame.o), tuple(round(c, 9) for c in frame.x), tuple(round(c, 9) for c in frame.y))
            self._plane_org = frame.o
            if key in self.cache_planes:
                return self.cache_planes[key], frame.x, frame.y
            fid = self.fid()
            self.feats.append({'type': 'plane', 'id': fid, 'mode': 'frame', 'origin': [round(c.v, 6) for c in frame.o], 'xDir': [round(c, 9) for c in frame.x], 'yDir': [round(c, 9) for c in frame.y], 'visible': False})
            ref = {'kind': 'feature', 'id': fid}
            self.cache_planes[key] = ref
            return ref, frame.x, frame.y
        pid, px, py, pn = PLANES[a]
        ai = 'xyz'.index(a)
        c = frame.o[ai]
        flip = sg < 0
        xP = tuple(-v for v in px) if flip else px
        yP = py
        if abs(c.v) < 1e-12 and not flip:
            return {'kind': 'std', 'id': pid}, xP, yP
        offset = neg(c) if flip else c
        key = (pid, flip, offset.t)
        if key in self.cache_planes:
            return self.cache_planes[key], xP, yP
        fid = self.fid()
        f = {'type': 'plane', 'id': fid, 'mode': 'offset', 'base': {'kind': 'std', 'id': pid}, 'offset': '=' + offset.t, 'visible': False}
        if flip:
            f['flip'] = True
        self.feats.append(f)
        ref = {'kind': 'feature', 'id': fid}
        self.cache_planes[key] = ref
        return ref, xP, yP

    def to_plane(self, frame, a, b, xP, yP):
        """local (a, b) of `frame` -> plane coordinates (u, v) as E."""
        p = frame.point(a, b, 0)
        if getattr(self, '_plane_org', None) is not None:
            p = tuple(sub(p[i], self._plane_org[i]) for i in range(3))
        u = lin(xP, p) if True else None
        v = lin(yP, p)
        return u, v

    def sketch(self, frame, loops, extra_pts=None, axis=False):
        frame = self.shf(frame)
        plane, xP, yP = self.plane_for(frame)
        sid = self.fid()
        pts = [{'id': 'O', 'x': 0, 'y': 0, 'fixed': True}]
        ents, cons = [], []
        info = []   # per entity: (kind, ids, local geometry) for edge picks
        pc = [0]
        ec = [0]
        kc = [0]

        def P(u, v):
            pc[0] += 1
            pid = 'p%d' % pc[0]
            pts.append({'id': pid, 'x': round(u.v, 9), 'y': round(v.v, 9)})
            return pid, u, v

        def K_(kind, refs, value, expr):
            kc[0] += 1
            cons.append({'id': 'k%d' % kc[0], 'type': kind, 'refs': refs, 'value': round(abs(value), 9), 'expr': '=' + expr})

        def pos_cons(pid, u, v):
            K_('hdist', ['O', pid], u.v, 'abs(%s)' % u.t)
            K_('vdist', ['O', pid], v.v, 'abs(%s)' % v.t)

        for loop in loops:
            if loop.kind == 'circle':
                _, c0, r = loop.ents[0]
                u, v = self.to_plane(frame, c0[0], c0[1], xP, yP)
                pid, _, _ = P(u, v)
                ec[0] += 1
                eid = 'e%d' % ec[0]
                ents.append({'type': 'circle', 'id': eid, 'c': pid, 'r': round(r.v, 9)})
                K_('diameter', [eid], 2 * r.v, '2*(%s)' % r.t)
                pos_cons(pid, u, v)
                info.append(('circle', eid, c0, r))
                continue
            if loop.kind == 'rect':
                corners = [self.to_plane(frame, c[0], c[1], xP, yP) for c in loop.info['corners']]
                ids = [P(u, v)[0] for u, v in corners]
                eids = []
                for i in range(4):
                    ec[0] += 1
                    eid = 'e%d' % ec[0]
                    ents.append({'type': 'line', 'id': eid, 'p1': ids[i], 'p2': ids[(i + 1) % 4]})
                    eids.append(eid)
                    info.append(('line', eid, loop.ents[i][1], loop.ents[i][2]))
                # keep each side axis-parallel in the plane when the rectangle is (it is, for axis-aligned frames)
                for i in range(4):
                    du = abs(corners[(i + 1) % 4][0].v - corners[i][0].v)
                    dv = abs(corners[(i + 1) % 4][1].v - corners[i][1].v)
                    if du < 1e-9 or dv < 1e-9:
                        kc[0] += 1
                        cons.append({'id': 'k%d' % kc[0], 'type': 'vertical' if du < 1e-9 else 'horizontal', 'refs': [eids[i]]})
                # size and place by distances from the origin (symbolic)
                for i in (0, 2):
                    pos_cons(ids[i], *corners[i])
                continue
            # general outline: shared points between consecutive entities
            idmap = {}

            def pt_id(pt):
                u, v = self.to_plane(frame, pt[0], pt[1], xP, yP)
                key = (round(u.v, 6), round(v.v, 6))
                if key not in idmap:
                    idmap[key] = P(u, v)[0]
                return idmap[key]
            for e in loop.ents:
                ec[0] += 1
                eid = 'e%d' % ec[0]
                if e[0] == 'line':
                    ents.append({'type': 'line', 'id': eid, 'p1': pt_id(e[1]), 'p2': pt_id(e[2])})
                    info.append(('line', eid, e[1], e[2]))
                else:
                    cen, a, b = e[1], e[2], e[3]
                    # arc is counter-clockwise from p1 to p2 in the PLANE; the plane may mirror the frame
                    ua, va = self.to_plane(frame, a[0], a[1], xP, yP)
                    ub, vb = self.to_plane(frame, b[0], b[1], xP, yP)
                    uc, vc = self.to_plane(frame, cen[0], cen[1], xP, yP)
                    det = dot(xP, frame.x) * dot(yP, frame.y) - dot(xP, frame.y) * dot(yP, frame.x)
                    p1, p2 = (pt_id(a), pt_id(b)) if det > 0 else (pt_id(b), pt_id(a))
                    ents.append({'type': 'arc', 'id': eid, 'c': pt_id(cen), 'p1': p1, 'p2': p2})
                    info.append(('arc', eid, a, b))
        if axis:
            P0, P1 = 'pa', 'pb'
            u0, v0 = self.to_plane(frame, C(0), C(0), xP, yP)
            u1, v1 = self.to_plane(frame, C(0), C(1), xP, yP)
            pts.append({'id': P0, 'x': round(u0.v, 9), 'y': round(v0.v, 9)}); pts.append({'id': P1, 'x': round(u1.v, 9), 'y': round(v1.v, 9)})
            ents.append({'type': 'line', 'id': 'eax', 'p1': P0, 'p2': P1, 'construction': True})
        for ep in (extra_pts or []):
            u, v = self.to_plane(frame, ep[0], ep[1], xP, yP)
            pid, _, _ = P(u, v)
            ec[0] += 1
            ents.append({'type': 'point', 'id': 'e%d' % ec[0], 'p': pid})
            pos_cons(pid, u, v)
        self.feats.append({'type': 'sketch', 'id': sid, 'plane': plane, 'points': pts, 'entities': ents, 'constraints': cons})
        return sid, info

    # ---------------------------------------------------------------------- emitting solids
    def emit(self, s, op):
        if s.fid is not None:
            return
        f = solid_frame(s)
        if s.kind == 'sphere':
            cen = self.sh(f.point(C(0), C(0), div(s.d, C(2))))
            s.fid = self.fid()
            self.names[s.fid] = s.name or 'Sphere'
            self.feats.append({'type': 'sphere', 'id': s.fid, 'name': s.name or 'Sphere', 'op': op, 'center': [round(c.v, 6) for c in cen], 'radius': round(s.d.v / 2, 6)})
            r = s.d.v / 2
            cw = [f.o[i].v + f.z[i] * r for i in range(3)]
            s.bb = [[cw[i] - r for i in range(3)], [cw[i] + r for i in range(3)]]
            s.info = []
            return
        if s.kind == 'revolve':
            return self.emit_revolve(s, op, f)
        sid, info = self.sketch(f, s.profile.loops)
        s.fid = self.fid()
        self.names[s.fid] = s.name or 'Body'
        ex = {'type': 'extrude', 'id': s.fid, 'name': s.name or 'Body', 'op': op, 'sketch': sid}
        if s.both:
            ex.update({'end': 'mid', 'depth': '=' + s.h.t})
        else:
            ex.update({'end': 'blind', 'depth': '=' + s.h.t})
            if s.h2 is not None and asE(s.h2).v:
                raise Unsupported('extrude h2')
        if s.taper is not None and asE(s.taper).v:
            if asE(s.taper).v < 0:
                ex['draft'] = '=-(' + asE(s.taper).t + ')'
                ex['draftOut'] = True
            else:
                ex['draft'] = '=' + asE(s.taper).t
        if op == 'cut':
            ex['flip'] = True
        self.feats.append(ex)
        s.info = info
        s.bb = self.aabb(s, f)

    def aabb(self, s, f):
        zlo, zhi = s.lo_hi_local()
        pts = []
        for loop in s.profile.loops[:1]:
            for e in loop.ents:
                if e[0] == 'circle':
                    r = e[2].v
                    for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r)):
                        pts.append((e[1][0].v + dx, e[1][1].v + dy))
                else:
                    for q in e[1:]:
                        if isinstance(q, tuple) and len(q) == 2 and isE(q[0]):
                            pts.append((q[0].v, q[1].v))
        out = [[1e18] * 3, [-1e18] * 3]
        for (a, b) in pts:
            for z in (zlo, zhi):
                w = [sum(c * d for c, d in zip((f.x[i], f.y[i], f.z[i], 1), (a, b, z, f.o[i].v))) for i in range(3)]
                for i in range(3):
                    out[0][i] = min(out[0][i], w[i]); out[1][i] = max(out[1][i], w[i])
        return out

    def emit_revolve(self, s, op, f):
        a, sg = axisof(f.z)
        ay, _ = axisof(f.y)
        ax_, _ = axisof(f.x)
        if a is None or ay is None or ax_ is None or len(s.profile.loops) != 1:
            raise Unsupported('revolve placement')
        # sketch plane through the axis, spanned by the solid's radial x and its axis z: normal = -y
        G = Frame(f.o, tuple(-c for c in f.y), f.z)
        sid, info = self.sketch(G, s.profile.loops, axis=True)
        s.fid = self.fid()
        self.names[s.fid] = s.name or 'Body'
        self.feats.append({'type': 'revolve', 'id': s.fid, 'name': s.name or 'Body', 'op': op, 'sketch': sid, 'axis': 'eax', 'angle': '=' + asE(s.angle).t})
        loop = s.profile.loops[0]
        qs = []
        for e in loop.ents:
            for q in e[1:]:
                if isinstance(q, tuple) and len(q) == 2 and isE(q[0]):
                    qs.append((q[0].v, q[1].v))
        rmax = max(abs(q[0]) for q in qs)
        zl, zh = min(q[1] for q in qs), max(q[1] for q in qs)
        pts = []
        for x in (-rmax, rmax):
            for y in (-rmax, rmax):
                for z in (zl, zh):
                    pts.append([f.o[i].v + f.x[i] * x + f.y[i] * y + f.z[i] * z for i in range(3)])
        s.bb = [[min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]]
        s.info = []

    # ---------------------------------------------------------------------- booleans
    def flat(self, xs):
        out = []
        for x in xs:
            if isinstance(x, list):
                out.extend(self.flat(x))
            else:
                out.append(x)
        return out

    def merge_bb(self, a, b):
        if a is None: return b
        if b is None: return a
        return [[min(a[0][i], b[0][i]) for i in range(3)], [max(a[1][i], b[1][i]) for i in range(3)]]

    def boolean(self, verb, A):
        target = A[0]
        if not isinstance(target, Solid):
            raise Unsupported('%s target' % verb)
        self.set_root(target)
        self.emit(target, 'add')
        for o in self.flat(A[1:]):
            if not isinstance(o, Solid):
                raise Unsupported('%s operand' % verb)
            if verb == 'intersect':
                raise Unsupported('intersect')
            if verb == 'join':
                self.want_place(target)
            if verb == 'cut' and o.kind == 'extrude' and o.fid is None and target.bb is not None:
                tb = self.aabb(o, solid_frame(o))
                if any(tb[0][i] >= target.bb[1][i] - 1e-9 or tb[1][i] <= target.bb[0][i] + 1e-9 for i in range(3)):
                    continue          # the tool misses the body: Sand3D cuts nothing
            self.emit(o, 'add' if verb == 'join' else 'cut')
            if verb == 'join':
                target.bb = self.merge_bb(target.bb, o.bb)
                target.parts = getattr(target, 'parts', []) + [o]
        return target

    # ---------------------------------------------------------------------- holes and pockets
    def frames_of(self, on, ob):
        if on is None:
            on = [C(0), C(0)]
        if isinstance(on, Frame):
            return [on]
        if isinstance(on, Frames):
            return list(on)
        if isinstance(on, list):
            if on and isE(on[0]):
                return [self.as_frame(on)]
            return [self.as_frame(x) for x in on]
        raise Unsupported('hole on= form')

    def entry_frame(self, ob, fr, point_like):
        """The frame on the plane where the hole's axis enters the part (AABB along the frame's normal)."""
        a, sg = axisof(fr.z)
        if a is None:
            raise Unsupported('hole frame not axis-aligned')
        ai = 'xyz'.index(a)
        bb = ob.bb
        top = bb[1][ai] if sg > 0 else bb[0][ai]
        o = list(fr.o)
        if point_like:
            o = [fr.o[0], fr.o[1], fr.o[2]]
        o[ai] = C(top)
        return Frame(o, fr.z, fr.y)

    def hole(self, A, K):
        ob = A[0]
        if not isinstance(ob, Solid) or ob.fid is None and False:
            raise Unsupported('hole target')
        self.set_root(ob)
        self.emit(ob, 'add')
        d = A[1]
        on = K.get('on', A[2] if len(A) > 2 else None)
        depth = K.get('depth')
        frames = self.frames_of(on, ob)
        pointlike = on is None or (isinstance(on, list) and not isinstance(on, Frames) and (not on or isE(on[0]) or not isinstance(on[0], Frame)))
        # a point (x, y) faces down onto the part: its frame looks up and the hole runs down
        groups = {}
        for fr in frames:
            if pointlike:
                fr = Frame((fr.o[0], fr.o[1], C(ob.bb[1][2])), (0, 0, 1))
            ef = self.entry_frame(ob, fr, False)
            key = (ef.z, ef.o[2].t if axisof(ef.z)[0] == 'z' else None, axisof(ef.z)[0], ef.o['xyz'.index(axisof(ef.z)[0])].t)
            groups.setdefault(key, []).append((ef, fr))
        for key, lst in groups.items():
            ef0 = lst[0][0]
            # one sketch per group of parallel entry planes; the hole points are the frames' positions in that plane
            sid, _ = self.sketch(ef0, [], extra_pts=[(fr_.o_local(ef0) if False else self.local_xy(ef0, fr_)) for _, fr_ in lst])
            hole = {'type': 'hole', 'id': self.fid(), 'name': 'Holes', 'sketch': sid, 'diameter': '=' + asE(d).t}
            if depth is not None and not (isinstance(depth, E) and False):
                hole.update({'end': 'blind', 'depth': '=' + asE(depth).t})
            else:
                hole['end'] = 'through'
            cb, cs = K.get('cbore'), K.get('csk')
            if cb:
                hole.update({'kind': 'cbore', 'cboreDiameter': '=' + asE(cb[0]).t, 'cboreDepth': '=' + asE(cb[1]).t})
            if cs:
                big, ang = (cs, C(90)) if isE(cs) else (cs[0], cs[1])
                hole.update({'kind': 'csink', 'cskDiameter': '=' + asE(big).t, 'cskAngle': '=' + asE(ang).t})
            self.feats.append(hole)
        return ob

    def local_xy(self, ef, fr):
        """(a, b): where frame `fr`'s origin lies in the entry frame `ef` (in ef's own x, y)."""
        d = tuple(sub(fr.o[i], ef.o[i]) for i in range(3))
        a = lin(ef.x, d)
        b = lin(ef.y, d)
        return (a, b)

    def pocket(self, A, K):
        ob, prof = A[0], A[1]
        if not isinstance(ob, Solid) or not isinstance(prof, Profile):
            raise Unsupported('pocket args')
        self.set_root(ob)
        self.emit(ob, 'add')
        depth = K.get('depth', A[2] if len(A) > 2 else None)
        on = K.get('on')
        frames = list(on) if isinstance(on, (Frames, list)) and not isE(on[0] if on else 0) else [on]
        if on is None:
            frames = [Frame((C(0), C(0), C(ob.bb[1][2])), (0, 0, 1))]
        for fr in frames:
            fr = self.as_frame(fr)
            sid, _ = self.sketch(fr, prof.loops)
            ex = {'type': 'extrude', 'id': self.fid(), 'name': 'Pocket', 'op': 'cut', 'sketch': sid}
            if depth is not None:
                ex.update({'end': 'blind', 'depth': '=' + asE(depth).t})
            else:
                ex.update({'end': 'through'})
            self.feats.append(ex)
        return ob

    # ---------------------------------------------------------------------- chamfer / fillet by Sand3D edge names
    def naive_picks(self, ob, names):
        base = ob if ob.kind == 'extrude' and getattr(ob, 'info', None) else None
        if base is None:
            return {}
        f = solid_frame(base)
        zlo, zhi = base.lo_hi_local()
        info = base.info
        n_ent = len(info)
        groups = {}
        for nm in names:
            picks = groups.setdefault(nm, [])
            if nm in ('top', 'bottom'):
                cap = 'C1' if nm == 'top' else 'C0'
                z = zhi if nm == 'top' else zlo
                for (kind, eid, a, b) in info:
                    if kind == 'circle':
                        mid = (add(a[0], b), a[1])
                    else:
                        mid = (div(add(a[0], b[0]), C(2)), div(add(a[1], b[1]), C(2)))
                    p = f.point(mid[0], mid[1], C(z))
                    picks.append({'faces': ['%s.%s' % (base.fid, cap), '%s.S.%s' % (base.fid, eid)], 'at': [round(c.v, 6) for c in self.sh(p)]})
            elif nm == 'side':
                for i, (kind, eid, a, b) in enumerate(info):
                    if kind == 'circle':
                        continue
                    k2, e2, a2, b2 = info[(i + 1) % n_ent]
                    if k2 == 'circle' or not self.same_pt(b, a2) or not self.sharp(info, i):
                        continue
                    p = f.point(b[0], b[1], C((zlo + zhi) / 2))
                    picks.append({'faces': ['%s.S.%s' % (base.fid, eid), '%s.S.%s' % (base.fid, e2)], 'at': [round(c.v, 6) for c in self.sh(p)]})
        return {k: v for k, v in groups.items() if v}

    def bevel(self, verb, A, K):
        ob = A[0]
        if not isinstance(ob, Solid):
            raise Unsupported('%s target' % verb)
        self.set_root(ob)
        self.want_place(ob)
        self.emit(ob, 'add')
        d = A[1]
        edges = K.get('edges', A[2] if len(A) > 2 else 'all')
        names = [x for x in (edges.replace(',', ' ').split() if isinstance(edges, str) else edges)]
        if not names or any(not isinstance(n, str) for n in names):
            raise Unsupported('edges %r' % (edges,))
        names = ['top', 'bottom', 'side'] if names == ['all'] else names
        if any(n not in ('top', 'bottom', 'side', 'hole', 'sharp') for n in names):
            raise Unsupported('edges=%s' % ' '.join(names))
        # the edges are chosen later, against the real body (resolve_picks.mjs): names -> edges by geometry
        naive = self.naive_picks(ob, names)
        capof = lambda nm: '%s.%s' % (ob.fid, 'C1' if nm == 'top' else 'C0')
        if verb == 'chamfer':
            d2, ang = K.get('d2'), K.get('angle')
            if ang is not None:
                d2 = E('(%s)*tan(%s)' % (asE(d).t, asE(ang).t), asE(d).v * math.tan(math.radians(asE(ang).v)))
            if d2 is None or abs(asE(d2).v - asE(d).v) < 1e-9:
                self.feats.append({'type': 'chamfer', 'id': self.fid(), 'chamferType': 'equal', 'distance': '=' + asE(d).t, '_pick': names, '_naive': [x for v in naive.values() for x in v]})
            else:
                for nm in names:
                    ft = {'type': 'chamfer', 'id': self.fid(), 'chamferType': 'distances', 'distance': '=' + asE(d).t, 'distance2': '=' + asE(d2).t, '_pick': [nm], '_naive': naive.get(nm, [])}
                    if nm in ('top', 'bottom'):
                        ft['_naive_face'] = capof(nm)
                    self.feats.append(ft)
        else:
            self.feats.append({'type': 'fillet', 'id': self.fid(), 'radius': '=' + asE(d).t, '_pick': names, '_naive': [x for v in naive.values() for x in v]})
        return ob

    def same_pt(self, p, q):
        return abs(p[0].v - q[0].v) < 1e-7 and abs(p[1].v - q[1].v) < 1e-7

    def sharp(self, info, i):
        k1, e1, a1, b1 = info[i]
        k2, e2, a2, b2 = info[(i + 1) % len(info)]
        if k1 == 'line' and k2 == 'line':
            d1 = (b1[0].v - a1[0].v, b1[1].v - a1[1].v)
            d2 = (b2[0].v - a2[0].v, b2[1].v - a2[1].v)
            return abs(d1[0] * d2[1] - d1[1] * d2[0]) > 1e-9 * math.hypot(*d1) * math.hypot(*d2)
        return False   # line-arc and arc-arc corners of the shapes built here are tangent

    # ---------------------------------------------------------------------- statements
    def stmt(self, s, env=None):
        env = self.env if env is None else env
        top = env is self.env
        if isinstance(s, (ast.Import, ast.ImportFrom, ast.Pass)):
            return None
        if isinstance(s, ast.FunctionDef):
            env[s.name] = s if env is self.env else ('fn', s, env)
            return None
        if isinstance(s, ast.Assign) and len(s.targets) == 1:
            val = self.ev(s.value, env)
            tgt = s.targets[0]
            if isinstance(tgt, ast.Name) and isE(val) and top and isinstance(s.value, (ast.Constant, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name)) and not self.is_geom_call(s.value):
                env[tgt.id] = E(tgt.id, val.v)
                self.vars.append((tgt.id, val))
                return None
            self.bind(tgt, val, env)
            return None
        if isinstance(s, ast.AugAssign) and isinstance(s.target, ast.Name):
            cur = env[s.target.id]
            rhs = self.ev(s.value, env)
            if isinstance(cur, list) and isinstance(s.op, ast.Add):
                cur.extend(rhs)
                return None
            f = {ast.Add: add, ast.Sub: sub, ast.Mult: mul, ast.Div: div}[type(s.op)]
            env[s.target.id] = f(cur, rhs)
            return None
        if isinstance(s, ast.Expr):
            if isinstance(s.value, ast.Constant):
                return None
            self.ev(s.value, env)
            return None
        if isinstance(s, ast.For):
            it = self.ev(s.iter, env)
            for item in it:
                self.bind(s.target, item, env)
                r = self.run_body(s.body, env)
                if r is not None:
                    return r
            return None
        if isinstance(s, ast.If):
            body = s.body if self.cond(s.test, env) else s.orelse
            return self.run_body(body, env)
        raise Unsupported('statement %s' % type(s).__name__)

    def is_geom_call(self, node):
        return False

    def run(self):
        for s in self.tree.body:
            self.stmt(s)
        if not self.feats:
            last = [v for v in self.env.values() if isinstance(v, Solid)]
            if last:
                self.emit(last[-1], 'add')
        if not self.feats:
            raise Unsupported('no feature was built')
        return {'format': 'ck-part', 'version': 1, 'name': self.name, 'upAxis': 'z', 'material': 'steel', 'rollback': None, 'counters': {},
                'variables': [{'name': n, 'expr': v.t} for n, v in self.vars], 'features': self.feats, 'seq': self.n + 1, 'bodyNames': dict(self.names)}


def convert(src, name='sand3d program'):
    c = Conv(src, name)
    part = c.run()
    js = c.join_shift
    if js is not None:
        c = Conv(src, name)
        c.local = js
        part = c.run()
    return part, c


if __name__ == '__main__':
    part, c = convert(open(sys.argv[1]).read(), sys.argv[1].rsplit('/', 1)[-1])
    json.dump(part, open(sys.argv[2], 'w'), indent=1)
    print('ok: %d variables, %d features' % (len(part['variables']), len(part['features'])))
