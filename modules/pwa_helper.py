"""
PWA Helper Module
Provides Progressive Web App functionality for mobile support
"""
import streamlit as st
import os


class PWAHelper:
    """Helper class for PWA functionality."""
    
    @staticmethod
    def inject_pwa_tags():
        """Inject PWA meta tags and service worker registration into Streamlit."""
        
        pwa_html = """
        <!-- PWA Meta Tags -->
        <meta name="theme-color" content="#1a1a2e">
        <meta name="mobile-web-app-capable" content="yes">
        <meta name="apple-mobile-web-app-capable" content="yes">
        <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
        <meta name="apple-mobile-web-app-title" content="DDE V2">
        <meta name="application-name" content="Data Decision Engine V2">
        <meta name="msapplication-TileColor" content="#1a1a2e">
        <meta name="msapplication-config" content="none">
        
        <!-- PWA Manifest -->
        <link rel="manifest" href="assets/manifest.json">
        
        <!-- Apple Touch Icons -->
        <link rel="apple-touch-icon" href="assets/icons/icon-192x192.png">
        <link rel="apple-touch-icon" sizes="152x152" href="assets/icons/icon-152x152.png">
        <link rel="apple-touch-icon" sizes="180x180" href="assets/icons/icon-192x192.png">
        <link rel="apple-touch-icon" sizes="167x167" href="assets/icons/icon-152x152.png">
        
        <!-- Favicon -->
        <link rel="icon" type="image/png" sizes="32x32" href="assets/icons/icon-72x72.png">
        <link rel="icon" type="image/png" sizes="16x16" href="assets/icons/icon-72x72.png">
        
        <!-- Service Worker Registration -->
        <script>
        if ('serviceWorker' in navigator) {
            window.addEventListener('load', function() {
                navigator.serviceWorker.register('assets/service-worker.js')
                    .then(function(registration) {
                        console.log('ServiceWorker registered:', registration.scope);
                        
                        // Check for updates
                        registration.addEventListener('updatefound', function() {
                            const newWorker = registration.installing;
                            newWorker.addEventListener('statechange', function() {
                                if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
                                    // New version available
                                    if (confirm('New version available! Reload to update?')) {
                                        newWorker.postMessage({ type: 'SKIP_WAITING' });
                                        window.location.reload();
                                    }
                                }
                            });
                        });
                    })
                    .catch(function(err) {
                        console.log('ServiceWorker registration failed:', err);
                    });
            });
        }
        </script>
        
        <!-- Mobile Viewport Optimization -->
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0, user-scalable=yes">
        
        <!-- iOS Splash Screen -->
        <link rel="apple-touch-startup-image" href="assets/icons/icon-512x512.png">
        
        <!-- Disable unwanted behaviors -->
        <meta name="format-detection" content="telephone=no">
        
        <!-- Mobile-specific CSS -->
        <style>
        /* Mobile optimizations */
        @media (max-width: 768px) {
            .main .block-container {
                padding: 1rem 0.5rem;
                max-width: 100%;
            }
            
            /* Touch-friendly buttons */
            .stButton > button {
                min-height: 44px;
                font-size: 16px;
            }
            
            /* Larger touch targets */
            .stSelectbox > div > div,
            .stMultiselect > div > div {
                min-height: 44px;
            }
            
            /* Responsive tables */
            .dataframe {
                font-size: 12px;
            }
            
            /* Hide scrollbars but keep functionality */
            ::-webkit-scrollbar {
                width: 6px;
                height: 6px;
            }
            
            /* Pull-to-refresh indicator */
            .pull-indicator {
                text-align: center;
                padding: 10px;
                color: #666;
                display: none;
            }
        }
        
        /* Pull-to-refresh styles */
        .ptr--ptr {
            background: #1a1a2e !important;
        }
        
        .ptr--text {
            color: #fff !important;
        }
        
        /* iOS safe area support */
        @supports (padding-top: env(safe-area-inset-top)) {
            .main {
                padding-top: env(safe-area-inset-top);
                padding-left: env(safe-area-inset-left);
                padding-right: env(safe-area-inset-right);
                padding-bottom: env(safe-area-inset-bottom);
            }
        }
        </style>
        """
        
        st.markdown(pwa_html, unsafe_allow_html=True)
    
    @staticmethod
    def show_install_prompt():
        """Show PWA install prompt for mobile users."""
        install_prompt = """
        <script>
        let deferredPrompt;
        
        window.addEventListener('beforeinstallprompt', (e) => {
            // Prevent the mini-infobar from appearing on mobile
            e.preventDefault();
            // Stash the event so it can be triggered later
            deferredPrompt = e;
            // Show custom install button
            document.getElementById('installButton').style.display = 'block';
        });
        
        function installPWA() {
            if (!deferredPrompt) return;
            
            // Show the install prompt
            deferredPrompt.prompt();
            
            // Wait for the user to respond to the prompt
            deferredPrompt.userChoice.then((choiceResult) => {
                if (choiceResult.outcome === 'accepted') {
                    console.log('User accepted the install prompt');
                    document.getElementById('installStatus').textContent = 'Installing...';
                } else {
                    console.log('User dismissed the install prompt');
                }
                deferredPrompt = null;
            });
        }
        
        // Check if app is already installed
        if (window.matchMedia('(display-mode: standalone)').matches || 
            window.navigator.standalone === true) {
            console.log('Running as installed PWA');
            document.body.classList.add('pwa-installed');
        }
        </script>
        
        <div id="installContainer" style="display: none; padding: 16px; background: linear-gradient(135deg, #2E86AB 0%, #A23B72 100%); border-radius: 12px; margin: 16px 0;">
            <h4 style="color: white; margin: 0 0 8px 0;">📲 Install App</h4>
            <p style="color: rgba(255,255,255,0.9); margin: 0 0 12px 0; font-size: 14px;">
                Install Data Decision Engine on your device for quick access and offline capabilities.
            </p>
            <button id="installButton" onclick="installPWA()" style="background: white; color: #2E86AB; border: none; padding: 10px 20px; border-radius: 6px; font-weight: 600; cursor: pointer; display: none;">
                Install Now
            </button>
            <span id="installStatus" style="color: white; font-size: 14px; margin-left: 10px;"></span>
        </div>
        
        <script>
        // Show install container on mobile
        if (/iPhone|iPad|iPod|Android/i.test(navigator.userAgent)) {
            document.getElementById('installContainer').style.display = 'block';
        }
        </script>
        """
        
        st.markdown(install_prompt, unsafe_allow_html=True)
    
    @staticmethod
    def detect_device_type() -> str:
        """Detect if user is on mobile, tablet, or desktop."""
        import streamlit as st
        
        # Get user agent from browser
        user_agent = st.context.headers.get('user-agent', '').lower() if hasattr(st.context, 'headers') else ''
        
        if 'iphone' in user_agent or 'ipod' in user_agent:
            return 'ios_mobile'
        elif 'ipad' in user_agent:
            return 'ios_tablet'
        elif 'android' in user_agent:
            if 'mobile' in user_agent:
                return 'android_mobile'
            else:
                return 'android_tablet'
        else:
            return 'desktop'
    
    @staticmethod
    def optimize_for_mobile():
        """Apply mobile-specific optimizations."""
        device = PWAHelper.detect_device_type()
        
        mobile_css = """
        <style>
        """
        
        if 'mobile' in device or 'tablet' in device:
            mobile_css += """
            /* Mobile/Tablet specific styles */
            .main .block-container {
                padding: 0.5rem !important;
            }
            
            h1 {
                font-size: 1.5rem !important;
            }
            
            h2 {
                font-size: 1.2rem !important;
            }
            
            h3 {
                font-size: 1rem !important;
            }
            
            .stPlotlyChart {
                overflow-x: auto;
            }
            
            /* Better touch targets */
            button, select, input {
                min-height: 44px !important;
            }
            
            /* Hide complex widgets on small screens */
            @media (max-width: 480px) {
                .desktop-only {
                    display: none !important;
                }
            }
            """
        
        mobile_css += """
        </style>
        """
        
        st.markdown(mobile_css, unsafe_allow_html=True)
        
        return device
    
    @staticmethod
    def request_notification_permission():
        """Request permission for push notifications."""
        notification_script = """
        <script>
        function requestNotificationPermission() {
            if (!('Notification' in window)) {
                console.log('This browser does not support notifications');
                return;
            }
            
            Notification.requestPermission().then((permission) => {
                if (permission === 'granted') {
                    console.log('Notification permission granted');
                    // Subscribe to push service
                    subscribeToPush();
                }
            });
        }
        
        function subscribeToPush() {
            navigator.serviceWorker.ready.then((registration) => {
                // This would typically use PushManager.subscribe
                // Requires VAPID keys from server
                console.log('Service Worker ready for push notifications');
            });
        }
        
        // Request permission on user interaction
        document.addEventListener('click', function initNotifications() {
            requestNotificationPermission();
            document.removeEventListener('click', initNotifications);
        }, { once: true });
        </script>
        """
        
        st.markdown(notification_script, unsafe_allow_html=True)
    
    @staticmethod
    def add_to_home_screen_guide():
        """Show guide for adding to home screen."""
        device = PWAHelper.detect_device_type()
        
        if 'ios' in device:
            guide = """
            📱 **Add to Home Screen**
            
            1. Tap the **Share** button (📤) in Safari
            2. Scroll down and tap **"Add to Home Screen"**
            3. Tap **Add** in the top right
            
            The app will appear on your home screen like a native app!
            """
        elif 'android' in device:
            guide = """
            📱 **Add to Home Screen**
            
            1. Tap the **menu** (⋮) in Chrome
            2. Tap **"Add to Home screen"**
            3. Tap **Add**
            
            Or tap the **Install** button when prompted!
            """
        else:
            guide = """
            📱 **Install as App**
            
            Look for the **Install** button in your browser's address bar,
            or use the menu to install this site as an app.
            """
        
        st.info(guide)
    
    @staticmethod
    def check_online_status() -> bool:
        """Check if app is online."""
        check_script = """
        <script>
        function updateOnlineStatus() {
            const status = navigator.onLine ? 'online' : 'offline';
            window.parent.postMessage({ type: 'ONLINE_STATUS', status: status }, '*');
        }
        
        window.addEventListener('online', updateOnlineStatus);
        window.addEventListener('offline', updateOnlineStatus);
        updateOnlineStatus();
        </script>
        """
        
        st.markdown(check_script, unsafe_allow_html=True)
        
        # Default to True if can't determine
        return True
    
    @staticmethod
    def sync_data_in_background(data_key: str, data: dict):
        """Queue data for background sync when online."""
        sync_script = f"""
        <script>
        if ('serviceWorker' in navigator && 'SyncManager' in window) {{
            navigator.serviceWorker.ready.then((registration) => {{
                // Store data in IndexedDB
                const request = indexedDB.open('DDE-Sync-Queue', 1);
                request.onsuccess = () => {{
                    const db = request.result;
                    const transaction = db.transaction(['syncQueue'], 'readwrite');
                    const store = transaction.objectStore('syncQueue');
                    store.put({{
                        key: '{data_key}',
                        data: {str(data).replace("'", '"')},
                        timestamp: Date.now(),
                        synced: false
                    }});
                }};
                
                // Register for background sync
                registration.sync.register('background-sync');
            }});
        }}
        </script>
        """
        
        st.markdown(sync_script, unsafe_allow_html=True)


# Global instance
pwa_helper = PWAHelper()
