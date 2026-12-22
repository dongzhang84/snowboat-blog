# The Philosophization of Mathematics: about 22 s, 1920x1080, English text.
# Usage: python philosophy_of_math_render.py out.mp4  |  python philosophy_of_math_render.py still 1.5 6 11 15 19 21.5
# Needs numpy, scipy, Pillow and ffmpeg (no OpenCV).
# This makes the silent master (save it as ../philosophy_of_math_silent.mp4); then run philosophy_of_math_narration.py,
# philosophy_of_math_music.py 24.5 and philosophy_of_math_mix.sh to add narration and music.
import sys, subprocess
import numpy as np
from multiprocessing import Pool
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, zoom
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, DUR = 1920, 1080, 30, 22.0
GOLD = np.array([1.0, .68, .26]); BLUE = np.array([.22, .55, 1.0]); ICE = np.array([.45, .82, 1.0]); TXT = np.array([.97, .96, .93])
SANS = '/System/Library/Fonts/Avenir Next.ttc'          # index 0 Bold, 2 Demi Bold, 5 Medium, 7 Regular
MATH = '/System/Library/Fonts/Supplemental/STIXTwoMath.otf'
SERIF_I = '/System/Library/Fonts/Supplemental/Georgia Italic.ttf'
rng = np.random.default_rng(11)
def ss(a, b, t): x = np.clip((t-a)/(b-a), 0, 1); return x*x*(3-2*x)
def font(path, size, index=0): return ImageFont.truetype(path, size, index=index)

# ---------------- camera: world pixels -> screen ----------------
def cam(t):
    z = ss(16.8, 19.9, t)
    s = float(np.exp(np.log(1.0)*(1-z)+np.log(.26)*z))
    return s, 0.0, 450.0*z
def proj(P, t):
    s, cx, cy = cam(t); return (P[:, 0]-cx)*s+W/2, (P[:, 1]-cy)*s+H/2

# ---------------- drawing primitives ----------------
def splat(buf, x, y, w):
    m = (x > 1) & (x < W-2) & (y > 1) & (y < H-2) & (w > .002)
    x, y, w = x[m], y[m], w[m]; ix, iy = x.astype(int), y.astype(int); fx, fy = x-ix, y-iy
    for dx, dy, q in ((0, 0, (1-fx)*(1-fy)), (1, 0, fx*(1-fy)), (0, 1, (1-fx)*fy), (1, 1, fx*fy)):
        buf += np.bincount((iy+dy)*W+ix+dx, weights=q*w, minlength=W*H)
def seg(buf, ax, ay, bx, by, w):
    """Screen-space segments, constant brightness per pixel of length."""
    ax, ay, bx, by, w = (np.atleast_1d(np.asarray(z, float)) for z in (ax, ay, bx, by, w))
    vis = (np.maximum(ax, bx) > 0) & (np.minimum(ax, bx) < W) & (np.maximum(ay, by) > 0) & (np.minimum(ay, by) < H) & (w > .003)
    ax, ay, bx, by, w = (z[vis] for z in (ax, ay, bx, by, w))
    if not len(ax): return
    n = np.minimum(np.hypot(bx-ax, by-ay).astype(int)+1, 3000); i = np.repeat(np.arange(len(n)), n)
    u = (np.arange(n.sum())-np.repeat(np.cumsum(n)-n, n))/np.repeat(n, n)
    splat(buf, ax[i]+(bx-ax)[i]*u, ay[i]+(by-ay)[i]*u, w[i])
def wlines(buf, A, B, prog, w, t):
    ax, ay = proj(A, t); bx, by = proj(B, t); prog = np.clip(prog, 0, 1)
    seg(buf, ax, ay, ax+(bx-ax)*prog, ay+(by-ay)*prog, w*(prog > 0))
def pop(t, b, d=.35):
    a = t-b; return np.where(a > 0, np.clip(a/d, 0, 1)+1.6*np.exp(-np.maximum(a, 0)/.18), 0)
def glow(buf, core, g):
    b = buf.reshape(H, W).astype(np.float32)
    out = gaussian_filter(b, core)*core*core*6.28
    sm = b.reshape(H//4, 4, W//4, 4).sum((1, 3))
    acc = sum(a*gaussian_filter(sm, sg) for sg, a in ((2.5, 1.0), (8, .9), (24, .8)))
    return out+g*zoom(acc, 4, order=1)

# ---------------- text ----------------
def text_layer(items):
    """items: (text, font, x, y, alpha, anchor). Returns text alpha and a soft dark shadow."""
    im = Image.new('L', (W, H)); d = ImageDraw.Draw(im)
    for s, f, x, y, a, anc in items:
        if a > .01: d.text((x, y), s, font=f, fill=int(255*min(a, 1)), anchor=anc)
    a = np.asarray(im, np.float32)/255
    if not a.any(): return None, None
    sm = a.reshape(H//4, 4, W//4, 4).max((1, 3)); sh = zoom(gaussian_filter(sm, 4), 4, order=1)
    return a, np.clip(sh*1.6, 0, 1)

F_CAP = font(SANS, 50, 2); F_LAB = font(SANS, 27, 5); F_LAB_B = font(SANS, 34, 0); F_SMALL = font(SANS, 25, 6)
F_ROOT = font(SANS, 40, 2); F_T1 = font(SANS, 80, 0); F_T2 = font(SANS, 38, 5)
CAP = [(.3, 2.9, 'A math textbook: one evening, two or three pages.'),
       (3.4, 7.2, 'To reach condensed mathematics, you must first cross this whole map.'),
       (7.5, 10.2, 'First ask: what structure does each theory study, and why?'),
       (10.4, 12.9, "A textbook's core ideas in days, not months."),
       (13.3, 16.6, 'See the structure, not just hundreds of theorems.'),
       ]
CAP_TOP = (17.2, 19.9, 'Bourbaki: all of mathematics as one edifice of structures.')

# ---------------- opening: a wall of symbols ----------------
TOK = ['Definition 3.1.', 'Lemma 2.4.', 'Theorem 5.7.', 'Proof.', 'Corollary 1.2.', 'Proposition 4.3.', '∎', 'Remark.', 'Lemma 7.1.', 'Axiom.']
FORM = ['∀ε>0 ∃δ>0', 'Hom(A, B)', '0 → A → B → C → 0', '∫ f dμ', 'lim← G', 'M ⊗ N', 'Ext¹(M, N)', 'Hⁿ(X; ℤ)', 'f : X → Y',
        '∂ ∘ ∂ = 0', 'π₁(S¹) ≅ ℤ', 'colim F', 'ker f / im g', 'σ-algebra', '‖Tx‖ ≤ C‖x‖', 'Spec R', 'U ⊂ X open', 'G ⋊ H', 'R[x]/(p)',
        'x ∈ ⋂ U', 'Aut(K/F)', 'L²(ℝⁿ)', 'β(S)', 'C(X, ℝ)', 'Tor₁(A, B)', '⨁ M', 'ℚ ⊂ ℝ', 'Ω¹(X)', 'A ≃ B', 'dim V = n']
def make_wall():
    Hh = 3*H; im = Image.new('L', (W, Hh)); d = ImageDraw.Draw(im); r = np.random.default_rng(3)
    for _ in range(650):
        if r.random() < .38: s, f = TOK[r.integers(len(TOK))], font(SERIF_I, int(r.uniform(18, 36)))
        else: s, f = FORM[r.integers(len(FORM))], font(MATH, int(r.uniform(20, 44)))
        d.text((r.uniform(-60, W), r.uniform(0, Hh)), s, font=f, fill=int(r.uniform(55, 210)))
    return np.asarray(im, np.float32)/255
WALL = make_wall()

# ---------------- the knowledge map ----------------
MAJ = [('Sets & maps', (0, 330), 3.9), ('Groups · Rings · Modules', (-400, 160), 4.4), ('Linear algebra', (400, 160), 4.4),
       ('Topology', (-700, -10), 4.9), ('Category theory', (-235, -10), 5.0), ('Homological algebra', (235, -10), 5.0),
       ('Functional analysis', (700, -10), 4.9), ('Condensed mathematics', (0, -235), 5.6)]
MP = np.array([m[1] for m in MAJ], float); MB = np.array([m[2] for m in MAJ])
MEDGE = np.array([(0, 1), (0, 2), (0, 3), (1, 4), (1, 5), (2, 5), (2, 6), (3, 7), (4, 7), (5, 7), (6, 7)])
# small unlabelled nodes around them
pts = []
while len(pts) < 230:
    c = np.array([rng.uniform(-920, 920), rng.uniform(-300, 400)])
    if np.min(np.hypot(*(MP-c).T)) > 95 and all(np.hypot(*(c-p)) > 46 for p in pts): pts.append(c)
NP_ = np.array(pts); NB = 3.6+(400-NP_[:, 1])/700*2.3+rng.uniform(0, .35, len(NP_))
ALLP = np.r_[MP, NP_]; ALLB = np.r_[MB, NB]
nn = cKDTree(ALLP).query(ALLP, 4)[1]
NE = np.array(sorted({tuple(sorted((i, int(j)))) for i in range(len(MP), len(ALLP)) for j in nn[i, 1:3]}))
# the slow traditional path: one student crawling along the map
PATH = MP[[0, 1, 4, 7]]
def walker(t):
    u = .42*ss(5.3, 7.3, t)                       # gets less than half way up the first edge
    return PATH[0]+(PATH[1]-PATH[0])*u
# AI sweep
SWEEP0, SWEEP1, Y0, Y1 = 7.4, 12.6, 430., -320.
def sweep_y(t): return Y0+(Y1-Y0)*np.clip((t-SWEEP0)/(SWEEP1-SWEEP0), 0, 1)
def t_pass(y): return SWEEP0+(Y0-y)/(Y0-Y1)*(SWEEP1-SWEEP0)
MA = t_pass(MP[:, 1]); NA = t_pass(NP_[:, 1])

# ---------------- structure glyphs (world coords around a centre c, radius R) ----------------
def circ(c, r, n=48, f=None):
    a = np.linspace(0, 2*np.pi, n+1); rr = r if f is None else r*f(a)
    P = np.c_[c[0]+rr*np.cos(a), c[1]+rr*np.sin(a)]; return P[:-1], P[1:]
def arrow(a, b, head=9):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b-a; d /= np.hypot(*d)+1e-9; n = np.array([-d[1], d[0]])
    b2 = b-d*14; a2 = a+d*14
    return [(a2, b2), (b2, b2-d*head+n*head*.6), (b2, b2-d*head-n*head*.6)]
def glyph(k, c, R, t):
    """Segments (list of (A, B)) and points for major node k."""
    S, P = [], []
    if k == 0:   # sets and maps: two sets, arrows between elements
        for dx in (-.55, .55):
            A, B = circ(c+np.array([dx*R, 0]), 1, 40, lambda a: np.hypot(.42*R*np.cos(a), .7*R*np.sin(a)))
            S += list(zip(A, B))
        L = [c+np.array([-.55*R, y*R]) for y in (-.35, 0, .35)]; Rr = [c+np.array([.55*R, y*R]) for y in (-.3, .3)]
        P += L+Rr
        for i, j in ((0, 0), (1, 0), (2, 1)): S += arrow(L[i], Rr[j], 7)
    elif k == 1:  # group: rotating hexagon
        a = .9*t+np.arange(6)*np.pi/3; V = c+.8*R*np.c_[np.cos(a), np.sin(a)]
        S += list(zip(V, np.roll(V, -1, 0))); P += list(V)+[c]
        S += [(c, V[0])]
    elif k == 2:  # linear algebra: sheared lattice and a basis
        sh = .45*np.sin(1.3*t); g = np.linspace(-1, 1, 5)*.7*R
        for v in g:
            S += [(c+np.array([v+sh*(-.7*R), -.7*R]), c+np.array([v+sh*(.7*R), .7*R])), (c+np.array([-.7*R+sh*v, v]), c+np.array([.7*R+sh*v, v]))]
        S += arrow(c, c+np.array([.75*R, 0]), 8)+arrow(c, c+np.array([sh*(-.75*R), -.75*R]), 8)
    elif k == 3:  # topology: nested open sets
        for i, r in enumerate((.95, .65, .35)):
            A, B = circ(c, r*R, 56, lambda a, i=i: 1+.09*np.sin(3*a+1.7*t+i)+.05*np.cos(5*a-t)); S += list(zip(A, B))
        P += [c]
    elif k == 4:  # category: a commuting triangle
        V = [c+R*np.array([-.75, .5]), c+R*np.array([.75, .5]), c+R*np.array([0, -.75])]
        P += V; S += arrow(V[0], V[1])+arrow(V[1], V[2])+arrow(V[0], V[2])
    elif k == 5:  # homological algebra: a chain complex with a moving element
        xs = np.linspace(-1, 1, 5)*R; V = [c+np.array([x, 0]) for x in xs]; P += V
        for i in range(4): S += arrow(V[i], V[i+1], 7)
        u = (t*.8) % 1; P += [V[0]+(V[-1]-V[0])*u]
    elif k == 6:  # functional analysis: functions as points of a space
        x = np.linspace(-1, 1, 60)*R
        for f, ph, amp in ((1.5, 0, .45), (3, 1, .3), (5, 2, .2)):
            y = amp*R*np.sin(f*np.pi*x/R+ph+1.5*t); Q = c+np.c_[x, y]; S += list(zip(Q[:-1], Q[1:]))
    return S, P

# Cantor dust for condensed mathematics (extremally disconnected / profinite pictures)
def cantor(level):
    P = np.zeros((1, 2))
    for l in range(level):
        d = 3.0**-(l+1)*2
        P = (P[:, None, :]+np.array([[-1, -1], [-1, 1], [1, -1], [1, 1]])[None]*d).reshape(-1, 2)
    return P
CD = [cantor(l) for l in range(7)]

# ---------------- Bourbaki: the big edifice ----------------
ROOTS = np.array([[-2000, 1650], [0, 1650], [2000, 1650]], float)
ROOTN = ['Algebraic structures', 'Order structures', 'Topological structures']
bp = []
r2 = np.random.default_rng(5)
while len(bp) < 1700:
    c = np.array([r2.uniform(-3300, 3300), r2.uniform(-1100, 1600)])
    dome = (c[0]/3400)**2+((c[1]-1650)/2750)**2 < 1
    hole = (c[0]/1010)**2+((c[1]-60)/420)**2 < 1
    if dome and not hole: bp.append(c)
BP = np.array(bp); BT = BP[:, 1]
dr = np.min(np.hypot(BP[:, None, 0]-ROOTS[None, :, 0], BP[:, None, 1]-ROOTS[None, :, 1]), 1)
BB = 17.0+2.5*dr/dr.max()+r2.uniform(0, .25, len(BP))
ALLW = np.r_[ROOTS, BP]; ALLWB = np.r_[np.full(3, 16.9), BB]
q = cKDTree(ALLW).query(ALLW, 5)[1]
BE = np.array(sorted({tuple(sorted((i, int(j)))) for i in range(len(ALLW)) for j in q[i, 1:3]}))
# new structures sprouting beyond the frontier
top = np.argsort(BT)[:30]
NEW = BP[top]+np.c_[r2.uniform(-120, 120, 30), -r2.uniform(170, 380, 30)]; NEWB = 19.9+r2.uniform(0, 1.1, 30)

_y, _x = np.mgrid[:H, :W]
VIGN = (1-.35*(((_x-W/2)/(W/2))**2+((_y-H/2)/(H/2))**2)).astype(np.float32)
TITLEBAND = np.exp(-((_y-H/2+10)/230.)**2).astype(np.float32)

def frame(n):
    t = n/FPS; s, _, _ = cam(t); img = np.zeros((H, W, 3), np.float32)
    # 1. wall of symbols
    wa = ss(0, .6, t)*(1-ss(2.7, 3.8, t))
    if wa > 0:
        off = int(40*t); sl = WALL[off+200:off+200+H]
        img += (wa*.75*sl)[..., None]*np.array([.85, .83, .78])
    # 2. particles condensing from the wall into the map
    gold = np.zeros(W*H); blue = np.zeros(W*H)
    if 2.6 < t < 5.6:
        r3 = np.random.default_rng(9); N = 3000
        tgt = r3.integers(len(ALLP), size=N); st = np.c_[r3.uniform(0, W, N), r3.uniform(0, H, N)]
        t0 = np.clip(ALLB[tgt]-1.3, 2.6, None); u = ss(t0, ALLB[tgt], t)[:, None]
        e = np.c_[proj(ALLP[tgt], t)]; Pp = st*(1-u)+e*u
        splat(gold, Pp[:, 0], Pp[:, 1], .35*(1-u[:, 0]*.85)*ss(2.6, 3.2, t)*(t < ALLB[tgt]+.05))
    # 3. the map
    fade_map_lab = 1-ss(17.0, 18.0, t)
    x, y = proj(ALLP, t); wnode = np.r_[np.full(len(MP), 4.0), np.full(len(NP_), .7)]
    splat(gold, x, y, wnode*pop(t, ALLB)*np.clip(s*1.2, .35, 1))
    i, j = NE.T; b = np.maximum(ALLB[i], ALLB[j]); wlines(gold, ALLP[i], ALLP[j], (t-b)/.4, np.full(len(i), .035*np.clip(s, .4, 1)), t)
    i, j = MEDGE.T; b = np.maximum(MB[i], MB[j]); wlines(gold, MP[i], MP[j], (t-b)/.5, np.full(len(i), .22*np.clip(s, .4, 1)), t)
    # traditional walker
    if 5.2 < t < 7.8:
        wp = walker(t)[None]; wx, wy = proj(wp, t); a = ss(5.2, 5.5, t)*(1-ss(7.3, 7.8, t))
        splat(gold, wx, wy, np.array([9.*a])); wlines(gold, PATH[:1], wp, np.ones(1), np.array([.5*a]), t)
    # AI sweep
    if SWEEP0-.2 < t < SWEEP1+.6:
        yy = sweep_y(t); a = ss(SWEEP0-.2, SWEEP0+.3, t)*(1-ss(SWEEP1, SWEEP1+.6, t))
        wlines(blue, np.array([[-980, yy]]), np.array([[980, yy]]), np.ones(1), np.array([.35*a]), t)
        for k in range(3): wlines(blue, np.array([[-980, yy+12*(k+1)]]), np.array([[980, yy+12*(k+1)]]), np.ones(1), np.array([.08*a/(k+1)]), t)
    nx, ny = proj(NP_, t); splat(blue, nx, ny, 1.3*np.exp(-np.maximum(t-NA, 0)/.35)*(t > NA)*np.clip(s, .4, 1))
    # glyphs grow when the sweep reaches each major node (they stay)
    for k in range(7):
        g = ss(MA[k], MA[k]+.7, t)
        if g <= 0: continue
        S, P = glyph(k, MP[k], 54*g, t)
        if S: A = np.array([a for a, _ in S]); B = np.array([b for _, b in S]); wlines(blue, A, B, np.ones(len(A)), np.full(len(A), .3*np.clip(s, .4, 1)), t)
        if P: P = np.array(P); px, py = proj(P, t); splat(blue, px, py, np.full(len(P), 2.2*np.clip(s, .4, 1)))
        splat(blue, *proj(MP[k:k+1], t), np.array([6*np.exp(-max(t-MA[k], 0)/.25)]))
    # condensed mathematics: Cantor dust bloom
    if t > 13.0:
        g = ss(13.0, 14.2, t); lev = np.clip((t-13.2)/.5, 0, 6); l0 = int(np.floor(lev)); fr = ss(0, 1, lev-l0)
        Pa = CD[l0]; Pb = CD[min(l0+1, 6)]
        Pa = np.repeat(Pa, len(Pb)//len(Pa), 0) if len(Pb) > len(Pa) else Pa
        rot = .12*(t-13); Rm = np.array([[np.cos(rot), -np.sin(rot)], [np.sin(rot), np.cos(rot)]])
        Q = MP[7]+((Pa*(1-fr)+Pb*fr)@Rm.T)*118*g
        qx, qy = proj(Q, t); wq = np.full(len(Q), 30./len(Q)**.62)*np.clip(s, .45, 1)
        splat(blue, qx, qy, wq*1.2); splat(gold, qx, qy, wq*.5)
    # 4. Bourbaki edifice
    if t > 16.8:
        x, y = proj(ALLW, t); splat(gold, x, y, np.r_[np.full(3, 70.), np.full(len(BP), 1.1)]*pop(t, ALLWB))
        i, j = BE.T; b = np.maximum(ALLWB[i], ALLWB[j]); wlines(gold, ALLW[i], ALLW[j], (t-b)/.35, np.full(len(i), .12), t)
        x, y = proj(NEW, t); splat(blue, x, y, 5.*pop(t, NEWB)*(1+.4*np.sin(9*t+np.arange(30))))
        src = cKDTree(BP).query(NEW)[1]; wlines(blue, BP[src], NEW, (t-NEWB+.4)/.4, np.full(30, .3), t)
    img += glow(gold, 1.5, .13)[..., None]*GOLD
    img += glow(blue, 1.4, .16)[..., None]*ICE
    img = 1-np.exp(-1.5*img)
    img *= VIGN[..., None]
    # title backdrop
    tt = ss(20.1, 20.8, t)
    if tt > 0: img *= 1-.82*tt*TITLEBAND[..., None]
    # 5. text
    items = []
    for a0, a1, s_ in CAP:
        o = float(ss(a0, a0+.45, t)*(1-ss(a1-.35, a1, t)))
        if o > 0: items.append((s_, F_CAP, W/2, 985, o, 'mm'))
    o = float(ss(CAP_TOP[0], CAP_TOP[0]+.45, t)*(1-ss(CAP_TOP[1]-.35, CAP_TOP[1], t)))
    if o > 0: items.append((CAP_TOP[2], F_CAP, W/2, 80, o, 'mm'))
    for k, (name, p, tb) in enumerate(MAJ):
        o = float(ss(tb+.15, tb+.6, t))*fade_map_lab
        if o <= 0: continue
        x, y = proj(np.array([p], float), t)
        if k == 7: items.append((name, F_LAB_B, x[0], y[0]-150, o, 'mm'))
        else: items.append((name, F_LAB, x[0], y[0]+64, o*.92, 'mm'))
    if 5.2 < t < 7.8:
        wp = walker(t)[None]; wx, wy = proj(wp, t); yr = int(1+7*ss(5.3, 7.3, t))
        items.append((f'Year {yr}', F_SMALL, wx[0]+26, wy[0]+4, ss(5.3, 5.6, t)*(1-ss(7.3, 7.8, t)), 'lm'))
    if 14.4 < t < 16.9:
        items.append(('built from extremally disconnected compact spaces', F_SMALL, W/2+140, H/2-235, ss(14.4, 14.9, t)*(1-ss(16.4, 16.9, t)), 'lm'))
    if t > 17.4:
        x, y = proj(ROOTS, t)
        for k in range(3): items.append((ROOTN[k], F_ROOT, x[k], y[k]+48, ss(17.4, 18.0, t)*(1-ss(19.9, 20.4, t)), 'mm'))
    if tt > 0:
        items.append(('The Philosophization of Mathematics', F_T1, W/2, H/2-40, tt, 'mm'))
        items.append(('With AI, understand mathematics from above, and create new structures.', F_T2, W/2, H/2+50, ss(20.5, 21.1, t), 'mm'))
    a, sh = text_layer(items)
    if a is not None:
        img = img*(1-.75*sh[..., None]); img = img*(1-a[..., None])+a[..., None]*TXT
    img *= ss(0, .3, t)
    g = np.random.default_rng(n).normal(0, .5, (H, W, 1))
    return np.clip(img*255+g, 0, 255).astype(np.uint8)

def fb(n): return frame(n).tobytes()
if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for t in sys.argv[2:]: Image.fromarray(frame(int(float(t)*FPS))).save(f'still_{t}.png')
    else:
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', sys.argv[1]], stdin=subprocess.PIPE)
        with Pool(8) as pool:
            for b in pool.imap(fb, range(int(DUR*FPS)), chunksize=4): p.stdin.write(b)
        p.stdin.close(); sys.exit(p.wait())
