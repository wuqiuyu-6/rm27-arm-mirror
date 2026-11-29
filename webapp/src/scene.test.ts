import { describe, expect, it } from 'vitest';
import { decodeF32, decodeU32 } from './scene';

function b64(bytes: Uint8Array): string {
  let s = '';
  for (const b of bytes) s += String.fromCharCode(b);
  return btoa(s);
}

describe('scene 二进制解码', () => {
  it('Float32 顶点往返一致', () => {
    const src = new Float32Array([0, 0.1, -0.2, 1.5, 2.5, 3.5]);
    const out = decodeF32(b64(new Uint8Array(src.buffer)));
    expect(Array.from(out)).toEqual(Array.from(src));
  });

  it('Uint32 面索引往返一致', () => {
    const src = new Uint32Array([0, 1, 2, 3, 4, 5]);
    const out = decodeU32(b64(new Uint8Array(src.buffer)));
    expect(Array.from(out)).toEqual(Array.from(src));
  });
});
