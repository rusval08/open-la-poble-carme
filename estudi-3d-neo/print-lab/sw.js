const CACHE='print-lab-shell-v9.78',ROOT=new URL('./',self.registration.scope).href;
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll([ROOT,ROOT+'manifest.webmanifest',ROOT+'brand-192.png',ROOT+'brand-512.png'])).then(()=>self.skipWaiting()));});
self.addEventListener('activate',e=>{e.waitUntil((async()=>{for(const key of await caches.keys())if(key.startsWith('print-lab-shell-')&&key!==CACHE)await caches.delete(key);await self.clients.claim();})());});
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==self.location.origin||!u.href.startsWith(ROOT))return;
 if(e.request.mode==='navigate'&&(u.pathname===new URL(ROOT).pathname||u.pathname===new URL('index.html',ROOT).pathname)){
 e.respondWith((async()=>{try{const r=await fetch(e.request,{cache:'no-store'});if(r.ok){const c=await caches.open(CACHE);await c.put(ROOT,r.clone());}return r;}catch{const c=await caches.open(CACHE);return (await c.match(ROOT))||new Response('Connecta’t a Internet per obrir 20Ei21.',{status:503,headers:{'Content-Type':'text/plain;charset=utf-8'}});}})());}
 else if(['manifest.webmanifest','brand-192.png','brand-512.png','app-icon.svg'].includes(u.pathname.split('/').pop()))e.respondWith((async()=>{const c=await caches.open(CACHE);try{const r=await fetch(e.request);if(r.ok)await c.put(e.request,r.clone());return r;}catch{return (await c.match(e.request))||Response.error();}})());
});