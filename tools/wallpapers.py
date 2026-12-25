#!/usr/bin/env python3
"""Render the Aurora wallpaper collection. Offline artwork tool; never run by the shell."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter, map_coordinates

OUT = Path(__file__).resolve().parents[1] / 'assets' / 'wallpapers'
PI = np.pi
sin, cos, exp = np.sin, np.cos, np.exp


def rgb(hex_value):
    return np.array(list(bytes.fromhex(hex_value)), dtype=np.float32)


def sat(a):
    return np.clip(a, 0., 1.)


def step(a, b, x):
    t = sat((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def blend(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


def ramp(t, colors):
    colors = np.array([rgb(c) for c in colors.split()])
    nodes = np.linspace(0, 1, len(colors))
    return np.stack([np.interp(t, nodes, channel).astype('f') for channel in colors.T], -1)


def gauss(x):
    return exp(-np.square(x))


class Paper:
    def __init__(self, width, light):
        h = width * 9 // 16
        self.width, self.height, self.light = width, h, light
        self.px = 1.0 / h
        self.x = np.linspace(0, 1, width, dtype='f')[None, :]
        self.y = np.linspace(0, 1, h, dtype='f')[:, None]
        self.rng = np.random.default_rng(4932)

    def cloud(self, x, y, scale):
        grid = self.rng.standard_normal((256, 256), dtype='f')
        xy = np.broadcast_arrays(x * scale + 80, y * scale + 80)
        return map_coordinates(grid, xy, order=3, mode='grid-wrap')

    def save(self, name, target, grain):
        pixels = getattr(self, name)()
        pixels += grain * self.rng.standard_normal((self.height, self.width, 1), dtype='f')
        image = Image.fromarray(np.clip(pixels + .5, 0, 255).astype('uint8'))
        path = target / (name + ('-light' if self.light else '-dark') + '.webp')
        image.save(path, quality=92, method=6)
        print(f'{path.name:18} {path.stat().st_size // 1024:5} KiB', flush=True)

    def fold(self):
        """Grazing light on deep pleats. Each spline is an edge of the same cloth."""
        x, y = self.x, self.y
        ink = '060613 100b2d 20124e 35237f 5131c0 7752ec 9978fc b7a4ff e0daff fcfaff'
        chalk = '403e88 6457b1 8171d3 9d8fe7 b4a6fc ccc0ff dbd2ff eae5fe f7f5ff ffffff'
        palette = chalk if self.light else ink
        glow = .22 * gauss((x - .75) / .42) * gauss((y - .19) / .56)
        glow += .16 * gauss((x - .03) / .24) * gauss((y - .45) / .4)
        paper = ramp(.024 + glow + (.71 if self.light else .0), palette)

        def pleat(points, body, light, tint):
            nonlocal paper
            edge = CubicSpline(*zip(*points), bc_type='natural')
            crest = edge(x).astype('f')
            slope = edge(x, 1).astype('f')
            d = (y - crest) / np.sqrt(1 + (.5625 * slope) ** 2)
            t = d / body
            # As a fold turns away from the light its specular lobe narrows.
            u = np.maximum(0, t)
            spec = (.44 * exp(-2.4 * u) + .19 * gauss((u - .065) / .12)
                    + .12 * exp(-9 * u) + .08 * exp(-80 * u))
            shade = .018 + (.17 + spec) * light
            shade += .135 * gauss((u - .51) / .53) * (.15 + .85 * light)
            shade *= .22 + .78 * exp(-.85 * u * u)
            shade += .012 * exp(-13 * u) * (1 + cos(230 * u))
            # Fine yarns run parallel to the bias. Suppress unresolved threads.
            thread = 96 * np.log1p(u * 1.8) * (body ** .7)
            contrast = (.006 + .022 * light) * exp(-1.6 * u)
            shade += contrast * sin(thread * 2 * PI) * step(650, 1750, self.width)
            if self.light:
                shade = .22 + shade * .8
            fabric = ramp(shade, palette)
            fabric += (light * gauss((u - .18) / .42))[..., None] * np.asarray(tint, 'f')
            contact = exp(13 * np.minimum(d, 0)) * (.29 if self.light else .61)
            paper = blend(paper, rgb('8472ba' if self.light else '080520'), contact)
            paper = blend(paper, fabric, step(-.66 * self.px, .66 * self.px, d))

        pleat([(-.1,.235),(.14,.21),(.42,.42),(.59,.37),(.77,-.11),(.91,-.19),(1.1,-.27)],
              .48, .12 + .36 * gauss((x - .15) / .17) + .6 * gauss((x - .68) / .14), (4,-3,1))
        pleat([(-.1,.43),(.02,.31),(.18,.29),(.36,.54),(.5,.68),(.77,.55),(1.1,.46)],
              .36 + .14 * x, .075 + .84 * gauss((x - .14) / .17), (11,1,0))
        pleat([(-.1,.45),(.07,.437),(.245,.57),(.4,.875),(.6,.98),(1.1,.75)],
              .4 + .05 * x, .06 + .88 * gauss((x - .035) / .19), (-11,0,10))
        pleat([(-.06,.93),(.14,.89),(.37,.68),(.56,.41),(.71,.004),(.85,-.25),(1.18,-.22)],
              .48 + .25 * x, .2 + .59 * gauss((x - .58) / .25), (0,-5,5))
        pleat([(-.1,.635),(.155,.797),(.306,.72),(.58,.56),(.74,.219),(.906,-.11),(1.1,-.15)],
              .49, .095 + .35 * gauss((x - .24) / .135) + .85 * gauss((x - .88) / .168), (8,-4,1))
        pleat([(-.08,1.02),(.066,.91),(.32,.76),(.56,.68),(.76,.41),(.93,.239),(1.1,.255)],
              .42 + .28 * x, .07 + .8 * gauss((x - .158) / .21) + .5 * gauss((x - .76) / .16), (16,-3,1))
        pleat([(-.1,1.4),(.27,1.06),(.5,.92),(.7,.67),(.89,.396),(1.08,.48)],
              .24 + .24 * x, .098 + .81 * gauss((x - .92) / .195), (-22,-4,12))
        pleat([(-.1,1.5),(.46,1.26),(.73,.94),(.93,.683),(1.12,.62)],
              .43, .08 + .4 * gauss((x - .89) / .2), (-8,-4,9))
        return paper

    def orbit(self):
        x, y = (self.x - .61) * 16 / 9, self.y - .493
        d = np.hypot(x, y)
        sky = 'ffe8c6 ffb998 d28487 6a486a 211c46 100f28 09091a'
        if self.light:
            sky = 'ffedc7 fdb697 ffb3ae eeb3ba d4c0d9 c4c7e2 b9c1e6'
        halo = gauss((x - .238) / .25) * gauss((y + .24) / .24)
        color = ramp(.07 + .62 * (d - .25) + .34 * step(.27,.42,d) + .22 * (y - x), sky)
        color = blend(color, rgb('ffecd4'), .6 * halo)
        # A soft, cool terminator and a thin hot rim on the planet.
        body = ramp(.19 + .86 * (x - y) + .25 * gauss((d - .3) / .043),
                    '423956 8b6f94 d597a1 ffae94 ffd398' if self.light else
                    '090a1e 121024 231732 42223d 8b4050')
        rim = step(.25,.55,x - y) * (exp(-350 * abs(d - .299)) + .31 * exp(-75 * abs(d - .299)))
        body = blend(body, rgb('ffdfb1'), sat(rim))
        color = blend(body, color, step(-self.px, self.px, d - .30))
        a, b = x * .818 - y * .575, x * .575 + y * .818
        radius = np.hypot(.24 * a, b)
        for r, strength in ((.19,.64), (.197,.22), (.269,.39)):
            shine = gauss((radius - r) / (.0004 + .46 * self.px)) * strength
            line = np.where(b > 0, 1., step(.3,.301,d)) * shine
            color = blend(color, rgb('fff0d2'), line)
        for u, v, size in ((-.645,.227,.037),(.477,-.196,.012),(-.317,-.083,.007)):
            length = np.hypot(x - u, y - v)
            color = blend(color, rgb('ffbd98'), .18 * gauss(length / (2 * size)))
            moon = ramp(.71 + .41 * (x - u - y + v) / size, '593957 d67b74 ffc597 fff1d9')
            color = blend(color, moon, step(self.px,-self.px,length - size))
        return color

    def mist(self):
        x, y = self.x, self.y
        sky = '6b75a1 f0abab f9c9a9' if not self.light else '93b5d3 fbdcce fff3df'
        backlight = gauss((x - .31) / .24) * gauss((y - .29) / .2)
        scene = ramp(y * 1.9 + .34 * backlight, sky)
        r = np.hypot((x - .31) * 16/9, y - .29)
        scene = blend(scene, rgb('fff8df'), .95 * step(self.px,-self.px,r - .039))
        mist = .46 * self.cloud(x, 3*y, 5) + .25 * self.cloud(x, 3*y, 11)
        mist += .12 * self.cloud(x, 5*y, 20) + .06 * self.cloud(x, 4*y, 41)
        scene = blend(scene, rgb('ffefdb'), .32 * sat(mist + .17) * gauss((y - .3) / .13))
        ridges = [( .31, .14, .82), ( .38, .13, .10), ( .47, .19, .65), ( .54, .1, .39),
                  ( .64, .22, .05), ( .7, .22, .76), ( .81, .23, .08), ( .94, .32, .96),
                  (1.22, .51, -.036)]
        for i, (h, rise, peak) in enumerate(ridges):
            z = i / (len(ridges) - 1)
            height = h - rise * gauss((x - peak) / (.19 + .14 * z))
            height += .10 - .07 * z + .018 * sin(31 * x + i * 5)
            for k in range(1, 12):
                freq = 3 * 2 ** k
                height += .036 * (.57 ** k) * self.cloud(x, x*0, freq)
            if i >= 4:
                # Staggered fir silhouettes on the ridgeline.
                for j in (1., 1.33):
                    count = int(j * (1320 - 139 * i))
                    tx = x * count
                    scale = self.rng.uniform(.2, 1., count + 1).astype('f')[np.int32(tx)]
                    height -= (i - 3) ** 2 * .00156 * scale * (1 - abs(tx % 1 - .5) * 2)
            dist = y - height
            ridge = ramp(.94 * z, '9a959f a99eaa 7995a7 437188 1e4158' if self.light else
                         'a06f83 7c6381 4a476b 282b4e 0b152d 050c1d')
            vapor = ramp(z, 'ffdbc0 e4d0cd c6dce6 d6e5e9' if self.light else
                         'edb6a4 cc9ca6 737395 303964')
            fog = step(-.034,.14,dist + .066 * mist) * (.88 - .63 * z**2)
            haze = blend(ridge, vapor, sat(fog + .42 * (1-z) * backlight))
            scene = blend(scene, haze, step(-self.px,self.px,dist))
        return scene

    def dune(self):
        x, y = self.x, self.y
        colors = ('492236 994444 df7141 f2a253 ffd398 ffebcc' if self.light else
                  '23142a 4f1b28 8c3224 c15029 e87532 ffa861 ffe3a5')
        sky = ramp(.4 + .27 * gauss((x - .24)/.35) + .28 * y + .11 * self.light, colors)

        def sand(curve, light, strength):
            nonlocal sky
            crest = CubicSpline(*zip(*curve), bc_type='natural')(x).astype('f')
            d = y - crest
            t = np.maximum(0, d)
            phase = (x - .18 + .15 * sin(3 * x) - .1 * t) * 650 + t * 57
            phase += 2 * sin(phase * .045) * sin(7 * y) + 4 * sin(36 * y + x * 8)
            ripples = (.64 * sin(phase) + .36 * sin(phase * 2)) * step(.03,.27,t)
            v = .028 + strength * (.17 + .73 * light) * exp(-2.7 * t)
            v += .054 * exp(-55 * t) + .044 * ripples * light
            v += .2 * self.light
            v += .022 * (1 - light) * gauss((t - .26) / .13)
            sky = blend(sky, ramp(v, colors), step(-self.px,self.px,d))

        sand([(-.1,.09),(.19,.182),(.48,.108),(.68,.215),(.96,.05),(1.1,.03)],
             step(.02,.5,x) * .55 + .12, .92)
        sand([(-.1,.16),(.125,.266),(.34,.229),(.72,.466),(1.1,.45)],
             .72 * step(.18,.34,x), .86)
        sand([(-.1,.71),(.37,.465),(.62,.31),(.775,.181),(.93,.257),(1.1,.399)],
             .09 + .79 * step(.65,.9,x), 1.)
        sand([(-.1,.37),(.08,.39),(.41,.54),(.62,.548),(.96,.4),(1.1,.31)],
             .7 * step(.74,.24,x) + .16, 1.)
        sand([(-.1,.61),(.21,.71),(.47,.599),(.764,.79),(1.1,.65)],
             .04 + .83 * step(.325,.554,x), 1.)
        sand([(-.1,1.21),(.23,1.),(.64,.805),(.87,.558),(1.2,.58)],
             .11 + .89 * step(.61,1.1,x), .94)
        sand([(-.1,.695),(.15,.841),(.43,.856),(.8,1.2),(1.1,1.3)],
             .01 + .69 * step(.12,.54,x), .99)
        return sky

    def depth(self):
        x, y = self.x, self.y
        # Refract the light through a rippling ceiling of water.
        v = 1 / (y + .51)
        u = (x - .66) * v
        cloud = .5 * self.cloud(u, v * 2, 3) + .21 * self.cloud(u, v * 2, 8)
        cloud += .105 * self.cloud(u, v * 2, 15) + .045 * self.cloud(u, v * 2, 30)
        caustic = gauss((cloud + .16) / .08) + .55 * gauss((cloud - .29) / .13)
        wave = .28 * (.87 * cloud + caustic) * gauss(y / .26)
        ray = .55 * self.cloud(u, y * .07, 14) + .38 * self.cloud(u, y * .14, 34)
        ray += .27 * self.cloud(u, y * .07, 70) + .09 * self.cloud(u, y * .07, 155)
        sun = gauss((u + .08) / .75)
        glow = exp(-2.18 * y) * (.66 + .47 * sun)
        brightness = (.55 + .22 * sun + .19 * ray + wave) * glow
        brightness += .05 * self.cloud(x, y, 4) * glow
        if self.light:
            brightness = brightness * .56 + .44
        water = ramp(brightness, '030b20 03223a 033e53 016070 058584 28a79b 75d8ba c0f8db fbfff0')
        return gaussian_filter(water, (self.height * .0011, self.height * .0011, 0))

    def prism(self):
        x, y = self.x, self.y
        backdrop = '18183e 394583 768fdb 96bae7' if not self.light else '8a98d3 b5cae6 d7eaf6 f1f1ff'
        field = .76 * gauss((x - .12)/.56) * gauss((y - .14)/.83) + .16 * x
        glass = ramp(field, backdrop)
        for i, (origin, slope, strength) in enumerate(((.08,.5,.66), (.28,.34,.7),
                                                      (.587,.236,.92), (.87,-.34,.99), (1.18,-.605,.83))):
            d = x + slope * (y - .6) - origin
            u = np.maximum(0,d)
            spec = .46 * exp(-72 * u) + .87 * exp(-8 * u)
            energy = gauss((y - (.87 - .17 * i)) / .46)
            glass = blend(glass, rgb('484695' if self.light else '0b0828'), .57 * gauss(np.minimum(0,d) / .114))
            # Chromatic dispersion across the inner bevel.
            spread = .007 + .076 * energy
            spectrum = ramp(u / spread, 'ec6d99 eca695 ffe3ae b7ffec 9dddff 8188ef 7273d4')
            slab = blend(rgb('99b7f7' if self.light else '201d63'), spectrum, sat(spec * energy * strength))
            slab = blend(slab, rgb('f0fbff'), .53 * exp(-338 * u) + .19 * energy)
            glass = blend(glass, slab, step(-.47 * self.px, .47 * self.px, d))
        return glass


COLLECTION = {'fold': 1.75, 'orbit': 1.5, 'mist': 1.54, 'dune': 2.43, 'depth': 1.2, 'prism': 1.65}


def preview(name, light, target):
    filename = name + ('-light' if light else '-dark') + '.webp'
    with Image.open(target / filename) as image:
        image.thumbnail((512, 288), Image.Resampling.LANCZOS)
        image.save(target / 'previews' / filename, quality=90, method=6)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('names', nargs='*', default=list(COLLECTION))
    parser.add_argument('--width', type=int, default=2560)
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--previews-only', action='store_true', help='resize the existing full-size WebPs')
    args = parser.parse_args()
    if any(name not in COLLECTION for name in args.names):
        parser.error('choose wallpapers from: ' + ', '.join(COLLECTION))
    if args.width < 512 or args.width % 16:
        parser.error('width must be at least 512 and divisible by 16')
    (args.out / 'previews').mkdir(parents=True, exist_ok=True)
    for name in args.names:
        for light in (False, True):
            if not args.previews_only:
                Paper(args.width, light).save(name, args.out, COLLECTION[name])
            preview(name, light, args.out)
