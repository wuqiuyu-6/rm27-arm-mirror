/** 与 Python 端 `/state` `/pose` `/scene.json` 一一对应的类型。 */

export interface ArmState {
  /** 页面标题，由服务端下发（可配置） */
  title?: string;
  model?: string;
  model_path?: string;
  bodies?: number;
  joints: number[];
  raw: number[];
  tau: number[];
  grip_open: boolean;
  has_gripper: boolean;
  grip_l: number;
  grip_r: number;
  serial_ok: boolean;
  serial_msg: string;
  port: string;
  source: string;
  frames: number;
  rate: number;
}

export interface PosePayload {
  /** 每个 body: [x, y, z, qw, qx, qy, qz]（MuJoCo 四元数顺序） */
  b: number[][];
}

export interface SceneGeom {
  body: number;
  name: string;
  type: 'mesh' | 'box' | 'sphere' | 'cylinder' | 'capsule' | 'plane' | 'other';
  pos: number[];
  quat: number[];
  size: number[];
  rgba: number[];
  v?: string;
  f?: string;
  nv?: number;
  nf?: number;
}

export interface SceneMeta {
  scene: string;
  nbody: number;
  bodies: string[];
  geoms: SceneGeom[];
  nq: number;
  nu: number;
  actuator_names: string[];
  camera: { lookat: number[]; distance: number; azimuth: number; elevation: number };
}

export const JOINT_NAMES = [
  'joint1',
  'joint2',
  'joint3',
  'joint4',
  'joint5',
  'joint6',
] as const;
