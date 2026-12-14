import * as THREE from 'three';
import { cloudField, cloudCover } from './cloudField.js';

// Moving sky dome: a zenith-to-horizon gradient that follows the biome and weather colours, two cloud
// layers that drift with the weather's wind, the sun (or moon at night) and stars. It replaces the
// static scattering sky. Drawn first, without depth, at infinity, so any camera (the water's mirror
// camera and the environment cube camera included) sees it centred on itself. The cost is two texture
// samples per sky pixel, cheap enough for entry-level mobile GPUs.
const vertexShader = `
varying vec3 vDirection;
void main() {
    vDirection = position;
    vec4 clip = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0);
    gl_Position = clip.xyww;
}`;

const fragmentShader = `
uniform vec3 zenith, horizon, haze, sunDirection, sunColor, cloudLight, cloudShade;
uniform sampler2D clouds;
uniform vec2 offsetA, offsetB;
uniform float cover, hazeAmount, night, time;
varying vec3 vDirection;
float hash(vec3 p) { return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453); }
void main() {
    vec3 dir = normalize(vDirection);
    float h = dir.y;
    float up = smoothstep(-0.02, 0.55, h);
    vec3 sky = mix(mix(horizon, haze, smoothstep(-0.01, 0.06, h) * (1.0 - up)), zenith, pow(up, 0.5));

    vec3 lightDir = normalize(mix(sunDirection, vec3(-sunDirection.x, abs(sunDirection.y), -sunDirection.z), night));
    float facing = max(dot(dir, lightDir), 0.0);
    float disc = smoothstep(0.9993, 0.9997, facing);
    sky += sunColor * (disc * mix(6.0, 1.4, night) + pow(facing, 14.0) * mix(0.35, 0.05, night));

    float cloud = 0.0;
    if (h > 0.0) {
        // Planar projection: clouds bunch up towards the horizon like a real cloud deck.
        vec2 uv = dir.xz / (h + 0.18);
        float n = texture2D(clouds, uv * 0.18 + offsetA).r * 0.62 + texture2D(clouds, uv * 0.47 + offsetB).r * 0.38;
        float edge = 1.0 - cover;
        cloud = smoothstep(edge, edge + 0.28, n) * smoothstep(0.0, 0.05, h);
        vec3 tint = mix(cloudShade, cloudLight, smoothstep(edge, edge + 0.5, n));
        tint += sunColor * pow(facing, 5.0) * 0.35 * (1.0 - night);
        sky = mix(sky, tint, cloud * 0.92);
        float star = step(0.9965, hash(floor(dir * 260.0))) * (0.6 + 0.4 * sin(time * 3.0 + hash(floor(dir * 260.0) + 1.0) * 30.0));
        sky += vec3(star) * night * (1.0 - cloud) * smoothstep(0.05, 0.35, h) * 0.9;
    }
    // Fog and storms swallow the sky the same way they swallow the islands.
    sky = mix(sky, horizon, hazeAmount * (1.0 - smoothstep(0.0, 0.9, h) * 0.35));
    gl_FragColor = vec4(sky, 1.0);
}`;

const DEEP_BLUE = new THREE.Color().setRGB(.10, .30, .62), WARM_HAZE = new THREE.Color(0xfff4e0), NIGHT_CLOUD = new THREE.Color(0x30455c);
const STORM_GREY = new THREE.Color(0x56636c), MOON = new THREE.Color(0xb9cde6);

export class MovingSky {
    constructor(sun) {
        this.sun = sun;
        this.cover = .5;
        const size = 256;
        const bytes = cloudField(size), rgba = new Uint8Array(size * size * 4);
        for (let i = 0; i < bytes.length; i++) rgba.fill(bytes[i], i * 4, i * 4 + 3), rgba[i * 4 + 3] = 255;
        this.texture = new THREE.DataTexture(rgba, size, size);
        this.texture.wrapS = this.texture.wrapT = THREE.RepeatWrapping;
        this.texture.magFilter = THREE.LinearFilter; this.texture.minFilter = THREE.LinearMipmapLinearFilter;
        this.texture.generateMipmaps = true; this.texture.needsUpdate = true;
        this.uniforms = {
            zenith: { value: new THREE.Color(0x3f8fc4) }, horizon: { value: new THREE.Color(0xaad8e6) }, haze: { value: new THREE.Color(0xe8f1ec) },
            sunDirection: { value: sun.clone() }, sunColor: { value: new THREE.Color(0xffe6b8) },
            cloudLight: { value: new THREE.Color(0xfffaf0) }, cloudShade: { value: new THREE.Color(0x8fa6b2) },
            clouds: { value: this.texture }, offsetA: { value: new THREE.Vector2() }, offsetB: { value: new THREE.Vector2(.37, .61) },
            cover: { value: this.cover }, hazeAmount: { value: .1 }, night: { value: 0 }, time: { value: 0 }
        };
        this.mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), new THREE.ShaderMaterial({
            uniforms: this.uniforms, vertexShader, fragmentShader, side: THREE.BackSide, depthWrite: false, depthTest: false, fog: false
        }));
        this.mesh.name = 'MovingSky'; this.mesh.frustumCulled = false; this.mesh.renderOrder = -1000;
        this.night = 0;
    }
    update(dt, time, weather, background, fog) {
        const u = this.uniforms, step = Math.min(1, dt * .6);
        const night = weather.phase === 'Malam' ? 1 : 0;
        this.night += (night - this.night) * step; u.night.value = this.night; u.time.value = time % 1000;
        this.cover += (cloudCover(weather.phase) - this.cover) * Math.min(1, dt * .25); u.cover.value = this.cover;
        // The scene background already carries the biome colour, storm darkening and night; fog matches it.
        u.horizon.value.copy(fog.color);
        u.zenith.value.copy(background).multiplyScalar(.6 - this.night * .2).lerp(DEEP_BLUE, .7 * (1 - this.night) * (1 - weather.strength));
        u.haze.value.copy(fog.color).lerp(WARM_HAZE, .12 * (1 - this.night) * (1 - weather.strength)).lerp(u.zenith.value, .15);
        u.hazeAmount.value = Math.min(.9, Math.max(0, (fog.density - .01) * 26));
        const light = 1 - weather.strength * .62;
        u.cloudLight.value.setRGB(1, .98, .94).multiplyScalar(light).lerp(NIGHT_CLOUD, this.night * .85);
        u.cloudShade.value.copy(background).lerp(STORM_GREY, .55).multiplyScalar(light * .95 + .05);
        u.sunColor.value.setHex(0xffe1ae).lerp(MOON, this.night).multiplyScalar(1 - weather.strength * .8);
        u.sunDirection.value.copy(this.sun);
        // Two layers drift with the wind at different speeds for parallax; a slow base drift keeps calm days alive.
        const wind = weather.wind;
        u.offsetA.value.x = (u.offsetA.value.x + (wind.x * .0016 + .0018) * dt) % 1;
        u.offsetA.value.y = (u.offsetA.value.y + (wind.y * .0016 + .0007) * dt) % 1;
        u.offsetB.value.x = (u.offsetB.value.x + (wind.x * .0031 + .0034) * dt) % 1;
        u.offsetB.value.y = (u.offsetB.value.y + (wind.y * .0031 + .0012) * dt) % 1;
    }
    dispose() { this.mesh.geometry.dispose(); this.mesh.material.dispose(); this.texture.dispose(); }
}
