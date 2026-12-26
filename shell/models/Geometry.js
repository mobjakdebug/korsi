.pragma library

// The preview bar, layer-shell bar and Studio miniature use the same slots.
// Components supply actual widths, including localized time and optional icons.
function bar(profile, width, sizes) {
    const inset = profile.barPadding
    const edge = profile.layout === "edge"
    const canvas = profile.layout === "canvas"
    const order = profile.barOrder.split(",")
    const left = order.slice(0, 2)
    const center = edge || canvas ? "" : order[2]
    const right = order.slice(center ? 3 : 2)
    const pos = {}
    let start = inset
    for (const name of left) {
        pos[name] = start
        start += sizes[name]
    }
    let end = width - inset
    for (const name of right.reverse()) {
        end -= sizes[name]
        pos[name] = end
    }
    const middle = center ? Math.max(start, Math.min(end - sizes[center], Math.round((width - sizes[center]) / 2))) : end
    if (center) pos[center] = middle
    return {pos, start, end, middle, leftSpan: canvas ? start + inset : width, rightSpan: canvas ? width - end + inset : 0}
}

// Sizes are relative to the shipped widgets. Positions are percentages of the
// remaining travel so 100% stays on the far edge on every output. If requested
// rectangles collide, try to move Notes the shortest distance before packing.
function widgets(p, width, height) {
    const pad = 20
    const gap = 14
    const w = Math.max(1, width - 2 * pad)
    const h = Math.max(1, height - 2 * pad)
    let c = Math.min(p.clockSize / 100, w / 252, h / 132)
    let n = Math.min(p.notesSize / 100, w / 280, h / 212)
    if (p.clock && p.notes) {
        const fit = Math.min(1, Math.max((w - gap) / (252 * c + 280 * n), (h - gap) / (132 * c + 212 * n)))
        c *= Math.max(.01, fit)
        n *= Math.max(.01, fit)
    }
    const box = (name, scale, naturalWidth, naturalHeight) => {
        const bw = naturalWidth * scale, bh = naturalHeight * scale
        const dx = Math.max(0, w - bw), dy = Math.max(0, h - bh)
        return {x: pad + dx * p[name + "X"] / 100, y: pad + dy * p[name + "Y"] / 100,
            width: bw, height: bh, dx, dy, scale}
    }
    const clock = box("clock", c, 252, 132)
    const notes = box("notes", n, 280, 212)
    if (p.clock && p.notes) {
        const a = clock.x - gap - notes.width, b = clock.x + clock.width + gap
        const t = clock.y - gap - notes.height, d = clock.y + clock.height + gap
        if (notes.x > a && notes.x < b && notes.y > t && notes.y < d) {
            const options = [[a, notes.y], [b, notes.y], [notes.x, t], [notes.x, d]]
                .filter(pt => pt[0] >= pad && pt[0] <= pad + notes.dx && pt[1] >= pad && pt[1] <= pad + notes.dy)
            const distance = pt => Math.abs(pt[0] - notes.x) + Math.abs(pt[1] - notes.y)
            options.sort((l, r) => distance(l) - distance(r))
            if (options.length) {
                notes.x = options[0][0]
                notes.y = options[0][1]
            } else if (clock.width + notes.width + gap <= w + .001) {
                const flip = p.clockX > p.notesX
                clock.x = pad + (flip ? clock.dx : 0)
                notes.x = pad + (flip ? 0 : notes.dx)
            } else {
                const flip = p.clockY > p.notesY
                clock.y = pad + (flip ? clock.dy : 0)
                notes.y = pad + (flip ? 0 : notes.dy)
            }
        }
    }
    return {clock, notes}
}
