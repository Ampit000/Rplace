<template>
  <main class="app-root">
    <PlaceCanvas
      ref="placeCanvasRef"
      :selectedPixel="selectedPixel"
      @select-pixel="handleSelectPixel"
    />

    <!-- Палитра цветов -->
    <ColorPalette v-model="selectedColorId" />

    <!-- Окно подтверждения установки пикселя -->
    <Transition name="fade-slide">
      <div v-if="selectedPixel" class="action-panel">
        <div class="pixel-info">
          <span class="coord-tag">({{ selectedPixel.x }}, {{ selectedPixel.y }})</span>
          <div
            class="color-preview"
            :style="{ backgroundColor: activeColorHex }"
          ></div>
        </div>

        <div class="btn-group">
          <button class="btn btn-cancel" @click="cancelSelection" :disabled="isSubmitting">
            ✕
          </button>
          <button class="btn btn-confirm" @click="confirmAndSendPixel" :disabled="isSubmitting">
            {{ isSubmitting ? 'Отправка...' : 'Поставить пиксель ✓' }}
          </button>
        </div>
      </div>
    </Transition>
  </main>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue';
import PlaceCanvas from './components/PlaceCanvas.vue';
import ColorPalette from './components/ColorPalette.vue';
import { PALETTE } from './constants/palette.js';
import { Centrifuge } from 'centrifuge';

// 1. Конфигурация URL сервисов
const BACKEND_URL = 'http://localhost:8000/set-pixel/';
const CANVAS_URL = 'http://localhost:8000/canvas/';
const CENTRIFUGO_WS_URL = 'ws://localhost:8001/connection/websocket';

const selectedColorId = ref(27);
const selectedPixel = ref(null);
const isSubmitting = ref(false);
const placeCanvasRef = ref(null);

let centrifuge = null;
let sub = null;
let canvasUpdateChain = Promise.resolve();
let hasSubscribedOnce = false;

function enqueueCanvasUpdate(update) {
  canvasUpdateChain = canvasUpdateChain
    .then(update)
    .catch((error) => {
      console.error('[Canvas] Ошибка синхронизации холста:', error);
    });
  return canvasUpdateChain;
}

function loadCanvas() {
  return enqueueCanvasUpdate(async () => {
    const res = await fetch(CANVAS_URL, { cache: 'no-store' });
    if (!res.ok) {
      throw new Error(`Не удалось загрузить холст: ${res.status}`);
    }
    placeCanvasRef.value.applyPackedFrame(await res.arrayBuffer());
  });
}

function applyDiff(data) {
  return enqueueCanvasUpdate(async () => {
    await placeCanvasRef.value.applyDiffFrame(data.url, data.timestamp);
  });
}

const activeColorHex = computed(() => {
  return PALETTE.find(c => c.id === selectedColorId.value)?.hex || '#000000';
});

function handleSelectPixel(coords) {
  selectedPixel.value = coords;
}

function cancelSelection() {
  selectedPixel.value = null;
}

async function confirmAndSendPixel() {
  if (!selectedPixel.value || isSubmitting.value) return;

  const payload = {
    x: selectedPixel.value.x,
    y: selectedPixel.value.y,
    color_id: selectedColorId.value
  };

  isSubmitting.value = true;

  try {
    const res = await fetch(BACKEND_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(payload)
    });

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || errData.error || `Ошибка сервера: ${res.status}`);
    }

    placeCanvasRef.value.paintPixel(payload.x, payload.y, activeColorHex.value);
    selectedPixel.value = null;
  } catch (err) {
    alert(`Не удалось поставить пиксель: ${err.message}`);
  } finally {
    isSubmitting.value = false;
  }
}

onMounted(() => {
  // Подключаем обновления, а состояние при открытии читаем непосредственно из Redis.
  centrifuge = new Centrifuge(CENTRIFUGO_WS_URL);

  centrifuge.on('connecting', (ctx) => {
    console.log('[Centrifugo] Подключение...', ctx);
  });

  centrifuge.on('connected', (ctx) => {
    console.log('[Centrifugo] Успешно подключено! ID клиента:', ctx.client);
  });

  centrifuge.on('disconnected', (ctx) => {
    console.warn('[Centrifugo] Отключено:', ctx);
  });

  centrifuge.on('error', (ctx) => {
    console.error('[Centrifugo] Ошибка подключения:', ctx);
  });

  // 3. Подписка на канал обновлений холста
  sub = centrifuge.newSubscription('canvas:updates');

  sub.on('subscribing', (ctx) => {
    console.log('[Centrifugo] Оформление подписки на canvas:updates...', ctx);
  });

  sub.on('subscribed', (ctx) => {
    console.log('[Centrifugo] Подписка активна:', ctx);
    // При переподключении сверяемся с актуальным состоянием Redis.
    if (hasSubscribedOnce) {
      loadCanvas();
    }
    hasSubscribedOnce = true;
  });

  sub.on('error', (ctx) => {
    console.error('[Centrifugo] Ошибка подписки на канал:', ctx);
  });

  sub.on('publication', (ctx) => {
    const data = ctx.data;
    if (data?.type === 'diff' && placeCanvasRef.value) {
      applyDiff(data);
    }
  });

  // 4. Сначала инициируем подписку, затем соединение сокета
  sub.subscribe();
  centrifuge.connect();
  loadCanvas();
});

onUnmounted(() => {
  if (sub) {
    sub.unsubscribe();
  }
  if (centrifuge) {
    centrifuge.disconnect();
  }
});
</script>

<style>
* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}
body, html {
  width: 100%;
  height: 100%;
  overflow: hidden;
  background-color: #000;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}
.app-root {
  width: 100vw;
  height: 100vh;
  position: relative;
}

/* Панель подтверждения над палитрой */
.action-panel {
  position: fixed;
  bottom: 84px;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(28, 28, 28, 0.95);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 12px;
  padding: 10px 16px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.6);
  z-index: 100;
}

.pixel-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.coord-tag {
  color: #fff;
  font-family: monospace;
  font-size: 14px;
  font-weight: bold;
}

.color-preview {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  border: 2px solid #fff;
  box-shadow: 0 0 4px rgba(0, 0, 0, 0.5);
}

.btn-group {
  display: flex;
  gap: 8px;
}

.btn {
  border: none;
  outline: none;
  font-size: 14px;
  font-weight: 600;
  border-radius: 8px;
  padding: 8px 14px;
  cursor: pointer;
  transition: opacity 0.15s, transform 0.1s;
}

.btn:active {
  transform: scale(0.96);
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-confirm {
  background-color: #ff4500;
  color: #fff;
}

.btn-confirm:hover:not(:disabled) {
  background-color: #e03d00;
}

.btn-cancel {
  background-color: rgba(255, 255, 255, 0.15);
  color: #fff;
}

.btn-cancel:hover:not(:disabled) {
  background-color: rgba(255, 255, 255, 0.25);
}

.fade-slide-enter-active,
.fade-slide-leave-active {
  transition: all 0.25s ease-out;
}

.fade-slide-enter-from,
.fade-slide-leave-to {
  opacity: 0;
  transform: translate(-50%, 15px);
}
</style>
