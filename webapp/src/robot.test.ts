import { describe, expect, it } from 'vitest';
import { Object3D } from 'three';
import { applyPose, mujocoQuatToThree } from './robot';

describe('mujocoQuatToThree', () => {
  it('把 MuJoCo (w,x,y,z) 换成 three (x,y,z,w)', () => {
    expect(mujocoQuatToThree([0.5, 0.5, -0.5, 0.5])).toEqual([0.5, -0.5, 0.5, 0.5]);
  });

  it('单位四元数两种顺序都得到同一姿态', () => {
    expect(mujocoQuatToThree([1, 0, 0, 0])).toEqual([0, 0, 0, 1]);
  });
});

describe('applyPose', () => {
  it('从 /pose 的 7 元组里正确取位姿（回归：四元数错位导致散架）', () => {
    const node = new Object3D();
    applyPose([node], [[1, 2, 3, 0.5, 0.5, -0.5, 0.5]]);
    expect(node.position.toArray()).toEqual([1, 2, 3]);
    expect(node.quaternion.toArray().map((v) => +v.toFixed(6))).toEqual([0.5, -0.5, 0.5, 0.5]);
  });
});
