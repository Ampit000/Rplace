<template>
  <div class="palette-container">
    <div
      v-for="color in palette"
      :key="color.id"
      class="color-slot"
      :class="{ active: modelValue === color.id }"
      :style="{ backgroundColor: color.hex }"
      :title="`${color.name} (#${color.id})`"
      @click="$emit('update:modelValue', color.id)"
    ></div>
  </div>
</template>

<script setup>
import { PALETTE } from '../constants/palette.js';

defineProps({
  modelValue: {
    type: Number,
    required: true
  }
});

defineEmits(['update:modelValue']);

const palette = PALETTE;
</script>

<style scoped>
.palette-container {
  position: fixed;
  bottom: 24px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  flex-wrap: wrap;
  max-width: 680px;
  background: rgba(20, 20, 20, 0.85);
  backdrop-filter: blur(8px);
  padding: 10px;
  border-radius: 12px;
  gap: 6px;
  box-shadow: 0 8px 24px rgba(0,0,0,0.5);
  justify-content: center;
}

.color-slot {
  width: 28px;
  height: 28px;
  border-radius: 4px;
  cursor: pointer;
  border: 2px solid transparent;
  transition: transform 0.1s ease, border-color 0.1s ease;
}

.color-slot:hover {
  transform: scale(1.15);
}

.color-slot.active {
  border-color: #ffffff;
  transform: scale(1.2);
  box-shadow: 0 0 8px rgba(255, 255, 255, 0.8);
}
</style>