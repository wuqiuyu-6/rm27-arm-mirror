import type { ArmState, PosePayload, SceneMeta } from './types';

async function getJSON<T>(url: string): Promise<T> {
  const resp = await fetch(url, { cache: 'no-store' });
  if (!resp.ok) throw new Error(`${url} -> HTTP ${resp.status}`);
  return (await resp.json()) as T;
}

export const fetchScene = (): Promise<SceneMeta> => getJSON<SceneMeta>('/scene.json');
export const fetchPose = (): Promise<PosePayload> => getJSON<PosePayload>('/pose');
export const fetchState = (): Promise<ArmState> => getJSON<ArmState>('/state');

export async function setGripper(open: boolean): Promise<void> {
  await fetch(`/gripper?open=${open ? 1 : 0}`, { cache: 'no-store' });
}
