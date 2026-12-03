[app]
title = TikTok Bot
package.name = tiktokbot2 
package.domain = com.nova
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,html,txt,json
version = 1.0.0

[app]
# ... other settings ...
requirements = python3==3.11.16,hostpython3==3.11.16,kivy==2.3.1,cython==3.0.12,pyjnius,requests,python-dotenv,schedule,colorama

# ✅ FIX: Add garden packages here, NOT in requirements
garden_requirements = webview

# ... rest of your settings ...
orientation = portrait
android.permissions = INTERNET, ACCESS_NETWORK_STATE

android.api = 33
android.minapi = 21
android.ndk_api = 21
android.ndk = 25b

android.archs = armeabi-v7a 
android.build_tools_version = 33.0.2
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1