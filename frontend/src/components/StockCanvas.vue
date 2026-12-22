<script setup lang="ts">
import { TresCanvas } from '@tresjs/core';
import { NoToneMapping, OrthographicCamera, Vector3, type Group } from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { onBeforeUnmount, onMounted, ref, shallowRef, watch, watchEffect } from 'vue';

import {
  buildSceneObjects,
  disposeSceneObjects,
  scaleLabels,
  toThree,
  type SceneLabels,
} from '@/viewport/objects';
import { VIEWPORT_PALETTE } from '@/viewport/palette';
import {
  ORBIT_LIMITS,
  frameBox,
  framingBox,
  mmPerPixel,
  orbitDirection,
  type CameraView,
  type Framing,
  type SceneModel,
} from '@/viewport/scene';

const props = defineProps<{
  model: SceneModel;
  labels: SceneLabels;
  view: CameraView;
  framing: Framing;
  /** Change à chaque demande de point de vue ou de recadrage : la vue revient à sa pose. */
  resetToken: number;
}>();

const CAMERA_DISTANCE_MM = 5000;

const root = ref<HTMLDivElement | null>(null);
const canvas = ref<InstanceType<typeof TresCanvas> | null>(null);
const size = ref({ width: 1, height: 1 });
const camera = new OrthographicCamera(-1, 1, 1, -1, 1, CAMERA_DISTANCE_MM * 2);
const objects = shallowRef<Group>(buildSceneObjects(props.model, props.labels));

let observer: ResizeObserver | null = null;
let controls: OrbitControls | null = null;
let halfHeight = 1;
let poseKey = '';
const target = new Vector3();

function render(): void {
  scaleLabels(objects.value, mmPerPixel(halfHeight, camera.zoom, size.value.height));
  canvas.value?.context?.renderer.invalidate();
}

function attachControls(): void {
  const element = root.value?.querySelector('canvas');
  if (!element || controls) return;
  controls = new OrbitControls(camera, element);
  controls.enablePan = false;
  controls.enableDamping = false;
  controls.minPolarAngle = ORBIT_LIMITS.minPolar;
  controls.maxPolarAngle = ORBIT_LIMITS.maxPolar;
  controls.minZoom = ORBIT_LIMITS.minZoom;
  controls.maxZoom = ORBIT_LIMITS.maxZoom;
  controls.target.copy(target);
  controls.update();
  controls.addEventListener('change', render);
}

onMounted(() => {
  attachControls();
  if (!controls) requestAnimationFrame(attachControls);
  if (!root.value || typeof ResizeObserver === 'undefined') return;
  observer = new ResizeObserver(([entry]) => {
    if (!entry) return;
    size.value = {
      width: Math.max(1, entry.contentRect.width),
      height: Math.max(1, entry.contentRect.height),
    };
  });
  observer.observe(root.value);
});

onBeforeUnmount(() => {
  observer?.disconnect();
  controls?.removeEventListener('change', render);
  controls?.dispose();
  disposeSceneObjects(objects.value);
});

watch(
  () => [props.model, props.labels] as const,
  ([model, labels]) => {
    const previous = objects.value;
    objects.value = buildSceneObjects(model, labels);
    disposeSceneObjects(previous);
  },
);

watchEffect(() => {
  const box = framingBox(props.model, props.framing);
  if (!box) return;
  const { width, height } = size.value;
  const frame = frameBox(box, props.view, width / height);
  camera.left = -frame.halfWidth;
  camera.right = frame.halfWidth;
  camera.top = frame.halfHeight;
  camera.bottom = -frame.halfHeight;
  halfHeight = frame.halfHeight;

  const key = `${props.view}|${props.framing}|${props.resetToken}`;
  if (key !== poseKey) {
    poseKey = key;
    target.copy(toThree(frame.target));
    camera.position
      .copy(target)
      .add(toThree(orbitDirection(props.view)).multiplyScalar(CAMERA_DISTANCE_MM));
    camera.up.set(0, 1, 0);
    camera.zoom = 1;
    camera.lookAt(target);
    controls?.target.copy(target);
  }
  camera.updateProjectionMatrix();
  controls?.update();
  render();
});
</script>

<template>
  <div ref="root" class="stock-canvas">
    <TresCanvas
      ref="canvas"
      :camera="camera"
      :clear-color="VIEWPORT_PALETTE.background"
      :tone-mapping="NoToneMapping"
      render-mode="on-demand"
    >
      <primitive :object="objects" />
    </TresCanvas>
  </div>
</template>

<style scoped>
.stock-canvas {
  position: absolute;
  inset: 0;
  touch-action: none;
}
</style>
