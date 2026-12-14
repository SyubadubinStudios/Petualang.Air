// On-screen paddle stick and turbo button for touch screens. They appear after the first touch
// (or immediately on Android) and hide while a menu is open. The camera keeps OrbitControls'
// own touch handling: drag on the water to look around, pinch to zoom.
// stickVector stays DOM-free so Node tests can import this module.
export function stickVector(dx, dy, radius, threshold = .12) {
    if (!(radius > 0) || !Number.isFinite(dx) || !Number.isFinite(dy)) return { forward: 0, turn: 0, x: 0, y: 0 };
    const x = dx / radius, y = dy / radius, length = Math.hypot(x, y);
    const clamp = length > 1 ? 1 / length : 1;
    const knob = { x: x * clamp, y: y * clamp };
    if (length <= threshold) return { forward: 0, turn: 0, ...knob };
    const scale = Math.min(1, (length - threshold) / (1 - threshold)) / length;
    // Screen up is forward; screen left turns left, which the engine expresses as positive turn (like A / ArrowLeft).
    return { forward: -y * scale || 0, turn: -x * scale || 0, ...knob };
}

export class TouchControls {
    constructor(wake) {
        this.wake = wake; this.forward = 0; this.turn = 0; this.boost = false;
        this.stickPointer = null; this.boostPointer = null;
        const root = this.root = document.createElement('div');
        root.className = 'touch-controls'; root.hidden = true;
        root.innerHTML = '<div class="touch-stick" aria-hidden="true"><span class="touch-knob"></span></div>'
            + '<button type="button" class="touch-boost" tabindex="-1" aria-label="Turbo">TURBO</button>';
        document.body.appendChild(root);
        this.stick = root.querySelector('.touch-stick'); this.knob = root.querySelector('.touch-knob'); this.boostButton = root.querySelector('.touch-boost');

        this.mode = e => {
            if (e.pointerType === 'touch') document.documentElement.classList.add('touch-mode');
            else if (e.pointerType === 'mouse' && !window.petualangAndroid) document.documentElement.classList.remove('touch-mode');
        };
        this.stickDown = e => {
            e.preventDefault(); if (this.stickPointer !== null) return;
            this.stickPointer = e.pointerId; this.stick.setPointerCapture(e.pointerId); this.wake(); this.moveStick(e);
        };
        this.stickMove = e => { if (e.pointerId === this.stickPointer) { e.preventDefault(); this.moveStick(e); } };
        this.stickUp = e => { if (e.pointerId === this.stickPointer) this.releaseStick(); };
        this.boostDown = e => {
            e.preventDefault(); this.boostPointer = e.pointerId; this.boostButton.setPointerCapture(e.pointerId);
            this.boost = true; this.boostButton.classList.add('active'); this.wake();
        };
        this.boostUp = e => { if (e.pointerId === this.boostPointer) this.releaseBoost(); };
        this.noMenu = e => e.preventDefault();

        window.addEventListener('pointerdown', this.mode, true);
        this.stick.addEventListener('pointerdown', this.stickDown); this.stick.addEventListener('pointermove', this.stickMove);
        this.stick.addEventListener('pointerup', this.stickUp); this.stick.addEventListener('pointercancel', this.stickUp);
        this.boostButton.addEventListener('pointerdown', this.boostDown);
        this.boostButton.addEventListener('pointerup', this.boostUp); this.boostButton.addEventListener('pointercancel', this.boostUp);
        root.addEventListener('contextmenu', this.noMenu);
    }
    moveStick(e) {
        const rect = this.stick.getBoundingClientRect(), radius = rect.width / 2;
        const v = stickVector(e.clientX - rect.left - radius, e.clientY - rect.top - radius, radius);
        this.forward = v.forward; this.turn = v.turn;
        this.knob.style.transform = `translate(${v.x * radius * .62}px, ${v.y * radius * .62}px)`;
    }
    releaseStick() { this.stickPointer = null; this.forward = 0; this.turn = 0; this.knob.style.transform = ''; }
    releaseBoost() { this.boostPointer = null; this.boost = false; this.boostButton.classList.remove('active'); }
    update(paused) {
        const visible = !paused && document.documentElement.classList.contains('touch-mode');
        if (this.root.hidden === visible) {
            this.root.hidden = !visible;
            if (!visible) { this.releaseStick(); this.releaseBoost(); }
        }
        return { forward: this.forward, turn: this.turn, boost: this.boost };
    }
    dispose() {
        window.removeEventListener('pointerdown', this.mode, true);
        this.root.remove();
    }
}
