import * as THREE from 'three';
import { MovingSky } from './sky.js';
import { Water } from 'three/addons/objects/Water.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { FXAAShader } from 'three/addons/shaders/FXAAShader.js';
import { SSAOPass } from 'three/addons/postprocessing/SSAOPass.js';

export const PRESETS = {
    low: { ratio: .75, shadows: 512, bloom: false, ao: false, reflection: 4 },
    medium: { ratio: 1, shadows: 1024, bloom: true, ao: false, reflection: 2 },
    high: { ratio: 1.25, shadows: 2048, bloom: true, ao: false, reflection: 1 },
    ultra: { ratio: 1.5, shadows: 2048, bloom: true, ao: true, reflection: 1 }
};
function normalTexture(size = 256) {
    const data = new Uint8Array(size * size * 4);
    for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
        const u = x / size * Math.PI * 2, v = y / size * Math.PI * 2;
        const dx = Math.cos(u * 7 + Math.sin(v * 3)) * .18 + Math.cos(u * 13 - v * 9) * .10;
        const dy = Math.sin(v * 9 + Math.cos(u * 5)) * .18 + Math.sin(v * 17 + u * 11) * .10;
        const n = new THREE.Vector3(dx, dy, 1).normalize(), i = (y * size + x) * 4;
        data[i] = (n.x * .5 + .5) * 255; data[i + 1] = (n.y * .5 + .5) * 255; data[i + 2] = (n.z * .5 + .5) * 255; data[i + 3] = 255;
    }
    const texture = new THREE.DataTexture(data, size, size); texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
    texture.magFilter = THREE.LinearFilter; texture.minFilter = THREE.LinearMipmapLinearFilter; texture.generateMipmaps = true; texture.needsUpdate = true; return texture;
}
export class CinematicGraphics {
    constructor(renderer, scene, camera) {
        this.renderer = renderer; this.scene = scene; this.camera = camera; this.frame = 0; this.visualTime = 0;
        this.sun = new THREE.Vector3(); this.sun.setFromSphericalCoords(1, THREE.MathUtils.degToRad(58), THREE.MathUtils.degToRad(155));
        this.sky = new MovingSky(this.sun);
        this.pmrem = new THREE.PMREMGenerator(renderer);
        const envScene = new THREE.Scene(); envScene.add(this.sky.mesh);
        this.environment = this.pmrem.fromScene(envScene, .035); scene.add(this.sky.mesh); scene.environment = this.environment.texture; scene.environmentIntensity = .55;
        this.normal = normalTexture();
        this.waterGeometry = new THREE.PlaneGeometry(300, 300, 96, 96);
        this.water = new Water(this.waterGeometry, { textureWidth: 512, textureHeight: 512, waterNormals: this.normal, sunDirection: this.sun, sunColor: 0xffe1ae, waterColor: 0x126f69, distortionScale: 2.5, fog: true });
        this.water.rotation.x = -Math.PI / 2; scene.add(this.water);
        this.waterBase = this.waterGeometry.attributes.position.array.slice();
        // Fine foam follows wave-normal crests instead of using particle sheets.
        this.water.material.fragmentShader = this.water.material.fragmentShader.replace('float rf0 = 0.3;', 'float rf0 = 0.02;').replace('gl_FragColor = vec4( outgoingLight, alpha );', `
            float ridge = abs(noise.x + noise.z) * 0.5;
            float foam = smoothstep(0.6, 0.95, ridge) * (0.5 + 0.5 * sin(worldPosition.x * 0.8 + time));
            outgoingLight = mix(outgoingLight, vec3(0.79, 0.90, 0.85), foam * 0.22);
            gl_FragColor = vec4(outgoingLight, alpha);`);
        const reflect = this.water.onBeforeRender.bind(this.water);
        this.water.onBeforeRender = (...args) => {
            if (scene.overrideMaterial || this.lastReflection === this.frame || this.frame % (this.preset?.reflection || 1)) return;
            this.lastReflection = this.frame; reflect(...args);
        };
        this.composer = new EffectComposer(renderer); this.composer.addPass(new RenderPass(scene, camera));
        this.ao = new SSAOPass(scene, camera, innerWidth, innerHeight); this.ao.kernelRadius = 10; this.ao.minDistance = .003; this.ao.maxDistance = .16; this.composer.addPass(this.ao);
        this.bloom = new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), .18, .5, 1.2); this.composer.addPass(this.bloom);
        this.composer.addPass(new OutputPass());
        this.fxaa = new ShaderPass(FXAAShader); this.composer.addPass(this.fxaa);
        this.grade = new ShaderPass({
            uniforms: { tDiffuse: { value: null }, vignette: { value: .18 }, grainTime: { value: 0 } },
            vertexShader: 'varying vec2 vUv; void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',
            fragmentShader: `uniform sampler2D tDiffuse;uniform float vignette;uniform float grainTime;varying vec2 vUv;
            void main(){vec3 c=texture2D(tDiffuse,vUv).rgb;float d=distance(vUv,vec2(.5));c*=1.0-vignette*smoothstep(.2,.72,d);c=pow(c,vec3(.98,1.0,1.015));float n=fract(sin(dot(vUv+grainTime,vec2(12.9898,78.233)))*43758.5453);c+=(n-.5)*.006;gl_FragColor=vec4(c,1.0);}`
        }); this.composer.addPass(this.grade);
        this.lastSkyTime = 0; this.setQuality('high');
    }
    setQuality(name) {
        this.quality = PRESETS[name] ? name : 'high'; this.preset = PRESETS[this.quality];
        this.renderer.setPixelRatio(Math.min(devicePixelRatio, this.preset.ratio));
        this.renderer.shadowMap.enabled = this.quality !== 'low'; this.bloom.enabled = this.preset.bloom; this.ao.enabled = this.preset.ao;
        this.resize();
    }
    configure(settings) {
        if (settings.quality !== this.quality) this.setQuality(settings.quality);
        this.camera.fov = settings.fov || 58; this.camera.updateProjectionMatrix();
        this.renderer.toneMappingExposure = settings.exposure || 1.1; this.grade.uniforms.vignette.value = settings.reducedMotion ? .08 : .18;
    }
    update(time, raft, weather, config, wave) {
        this.water.position.set(raft.x, 0, raft.z); const pos = this.waterGeometry.attributes.position;
        for (let i = 0; i < pos.count; i++) pos.setZ(i, wave(this.waterBase[i * 3] + raft.x, -this.waterBase[i * 3 + 1] + raft.z));
        pos.needsUpdate = true;
        const u = this.water.material.uniforms; u.time.value = time * .65; u.size.value = 5; u.distortionScale.value = .8 + weather.strength * 2;
        u.waterColor.value.setHex(config.waterColor).multiplyScalar(weather.phase === 'Malam' ? .25 : 1);
        u.sunColor.value.setHex(weather.phase === 'Malam' ? 0x759abe : 0xffe1ae).multiplyScalar(1 - weather.strength * .65);
        const skyStep = Math.max(0, Math.min(.1, time - this.lastSkyTime)); this.lastSkyTime = time;
        this.sky.update(skyStep, time, weather, this.scene.background, this.scene.fog);
    }
    render(dt) { this.frame++; this.visualTime += dt; this.grade.uniforms.grainTime.value = this.visualTime % 100; this.composer.render(dt); }
    resize() {
        this.renderer.setSize(innerWidth, innerHeight); this.composer.setPixelRatio(this.renderer.getPixelRatio()); this.composer.setSize(innerWidth, innerHeight);
        const ratio = this.renderer.getPixelRatio(); this.fxaa.material.uniforms.resolution.value.set(1 / (innerWidth * ratio), 1 / (innerHeight * ratio));
    }
    dispose() {
        this.composer.passes.forEach(p => p.dispose?.()); this.composer.dispose(); this.environment.dispose(); this.pmrem.dispose(); this.normal.dispose();
        this.sky.dispose(); this.waterGeometry.dispose(); this.water.dispose?.();
    }
}
