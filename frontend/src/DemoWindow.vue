<template>
  <figure class="demo" aria-label="Example of MatchWise comparing a resume with a job">
    <div class="bar"><i></i><i></i><i></i><span>example · Data Analyst</span></div>
    <div class="body" aria-hidden="true">
      <div class="score">
        <strong>{{ score }}%</strong><span>match score</span>
        <div class="track"><div :style="{ width: score + '%' }"></div></div>
      </div>
      <div class="chips">
        <b v-for="s in ['python', 'sql', 'tableau']" v-show="step > 40" :key="s" class="have">✓ {{ s }}</b>
        <b v-for="s in ['docker', 'snowflake']" v-show="step > 55" :key="s" class="miss">+ {{ s }}</b>
      </div>
      <p v-show="step > 65" class="ask">{{ question.slice(0, step - 65) }}</p>
      <p v-show="step > 110" class="answer">{{ answer.slice(0, (step - 110) * 3) }}</p>
    </div>
    <figcaption>Illustration with sample data</figcaption>
  </figure>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

const question = 'What should I add to my resume?'
const answer = 'SQL is strong: your report automation shows real use. Docker is absent. Try containerising one project, then describe the result.'
const END = 220 // includes a pause on the finished screen before it loops
const step = ref(0)
const score = computed(() => Math.min(72, step.value * 2))
let timer

onMounted(() => {
  if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
    step.value = END
    return
  }
  timer = setInterval(() => (step.value = step.value >= END ? 0 : step.value + 1), 60)
})
onBeforeUnmount(() => clearInterval(timer))
</script>

<style scoped>
.demo { margin: 0; background: #17142b; color: #e8ebf4; border-radius: 16px; overflow: hidden; box-shadow: 0 20px 50px rgba(15, 23, 42, 0.25); }
.bar { display: flex; gap: 6px; align-items: center; padding: 12px 14px; border-bottom: 1px solid #2c2850; }
.bar i { width: 11px; height: 11px; border-radius: 50%; background: #ff5f57; }
.bar i:nth-child(2) { background: #febc2e; }
.bar i:nth-child(3) { background: #28c840; }
.bar span { margin-left: 10px; font-size: 0.85rem; color: #9aa4bd; }
.body { height: 340px; padding: 18px; overflow: hidden; }
.score strong { font-size: 2.4rem; margin-right: 8px; }
.track { height: 8px; background: #2c2850; border-radius: 8px; margin-top: 6px; }
.track div { height: 100%; background: #8b93ff; border-radius: 8px; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin: 14px 0; min-height: 28px; }
.chips b { font-size: 0.85rem; padding: 3px 10px; border-radius: 999px; }
.have { background: #12372a; color: #6ee7a8; }
.miss { background: #43220f; color: #fdba74; }
.ask { background: #252042; padding: 10px 12px; border-radius: 12px; }
.answer { margin-top: 12px; line-height: 1.6; }
figcaption { font-size: 0.75rem; color: #9aa4bd; padding: 0 18px 12px; }
</style>
