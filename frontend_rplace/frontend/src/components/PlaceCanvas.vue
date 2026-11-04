<template>
  <div
    class="canvas-wrapper"
    ref="wrapperRef"
    @mousedown="startPan"
    @mousemove="onMouseMove"
    @mouseup="endPan"
    @mouseleave="endPan"
    @wheel.prevent="onWheel"
  >
    <canvas
      ref="screenCanvasRef"
      class="screen-canvas"
      @click="onCanvasClick"
    ></canvas>

    <!-- Информация о координатах под курсором -->
    <div class="hud-coords">
      X: {{ hoverX ?? '-' }} | Y: {{ hoverY ?? '-' }} | Зум: {{ scale.toFixed(2) }}x
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch } from 'vue';
import { PALETTE } from '../constants/palette.js';

const props = defineProps({
  // Выделенный пиксель из родителя { x, y } или null
  selectedPixel: {
    type: Object,
    default: null
  }
});

const emit = defineEmits(['select-pixel']);

const WIDTH = 1000;
const HEIGHT = 1000;

const wrapperRef = ref(null);
const screenCanvasRef = ref(null);

// Фоновый буфер холста 1000x1000 в памяти
let memoryCanvas = null;
let memCtx = null;
let screenCtx = null;

// Параметры трансформации (Pan & Zoom)
const scale = ref(1);
const offsetX = ref(0);
const offsetY = ref(0);

const hoverX = ref(null);
const hoverY = ref(null);

let isPanning = false;
let startMousePos = { x: 0, y: 0 };
let startOffsets = { x: 0, y: 0 };
let hasMoved = false;

// Метка времени последнего применённого кадра
let lastSeenTimestamp = 0;
const PALETTE_RGB = PALETTE.map(({ hex }) => [
  Number.parseInt(hex.slice(1, 3), 16),
  Number.parseInt(hex.slice(3, 5), 16),
  Number.parseInt(hex.slice(5, 7), 16)
]);

// Если выделенный пиксель сброшен или изменился — перерисовываем экран
watch(() => props.selectedPixel, () => {
  renderScreen();
}, { deep: true });

onMounted(() => {
  memoryCanvas = document.createElement('canvas');
  memoryCanvas.width = WIDTH;
  memoryCanvas.height = HEIGHT;
  memCtx = memoryCanvas.getContext('2d', { willReadFrequently: false });

  // Базовая заливка белым цветом
  memCtx.fillStyle = '#FFFFFF';
  memCtx.fillRect(0, 0, WIDTH, HEIGHT);

  screenCtx = screenCanvasRef.value.getContext('2d');

  resizeScreen();
  window.addEventListener('resize', resizeScreen);
  centerCanvas();
  renderScreen();
});

onUnmounted(() => {
  window.removeEventListener('resize', resizeScreen);
});

function resizeScreen() {
  if (!wrapperRef.value || !screenCanvasRef.value) return;
  screenCanvasRef.value.width = wrapperRef.value.clientWidth;
  screenCanvasRef.value.height = wrapperRef.value.clientHeight;
  renderScreen();
}

function centerCanvas() {
  if (!wrapperRef.value) return;
  offsetX.value = (wrapperRef.value.clientWidth - WIDTH * scale.value) / 2;
  offsetY.value = (wrapperRef.value.clientHeight - HEIGHT * scale.value) / 2;
}

// Отрисовка видимой области
function renderScreen() {
  if (!screenCtx || !memoryCanvas) return;

  screenCtx.clearRect(0, 0, screenCanvasRef.value.width, screenCanvasRef.value.height);
  screenCtx.imageSmoothingEnabled = false;

  screenCtx.save();
  screenCtx.translate(offsetX.value, offsetY.value);
  screenCtx.scale(scale.value, scale.value);

  // 1. Отрисовка основного буфера
  screenCtx.drawImage(memoryCanvas, 0, 0);

  // 2. Рамка предпросмотра под курсором (ховер)
  if (hoverX.value !== null && hoverY.value !== null) {
    screenCtx.strokeStyle = 'rgba(255, 255, 255, 0.6)';
    screenCtx.lineWidth = 1 / scale.value;
    screenCtx.strokeRect(hoverX.value, hoverY.value, 1, 1);
  }

  // 3. Контрастная двойная рамка выделенного пикселя
  if (props.selectedPixel) {
    const { x, y } = props.selectedPixel;

    screenCtx.strokeStyle = '#000000';
    screenCtx.lineWidth = 2.5 / scale.value;
    screenCtx.strokeRect(x, y, 1, 1);

    screenCtx.strokeStyle = '#FFFFFF';
    screenCtx.lineWidth = 1 / scale.value;
    screenCtx.strokeRect(x, y, 1, 1);
  }

  screenCtx.restore();
}

// Преобразование координат курсора в координаты пикселя (0..999)
function screenToCanvasCoords(clientX, clientY) {
  const rect = screenCanvasRef.value.getBoundingClientRect();
  const screenX = clientX - rect.left;
  const screenY = clientY - rect.top;

  const canvasX = Math.floor((screenX - offsetX.value) / scale.value);
  const canvasY = Math.floor((screenY - offsetY.value) / scale.value);

  if (canvasX >= 0 && canvasX < WIDTH && canvasY >= 0 && canvasY < HEIGHT) {
    return { x: canvasX, y: canvasY };
  }
  return null;
}

function startPan(e) {
  if (e.button !== 0) return;
  isPanning = true;
  hasMoved = false;
  startMousePos = { x: e.clientX, y: e.clientY };
  startOffsets = { x: offsetX.value, y: offsetY.value };
}

function onMouseMove(e) {
  if (isPanning) {
    const dx = e.clientX - startMousePos.x;
    const dy = e.clientY - startMousePos.y;
    if (Math.abs(dx) > 3 || Math.abs(dy) > 3) {
      hasMoved = true;
    }
    offsetX.value = startOffsets.x + dx;
    offsetY.value = startOffsets.y + dy;
  }

  const coords = screenToCanvasCoords(e.clientX, e.clientY);
  if (coords) {
    hoverX.value = coords.x;
    hoverY.value = coords.y;
  } else {
    hoverX.value = null;
    hoverY.value = null;
  }
  renderScreen();
}

function endPan() {
  isPanning = false;
}

function onWheel(e) {
  const zoomFactor = 1.15;
  const newScale = e.deltaY < 0 ? scale.value * zoomFactor : scale.value / zoomFactor;

  if (newScale < 0.2 || newScale > 40) return;

  const rect = screenCanvasRef.value.getBoundingClientRect();
  const mouseX = e.clientX - rect.left;
  const mouseY = e.clientY - rect.top;

  offsetX.value = mouseX - (mouseX - offsetX.value) * (newScale / scale.value);
  offsetY.value = mouseY - (mouseY - offsetY.value) * (newScale / scale.value);
  scale.value = newScale;

  renderScreen();
}

// Клик только выделяет точку
function onCanvasClick(e) {
  if (hasMoved) return;
  const coords = screenToCanvasCoords(e.clientX, e.clientY);
  if (coords) {
    emit('select-pixel', { x: coords.x, y: coords.y });
  }
}

// ------------------------------------------------------------------
// Методы синхронизации и отрисовки
// ------------------------------------------------------------------

// Полный холст из Redis: 5 бит на цвет, биты записаны от старшего к младшему.
function applyPackedFrame(buffer) {
  const packed = new Uint8Array(buffer);
  const frame = memCtx.createImageData(WIDTH, HEIGHT);

  for (let pixel = 0; pixel < WIDTH * HEIGHT; pixel += 1) {
    const bitOffset = pixel * 5;
    const byteIndex = bitOffset >> 3;
    const offsetInByte = bitOffset & 7;
    const pair = ((packed[byteIndex] || 0) << 8) | (packed[byteIndex + 1] || 0);
    const colorId = (pair >> (11 - offsetInByte)) & 0x1f;
    const [red, green, blue] = PALETTE_RGB[colorId] || PALETTE_RGB[0];
    const rgbaOffset = pixel * 4;

    frame.data[rgbaOffset] = red;
    frame.data[rgbaOffset + 1] = green;
    frame.data[rgbaOffset + 2] = blue;
    frame.data[rgbaOffset + 3] = 255;
  }

  memCtx.putImageData(frame, 0, 0);
  lastSeenTimestamp = 0;
  renderScreen();
}

// Накатывание прозрачного слоя изменений (Diff PNG)
function applyDiffFrame(url, timestamp) {
  // Игнорируем устаревшие пакеты
  if (timestamp && timestamp <= lastSeenTimestamp) {
    return Promise.resolve(false);
  }

  return new Promise((resolve) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => {
      // События из Centrifugo применяются последовательно вызывающей стороной.
      if (timestamp && timestamp <= lastSeenTimestamp) {
        resolve(false);
        return;
      }
      memCtx.drawImage(img, 0, 0);
      if (timestamp) {
        lastSeenTimestamp = timestamp;
      }
      renderScreen();
      resolve(true);
    };
    img.onerror = () => {
      console.error('[Canvas] Не удалось загрузить diff:', url);
      resolve(false);
    };
    img.src = url;
  });
}

// Локальное оптимистичное закрашивание пикселя
function paintPixel(x, y, hexColor) {
  memCtx.fillStyle = hexColor;
  memCtx.fillRect(x, y, 1, 1);
  renderScreen();
}

defineExpose({
  applyPackedFrame,
  applyDiffFrame,
  paintPixel
});
</script>

<style scoped>
.canvas-wrapper {
  position: relative;
  width: 100vw;
  height: 100vh;
  overflow: hidden;
  background-color: #1a1a1a;
  cursor: crosshair;
}

.screen-canvas {
  display: block;
  image-rendering: pixelated;
}

.hud-coords {
  position: absolute;
  top: 16px;
  left: 16px;
  background: rgba(0, 0, 0, 0.75);
  color: #eee;
  padding: 6px 12px;
  border-radius: 6px;
  font-family: monospace;
  font-size: 13px;
  pointer-events: none;
  user-select: none;
  border: 1px solid rgba(255, 255, 255, 0.1);
}
</style>
