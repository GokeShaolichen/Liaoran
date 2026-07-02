[app]

# (str) Title of your application
title = 了然

# (str) Package name
package.name = liaoran

# (str) Package domain (needed for android/ios packaging)
package.domain = org.liaoran

# (str) Source code where the main.py live
source.dir = ../../

# (list) Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,kv,atlas,md,txt

# (list) List of inclusions using pattern matching
source.include_patterns = docs/*,config.py

# (list) Source files to ignore (let empty to ignore nothing)
source.ignore_patterns = test.py,__pycache__,*.pyc,venv,.git

# (list) Application requirements
# comma separated e.g. requirements = sqlite3,kivy
requirements = python3,kivy,pyecharts,pandas,openpyxl,sqlite3

# (str) Custom source folders for requirements
# Sets custom source for any requirements with recipes
# requirements.source.kivy = ../../kivy

# (list) Garden packages to install, comma separated
# garden_packages =

# (str) Presplash of the application
# presplash.filename = %(source.dir)s/data/presplash.png

# (str) Icon of the application
# icon.filename = %(source.dir)s/data/icon.png

# (list) Supported orientations
# Valid options are: landscape, portrait, portrait-reverse or landscape-reverse
orientation = landscape

# (list) List of service to declare
#services = NAME:ENTRYPOINT_TO_PYTHON, NAME2:ENTRYPOINT_TO_PYTHON2

# (bool) Indicate whether the application should be fullscreen or not
fullscreen = 0

# (list) Permissions
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE

# (list) features (adds uses-feature -tags to manifest)
#android.features = android.hardware.usb.host

# (int) Target Android API, should be as high as possible.
#android.api = 33

# (int) Minimum API your APK will support.
#android.minapi = 21

# (int) Android SDK version to use
#android.sdk = 20

# (str) Android NDK version to use
#android.ndk = 23b

# (int) Android NDK API to use. This is the minimum API your app will support, it should usually match android.minapi.
#android.ndk_api = 21

# (bool) Use --private data storage (True) or --dir public storage (False)
#android.private_storage = True

# (str) Android NDK directory (if empty, it will be automatically downloaded.)
#android.ndk_path =

# (str) Android SDK directory (if empty, it will be automatically downloaded.)
#android.sdk_path =

# (str) ANT executable (if empty, it will be automatically downloaded.)
#android.ant_path =

# (bool) If True, then skip trying to update the Android SDK
# This can be useful to avoid excess Internet downloads or save time
# when an update is due and you just want to test/build your package
# android.skip_update = False

# (bool) If True, then automatically accept SDK license
# agreements. This is intended for automation only.
#android.accept_sdk_license = False

# (str) Android entry point, default is ok for Kivy-based app.
#android.entrypoint = org.renpy.android.PythonActivity

# (str) Android app theme, default is ok for Kivy-based app.
# android.theme = @android:style/Theme.NoTitleBar

# (list) Pattern to whitelist for the whole project
#android.whitelist =

# (str) Path to a custom whitelist file
#android.whitelist_src =

# (str) Path to a custom blacklist file
#android.blacklist_src =

# (list) List of Java .jar files to add to the libs so that pyjnius can access
# their classes. Don't add jars that you do not need, since extra jars can slow
# down the build process and allow more code paths to be exposed.
#android.add_jars = foo.jar,bar.jar

# (list) List of Java classes to add as activities to the manifest.
#android.add_activities = com.example.ExampleActivity

# (str) OUYA Console category. Want to set GAME or APP?
# If you want GAME, delete APP and vice-versa
#ouya.category = APP

# (str) OUYA Console icon that must be 732x412 png
#ouya.icon.filename = %(source.dir)s/data/ouya_icon.png

# (str) XML file to include as an intent filters in the main activity
#android.manifest.intent_filters =

# (str) launchMode to set for the main activity
#android.manifest.launch_mode = standard

# (list) Android additional libraries to copy into libs/armeabi
#android.add_libs_armeabi = libs/android/*.so
#android.add_libs_armeabi_v7a = libs/android-v7/*.so
#android.add_libs_arm64_v8a = libs/android-v8/*.so
#android.add_libs_x86 = libs/android-x86/*.so
#android.add_libs_x86_64 = libs/android-x86_64/*.so

# (bool) Indicate whether the screen should stay on
# Don't forget to add the WAKE_LOCK permission if you set this to True
#android.wakelock = False

# (list) Android meta-data to add to the application tag
#android.meta_data =

# (list) Android shared libraries which will be added to the AndroidManifest.xml
#android.shared_libs =

# (str) Android logcat filters to use
#android.logcat_filters = *:S python:D

# (bool) Copy library instead of making a libpython.so symlink
#android.copy_libs = 1

# (str) The Android arch to build for, choices: armeabi-v7a, arm64-v8a, x86, x86_64
android.arch = arm64-v8a

#
# Python for android (p4a) specific
#

# (str) python-for-android fork to use, defaults to upstream (kivy)
#p4a.fork = kivy

# (str) python-for-android branch to use, defaults to master
#p4a.branch = master

# (str) python-for-android git clone directory (if empty, it will be automatically cloned from github)
#p4a.source_dir =

# (str) The directory in which python-for-android should look for your own build recipes (if any)
#p4a.local_recipes =

# (str) Filename to the hook for p4a
#p4a.hook =

# (str) Bootstrap to use for android builds
# p4a.bootstrap = sdl2

# (int) port number to specify an explicit display port for the server backend in case of a kivy or pygame bootstrap
#p4a.port = 0

# (str) The URL of a remote server in case a remote backend is used.
#p4a.remote_server =

# (bool) If True, asks for storage access permission on startup
# android.permissions = WRITE_EXTERNAL_STORAGE

# (bool) If True, then try to use a blacklist for excluding some modules from the compilation
#p4a.use_blacklist = False

# (list) The list of modules to exclude if blacklist is used
#p4a.blacklist_modules =

# (bool) If True, print the debug output
#p4a.debug = False

# (list) The list of additional dists to add
#p4a.additional_dist =

# (list) The list of additional sources to add
#p4a.additional_srcs =

# (str) Bootstrap class name that derive from the base bootstrap,
# allowing you to customize the default one.
#p4a.bootstrap_class =

# (str) Extra command line arguments for the bootstrap
#p4a.bootstrap_args =

# (list) List of additional commands to add
#p4a.add_command =

#
# Buildozer specific
#

# (str) The directory in which buildozer will put all the builds, downloads, etc.
# (default to ./buildozer)
build_dir = ./buildozer

# (int) Log level (0 = error only, 1 = info, 2 = debug)
log_level = 2

# (bool) If True, buildozer will print the build output
#warn_on_root = 1

# (int) The number of days a cached version can be reused before checking for updates
#cache_validity = 7

# (list) List of commands to run before the build starts
#pre_build_commands =

# (list) List of commands to run after the build completes
#post_build_commands =
