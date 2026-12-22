# 什么是人类的知识：约 19 秒，1920x1080。用法: python render.py out.mp4  |  python render.py still 4.5 8 11
import sys, subprocess
import numpy as np, cv2
from multiprocessing import Pool
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image, ImageDraw, ImageFont
cv2.setNumThreads(1)
W, H, FPS, DUR = 1920, 1080, 30, 19.0
GOLD = np.array([1.0, .68, .26]); BLUE = np.array([.22, .55, 1.0]); ICE = np.array([.45, .82, 1.0])
rng = np.random.default_rng(7)
FONT = '/System/Library/Fonts/Hiragino Sans GB.ttc'
def ss(a, b, t): x = np.clip((t-a)/(b-a), 0, 1); return x*x*(3-2*x)

# 镜头：每单位多少像素（金色网半径 = 1）
_cam = PchipInterpolator([0, 3, 6, 9, 12, 13.5, 15.2, 19], np.log([330, 300, 200, 135, 98, 30, 6.5, 5.6]))
cam = lambda t: float(np.exp(_cam(t)))

# ---- 人类：金色 ----
pts = [np.zeros(2)]
while len(pts) < 170:
    c = rng.uniform(-1, 1, 2)
    if np.hypot(*c) < 1 and min(np.hypot(*(c-p)) for p in pts) > .105: pts.append(c)
    elif rng.random() < .0004: break
G = np.array(pts); gr = np.hypot(*G.T)
gb = .15 + 2.5*gr**.9 + rng.uniform(0, .25, len(G)); gb[0] = .1
ge = np.array(sorted({tuple(sorted((i, j))) for i, q in enumerate(cKDTree(G).query(G, 4)[1]) for j in q[1:]}))
gw = rng.uniform(.6, 1.5, len(G))

# ---- 数学：在 (log r, θ) 里均匀撒点，各尺度看起来一样 ----
N = 46000; RM = 260.
u = rng.random(N*5); k = .3
r = ((1.06**k) + u*(RM**k-1.06**k))**(1/k)
half = np.interp(np.log(r)+np.where(r > 7.5, rng.normal(0, .16, N*5), 0), np.log([1, 2, 9.5, 12, 15]), [.55, .75, .88, 1.6, np.pi])
th = rng.uniform(-1, 1, N*5)*half
f = gaussian_filter(rng.standard_normal((256, 256)), 5, mode='wrap'); f /= f.std()
v = map_coordinates(f, [np.log(r)*32 % 256, (th/(2*np.pi) % 1)*256], order=1, mode='grid-wrap')
keep = np.flatnonzero(rng.random(N*5) < np.clip(.28+.35*v, .03, 1))[:N]
r, th = r[keep], th[keep]; o = np.argsort(r); r, th = r[o], th[o]
M = np.c_[r*np.cos(th), r*np.sin(th)]
front = PchipInterpolator(np.log([1.0, 1.35, 2.2, 4.2, 8, 13, 60, 280]), [3.2, 4.6, 6, 8, 10, 12, 13.6, 15.1])
mb = front(np.log(r)) + rng.exponential(.28, len(r))
nn = cKDTree(np.c_[np.log(r), th]).query(np.c_[np.log(r), th], 7)[1]
ed = set()
for i in range(len(r)):
    c = 0
    for j in nn[i, 1:]:
        if j < i: ed.add((i, int(j))); c += 1
        if c == 2: break
me = np.array(sorted(ed)); mw = rng.uniform(.35, 1.2, len(r))*(1+1.6*(rng.random(len(r)) < .04))
# 根部接到金色网
root = np.flatnonzero(r < 1.5)[::14]; rg = cKDTree(G).query(M[root])[1]

# ---- 实验科学：一圈一圈 ----
L, lb, le = [], [], []; prev = None
for q in range(10):
    R = 1.35+.62*q; n = 5+2*q; a = np.radians(209)+np.linspace(-.36, .36, n)
    t0 = 4.2+q*.8 if q < 3 else 6.6+(q-3)*.8
    ids = list(range(len(L), len(L)+n))
    for a_ in a: L.append([R*np.cos(a_), -R*np.sin(a_)]); lb.append(t0+.25*abs(a_-a.mean())/.36)
    le += list(zip(ids[1:], ids[:-1]))
    if prev: le += [(i, prev[int(round(x*(len(prev)-1)/(n-1)))]) for x, i in enumerate(ids)]
    prev = ids
L = np.array(L); lg = cKDTree(G).query(L[:5])[1]; lb = np.array(lb); le = np.array(le)
# ---- 大科学工程：很久才亮一个 ----
ang = np.radians([152, 156, 147, 153]); BR = np.array([.95, 2.3, 4.1, 6.3])
B = np.c_[BR*np.cos(ang), -BR*np.sin(ang)]; bb = np.array([3.6, 6.2, 9.0, 11.6])

def splat(buf, x, y, w):
    m = (x > 1) & (x < W-2) & (y > 1) & (y < H-2) & (w > .002)
    x, y, w = x[m], y[m], w[m]; ix, iy = x.astype(int), y.astype(int); fx, fy = x-ix, y-iy
    for dx, dy, q in ((0, 0, (1-fx)*(1-fy)), (1, 0, fx*(1-fy)), (0, 1, (1-fx)*fy), (1, 1, fx*fy)):
        buf += np.bincount((iy+dy)*W+ix+dx, weights=q*w, minlength=W*H)
def proj(P, s): return P[:, 0]*s+W/2, P[:, 1]*s+H/2
def lines(buf, A, Bp, prog, w, s):
    ax, ay = proj(A, s); bx, by = proj(Bp, s); bx = ax+(bx-ax)*prog; by = ay+(by-ay)*prog
    vis = (np.maximum(ax, bx) > 0) & (np.minimum(ax, bx) < W) & (np.maximum(ay, by) > 0) & (np.minimum(ay, by) < H) & (prog > 0) & (w > .003)
    ax, ay, bx, by, w = (z[vis] for z in (ax, ay, bx, by, w))
    if not len(ax): return
    n = np.minimum(np.hypot(bx-ax, by-ay).astype(int)+1, 2500); i = np.repeat(np.arange(len(n)), n)
    u = (np.arange(n.sum())-np.repeat(np.cumsum(n)-n, n))/np.repeat(n, n)
    splat(buf, ax[i]+(bx-ax)[i]*u, ay[i]+(by-ay)[i]*u, w[i])
def pop(t, b, d=.35):
    a = t-b; return np.where(a > 0, np.clip(a/d, 0, 1)+1.8*np.exp(-np.maximum(a, 0)/.18)*(a > 0), 0)
def glow(buf, core, g):
    b = buf.reshape(H, W).astype(np.float32); out = cv2.GaussianBlur(b, (0, 0), core)*core*core*6.28
    sm = cv2.resize(b, (W//4, H//4), interpolation=cv2.INTER_AREA)
    for sg, a in ((2.5, 1.0), (8, .9), (24, .8)):
        out += g*a*cv2.resize(cv2.GaussianBlur(sm, (0, 0), sg), (W, H), interpolation=cv2.INTER_LINEAR)*16/1.0
    return out

# ---- 字幕：(起, 止, x, y, 对齐, [(文字, 字号, 粗)]) ----
CAP = [(.5, 2.9, 960, 950, [('什么是人类的知识？', 66, 1)]),
       (3.3, 5.8, 960, 950, [('当 AI 开始自己创造知识', 66, 1)]),
       (6.3, 12.0, 1500, 880, [('数学', 60, 1), ('自主生长', 40, 0)]),
       (7.3, 12.0, 830, 900, [('实验科学', 60, 1), ('工业化', 40, 0)]),
       (8.3, 12.0, 330, 110, [('大科学工程', 60, 1), ('受制于现实', 40, 0)]),
       (12.9, 15.3, 960, 930, [('绝大多数，没有人能理解', 66, 1)]),
       (15.9, 99, 960, 760, [('在认知上保持谦逊', 62, 1), ('在价值和责任上保持自主', 62, 1)])]
def layer(c):
    im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); y = c[3]
    for s, z, b in c[4]:
        d.text((c[2], y), s, font=ImageFont.truetype(FONT, z, index=2 if b else 0), fill=255 if b else 205, anchor='mm'); y += int(z*1.35)
    a = np.asarray(im, np.float32)/255
    sh = cv2.resize(cv2.GaussianBlur(cv2.dilate(cv2.resize(a, (W//4, H//4), interpolation=cv2.INTER_AREA), np.ones((9, 9))), (0, 0), 9), (W, H))
    return a, np.clip(sh*1.3, 0, 1)
LAY = [layer(c) for c in CAP]

_y, _x = np.mgrid[:H, :W]; HALO = np.exp(-((_x-W/2)**2+(_y-H/2)**2)/(2*95**2)).astype(np.float32)
def frame(n):
    t = n/FPS; s = cam(t); img = np.zeros((H, W, 3), np.float32)
    dim = 1-.88*ss(15.1, 16.3, t)
    # 数学
    buf = np.zeros(W*H); px = .17*r*s; lod = np.clip(px/20, 0, 1)**1.9
    act = mb < t; x, y = proj(M[act], s); splat(buf, x, y, (mw*lod)[act]*pop(t, mb[act])*.95)
    i, j = me.T; a = mb[i] < t+.3
    lines(buf, M[j[a]], M[i[a]], np.clip((t+.3-mb[i[a]])/.4, 0, 1), .085*lod[i[a]], s)
    if s > 40: lines(buf, G[rg], M[root], np.clip((t+.3-mb[root])/.4, 0, 1), np.full(len(root), .13), s)
    img += (glow(buf, 1.15, .10)*dim)[..., None]*BLUE
    # 实验科学 + 大科学工程
    buf = np.zeros(W*H); lo = np.clip(s/60, .12, 1); x, y = proj(L, s); splat(buf, x, y, 1.5*lo*pop(t, lb))
    i, j = le.T; lines(buf, L[j], L[i], np.clip((t+.2-lb[i])/.3, 0, 1), np.full(len(i), .16*lo), s)
    x, y = proj(B[1:], s); splat(buf, x, y, 14*lo*pop(t, bb[1:], .6))
    if s > 60: lines(buf, G[lg], L[:5], np.clip((t+.2-lb[:5])/.3, 0, 1), np.full(5, .16), s)
    lines(buf, B[:-1], B[1:], np.clip((t-bb[:-1])/(bb[1:]-bb[:-1]), 0, 1), np.full(3, .3*lo), s)
    img += (glow(buf, 1.6, .16)*dim)[..., None]*ICE
    # 人类
    buf = np.zeros(W*H); lo = np.clip(s/150, .05, 1); x, y = proj(G, s); splat(buf, x, y, 1.9*gw*lo*pop(t, gb))
    i, j = ge.T; b = np.maximum(gb[i], gb[j]); lines(buf, G[i], G[j], np.clip((t-b)/.4, 0, 1), np.full(len(i), .22*lo), s)
    br = 1+.12*np.sin(2*np.pi*(t-15)/2.2)*ss(15.5, 16.5, t)
    end = np.zeros(W*H); splat(end, np.array([W/2]), np.array([H/2]), np.array([26.*ss(13.8, 16, t)]))
    img *= 1-.75*ss(14.5, 16.3, t)*HALO[..., None]
    img += (glow(buf, 1.6, .15)*br+glow(end, 3.2, .5)*br)[..., None]*GOLD
    img = 1-np.exp(-1.5*img)
    for c, (a, sh) in zip(CAP, LAY):
        o = float(ss(c[0], c[0]+.45, t)*(1-ss(c[1]-.35, c[1], t)))
        if o > 0: img = img*(1-.8*o*sh[..., None]); img = img*(1-o*a[..., None])+o*a[..., None]*np.array([.97, .96, .93])
    img *= 1-ss(DUR-.35, DUR, t)*.0
    g = np.random.default_rng(n).normal(0, .5, (H, W, 1))
    return np.clip(img*255+g, 0, 255).astype(np.uint8)
def fb(n): return frame(n).tobytes()
if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for t in sys.argv[2:]: Image.fromarray(frame(int(float(t)*FPS))).save(f'still_{t}.png')
    else:
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', sys.argv[1]], stdin=subprocess.PIPE)
        with Pool(12) as pool:
            for b in pool.imap(fb, range(int(DUR*FPS)), chunksize=4): p.stdin.write(b)
        p.stdin.close(); sys.exit(p.wait())
