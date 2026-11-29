import { defineConfig } from 'vitest/config';

// Python 服务地址（`python -m arm_mirror.web --port 8007`）。
// 开发时由 vite 代理，页面代码只用相对路径，生产和开发一致。
const API = 'http://127.0.0.1:8007';

export default defineConfig({
  base: './',
  build: {
    // 直接产出到 armview 包里，pip 安装后即可用，用户端不需要 node
    outDir: '../packages/armview/src/armview/static',
    emptyOutDir: true,
    assetsDir: 'assets',
    sourcemap: false,
  },
  server: {
    port: 5173,
    proxy: {
      '/pose': API,
      '/state': API,
      '/scene.json': API,
      '/gripper': API,
    },
  },
  test: {
    environment: 'node',
    include: ['src/**/*.test.ts'],
  },
});
