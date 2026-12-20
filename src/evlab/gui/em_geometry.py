"""Planar FEM geometry → Lab 3D. Preserve FEM x,y in mm until the SI mesh boundary."""
from functools import lru_cache
from math import pi, ceil

import numpy as np
from scipy.spatial import Delaunay

from evlab.core import scene3d as sc, winding
from evlab.io import femm_model as fm


def _circle(theta):
    return np.column_stack((np.cos(theta), np.sin(theta)))


def _prism(points, triangles, half, edges=None):
    """CCW cap triangles. Boundary edges point with solid on their left."""
    xy = np.asarray(points)
    n = len(xy)
    if edges is None:
        edges = np.column_stack((np.arange(n), np.roll(np.arange(n), -1)))
    a, b = xy[edges].transpose(1, 0, 2)
    normal = (b-a)[:, ::-1] * [1, -1]
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    side = np.vstack([a, b])
    xy2 = np.vstack([xy, side])
    h = np.full(len(xy2), half)
    up = np.column_stack((np.zeros_like(xy), np.ones(n)))
    outward = np.tile(np.column_stack((normal, np.zeros(len(a)))), (2, 1))
    i = n + np.arange(len(a))
    j = i + len(a)
    k = len(xy2)
    cap = np.asarray(triangles)
    return sc.Mesh(np.vstack([np.c_[xy2, h], np.c_[xy2, -h]]) * .001,
                   np.vstack([up, outward, -up, outward]),
                   np.vstack([cap, cap[:, ::-1]+k, np.c_[i+k, j+k, j], np.c_[i+k, j, i]]))


def _tooth(case, slots, half):
    """One pitch, from slot axis to slot axis. Split into yoke, tooth and lips."""
    g = case.geometry
    da = 2*pi/case.winding.z
    p, q = slots[:2]
    outer = g.r_outer * _circle(np.linspace(0, da, ceil(360/case.winding.z)+1))
    a = np.arcsin(g.slot_opening/2/g.r_bore)
    bore = g.r_bore * _circle(np.linspace(da-a, a, len(outer)))
    # CCW polygon. Axis endpoints at the slot bottom and outside the yoke.
    xy = np.vstack([(p[4]+p[5])/2, outer, (q[4]+q[5])/2, q[[4, 2, 1]], bore, p[[8, 7, 5]]])
    # Ear clipping of a single pitch keeps even a shallow lip outside the
    # bore. A fixed fan can run through air for a large bore and a small lip.
    active = list(range(len(xy)))
    tri = []
    while len(active) >= 3:
        for i, j in enumerate(active):
            ear = [active[i-1], j, active[(i+1) % len(active)]]
            pts = xy[ear]
            side = np.roll(pts, -1, axis=0)-pts
            other = xy[active, None, :]-pts
            signed = side[:, 0]*other[:, :, 1]-side[:, 1]*other[:, :, 0]
            if signed[i-1, 1] <= 1e-10:
                continue
            if np.count_nonzero((signed >= -1e-10).all(axis=1)) == 3:
                tri.append(ear)
                active.pop(i)
                break
        else:
            raise ValueError("Profil de dent non triangulable")
    return _prism(xy, tri, half)


def _rotor(g, cage, half, count):
    outer = g.r_rotor * _circle(np.arange(360)*pi/180)
    if cage is None:
        return sc.annular_sector(0, g.r_rotor*.001, -half*.001, half*.001, n_seg=360)
    holes = cage.centres(g)[:, None, :] + cage.bar_radius * _circle(-np.arange(count)*2*pi/count)
    xy = np.vstack([outer, holes.reshape(-1, 2)])
    boundary = []
    for ring in (np.arange(len(outer))[None, :], np.arange(len(outer), len(xy)).reshape(-1, count)):
        boundary.extend(np.column_stack((ring.ravel(), np.roll(ring, -1, axis=1).ravel())))
    tri = Delaunay(xy).simplices
    hole = (tri-len(outer))//count
    inside = (hole[:, 0] >= 0) & (np.ptp(hole, axis=1) == 0)
    return _prism(xy, tri[~inside], half, np.asarray(boundary))


def _return_path(g, w, half, detail):
    """Illustrative insulated coil return, upper side i → lower side i+y."""
    u = np.linspace(0, 1, 25 if detail else 13)
    angle = (1-np.cos(pi*u))*pi*w.y/w.z
    radius = g.r_bore + g.lip + g.slot_depth*(.25+.5*u)
    height = min(.28*g.r_outer, .45*radius.mean()*angle[-1])
    xyz = np.c_[radius[:, None]*_circle(angle), half + height*np.sin(pi*u)]
    tangent = np.gradient(xyz, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    v = np.cross(tangent, np.c_[_circle(angle), np.zeros_like(u)])
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    m = 10 if detail else 6
    c, s = _circle(2*pi*np.arange(m)/m).T
    normals = v[:, None]*c[:, None] + np.cross(tangent, v)[:, None]*s[:, None]
    tube = xyz[:, None] + normals*min(g.slot_width*.39, g.slot_depth*.19)
    i = np.arange((len(u)-1)*m)
    j = i+1 - m*((i+1) % m == 0)
    mesh = sc.Mesh(tube.reshape(-1, 3)*.001, normals.reshape(-1, 3),
                   np.vstack([np.c_[i, j, j+m], np.c_[i, j+m, i+m]]))
    return sc.merge([mesh, sc.Mesh(mesh.positions*[1, 1, -1], mesh.normals*[1, 1, -1], mesh.indices[:, ::-1])])


@lru_cache(maxsize=6)
def machine(case, cage=None, cut=0, detail=True):
    """Active solids follow case exactly. Cut removes consecutive stationary pitches."""
    g, w = case.geometry, case.winding
    h, r = g.stack*.0005, g.r_outer*.001
    if not 0 <= cut < w.z:
        raise ValueError("Découpe hors limites")
    slots = np.asarray(list(fm.slot_sections(case)))
    tooth = _tooth(case, slots, g.stack/2)
    arc = _return_path(g, w, g.stack/2, detail)
    table = winding.slot_table(w)
    step = 2*pi/w.z
    turns = [sc.rotation("z", a) for a in fm.slot_angles(w)]
    parts = []

    def add(key, group, material, mesh, shift=0.):
        parts.append(sc.Part(key, group, material, mesh, explode=(0., 0., shift*(2*h+r*.6)),
                             anchor=tuple(mesh.positions.mean(axis=0))))

    add("stator", "stator", "steel", sc.merge([tooth.transformed(t) for t in turns[cut:]]), -1)
    add("rotor", "rotor", "steel_rotor", _rotor(g, cage, g.stack/2, 72 if detail else 24), .85)
    for i in range(cut, w.z):
        for layer, indices in (("top", [2, 3, 6, 7]), ("bottom", [3, 4, 5, 6])):
            ph, _ = getattr(table[i], layer)
            add(f"{layer}_{i}", layer, "phase_"+ph,
                _prism(slots[i, indices], [[0, 1, 2], [0, 2, 3]], g.stack/2))
    for ph in winding.PHASES:
        ends = [arc.transformed(turns[i]) for i in range(cut, w.z)
                if table[i].top[0] == ph and (i+w.y) % w.z >= cut]
        if ends:
            add("ends_"+ph, "ends", "phase_"+ph, sc.merge(ends))

    rr = g.r_rotor*.001
    shaft = rr*.24
    if cage:
        centres = cage.centres(g)*.001
        br = cage.bar_radius*.001
        bar = sc.annular_sector(0, br, -h, h, n_seg=72 if detail else 24)
        for i, (x, y) in enumerate(centres):
            add(f"bar_{i}", "bars", "aluminium", bar.transformed(translation=(x, y, 0)), 1.90)
        inner = centres[0, 0]-br
        shaft = min(shaft, inner*.7)
        add("rings", "rings", "aluminium", sc.merge([
            sc.annular_sector(inner, centres[0, 0]+br, z, z+2*br) for z in (-h-2*br, h)]), 1.90)

    # FEMM fills the rotor centre with steel. Only external shaft stubs are shown.
    for sign in (-1, 1):
        def axial(a, b, start, stop):
            return sc.annular_sector(a, b, *sorted((sign*(h+start*r), sign*(h+stop*r))))
        add(f"shaft_{sign}", "shaft", "shaft", axial(0, shaft, 0, .63 if sign > 0 else .38), .85)
        add(f"bearing_{sign}", "shaft", "bearing", sc.merge([
            axial(shaft, shaft*1.25, .17, .3), axial(shaft*1.75, shaft*2, .17, .3),
            axial(shaft*1.25, shaft*1.75, .19, .28)]), .85+sign*.55)

    start, span = cut*step, 2*pi-cut*step
    shell = [sc.annular_sector(r+.00007, r*1.045, -h, h, start, span)]
    for theta in np.arange(start+step/2, 2*pi, step):
        shell.append(sc.annular_sector(r*1.045, r*1.14, -h, h, theta-step*.09, step*.18, 2))
    add("housing", "housing", "housing_dark", sc.merge(shell), -2.05)
    if detail:
        for name, rad, offset in (("stator", r, -1), ("rotor", rr, .85)):
            angle, width = (start, span) if name == "stator" else (0, 2*pi)
            # Fine seams indicate stacked sheets. No claim of actual lamination gauge.
            add("sheets_"+name, name, "housing_dark", sc.merge([
                sc.annular_sector(rad, rad+min(.00006, g.gap*.0001), z, z+.004*h, angle, width)
                for z in np.linspace(-.96*h, .96*h, 33)]), offset)
    return parts


def field_surface(mesh, half, extrude):
    """Unshared vertices preserve element discontinuities. Return mm, element ids and wire edges."""
    faces = mesh.nodes[mesh.elements]
    z = np.full((len(faces), 3, 1), half)
    front = np.concatenate((faces, z), axis=2)
    ids = np.arange(len(faces))
    wire = front[:, [0, 1, 1, 2, 2, 0]].copy()
    wire[:, :, 2] += .02
    if not extrude:
        return front, ids, wire
    edges = mesh.elements[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    _, first, counts = np.unique(np.sort(edges, axis=1), axis=0, return_index=True, return_counts=True)
    boundary = first[counts == 1]
    sides = mesh.nodes[edges[boundary]][:, [0, 1, 1, 0, 1, 0]]
    zz = np.broadcast_to(np.array([1, 1, -1, 1, -1, -1])*half, sides.shape[:2])
    walls = np.concatenate((sides, zz[..., None]), axis=2).reshape(-1, 3, 3)
    return (np.vstack([front, front*[1, 1, -1], walls]),
            np.r_[ids, ids, np.repeat(boundary//3, 2)], wire)


def sample_band(frame, geometry):
    """Finite screen glyphs centred on each sample. No off-circle field evaluation."""
    r = geometry.r_mid_gap
    a = frame.theta
    delta = .5*np.pi*2/len(a)
    points = _circle(np.c_[a-delta, a+delta].ravel()).reshape(-1, 2, 2)
    xy = (points[:, [0, 0, 1, 1]] * np.array([.97, 1.03, 1.03, .97])[None, :, None]*r)
    triangles = xy[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3, 2)
    return (np.dstack((triangles, np.full(triangles.shape[:2], geometry.stack/2+.1))),
            np.repeat(np.arange(len(a)), 2), None)
