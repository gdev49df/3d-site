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
const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 200);
camera.position.set(13, 9, 13);

const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.autoRotate = true;
controls.autoRotateSpeed = 0.8;
controls.minDistance = 6;
controls.maxDistance = 30;
controls.maxPolarAngle = Math.PI * 0.49;
controls.target.set(0, 2, 0);

const hemi = new THREE.HemisphereLight(0xffffff, 0x4a6a8a, 0.9);
const sun = new THREE.DirectionalLight(0xfff2d6, 2.4);
sun.position.set(10, 14, 6);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -10, right: 10, top: 10, bottom: -10, near: 1, far: 40 });
scene.add(hemi, sun);

const lampLight = new THREE.PointLight(0xffc04d, 0, 25, 1.5);
scene.add(lampLight);

let night = false;
function applyTheme() {
  const sky = night ? 0x0b1430 : 0x9cc7f2;
  scene.background = new THREE.Color(sky);
  scene.fog = new THREE.Fog(sky, 25, 60);
  hemi.intensity = night ? 0.25 : 0.9;
  hemi.color.set(night ? 0x6a7fc0 : 0xffffff);
  sun.intensity = night ? 0.5 : 2.4;
  sun.color.set(night ? 0x8fa8ff : 0xfff2d6);
  lampLight.intensity = night ? 120 : 0;
  document.body.classList.toggle('night', night);
  document.getElementById('day').textContent = night ? 'День' : 'Ночь';
}
applyTheme();

new GLTFLoader().load('island.glb', gltf => {
  gltf.scene.traverse(o => {
    if (!o.isMesh) return;
    o.castShadow = true; o.receiveShadow = true;
    if (o.name.startsWith('LH_Lamp')) {
      lampLight.position.copy(o.getWorldPosition(new THREE.Vector3()));
      lampLight.position.y += 0.2;
    }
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

renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });
