export const CANVAS_ONLY_STYLE: string;

export function sampleCanvas(page: import('@playwright/test').Page): Promise<
  ReturnType<typeof sampleImage> | { ok: false; reason: 'canvas-too-small' | 'canvas-moved' }
>;

export function sampleImage(image: { width: number; height: number; data: ArrayLike<number> }): {
  ok: boolean;
  reason: 'nonblank' | 'low-variance';
  alphaPixels: number;
  variance: number;
  colorBuckets: number;
};
