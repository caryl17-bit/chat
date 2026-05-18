const CACHE_NAME = 'pwa-chatter-dark-v2';
const ASSETS_TO_CACHE = [
  '/board',
  '/login',
  '/register',
  '/settings',
  '/static/manifest.json'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => {
      return cache.addAll(ASSETS_TO_CACHE);
    })
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys => {
      return Promise.all(
        keys.map(key => {
          if (key !== CACHE_NAME) {
            return caches.delete(key);
          }
        })
      );
    })
  );
});

// 攔截請求規則
self.addEventListener('fetch', event => {
  // 關鍵點：非同步 API 心情路由，一律走即時網路連線，不快取
  if (event.request.url.includes('/api/')) {
    event.respondWith(fetch(event.request));
  } else {
    // 靜態網頁資源，若斷網則回傳快取
    event.respondWith(
      fetch(event.request).catch(() => {
        return caches.match(event.request);
      })
    );
  }
});