import test from 'node:test';
import assert from 'node:assert/strict';
import { cloudField, cloudCover } from '../PetualangAir.Wpf/wwwroot/js/cloudField.js';
import { stickVector } from '../PetualangAir.Wpf/wwwroot/js/touch.js';
// The cloud texture scrolls forever with RepeatWrapping, so opposite edges must continue each other.
test('cloud noise tiles seamlessly and uses the full range', () => {
    const size = 64, data = cloudField(size, 3);
    assert.equal(data.length, size * size);
    let seam = 0, inner = 0;
    for (let i = 0; i < size; i++) {
        seam += Math.abs(data[i * size + size - 1] - data[i * size]) + Math.abs(data[(size - 1) * size + i] - data[i]);
        inner += Math.abs(data[i * size + 1] - data[i * size]) + Math.abs(data[size + i] - data[i]);
    }
    assert.ok(seam <= inner * 1.6, `seam ${seam} vs neighbours ${inner}`);
    assert.ok(Math.max(...data) - Math.min(...data) > 90, 'noise has contrast');
    assert.deepEqual(cloudField(size, 3), data, 'deterministic for a seed');
});
test('storms are cloudier than clear days', () => {
    assert.ok(cloudCover('Badai') > cloudCover('Mendung'));
    assert.ok(cloudCover('Mendung') > cloudCover('Cerah'));
    assert.equal(cloudCover('unknown'), cloudCover('Cerah'));
});
test('touch stick maps screen direction to paddle input', () => {
    const r = 75;
    assert.deepEqual([stickVector(0, 0, r).forward, stickVector(0, 0, r).turn], [0, 0]);
    assert.ok(stickVector(0, -r, r).forward > .99, 'up is forward');
    assert.ok(stickVector(0, r, r).forward < -.99, 'down is reverse');
    assert.ok(stickVector(-r, 0, r).turn > .99, 'left turns left like A');
    assert.equal(stickVector(4, 4, r).forward, 0, 'deadzone');
    const far = stickVector(0, -10 * r, r);
    assert.ok(Math.abs(far.forward - 1) < 1e-9 && Math.abs(far.y + 1) < 1e-9, 'clamped to the rim');
    assert.deepEqual(stickVector(NaN, 0, r).forward, 0);
});
