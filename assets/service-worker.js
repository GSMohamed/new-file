"""
PWA Service Worker for Offline Support
Provides caching, background sync, and push notification capabilities
"""

const CACHE_NAME = 'dde-v2-cache-v1';
const STATIC_ASSETS = [
    '/',
    '/app.py',
    '/assets/style.css',
    '/assets/manifest.json',
    '/assets/icons/icon-192x192.png',
    '/assets/icons/icon-512x512.png'
];

const API_CACHE_NAME = 'dde-api-cache-v1';
const DATA_CACHE_NAME = 'dde-data-cache-v1';

// Install event - cache static assets
self.addEventListener('install', (event) => {
    console.log('[Service Worker] Installing...');
    
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then((cache) => {
                console.log('[Service Worker] Caching static assets');
                return cache.addAll(STATIC_ASSETS);
            })
            .then(() => {
                console.log('[Service Worker] Skip waiting');
                return self.skipWaiting();
            })
            .catch((err) => {
                console.error('[Service Worker] Cache failed:', err);
            })
    );
});

// Activate event - clean up old caches
self.addEventListener('activate', (event) => {
    console.log('[Service Worker] Activating...');
    
    event.waitUntil(
        caches.keys()
            .then((cacheNames) => {
                return Promise.all(
                    cacheNames.map((cacheName) => {
                        if (cacheName !== CACHE_NAME && 
                            cacheName !== API_CACHE_NAME &&
                            cacheName !== DATA_CACHE_NAME) {
                            console.log('[Service Worker] Deleting old cache:', cacheName);
                            return caches.delete(cacheName);
                        }
                    })
                );
            })
            .then(() => {
                console.log('[Service Worker] Claiming clients');
                return self.clients.claim();
            })
    );
});

// Fetch event - serve from cache or network
self.addEventListener('fetch', (event) => {
    const { request } = event;
    const url = new URL(request.url);
    
    // Skip non-GET requests
    if (request.method !== 'GET') {
        return;
    }
    
    // Handle API requests
    if (url.pathname.startsWith('/api/')) {
        event.respondWith(handleAPIRequest(request));
        return;
    }
    
    // Handle static assets
    if (isStaticAsset(url.pathname)) {
        event.respondWith(handleStaticRequest(request));
        return;
    }
    
    // Default: network first, then cache
    event.respondWith(
        fetch(request)
            .then((response) => {
                // Cache successful responses
                if (response.status === 200) {
                    const responseClone = response.clone();
                    caches.open(DATA_CACHE_NAME)
                        .then((cache) => cache.put(request, responseClone));
                }
                return response;
            })
            .catch(() => {
                // Return from cache if network fails
                return caches.match(request)
                    .then((cached) => {
                        if (cached) {
                            return cached;
                        }
                        // Return offline page
                        return caches.match('/offline.html');
                    });
            })
    );
});

// Handle static asset requests
async function handleStaticRequest(request) {
    const cached = await caches.match(request);
    
    if (cached) {
        // Return cached version and update in background
        fetch(request)
            .then((response) => {
                if (response.status === 200) {
                    caches.open(CACHE_NAME)
                        .then((cache) => cache.put(request, response));
                }
            })
            .catch(() => {});
        
        return cached;
    }
    
    // Not in cache, fetch from network
    try {
        const response = await fetch(request);
        if (response.status === 200) {
            const cache = await caches.open(CACHE_NAME);
            cache.put(request, response.clone());
        }
        return response;
    } catch (err) {
        console.error('[Service Worker] Fetch failed:', err);
        return new Response('Offline', { status: 503 });
    }
}

// Handle API requests with stale-while-revalidate strategy
async function handleAPIRequest(request) {
    const cache = await caches.open(API_CACHE_NAME);
    const cached = await cache.match(request);
    
    const networkFetch = fetch(request)
        .then((response) => {
            if (response.status === 200) {
                cache.put(request, response.clone());
            }
            return response;
        })
        .catch((err) => {
            console.error('[Service Worker] API fetch failed:', err);
            return null;
        });
    
    // Return cached version immediately if available
    if (cached) {
        networkFetch; // Trigger background update
        return cached;
    }
    
    // No cache, wait for network
    const response = await networkFetch;
    if (response) {
        return response;
    }
    
    return new Response(
        JSON.stringify({ error: 'Offline', message: 'API unavailable' }),
        { status: 503, headers: { 'Content-Type': 'application/json' } }
    );
}

// Check if path is a static asset
function isStaticAsset(pathname) {
    const staticExtensions = ['.css', '.js', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.ico', '.woff', '.woff2'];
    return staticExtensions.some((ext) => pathname.endsWith(ext));
}

// Background sync for offline form submissions
self.addEventListener('sync', (event) => {
    if (event.tag === 'background-sync') {
        console.log('[Service Worker] Background sync triggered');
        event.waitUntil(doBackgroundSync());
    }
});

async function doBackgroundSync() {
    // Process queued operations
    // This would typically read from IndexedDB and process pending operations
    console.log('[Service Worker] Processing background sync');
}

// Push notification support
self.addEventListener('push', (event) => {
    console.log('[Service Worker] Push received');
    
    const data = event.data ? event.data.json() : {};
    const title = data.title || 'Data Decision Engine';
    const options = {
        body: data.body || 'New insight available',
        icon: '/assets/icons/icon-192x192.png',
        badge: '/assets/icons/icon-72x72.png',
        tag: data.tag || 'general',
        requireInteraction: data.requireInteraction || false,
        actions: data.actions || [
            { action: 'open', title: 'Open' },
            { action: 'dismiss', title: 'Dismiss' }
        ],
        data: data.data || {}
    };
    
    event.waitUntil(
        self.registration.showNotification(title, options)
    );
});

// Notification click handling
self.addEventListener('notificationclick', (event) => {
    console.log('[Service Worker] Notification click');
    
    event.notification.close();
    
    const action = event.action;
    const data = event.notification.data;
    
    if (action === 'dismiss') {
        return;
    }
    
    // Open or focus the app
    event.waitUntil(
        clients.matchAll({ type: 'window' })
            .then((clientList) => {
                const url = data.url || '/';
                
                // Focus existing window if available
                for (const client of clientList) {
                    if (client.url === url && 'focus' in client) {
                        return client.focus();
                    }
                }
                
                // Open new window
                if (clients.openWindow) {
                    return clients.openWindow(url);
                }
            })
    );
});

// Message handling from main thread
self.addEventListener('message', (event) => {
    console.log('[Service Worker] Message received:', event.data);
    
    const { type, payload } = event.data;
    
    switch (type) {
        case 'SKIP_WAITING':
            self.skipWaiting();
            break;
            
        case 'CACHE_DATA':
            cacheData(payload.key, payload.data);
            break;
            
        case 'GET_CACHED_DATA':
            getCachedData(payload.key).then((data) => {
                event.source.postMessage({
                    type: 'CACHED_DATA',
                    payload: { key: payload.key, data }
                });
            });
            break;
            
        case 'CLEAR_CACHE':
            clearAllCaches();
            break;
    }
});

// Cache data to IndexedDB
async function cacheData(key, data) {
    // Use IndexedDB for structured data
    return new Promise((resolve, reject) => {
        const request = indexedDB.open('DDE-Data-Cache', 1);
        
        request.onerror = () => reject(request.error);
        request.onsuccess = () => {
            const db = request.result;
            const transaction = db.transaction(['data'], 'readwrite');
            const store = transaction.objectStore('data');
            
            const item = {
                key,
                data,
                timestamp: Date.now()
            };
            
            const putRequest = store.put(item);
            putRequest.onsuccess = () => resolve();
            putRequest.onerror = () => reject(putRequest.error);
        };
        
        request.onupgradeneeded = () => {
            const db = request.result;
            if (!db.objectStoreNames.contains('data')) {
                db.createObjectStore('data', { keyPath: 'key' });
            }
        };
    });
}

// Get cached data from IndexedDB
async function getCachedData(key) {
    return new Promise((resolve, reject) => {
        const request = indexedDB.open('DDE-Data-Cache', 1);
        
        request.onerror = () => reject(request.error);
        request.onsuccess = () => {
            const db = request.result;
            const transaction = db.transaction(['data'], 'readonly');
            const store = transaction.objectStore('data');
            
            const getRequest = store.get(key);
            getRequest.onsuccess = () => {
                resolve(getRequest.result ? getRequest.result.data : null);
            };
            getRequest.onerror = () => reject(getRequest.error);
        };
    });
}

// Clear all caches
async function clearAllCaches() {
    const cacheNames = [CACHE_NAME, API_CACHE_NAME, DATA_CACHE_NAME];
    
    for (const name of cacheNames) {
        await caches.delete(name);
    }
    
    console.log('[Service Worker] All caches cleared');
}

// Periodic background sync (if supported)
self.addEventListener('periodicsync', (event) => {
    if (event.tag === 'update-data') {
        event.waitUntil(updateDataInBackground());
    }
});

async function updateDataInBackground() {
    console.log('[Service Worker] Periodic sync - updating data');
    
    // Fetch latest data in background
    // This could update cached dashboards, reports, etc.
    
    // Notify clients of update
    const clients = await self.clients.matchAll();
    for (const client of clients) {
        client.postMessage({
            type: 'DATA_UPDATED',
            payload: { timestamp: Date.now() }
        });
    }
}

console.log('[Service Worker] Service worker loaded');
