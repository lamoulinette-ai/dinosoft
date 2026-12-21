<script setup lang="ts">
import { TresCanvas } from '@tresjs/core';
import { NoToneMapping, OrthographicCamera, type Group } from 'three';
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
  frameBox,
  framingBox,
  type CameraView,
  type Framing,
  type SceneModel,
} from '@/viewport/scene';

const props = defineProps<{
  model: SceneModel;
  labels: SceneLabels;
  view: CameraView;
  framing: Framing;
}>();

const CAMERA_DISTANCE_MM = 5000;

const root = ref<HTMLDivElement | null>(null);
const canvas = ref<InstanceType<typeof TresCanvas> | null>(null);
const size = ref({ width: 1, height: 1 });
const camera = new OrthographicCamera(-1, 1, 1, -1, 1, CAMERA_DISTANCE_MM * 2);
const objects = shallowRef<Group>(buildSceneObjects(props.model, props.labels));

let observer: ResizeObserver | null = null;

onMounted(() => {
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
  const target = toThree(frame.target);
  camera.position
    .copy(target)
    .add(toThree(frame.basis.toCamera).multiplyScalar(CAMERA_DISTANCE_MM));
  camera.up.copy(toThree(frame.basis.up));
  camera.lookAt(target);
  camera.updateProjectionMatrix();
  scaleLabels(objects.value, (2 * frame.halfHeight) / height);
  canvas.value?.context?.renderer.invalidate();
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
}
</style>
