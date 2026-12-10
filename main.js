import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 400);
camera.position.set(14, 8, 14);

const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.autoRotate = true;
controls.autoRotateSpeed = 0.8;
controls.minDistance = 6;
controls.maxDistance = 40;
controls.maxPolarAngle = Math.PI * 0.49;
controls.target.set(0, 2, 0);

const hemi = new THREE.HemisphereLight(0xffffff, 0x4a6a8a, 0.9);
const sun = new THREE.DirectionalLight(0xfff2d6, 2.4);
sun.position.set(10, 14, 6);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -12, right: 12, top: 12, bottom: -12, near: 1, far: 50 });
scene.add(hemi, sun);

const lampLight = new THREE.PointLight(0xffc04d, 0, 25, 1.5);
scene.add(lampLight);

let night = false;
function applyTheme() {
  const sky = night ? 0x0b1430 : 0x9cc7f2;
  scene.background = new THREE.Color(sky);
  scene.fog = new THREE.Fog(sky, 35, 90);
  hemi.intensity = night ? 0.25 : 0.9;
  hemi.color.set(night ? 0x6a7fc0 : 0xffffff);
  sun.intensity = night ? 0.5 : 2.4;
  sun.color.set(night ? 0x8fa8ff : 0xfff2d6);
  lampLight.intensity = night ? 120 : 0;
  document.body.classList.toggle('night', night);
  document.getElementById('day').textContent = night ? 'День' : 'Ночь';
}
applyTheme();

const clock = new THREE.Clock();
let lastT = 0;
let water = null, waterBase = null;
const floaters = [];
const birds = [];
const foams = [];
const boulderPts = [], buoyPts = [], boatObjs = [];
const WATER_Y = -0.5;
const cDeep = new THREE.Color(0x0f6296), cShallow = new THREE.Color(0x2bb3c0), cFoam = new THREE.Color(0xf4fbff);
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
let _s = 0;
function wave(x, z, t) {
  const r = Math.hypot(x, z);
  const amp = 0.04 + 0.22 * smooth(6, 26, r);
  // main swell + cross swell + ripples radiating from the island
  const s = (Math.sin(x * 0.55 + t * 1.3) + Math.sin(z * 0.7 - t * 1.0) + Math.sin((x + z) * 0.33 + t * 0.7)
            + 0.6 * Math.sin((x - z) * 0.9 - t * 1.7)) / 3.6;
  _s = s;
  const ring = 0.035 * Math.sin(r * 1.8 - t * 2.4) * (1 - smooth(5, 12, r)) * smooth(4, 5, r);
  return amp * 1.7 * s + ring;
}

new GLTFLoader().load('island.glb', gltf => {
  gltf.scene.traverse(o => {
    if (!o.isMesh) return;
    const n = o.name;
    if (n === 'Water') {
      water = o;
      o.receiveShadow = true;
      o.material.roughness = 0.25;
      o.material.metalness = 0.1;
      o.material.flatShading = true;
      o.frustumCulled = false;
      waterBase = o.geometry.attributes.position.array.slice();
      o.geometry.setAttribute('color', new THREE.BufferAttribute(new Float32Array(waterBase.length), 3));
      o.material.vertexColors = true;
      o.material.color.set(0xffffff);
      o.material.needsUpdate = true;
      return;
    }
    if (n === 'Foam1' || n === 'Foam2') { o.userData.by = o.position.y; foams.push(o); }
    if (/^Boulder\d+$/.test(n)) { const p = o.getWorldPosition(new THREE.Vector3()); boulderPts.push({ x: p.x, z: p.z }); }
    if (/^Buoy\d+$/.test(n)) { const p = o.getWorldPosition(new THREE.Vector3()); buoyPts.push({ x: p.x, z: p.z }); }
    o.castShadow = !n.startsWith('Foam') && !n.startsWith('BoulderFoam');
    o.receiveShadow = true;
    if (o.parent === gltf.scene && /^Buoy/.test(n)) {
      const p = o.getWorldPosition(new THREE.Vector3());
      floaters.push({ o, y: o.position.y, x: p.x, z: p.z });
    }
    if (n.startsWith('LH_Lamp')) {
      lampLight.position.copy(o.getWorldPosition(new THREE.Vector3()));
      lampLight.position.y += 0.2;
    }
  });
  for (const nm of ['Boat', 'Rowboat']) {
    const o = gltf.scene.getObjectByName(nm);
    if (o) { boatObjs.push(o); const p = o.getWorldPosition(new THREE.Vector3()); floaters.push({ o, y: o.position.y, x: p.x, z: p.z, tilt: true, rz: o.rotation.z }); }
  }
  const circ = [
    { r: 3.0, h: 6.6, w: 0.9, ph: 0 }, { r: 3.6, h: 7.2, w: -0.8, ph: 2 },
    { r: 8.5, h: 5.5, w: 0.5, ph: 1 }, { r: 10, h: 7.5, w: -0.42, ph: 4 },
    { r: 12.5, h: 4.5, w: 0.36, ph: 3 }, { r: 6, h: 4.2, w: -0.6, ph: 5 },
  ];
  circ.forEach((c, i) => {
    const g = gltf.scene.getObjectByName('Gull' + i);
    if (g) birds.push({ g, wl: g.getObjectByName('Gull' + i + '_WL'), wr: g.getObjectByName('Gull' + i + '_WR'), ...c });
  });
  scene.add(gltf.scene);
  document.getElementById('loader').classList.add('hide');
}, undefined, e => {
  document.querySelector('#loader span').textContent = 'Не удалось загрузить модель';
  console.error(e);
});

// ---------- splashes ----------
const MAXD = 600, MAXR = 40;
const dropMesh = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.07, 0),
  new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.3, emissive: 0x335577, emissiveIntensity: 0.4 }), MAXD);
dropMesh.frustumCulled = false;
scene.add(dropMesh);
const drops = Array.from({ length: MAXD }, () => ({ alive: false, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, life: 0, max: 1, s: 1 }));
let dropI = 0;
const rings = Array.from({ length: MAXR }, () => {
  const m = new THREE.Mesh(new THREE.RingGeometry(0.82, 1, 28).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false }));
  m.visible = false; m.userData = { life: 0, max: 1, size: 1 }; scene.add(m); return m;
});
let ringI = 0;
const dummy = new THREE.Object3D();
function ring(x, z, size, dur) {
  const m = rings[ringI++ % MAXR];
  m.position.set(x, WATER_Y + wave(x, z, clock.elapsedTime) + 0.06, z);
  m.userData = { life: dur, max: dur, size };
  m.visible = true;
}
function splash(x, z, power = 1) {
  const n = Math.round(10 + 14 * power);
  const y0 = WATER_Y + wave(x, z, clock.elapsedTime);
  for (let i = 0; i < n; i++) {
    const d = drops[dropI++ % MAXD];
    const ang = Math.random() * Math.PI * 2, sp = (0.4 + Math.random() * 1.4) * (0.7 + power * 0.5);
    d.alive = true; d.x = x; d.y = y0 + 0.05; d.z = z;
    d.vx = Math.cos(ang) * sp; d.vz = Math.sin(ang) * sp;
    d.vy = (2.2 + Math.random() * 3.2) * (0.7 + power * 0.45);
    d.max = d.life = 0.7 + Math.random() * 0.5; d.s = 0.6 + Math.random() * 0.9 * power;
  }
  ring(x, z, 0.9 + power * 0.9, 1.1);
  if (power > 1) setTimeout(() => ring(x, z, 0.5 + power * 0.7, 1.0), 180);
}
let nextSplash = 0;
function spawnSplash(t) {
  if (t < nextSplash) return;
  nextSplash = t + 0.12 + Math.random() * 0.3;
  const r = Math.random();
  if (r < 0.4 && boulderPts.length) {
    const p = boulderPts[(Math.random() * boulderPts.length) | 0];
    splash(p.x + (Math.random() - 0.5) * 0.9, p.z + (Math.random() - 0.5) * 0.9, 0.7 + Math.random() * 0.8);
  } else if (r < 0.7) {
    const a = Math.random() * Math.PI * 2, rr = 4.4 + Math.random() * 1.0;
    splash(Math.cos(a) * rr, Math.sin(a) * rr, 1 + Math.random() * 1.2);   // surf crashing on the cliffs
  } else if (r < 0.85 && buoyPts.length) {
    const p = buoyPts[(Math.random() * buoyPts.length) | 0];
    splash(p.x, p.z, 0.5);
  } else if (boatObjs.length) {
    const b = boatObjs[(Math.random() * boatObjs.length) | 0];
    const p = b.getWorldPosition(new THREE.Vector3());
    splash(p.x + (Math.random() - 0.5) * 1.2, p.z + (Math.random() - 0.5) * 1.2, 0.5);
  }
}
function updateSplashes(dt, t) {
  let k = 0;
  for (const d of drops) {
    if (!d.alive) { dummy.position.set(0, -100, 0); dummy.scale.setScalar(0); }
    else {
      d.vy -= 9.8 * dt; d.x += d.vx * dt; d.y += d.vy * dt; d.z += d.vz * dt; d.life -= dt;
      const wy = WATER_Y + wave(d.x, d.z, t);
      if (d.y < wy && d.vy < 0 || d.life <= 0) { d.alive = false; if (Math.random() < 0.25) ring(d.x, d.z, 0.25, 0.7); }
      dummy.position.set(d.x, d.y, d.z);
      dummy.scale.setScalar(d.s * Math.min(1, d.life / (d.max * 0.4)));
    }
    dummy.updateMatrix(); dropMesh.setMatrixAt(k++, dummy.matrix);
  }
  dropMesh.instanceMatrix.needsUpdate = true;
  for (const m of rings) {
    if (!m.visible) continue;
    const u = m.userData; u.life -= dt;
    if (u.life <= 0) { m.visible = false; continue; }
    const f = 1 - u.life / u.max;
    m.scale.setScalar(0.15 + u.size * f);
    m.material.opacity = 0.85 * (1 - f) * (1 - f);
    m.position.y = WATER_Y + wave(m.position.x, m.position.z, t) + 0.06;
  }
}

function resize() {
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
}
addEventListener('resize', resize); resize();

document.getElementById('rot').onclick = e => {
  controls.autoRotate = !controls.autoRotate;
  e.target.classList.toggle('on', controls.autoRotate);
};
document.getElementById('day').onclick = () => { night = !night; applyTheme(); };

renderer.setAnimationLoop(() => {
  const t = clock.getElapsedTime();
  if (water) {
    const pos = water.geometry.attributes.position;
    const a = pos.array;
    const col = water.geometry.attributes.color;
    const ca = col.array;
    for (let i = 0; i < a.length; i += 3) {
      const x = waterBase[i], z = waterBase[i + 2];
      a[i + 1] = waterBase[i + 1] + wave(x, z, t);
      const r = Math.hypot(x, z);
      const crest = smooth(0.62, 0.95, _s) * smooth(5, 15, r) * 0.95;
      const shore = (0.5 + 0.5 * Math.sin(r * 3.2 - t * 2.6 + Math.sin(Math.atan2(z, x) * 7) * 1.2)) * (1 - smooth(4.6, 6.4, r)) * smooth(4.0, 4.5, r) * 0.9;
      const foam = Math.max(crest, shore);
      const dk = smooth(7, 22, r);
      const cr = cShallow.r + (cDeep.r - cShallow.r) * dk, cg = cShallow.g + (cDeep.g - cShallow.g) * dk, cb = cShallow.b + (cDeep.b - cShallow.b) * dk;
      ca[i] = cr + (cFoam.r - cr) * foam; ca[i + 1] = cg + (cFoam.g - cg) * foam; ca[i + 2] = cb + (cFoam.b - cb) * foam;
    }
    col.needsUpdate = true;
    pos.needsUpdate = true;
    water.geometry.computeVertexNormals();
  }
  for (const f of floaters) {
    f.o.position.y = f.y + wave(f.x, f.z, t) * 0.8;
    if (f.tilt) { f.o.rotation.x = Math.sin(t * 1.1 + f.x) * 0.04; f.o.rotation.z = Math.sin(t * 0.9 + f.z) * 0.035; }
  }
  for (const b of birds) {
    const th = b.ph + t * b.w * 0.5;
    const dir = Math.sign(b.w);
    b.g.position.set(Math.cos(th) * b.r, b.h + Math.sin(t * 1.3 + b.ph) * 0.35, Math.sin(th) * b.r);
    // facing the direction of travel, banking into the turn
    b.g.rotation.order = 'YXZ';
    b.g.rotation.y = dir > 0 ? -th - Math.PI / 2 : -th + Math.PI / 2;
    b.g.rotation.x = -dir * 0.3;
    const flap = Math.sin(t * 7 + b.ph * 2) * 0.55;
    if (b.wl) b.wl.rotation.x = flap;
    if (b.wr) b.wr.rotation.x = -flap;
  }
  for (const f of foams) { const k = 1 + 0.025 * Math.sin(t * 1.6 + f.id); f.scale.set(k, 1, k); f.position.y = f.userData.by + 0.04 * Math.sin(t * 1.3 + f.id); }
  const dt = Math.min(Math.max(t - lastT, 0), 0.05); lastT = t;
  spawnSplash(t);
  updateSplashes(dt, t);
  controls.update();
  renderer.render(scene, camera);
});
