import * as THREE from 'three';

/** 鼠标轨道相机：左键旋转、右键平移、滚轮缩放（与原页面手感一致）。 */
export class OrbitController {
  yaw = 2.35;
  pitch = -0.25;
  dist = 1.35;
  readonly target = new THREE.Vector3(0.15, 0, 0.3);

  private drag: { x: number; y: number; button: number } | null = null;

  constructor(
    private readonly camera: THREE.PerspectiveCamera,
    element: HTMLElement,
  ) {
    element.addEventListener('pointerdown', (e) => {
      this.drag = { x: e.clientX, y: e.clientY, button: e.button };
    });
    window.addEventListener('pointerup', () => {
      this.drag = null;
    });
    window.addEventListener('pointermove', (e) => this.onMove(e));
    element.addEventListener('contextmenu', (e) => e.preventDefault());
    element.addEventListener('wheel', (e) => this.onWheel(e), { passive: false });
    this.apply();
  }

  private onMove(e: PointerEvent): void {
    if (!this.drag) return;
    const dx = e.clientX - this.drag.x;
    const dy = e.clientY - this.drag.y;
    this.drag.x = e.clientX;
    this.drag.y = e.clientY;

    if (this.drag.button === 0) {
      this.yaw += dx * 0.01;
      this.pitch = Math.max(-1.4, Math.min(1.4, this.pitch + dy * 0.01));
    } else {
      this.target.x -= dx * 0.002;
      this.target.z += dy * 0.002;
    }
    this.apply();
  }

  private onWheel(e: WheelEvent): void {
    this.dist = Math.max(0.3, Math.min(4, this.dist * (1 + Math.sign(e.deltaY) * 0.1)));
    this.apply();
    e.preventDefault();
  }

  apply(): void {
    const c = Math.cos(this.pitch);
    const s = Math.sin(this.pitch);
    const x = this.target.x + this.dist * c * Math.sin(this.yaw);
    const y = this.target.y - this.dist * c * Math.cos(this.yaw);
    const z = this.target.z - this.dist * s;
    this.camera.position.set(x, y, z);
    this.camera.lookAt(this.target);
  }
}
