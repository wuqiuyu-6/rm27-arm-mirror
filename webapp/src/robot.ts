import type { Object3D } from 'three';

/**
 * MuJoCo 四元数是 (w, x, y, z)，three.js 是 (x, y, z, w)。
 * v1.8 之前的页面把顺序弄反过，导致连杆朝向错乱——这里单独抽出来并有单测。
 */
export function mujocoQuatToThree(
  q: ArrayLike<number>,
  offset = 0,
): [number, number, number, number] {
  return [q[offset + 1], q[offset + 2], q[offset + 3], q[offset]];
}

/** 把 `/pose` 的每个 body 位姿套到对应节点上。 */
export function applyPose(nodes: Object3D[], rows: number[][]): void {
  const n = Math.min(nodes.length, rows.length);
  for (let i = 0; i < n; i++) {
    const p = rows[i];
    if (!p || p.length < 7) continue;
    const node = nodes[i];
    node.position.set(p[0], p[1], p[2]);
    // /pose 每行是 [x, y, z, qw, qx, qy, qz]，四元数从下标 3 开始
    const [x, y, z, w] = mujocoQuatToThree(p, 3);
    node.quaternion.set(x, y, z, w);
  }
}
