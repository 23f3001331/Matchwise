<template>
  <!-- AI output is untrusted: it is converted to HTML and then sanitized before being shown -->
  <div class="markdown" v-html="html"></div>
</template>

<script setup>
import DOMPurify from 'dompurify'
import { marked } from 'marked'
import { computed } from 'vue'

const props = defineProps({ source: { type: String, default: '' } })

// open links safely in a new tab
DOMPurify.addHook('afterSanitizeAttributes', (node) => {
  if (node.tagName === 'A') {
    node.setAttribute('target', '_blank')
    node.setAttribute('rel', 'noopener noreferrer')
  }
})

const html = computed(() =>
  DOMPurify.sanitize(marked.parse(props.source || '', { async: false, gfm: true, breaks: true })),
)
</script>
