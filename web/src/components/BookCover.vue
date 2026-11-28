<script setup lang="ts">
import { computed, ref } from 'vue'
const props=defineProps<{book:any;large?:boolean}>()
const failed=ref(false)
const source=computed(()=>props.book?.cover_url || ((props.book?.cover_lookup_isbn||props.book?.isbn) ? `https://covers.openlibrary.org/b/isbn/${encodeURIComponent(props.book.cover_lookup_isbn||props.book.isbn)}-L.jpg?default=false` : ''))
const palette=['cover-sand','cover-red','cover-green','cover-blue','cover-plum']
const shade=computed(()=>palette[(Number(props.book?.id)||1)%palette.length])
</script>
<template>
  <div class="book-cover cover-image-shell" :class="[shade,{large}]">
    <img v-if="source&&!failed" :src="source" :alt="`Обложка книги ${book.title}`" loading="lazy" @error="failed=true" />
    <template v-else>
      <span class="cover-label">{{book.categories?.[0]?.name||'Книжная лавка'}}</span>
      <div class="cover-symbol">✦</div><strong>{{book.title}}</strong>
      <small>{{book.authors?.map((a:any)=>a.full_name).join(', ')||'Автор неизвестен'}}</small>
      <span class="cover-ornament">✧</span>
    </template>
  </div>
</template>
