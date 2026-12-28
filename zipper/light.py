"""The light pass.

Scenes do not paint final colours any more. They paint *material*: a shape's
albedo and a height. This module turns that into a picture with a real light
buffer: an additive point light with exponential falloff, a normal derived from
the height field, a rim where the height steps, an ambient occlusion term from
the height field, multi-radius bloom on everything bright, and an ordered-dither
quantise at the end so gradients survive at 540x960 with hard pixels.

Interface the fireworks helpers are meant to replace (same names, same shapes):

  box_blur(a, r, passes)        separable box blur, float32 (h, w, c)
  bloom(light, radii, weights)  multi-radius additive bloom
  point_light(h, w, x, y, z, colour, power, falloff)
                                additive point light with exponential falloff
  shade(albedo, height, key, ambient, ...)   the lighting model
  quantise(rgb, levels, dither)  ordered-dither palette snap

Everything here is a pure function of its inputs, so a frame is a pure function
of its index and the Actions shards stay independent.
"""
import numpy as np

BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]],
                  np.float32) / 16.0

# ---------------------------------------------------------------- key lights
# (x, y, z, colour, power). x/y are fractions of the canvas, z is in height
# units, colour is linear-ish 0..1.
KEY = dict(pos=(0.34, 0.18, 220.0), colour=(1.00, 0.96, 0.88), power=0.95)
FILL = dict(pos=(0.82, 0.78, 140.0), colour=(0.42, 0.55, 0.85), power=0.45)
LOCK = dict(pos=(0.50, 0.62, 60.0), colour=(1.00, 0.82, 0.50), power=0.55)


def box_blur(a, r, passes=2):
    """Separable box blur, ported from the fireworks film's tuned version.

    a: (h, w) or (h, w, c) float32. Edge-padded, so no dark border creeps in
    from the frame edge, which matters because every scene here is lit and
    bloomed against the frame border.
    """
    if r < 1:
        return a
    k = 2 * r + 1
    out = a.astype(np.float32)
    for _ in range(passes):
        for ax in (0, 1):
            pad = [(0, 0)] * out.ndim
            pad[ax] = (r + 1, r)
            p = np.pad(out, pad, mode="edge")
            cs = np.cumsum(p, axis=ax, dtype=np.float32)
            sl_hi = [slice(None)] * out.ndim
            sl_lo = [slice(None)] * out.ndim
            sl_hi[ax] = slice(k, None)
            sl_lo[ax] = slice(0, -k)
            out = (cs[tuple(sl_hi)] - cs[tuple(sl_lo)]) / float(k)
    return out


def glow(light, radii=((1, 0.90), (3, 0.55), (7, 0.32), (15, 0.18))):
    """Additive multi-radius bloom of a light buffer, the fireworks tuning."""
    out = light.astype(np.float32).copy()
    for r, wgt in radii:
        out += box_blur(light, r, passes=2) * wgt
    return out


def add_light(light, x, y, colour, power=1.0, rad=0.0):
    """Additive point light into an (h, w, 3) float buffer, ported from the
    fireworks film. Small radii stamp a single pixel; large radii taper to zero
    at the patch edge so a big halo never shows a square seam."""
    h, w = light.shape[:2]
    xi, yi = int(round(x)), int(round(y))
    if rad < 0.6:
        if 0 <= xi < w and 0 <= yi < h:
            light[yi, xi] += np.array(colour, np.float32) * power
        return
    r = int(np.ceil(rad))
    x0, x1 = max(0, xi - r), min(w, xi + r + 1)
    y0, y1 = max(0, yi - r), min(h, yi + r + 1)
    if x1 <= x0 or y1 <= y0:
        return
    ys = np.arange(y0, y1, dtype=np.float32)[:, None] - yi
    xs = np.arange(x0, x1, dtype=np.float32)[None, :] - xi
    d2 = (xs * xs + ys * ys) / max(1.0, rad * rad)
    f = np.exp(-d2 * 2.2)
    if rad > 6.0:
        edge = np.exp(-2.2)
        f = np.clip(f - edge, 0.0, None) / (1.0 - edge)
    light[y0:y1, x0:x1] += f[..., None] * np.array(colour, np.float32) * power


def light_points(light, xs, ys, cols, power):
    """Vectorised additive points into an (h, w, 3) float buffer."""
    h, w = light.shape[:2]
    m = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h)
    if not m.any():
        return
    idx = ys[m].astype(np.int64) * w + xs[m].astype(np.int64)
    c = np.asarray(cols, np.float32)
    p = np.asarray(power, np.float32)
    c = np.broadcast_to(c, (len(idx), 3)) if c.ndim == 1 else c[m]
    p = np.full(len(idx), float(p), np.float32) if p.ndim == 0 else p[m]
    flat = light.reshape(-1, 3)
    for ch in range(3):
        flat[:, ch] += np.bincount(idx, weights=c[:, ch] * p, minlength=flat.shape[0])[:flat.shape[0]]


def point_light(h, w, x, y, z, colour, power=1.0, falloff=1.0):
    """Additive point light as a full (h, w, 3) buffer, using the ported
    fireworks falloff and seam taper. z doubles as the light's radius."""
    buf = np.zeros((h, w, 3), np.float32)
    add_light(buf, x, y, colour, power=power * 255.0, rad=max(1.0, float(z) * 0.05))
    return buf


def normals(height, strength=1.0):
    """Normal from the height field, as unit vectors."""
    gy, gx = np.gradient(height.astype(np.float32) * strength)
    inv = 1.0 / np.sqrt(gx * gx + gy * gy + 1.0)
    return -gx * inv, -gy * inv, inv


def light_dir(h, w, pos):
    """Per-pixel unit vector towards a point light."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    lx, ly, lz = xx - pos[0] * w, yy - pos[1] * h, -pos[2]
    inv = 1.0 / np.sqrt(lx * lx + ly * ly + lz * lz)
    return lx * inv, ly * inv, lz * inv


def shade(albedo, height, lights=(KEY, FILL), ambient=0.50, spec=0.45,
          rim=0.36, relief=1.35, ao=0.52):
    """albedo: (h, w, 3) 0..1. height: (h, w) float32. Returns (h, w, 3) 0..1."""
    h, w = height.shape
    nx, ny, nz = normals(height, relief)
    acc = np.full((h, w, 3), ambient, np.float32)
    for L in lights:
        lx, ly, lz = light_dir(h, w, L["pos"])
        ndl = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
        acc += ndl[..., None] * np.array(L["colour"], np.float32) * L["power"]
    out = albedo * np.clip(acc, 0.0, 2.0)

    # specular: the half-vector between each light and the eye, on the normals.
    # This is what makes forged metal read as metal instead of painted card.
    for L in lights:
        lx, ly, lz = light_dir(h, w, L["pos"])
        hx, hy, hz = lx, ly, lz + 1.0
        inv = 1.0 / np.sqrt(hx * hx + hy * hy + hz * hz)
        ndh = np.clip(nx * hx * inv + ny * hy * inv + nz * hz * inv, 0.0, 1.0)
        glint = (ndh ** 28) * spec
        out += glint[..., None] * np.array(L["colour"], np.float32) * L["power"]

    # rim: where the height steps, the silhouette catches the key light
    step = np.abs(np.gradient(height.astype(np.float32))[0]) + \
        np.abs(np.gradient(height.astype(np.float32))[1])
    edge = np.clip(step, 0.0, 1.0)
    out += (edge * rim)[..., None] * np.array(KEY["colour"], np.float32) * 0.5

    # ambient occlusion: pixels sitting lower than their neighbourhood darken
    occ = np.clip(height - box_blur(height, 3), -2.0, 2.0)
    out *= (1.0 - ao * np.clip(-occ, 0.0, 1.0))[..., None]
    return np.clip(out, 0.0, 4.0)


def bloom(rgb, radii=(1, 3, 7, 15), weights=(0.90, 0.55, 0.32, 0.18),
          threshold=0.55, amount=0.75):
    """Additive multi-radius bloom above a threshold, using the fireworks radii
    and weights and the ported box blur."""
    lum = rgb @ np.array([0.30, 0.59, 0.11], np.float32)
    hot = np.clip(lum - threshold, 0.0, None) / max(1e-6, 1.0 - threshold)
    src = rgb * hot[..., None]
    acc = np.zeros_like(rgb)
    for r, wgt in zip(radii, weights):
        acc += box_blur(src, r, 2) * wgt
    return rgb + acc * amount


def quantise(rgb, levels=18):
    """Snap to a pixel-art palette, dithering only where there is a gradient.

    The dither used to run over the whole frame, which put visible stipple on
    large flat faces. Now its amplitude follows local contrast: a flat face
    quantises to one flat tone, a falloff or a lit edge keeps its dither.
    """
    h, w = rgb.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    lum = rgb @ np.array([0.30, 0.59, 0.11], np.float32)
    local = box_blur(lum[..., None], 2, 1)[..., 0]
    grad = np.abs(lum - local)
    amp = np.clip(grad * 14.0, 0.0, 1.0)
    d = (BAYER4[yy % 4, xx % 4] - 0.5) / float(levels) * amp
    q = np.clip(rgb + d[..., None], 0.0, 1.0)
    return np.floor(q * levels + 0.5) / float(levels)


def finish(a, lights=(KEY, FILL), ambient=0.50, bloom_amount=0.55,
           levels=18, relief=1.35):
    """Take a painted Canvas (albedo + height) to the final frame."""
    from px import Canvas
    if not isinstance(a, Canvas) or getattr(a, "z", None) is None:
        return a
    albedo = a.astype(np.float32) / 255.0
    height = a.z
    lit = shade(albedo, height, lights=lights, ambient=ambient, relief=relief)
    lit = bloom(lit, amount=bloom_amount)
    lit = quantise(lit, levels=levels)
    return (lit * 255.0 + 0.5).astype(np.uint8)
