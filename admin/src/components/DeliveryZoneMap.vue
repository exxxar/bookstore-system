<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
const props = defineProps<{ zones: any[]; originLatitude?: number|null; originLongitude?: number|null }>()
const emit = defineEmits<{ (e:'update:zones', value:any[]):void }>()
const host=ref<HTMLDivElement|null>(null), status=ref('Загрузка карты…'), selectedId=ref(''), draftName=ref(''), drawing=ref(false), editing=ref(false)
let map:any=null, layerGroup:any=null, draftLayer:any=null, points:number[][]=[], L:any=null
const cssId='bookstore-leaflet-css', scriptId='bookstore-leaflet-js'
function loadLeaflet(){return new Promise<any>((resolve,reject)=>{
  if((window as any).L){resolve((window as any).L);return}
  if(!document.getElementById(cssId)){const link=document.createElement('link');link.id=cssId;link.rel='stylesheet';link.href='https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';document.head.appendChild(link)}
  let script=document.getElementById(scriptId) as HTMLScriptElement|null
  if(!script){script=document.createElement('script');script.id=scriptId;script.src='https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';script.async=true;document.body.appendChild(script)}
  script.addEventListener('load',()=>resolve((window as any).L),{once:true});script.addEventListener('error',()=>reject(new Error('Не удалось загрузить Leaflet')),{once:true})
})}
function renderZones(){if(!L||!layerGroup)return;layerGroup.clearLayers();(props.zones||[]).forEach((z:any)=>{const pts=(z.polygon||[]).map((p:number[])=>[p[1],p[0]]);if(pts.length>=3){const polygon=L.polygon(pts,{color:z.enabled===false?'#9a9a9a':'#17836a',fillColor:z.enabled===false?'#aaa':'#39b98b',fillOpacity:.16,weight:2}).addTo(layerGroup);polygon.bindTooltip(`${z.name||z.id}${z.enabled===false?' (выключена)':''}`)}})}
function beginDraw(isEdit:boolean){drawing.value=true;editing.value=isEdit;points=[];if(draftLayer){draftLayer.remove();draftLayer=null};if(isEdit){const z=(props.zones||[]).find((x:any)=>x.id===selectedId.value);draftName.value=z?.name||''};status.value=isEdit?'Кликайте по карте, чтобы заново нарисовать контур выбранной зоны.':'Кликайте по карте, чтобы поставить вершины нового полигона.'}
function onMapClick(e:any){if(!drawing.value)return;points.push([Number(e.latlng.lng.toFixed(6)),Number(e.latlng.lat.toFixed(6))]);const latlngs=points.map(p=>[p[1],p[0]]);if(draftLayer)draftLayer.setLatLngs(latlngs);else draftLayer=L.polyline(latlngs,{color:'#d17a28',weight:3,dashArray:'6 5'}).addTo(map);status.value=`Вершин: ${points.length}. ${points.length>=3?'Можно сохранить контур.':'Добавьте ещё точки.'}`}
function finishDraw(){if(points.length<3){status.value='Для полигона нужно минимум 3 точки.';return};const name=draftName.value.trim()||window.prompt('Название зоны доставки','Новая зона')||'Новая зона';const zones=[...(props.zones||[])];if(editing.value){const index=zones.findIndex((z:any)=>z.id===selectedId.value);if(index>=0)zones[index]={...zones[index],name,polygon:points};}else{const id=`zone-${Date.now()}`;zones.push({id,name,enabled:true,polygon:points,fee_mode:'distance',base_fee:null,per_km_fee:null,minimum_fee:null,max_radius_km:null,free_delivery_over:null});selectedId.value=id};emit('update:zones',zones);drawing.value=false;editing.value=false;if(draftLayer){draftLayer.remove();draftLayer=null};points=[];status.value='Контур сохранён. Не забудьте сохранить настройки доставки.';renderZones()}
function cancelDraw(){drawing.value=false;points=[];if(draftLayer){draftLayer.remove();draftLayer=null};status.value='Рисование отменено.'}
function removeSelected(){if(!selectedId.value)return;emit('update:zones',(props.zones||[]).filter((z:any)=>z.id!==selectedId.value));selectedId.value='';renderZones()}
onMounted(async()=>{try{L=await loadLeaflet();if(!host.value)return;const lat=Number(props.originLatitude),lon=Number(props.originLongitude);map=L.map(host.value).setView(Number.isFinite(lat)&&Number.isFinite(lon)?[lat,lon]:[48.2082,16.3738],12);L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'&copy; OpenStreetMap contributors'}).addTo(map);layerGroup=L.layerGroup().addTo(map);map.on('click',onMapClick);renderZones();status.value='Карта готова. Выберите зону или начните рисование.'}catch(e:any){status.value=e?.message||'Карта не загрузилась. Можно редактировать полигоны JSON ниже.'}})
onBeforeUnmount(()=>{if(map){map.off('click',onMapClick);map.remove();map=null}})
watch(()=>props.zones,()=>renderZones(),{deep:true})
</script>
<template>
  <div class="delivery-zone-map-tool">
    <div class="zone-map-controls">
      <select v-model="selectedId"><option value="">— выбрать зону —</option><option v-for="z in zones" :key="z.id" :value="z.id">{{z.name||z.id}}</option></select>
      <button type="button" class="secondary" @click="beginDraw(false)">＋ Нарисовать зону</button>
      <button type="button" class="secondary" :disabled="!selectedId" @click="beginDraw(true)">Перерисовать выбранную</button>
      <button type="button" class="secondary danger-action" :disabled="!selectedId" @click="removeSelected">Удалить</button>
    </div>
    <label v-if="drawing" class="zone-name-field">Название зоны<input v-model="draftName" placeholder="Например, Центральный район" /></label>
    <div ref="host" class="delivery-zone-map"></div>
    <div class="zone-map-controls" v-if="drawing"><button type="button" class="primary" :disabled="points.length<3" @click="finishDraw">Сохранить контур ({{points.length}} точек)</button><button type="button" class="secondary" @click="cancelDraw">Отмена</button></div>
    <small class="zone-map-status">{{status}} · © OpenStreetMap</small>
  </div>
</template>
<style scoped>
.delivery-zone-map-tool{border:1px solid #e8e2da;border-radius:10px;padding:10px;background:#fff}.zone-map-controls{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 9px}.zone-map-controls select{min-width:170px;border:1px solid #e8e2da;border-radius:8px;padding:9px;font-size:11px}.zone-map-controls button{padding:8px 10px}.zone-map-controls button:disabled{opacity:.45;cursor:not-allowed}.delivery-zone-map{height:340px;width:100%;border-radius:8px;overflow:hidden}.zone-map-status{display:block;margin-top:8px;color:#9a9086;font-size:10px}.zone-name-field{display:block;margin:8px 0;font-size:11px;color:#807368}.zone-name-field input{display:block;width:100%;margin-top:4px;padding:8px;border:1px solid #e8e2da;border-radius:8px;font:inherit}
</style>
