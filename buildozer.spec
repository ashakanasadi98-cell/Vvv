[app]
title = SheepGoatVet
package.name = sheepgoatvet
package.domain = com.vetassist
source.dir = .
source.include_exts = py,json,png,jpg,ttf
version = 1.0
requirements = python3,kivy==2.3.0,openssl,requests,certifi,urllib3,chardet,idna,arabic-reshaper,python-bidi
orientation = portrait
fullscreen = 0

android.permissions = INTERNET,ACCESS_NETWORK_STATE
android.api = 33
android.minapi = 24
android.ndk = 25b
android.build_tools_version = 35.0.0
android.skip_update = True
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True
