import * as THREE from 'three';
import { mujocoQuatToThree } from './robot';
import type { SceneGeom, SceneMeta } from './types';

/** base64 → Float32Array（Float32 与 4 字节对齐，直接看 buffer）。 */
export function decodeF32(b64: string): Float32Array {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new Float32Array(bytes.buffer);
}

/** base64 → Uint32Array（网格面索引）。 */
export function decodeU32(b64: string): Uint32Array {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new Uint32Array(bytes.buffer);
}

function material(rgba: number[]): THREE.MeshStandardMaterial {
  return new THREE.MeshStandardMaterial({
    color: new THREE.Color(rgba[0], rgba[1], rgba[2]),
    metalness: 0.25,
    roughness: 0.55,
    side: THREE.DoubleSide,
  });
}

export function buildGeom(g: SceneGeom): THREE.Mesh | null {
  if (g.type === 'mesh' && g.v && g.f) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(decodeF32(g.v), 3));
    geo.setIndex(new THREE.BufferAttribute(decodeU32(g.f), 1));
    geo.computeVertexNormals();
    return new THREE.Mesh(geo, material(g.rgba));
  }
  if (g.type === 'box') {
    const geo = new THREE.BoxGeometry(g.size[0] * 2, g.size[1] * 2, g.size[2] * 2);
    return new THREE.Mesh(geo, material(g.rgba));
  }
  if (g.type === 'plane') {
    const geo = new THREE.PlaneGeometry(6, 6);
    return new THREE.Mesh(
      geo,
      new THREE.MeshStandardMaterial({ color: 0x1a2230, side: THREE.DoubleSide }),
    );
  }
  return null;
}

export interface RobotScene {
  pivot: THREE.Group;
  bodyNodes: THREE.Group[];
}

/** 按 body 分组搭出模型；每个 body 一个 Group，之后只改这个 Group 的位姿。 */
export function buildRobot(meta: SceneMeta): RobotScene {
  const pivot = new THREE.Group();
  const bodyNodes = meta.bodies.map(() => {
    const group = new THREE.Group();
    pivot.add(group);
    return group;
  });

  for (const g of meta.geoms) {
    const mesh = buildGeom(g);
    if (!mesh) continue;
    mesh.position.set(g.pos[0], g.pos[1], g.pos[2]);
    const [x, y, z, w] = mujocoQuatToThree(g.quat);
    mesh.quaternion.set(x, y, z, w);
    bodyNodes[g.body]?.add(mesh);
  }

  return { pivot, bodyNodes };
}
