"""Matrices of 16 numbers, written by columns as glTF has them, and turns as x y z w."""
import math

ONE = (1., 0., 0., 0., 0., 1., 0., 0., 0., 0., 1., 0., 0., 0., 0., 1.)


def times(a, b):
    return tuple(a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3] for c in range(4) for r in range(4))


def chain(*ms):
    out = ONE
    for m in ms: out = times(out, m)
    return out


def apply(m, p):
    x, y, z = p
    return (m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14])


def turnv(m, p):
    x, y, z = p
    return (m[0] * x + m[4] * y + m[8] * z, m[1] * x + m[5] * y + m[9] * z, m[2] * x + m[6] * y + m[10] * z)


def trs(t=(0, 0, 0), q=(0, 0, 0, 1), s=(1, 1, 1)):
    x, y, z, w = q
    return ((1 - 2 * (y * y + z * z)) * s[0], 2 * (x * y + z * w) * s[0], 2 * (x * z - y * w) * s[0], 0.,
            2 * (x * y - z * w) * s[1], (1 - 2 * (x * x + z * z)) * s[1], 2 * (y * z + x * w) * s[1], 0.,
            2 * (x * z + y * w) * s[2], 2 * (y * z - x * w) * s[2], (1 - 2 * (x * x + y * y)) * s[2], 0., t[0], t[1], t[2], 1.)


def inverse(m):
    a, b, c, d, e, f, g, h, i = m[0], m[4], m[8], m[1], m[5], m[9], m[2], m[6], m[10]
    A, B, C = e * i - f * h, f * g - d * i, d * h - e * g
    k = 1 / (a * A + b * B + c * C)
    r = (A * k, B * k, C * k, 0., (c * h - b * i) * k, (a * i - c * g) * k, (b * g - a * h) * k, 0., (b * f - c * e) * k, (c * d - a * f) * k, (a * e - b * d) * k, 0.)
    t = m[12:15]
    return (*r, -(r[0] * t[0] + r[4] * t[1] + r[8] * t[2]), -(r[1] * t[0] + r[5] * t[1] + r[9] * t[2]), -(r[2] * t[0] + r[6] * t[1] + r[10] * t[2]), 1.)


def split(m):
    """Place, turn and size of a matrix without shear."""
    s = [math.sqrt(sum(x * x for x in m[c * 4:c * 4 + 3])) or 1. for c in range(3)]
    r = [[m[c * 4 + k] / s[c] for c in range(3)] for k in range(3)]
    t = r[0][0] + r[1][1] + r[2][2]
    if t > 0:
        k = math.sqrt(t + 1) * 2
        q = ((r[2][1] - r[1][2]) / k, (r[0][2] - r[2][0]) / k, (r[1][0] - r[0][1]) / k, k / 4)
    else:
        i = max(range(3), key=lambda x: r[x][x])
        j, l = (i + 1) % 3, (i + 2) % 3
        k = math.sqrt(max(1e-12, 1 + r[i][i] - r[j][j] - r[l][l])) * 2
        q = [0.] * 4
        q[i], q[j], q[l], q[3] = k / 4, (r[j][i] + r[i][j]) / k, (r[l][i] + r[i][l]) / k, (r[l][j] - r[j][l]) / k
        q = tuple(q)
    return tuple(m[12:15]), q, tuple(s)


def qmul(a, b):
    return (a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
            a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2])


def between(a, b):
    """The shortest turn that brings one direction onto another."""
    d = sum(x * y for x, y in zip(a, b))
    if d < -.99999:
        n = (0., a[2], -a[1]) if abs(a[0]) < .9 else (-a[2], 0., a[0])
        k = math.sqrt(sum(x * x for x in n))
        return (n[0] / k, n[1] / k, n[2] / k, 0.)
    q = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0], 1 + d)
    k = math.sqrt(sum(x * x for x in q))
    return tuple(x / k for x in q)


def euler(x, y, z):
    """Degrees round x, then y, then z."""
    a, b, c = (math.radians(v) / 2 for v in (x, y, z))
    return qmul((0, 0, math.sin(c), math.cos(c)), qmul((0, math.sin(b), 0, math.cos(b)), (math.sin(a), 0, 0, math.cos(a))))


def slerp(a, b, t):
    d = sum(x * y for x, y in zip(a, b))
    if d < 0: b, d = tuple(-x for x in b), -d
    if d > .9995: q = tuple(x + (y - x) * t for x, y in zip(a, b))
    else:
        w = math.acos(d)
        q = tuple((math.sin((1 - t) * w) * x + math.sin(t * w) * y) / math.sin(w) for x, y in zip(a, b))
    k = math.sqrt(sum(x * x for x in q)) or 1.
    return tuple(x / k for x in q)


def local(node):
    if 'matrix' in node: return tuple(map(float, node['matrix']))
    return trs(node.get('translation', (0, 0, 0)), node.get('rotation', (0, 0, 0, 1)), node.get('scale', (1, 1, 1)))


def world(nodes):
    """Where every node of a file is."""
    up = {c: i for i, n in enumerate(nodes) for c in n.get('children', ())}
    out = {}

    def at(i):
        if i not in out: out[i] = times(at(up[i]), local(nodes[i])) if i in up else local(nodes[i])
        return out[i]
    return [at(i) for i in range(len(nodes))]
