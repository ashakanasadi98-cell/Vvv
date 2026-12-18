[app]
title = SheepGoatVet
package.name = sheepgoatvet
package.domain = com.vetassist
source.dir = .
source.include_exts = py,png,jpg,kv,json,ttf
version = 1.0
requirements = python3,kivy==2.3.0,openssl,requests,certifi,urllib3,chardet,idna,plyer,arabic-reshaper,python-bidi,pypdf==4.3.1
orientation = portrait
fullscreen = 0

android.permissions = INTERNET,ACCESS_NETWORK_STATE,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,MANAGE_EXTERNAL_STORAGE
android.api = 33
android.minapi = 24
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True
