// Tileable fractal value noise for the moving sky's cloud layers. Kept free of three and the DOM so
// Node tests can check that it tiles seamlessly and stays in range.
function hash(x, y, seed) {
    let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(seed, 2246822519);
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
}

// Returns size*size bytes (0-255). The pattern wraps at the edges on every octave, so a sampler with
// RepeatWrapping can scroll it forever without seams.
export function cloudField(size = 256, seed = 7, octaves = 5) {
    const data = new Uint8Array(size * size), sums = new Float32Array(size * size);
    let amplitude = .5;
    for (let octave = 0; octave < octaves; octave++) {
        const cells = 4 << octave, scale = cells / size;
        for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
            const fx = x * scale, fy = y * scale, ix = Math.floor(fx), iy = Math.floor(fy);
            const tx = fx - ix, ty = fy - iy, sx = tx * tx * (3 - 2 * tx), sy = ty * ty * (3 - 2 * ty);
            const x0 = ix % cells, y0 = iy % cells, x1 = (ix + 1) % cells, y1 = (iy + 1) % cells, s = seed + octave * 101;
            const top = hash(x0, y0, s) + (hash(x1, y0, s) - hash(x0, y0, s)) * sx;
            const bottom = hash(x0, y1, s) + (hash(x1, y1, s) - hash(x0, y1, s)) * sx;
            sums[y * size + x] += (top + (bottom - top) * sy) * amplitude;
        }
        amplitude *= .5;
    }
    // Fractal sums cluster around the middle; stretch to the full range so cover thresholds behave linearly.
    let min = Infinity, max = -Infinity;
    for (const v of sums) { if (v < min) min = v; if (v > max) max = v; }
    for (let i = 0; i < data.length; i++) data[i] = Math.round((sums[i] - min) / (max - min || 1) * 255);
    return data;
}

// Cloud cover (0-1) the sky eases toward for each weather phase.
export function cloudCover(phase) {
    return { Cerah: .5, Mendung: .68, Badai: .86, Hujan: .72, Pelangi: .52, Kabut: .58, Malam: .36 }[phase] ?? .5;
}
