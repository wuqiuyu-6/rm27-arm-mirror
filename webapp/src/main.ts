import './style.css';
import * as THREE from 'three';
import { fetchPose, fetchScene, fetchState, setGripper } from './api';
import { OrbitController } from './orbit';
import { applyPose } from './robot';
import { buildRobot } from './scene';
import { createUi } from './ui';
import type { RobotScene } from './scene';

const view = document.getElementById('view');
if (!view) throw new Error('缺少 #view 容器');
const hint = document.getElementById('hint');

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setClearColor(0x0b0e14, 1);
view.appendChild(renderer.domElement);

const scene3d = new THREE.Scene();
scene3d.add(new THREE.HemisphereLight(0xbdd7ff, 0x1b2330, 1.1));
const key = new THREE.DirectionalLight(0xffffff, 1.4);
key.position.set(2, -2, 3);
scene3d.add(key);
const fill = new THREE.DirectionalLight(0x88aaff, 0.6);
fill.position.set(-2, 1, 1);
scene3d.add(fill);

const camera = new THREE.PerspectiveCamera(45, 1, 0.01, 100);
camera.up.set(0, 0, 1); // MuJoCo 是 Z-up

const grid = new THREE.GridHelper(4, 40, 0x2a3546, 0x1a2230);
grid.rotation.x = Math.PI / 2;
scene3d.add(grid);

new OrbitController(camera, renderer.domElement);
const ui = createUi();

function resize(): void {
  const w = view!.clientWidth;
  const h = view!.clientHeight;
  renderer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);
resize();

renderer.setAnimationLoop(() => renderer.render(scene3d, camera));

document.getElementById('btnOpen')?.addEventListener('click', () => void setGripper(true));
document.getElementById('btnClose')?.addEventListener('click', () => void setGripper(false));

let robot: RobotScene | null = null;
let poseBusy = false;

async function pollPose(): Promise<void> {
  if (!robot || poseBusy) return;
  poseBusy = true;
  try {
    const { b } = await fetchPose();
    if (b.length !== robot.bodyNodes.length) {
      if (hint) {
        hint.textContent = `模型不一致：scene.json 有 ${robot.bodyNodes.length} 个 body，`
          + `/pose 返回 ${b.length} 个。请刷新页面（换模型后服务端会重新生成 scene.json）`;
      }
      return;
    }
    applyPose(robot.bodyNodes, b);
  } catch {
    /* 瞬时错误（如服务重启）忽略，下一次轮询再试 */
  } finally {
    poseBusy = false;
  }
}

let stateBusy = false;

async function pollState(): Promise<void> {
  if (stateBusy) return;
  stateBusy = true;
  try {
    ui.update(await fetchState());
  } catch {
    /* 同上 */
  } finally {
    stateBusy = false;
  }
}

async function boot(): Promise<void> {
  try {
    const meta = await fetchScene();
    robot = buildRobot(meta);
    scene3d.add(robot.pivot);
    setInterval(() => void pollPose(), 1000 / 60);
    setInterval(() => void pollState(), 200);
    void pollState();
  } catch (err) {
    if (hint) hint.textContent = `加载 scene.json 失败：${String(err)}`;
    console.error(err);
  }
}

void boot();
