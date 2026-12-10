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

let water = null, waterBase = null;
const floaters = [];
const birds = [];
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
function wave(x, z, t) {
  const r = Math.hypot(x, z);
  const amp = 0.03 + 0.14 * smooth(7, 24, r);
  return amp * (Math.sin(x * 0.55 + t * 1.3) + Math.sin(z * 0.7 - t * 1.0) + Math.sin((x + z) * 0.33 + t * 0.7)) / 3 * 1.6;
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
      return;
    }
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
    if (o) { const p = o.getWorldPosition(new THREE.Vector3()); floaters.push({ o, y: o.position.y, x: p.x, z: p.z, tilt: true, rz: o.rotation.z }); }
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

const clock = new THREE.Clock();
renderer.setAnimationLoop(() => {
  const t = clock.getElapsedTime();
  if (water) {
    const pos = water.geometry.attributes.position;
    const a = pos.array;
    for (let i = 0; i < a.length; i += 3) a[i + 1] = waterBase[i + 1] + wave(waterBase[i], waterBase[i + 2], t);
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
  controls.update();
  renderer.render(scene, camera);
});
