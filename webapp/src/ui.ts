import { JOINT_NAMES } from './types';
import type { ArmState } from './types';

const RAD2DEG = 180 / Math.PI;

function byId<T extends HTMLElement>(id: string): T {
  const el = document.getElementById(id);
  if (!el) throw new Error(`缺少页面元素 #${id}`);
  return el as T;
}

export interface Ui {
  update(state: ArmState): void;
}

/** 右侧面板：关节角、力矩、夹爪、数据源状态。 */
export function createUi(): Ui {
  const jointsBody = byId<HTMLTableSectionElement>('joints');
  const torquesBody = byId<HTMLTableSectionElement>('torques');
  const gripSection = byId<HTMLElement>('gripSection');
  const gripState = byId<HTMLElement>('gripState');
  const btnOpen = byId<HTMLButtonElement>('btnOpen');
  const btnClose = byId<HTMLButtonElement>('btnClose');
  const source = byId<HTMLElement>('source');
  const fps = byId<HTMLElement>('fps');
  const frames = byId<HTMLElement>('frames');
  const sPort = byId<HTMLElement>('sPort');
  const sRate = byId<HTMLElement>('sRate');

  jointsBody.innerHTML = JOINT_NAMES.map(
    (n) => `<tr><td class="muted">J${JOINT_NAMES.indexOf(n) + 1} ${n}</td><td>—</td></tr>`,
  ).join('');
  torquesBody.innerHTML = JOINT_NAMES.map(
    (n) => `<tr><td class="muted">J${JOINT_NAMES.indexOf(n) + 1} ${n}</td><td>—</td></tr>`,
  ).join('');

  let currentTitle = '';

  return {
    update(state: ArmState): void {
      if (state.title && state.title !== currentTitle) {
        currentTitle = state.title;
        document.title = state.title;
        const h1 = document.querySelector('header h1');
        if (h1) h1.textContent = state.title;
      }
      const jointCells = jointsBody.querySelectorAll('tr td:last-child');
      const torqueCells = torquesBody.querySelectorAll('tr td:last-child');
      for (let i = 0; i < JOINT_NAMES.length; i++) {
        jointCells[i].textContent = `${(state.joints[i] * RAD2DEG).toFixed(2)}°`;
        torqueCells[i].textContent = `${state.tau[i].toFixed(2)} N·m`;
      }

      fps.textContent = state.rate.toFixed(0);
      frames.textContent = String(state.frames);
      source.textContent = state.serial_ok ? '已连接' : '未连接';
      source.className = state.serial_ok ? 'ok' : 'bad';
      sPort.textContent = state.serial_msg || '—';
      sPort.className = state.serial_ok ? 'ok' : 'bad';
      sRate.textContent = `${state.rate.toFixed(0)} Hz`;
      const modelCell = document.getElementById('sModel');
      if (modelCell) modelCell.textContent = state.model ?? '—';

      gripSection.style.display = state.has_gripper ? '' : 'none';
      if (state.has_gripper) {
        const mm = (state.grip_l * 1000).toFixed(0);
        gripState.textContent = state.grip_open ? `张开（左指 ${mm} mm）` : `合拢（左指 ${mm} mm）`;
        btnOpen.classList.toggle('on', state.grip_open);
        btnClose.classList.toggle('on', !state.grip_open);
      }
    },
  };
}
