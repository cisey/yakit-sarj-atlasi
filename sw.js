// Yakıt ve Şarj Atlası — çevrimdışı önbellek
const CACHE_PREFIX='yakit-sarj-atlasi-';
const V=CACHE_PREFIX+'v11';
const SCOPE=new URL(self.registration.scope);
const KABUK=['./','index.html','hakkinda.html','istasyonlar_yakit.json','manifest.webmanifest','icon-192.png','icon-512.png'];
const DIS=['https://unpkg.com/leaflet@1.9.4/dist/leaflet.js','https://unpkg.com/leaflet@1.9.4/dist/leaflet.css','https://unpkg.com/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js','https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.css','https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.Default.css'];
self.addEventListener('install',e=>{
  e.waitUntil(caches.open(V).then(c=>Promise.all([c.addAll(KABUK),...DIS.map(u=>c.add(u).catch(()=>{}))])).then(()=>self.skipWaiting()));
});
self.addEventListener('activate',e=>{
  e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith(CACHE_PREFIX)&&x!==V).map(x=>caches.delete(x)))).then(()=>self.clients.claim()));
});
// Yerel kaynaklar: ağ öncelikli; sabit CDN kaynakları: cache öncelikli.
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  const u=new URL(r.url);
  const bizim=u.origin===SCOPE.origin&&u.pathname.startsWith(SCOPE.pathname);
  const leaflet=DIS.includes(u.href);
  if(!bizim&&!leaflet)return;
  e.respondWith((async()=>{
    const c=await caches.open(V);
    const eski=await c.match(r);
    if(leaflet&&eski)return eski;
    try{
      const y=await (bizim?fetch(r,{cache:'no-cache'}):fetch(r));
      if(y.ok){await c.put(r,y.clone()).catch(()=>{});return y;}
      return eski||y;
    }catch(err){
      return eski||new Response('Çevrimdışı',{status:503});
    }
  })());
});
