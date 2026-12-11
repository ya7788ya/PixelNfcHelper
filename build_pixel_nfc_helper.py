#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pixel 11 Pro (Android 17) 全能助手 — 完整 Android 專案產生器 (v2.0.0)
================================================================================
v2.0.0 全能免無障礙版（100% 相容台灣銀行 App）：
1. 頂端下拉一鍵 NFC 開關方塊（NfcQuickTileService）：
   - 按一下直接開/關 NFC，絕不跳轉系統 NFC 設定頁。
2. Google 錢包自動開關 NFC（WalletMonitorService）：
   - 徹底不使用無障礙服務，改用「使用量存取權（UsageStatsManager）」。
   - 熄屏自動停止輪詢零待機耗電，銀行 App 皆可順暢登入。
3. IG 連拍靜音截圖模式（BurstScreenshotService + BurstScreenshotTileService）：
   - 採用 Android 14–17 單一應用程式螢幕擷取（MediaProjection Single-App）。
   - 迷你可拖曳半透明浮動快門鈕：單手極速連拍、100% 絕對靜音、完全無左下角預覽浮窗、
     且浮動鈕與系統狀態列／小白條皆不會入鏡！關閉後 0 常駐、0 懸浮窗。
4. Niagara 氣泡啟動器（BubbleManager + BubbleHostActivity + BubbleLauncherTileService）：
   - 突破第三方啟動器限制，透過 Android 原生對話氣泡 API 以浮動氣泡開啟任意常用 App。
   - 支援「一鍵建立氣泡捷徑到 Niagara Launcher」與「頂端下拉氣泡啟動器方塊」。
5. 支援 Release 固定簽章與 R8 程式碼/資源瘦身（build.gradle.kts）：
   - 搭配 GitHub Secrets 自動簽署固定 Keystore，未來更新直接覆蓋安裝、不遺失 Shizuku 權限，
     並大幅縮小產出 APK 檔案體積。
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict

# ==============================================================================
# 專案目錄名稱與套件名稱設定
# ==============================================================================
PROJECT_DIR_NAME = "PixelNfcHelper"
PACKAGE_NAME = "com.pixel.nfchelper"


def get_project_files() -> Dict[str, str]:
    """
    回傳完整 Android 專案的所有檔案路徑與內容對照表（v2.0.0）。
    設計相容於 Pixel 11 Pro（Android 17）與 Android 12–17（minSdk 31）。
    """
    files: Dict[str, str] = {}

    def with_pkg(template: str) -> str:
        return template.replace("__PACKAGE_NAME__", PACKAGE_NAME)

    # --------------------------------------------------------------------------
    # 1. Gradle 建置與 Release 固定簽章／瘦身設定檔
    # --------------------------------------------------------------------------
    files["settings.gradle.kts"] = """\
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "PixelNfcHelper"
include(":app")
"""

    files["build.gradle.kts"] = """\
plugins {
    id("com.android.application") version "8.9.1" apply false
    id("org.jetbrains.kotlin.android") version "2.1.20" apply false
}
"""

    files["gradle.properties"] = """\
org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
kotlin.code.style=official
android.nonTransitiveRClass=true
"""

    files["gradle/wrapper/gradle-wrapper.properties"] = """\
distributionBase=GRADLE_USER_HOME
distributionPath=wrapper/dists
distributionUrl=https\\://services.gradle.org/distributions/gradle-8.11.1-bin.zip
networkTimeout=10000
validateDistributionUrl=true
zipStoreBase=GRADLE_USER_HOME
zipStorePath=wrapper/dists
"""

    files["app/build.gradle.kts"] = with_pkg("""\
plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "__PACKAGE_NAME__"
    compileSdk = 36

    defaultConfig {
        applicationId = "__PACKAGE_NAME__"
        minSdk = 31
        targetSdk = 36
        // 支援透過 Gradle 參數動態注入版本號（供 GitHub Releases 自動化使用）
        versionCode = (project.findProperty("versionCode") as String?)?.toIntOrNull() ?: 3
        versionName = (project.findProperty("versionName") as String?) ?: "2.0.0"
    }

    // Release 固定簽章設定：自動讀取環境變數中的 Keystore（供 GitHub Secrets 注入）
    signingConfigs {
        create("release") {
            val keystorePath = System.getenv("KEYSTORE_FILE")
            if (!keystorePath.isNullOrBlank() && file(keystorePath).exists()) {
                storeFile = file(keystorePath)
                storePassword = System.getenv("KEYSTORE_PASSWORD")
                keyAlias = System.getenv("KEY_ALIAS")
                keyPassword = System.getenv("KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            // 開啟 R8 程式碼最佳化與未用資源移除，顯著縮小 APK 體積
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
            // 若已提供固定 Keystore 則使用固定簽章；未設定時安全回退至 debug 簽章避免建置失敗
            val releaseSigning = signingConfigs.findByName("release")
            signingConfig = if (releaseSigning?.storeFile != null) {
                releaseSigning
            } else {
                signingConfigs.getByName("debug")
            }
        }
        debug {
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("androidx.activity:activity-ktx:1.10.1")
    implementation("com.google.android.material:material:1.12.0")
}
""")

    files["app/proguard-rules.pro"] = """\
# 保留透過反射呼叫的 NfcAdapter 隱藏系統方法（確保 R8 壓縮後不會誤刪）
-keepclassmembers class android.nfc.NfcAdapter {
    public boolean enable();
    public boolean disable();
    public boolean disable(boolean);
}
"""

    # --------------------------------------------------------------------------
    # 2. AndroidManifest.xml（完全不含無障礙服務，確保銀行 App 100% 相容）
    # --------------------------------------------------------------------------
    files["app/src/main/AndroidManifest.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">

    <!-- 功能 1 & 2：NFC 控制與使用量存取權（完全免無障礙服務） -->
    <uses-permission android:name="android.permission.NFC" />
    <uses-permission
        android:name="android.permission.WRITE_SECURE_SETTINGS"
        tools:ignore="ProtectedPermissions" />
    <uses-permission
        android:name="android.permission.PACKAGE_USAGE_STATS"
        tools:ignore="ProtectedPermissions" />

    <!-- 功能 2 & 3：前景服務權限（錢包監測 + 連拍靜音截圖） -->
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_SPECIAL_USE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MEDIA_PROJECTION" />
    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW" />

    <!-- 通用與功能 4（氣泡通知必備） -->
    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />

    <uses-feature
        android:name="android.hardware.nfc"
        android:required="false" />

    <!-- 合法宣告查詢可啟動的應用程式清單（供 Niagara 氣泡啟動器挑選 App，免用敏感權限） -->
    <queries>
        <intent>
            <action android:name="android.intent.action.MAIN" />
            <category android:name="android.intent.category.LAUNCHER" />
        </intent>
    </queries>

    <application
        android:name=".PixelNfcApp"
        android:allowBackup="true"
        android:icon="@mipmap/ic_launcher"
        android:label="@string/app_name"
        android:roundIcon="@mipmap/ic_launcher_round"
        android:supportsRtl="true"
        android:theme="@style/Theme.PixelNfcHelper">

        <!-- 主控制中心（同時支援長按任一快捷方塊開啟） -->
        <activity
            android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
            <intent-filter>
                <action android:name="android.service.quicksettings.action.QS_TILE_PREFERENCES" />
            </intent-filter>
        </activity>

        <!-- 功能 3：透明授權代理視窗（呼叫系統單一 App / 全螢幕擷取確認對話框） -->
        <activity
            android:name=".ScreenshotProjectionActivity"
            android:excludeFromRecents="true"
            android:exported="false"
            android:noHistory="true"
            android:theme="@style/Theme.PixelNfcHelper.Transparent" />

        <!-- 功能 4：氣泡捷徑透明啟動器（支援從 Niagara Launcher 桌面捷徑一鍵彈出氣泡） -->
        <activity
            android:name=".BubbleLaunchProxyActivity"
            android:excludeFromRecents="true"
            android:exported="true"
            android:noHistory="true"
            android:theme="@style/Theme.PixelNfcHelper.Transparent">
            <intent-filter>
                <action android:name="com.pixel.nfchelper.ACTION_LAUNCH_BUBBLE" />
                <category android:name="android.intent.category.DEFAULT" />
            </intent-filter>
        </activity>

        <!-- 功能 4：承載第三方 App 的系統對話氣泡容器視窗 -->
        <activity
            android:name=".BubbleHostActivity"
            android:allowEmbedded="true"
            android:documentLaunchMode="always"
            android:exported="false"
            android:resizeableActivity="true"
            android:theme="@style/Theme.PixelNfcHelper" />

        <!-- 功能 4：快捷方塊專用氣泡快速挑選面板（任何畫面下拉即開） -->
        <activity
            android:name=".BubblePickerActivity"
            android:excludeFromRecents="true"
            android:exported="false"
            android:theme="@style/Theme.PixelNfcHelper.TransparentDim" />

        <!-- 快捷方塊 1：一鍵開關 NFC -->
        <service
            android:name=".NfcQuickTileService"
            android:exported="true"
            android:icon="@drawable/ic_nfc_on"
            android:label="@string/tile_label"
            android:permission="android.permission.BIND_QUICK_SETTINGS_TILE">
            <intent-filter>
                <action android:name="android.service.quicksettings.action.QS_TILE" />
            </intent-filter>
            <meta-data
                android:name="android.service.quicksettings.TOGGLEABLE_TILE"
                android:value="true" />
            <meta-data
                android:name="android.service.quicksettings.ACTIVE_TILE"
                android:value="false" />
        </service>

        <!-- 快捷方塊 2：IG 連拍靜音截圖模式 -->
        <service
            android:name=".BurstScreenshotTileService"
            android:exported="true"
            android:icon="@drawable/ic_camera_burst"
            android:label="@string/tile_screenshot_label"
            android:permission="android.permission.BIND_QUICK_SETTINGS_TILE">
            <intent-filter>
                <action android:name="android.service.quicksettings.action.QS_TILE" />
            </intent-filter>
            <meta-data
                android:name="android.service.quicksettings.TOGGLEABLE_TILE"
                android:value="true" />
            <meta-data
                android:name="android.service.quicksettings.ACTIVE_TILE"
                android:value="false" />
        </service>

        <!-- 快捷方塊 3：Niagara 氣泡啟動器 -->
        <service
            android:name=".BubbleLauncherTileService"
            android:exported="true"
            android:icon="@drawable/ic_bubble_launcher"
            android:label="@string/tile_bubble_label"
            android:permission="android.permission.BIND_QUICK_SETTINGS_TILE">
            <intent-filter>
                <action android:name="android.service.quicksettings.action.QS_TILE" />
            </intent-filter>
            <meta-data
                android:name="android.service.quicksettings.ACTIVE_TILE"
                android:value="false" />
        </service>

        <!-- 背景服務 1：免無障礙的 Google 錢包監測服務 -->
        <service
            android:name=".WalletMonitorService"
            android:exported="false"
            android:foregroundServiceType="specialUse">
            <property
                android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="Monitors Google Wallet launch and exit via UsageStatsManager to automatically toggle NFC without AccessibilityService." />
        </service>

        <!-- 背景服務 2：IG 連拍靜音截圖服務（隨開隨停，平常 0 常駐） -->
        <service
            android:name=".BurstScreenshotService"
            android:exported="false"
            android:foregroundServiceType="mediaProjection" />

        <!-- 開機或更新後自動恢復錢包監測服務 -->
        <receiver
            android:name=".BootReceiver"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.intent.action.MY_PACKAGE_REPLACED" />
            </intent-filter>
        </receiver>

    </application>
</manifest>
"""

    # --------------------------------------------------------------------------
    # 3. Kotlin 原始碼
    # --------------------------------------------------------------------------
    pkg_path = "app/src/main/java/" + PACKAGE_NAME.replace(".", "/")

    # 3.1 PixelNfcApp.kt
    files[f"{pkg_path}/PixelNfcApp.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.app.Application
import com.google.android.material.color.DynamicColors

/**
 * 應用程式進入點：自動啟用 Pixel 原生 Material You 動態取色（支援淺色／深色主題）。
 */
class PixelNfcApp : Application() {
    override fun onCreate() {
        super.onCreate()
        DynamicColors.applyToActivitiesIfAvailable(this)
    }
}
""")

    # 3.2 AppPrefs.kt
    files[f"{pkg_path}/AppPrefs.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.content.Context
import android.content.SharedPreferences

/**
 * 集中管理偏好設定：涵蓋 Google 錢包自動化與 Niagara 氣泡常用 App 清單。
 */
object AppPrefs {
    private const val PREF_NAME = "pixel_nfc_helper_prefs"
    private const val KEY_AUTO_WALLET = "auto_wallet_enabled"
    private const val KEY_FORCE_OFF_ON_EXIT = "force_off_on_exit"
    private const val KEY_OFF_ON_SCREEN_OFF = "off_on_screen_off"
    private const val KEY_EXIT_DELAY_MS = "exit_delay_ms"
    private const val KEY_BUBBLE_FAVORITE_PKGS = "bubble_favorite_pkgs"

    private fun prefs(context: Context): SharedPreferences =
        context.getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE)

    fun isAutoWalletEnabled(context: Context): Boolean =
        prefs(context).getBoolean(KEY_AUTO_WALLET, true)

    fun setAutoWalletEnabled(context: Context, enabled: Boolean) {
        prefs(context).edit().putBoolean(KEY_AUTO_WALLET, enabled).apply()
    }

    fun isForceOffOnExit(context: Context): Boolean =
        prefs(context).getBoolean(KEY_FORCE_OFF_ON_EXIT, true)

    fun setForceOffOnExit(context: Context, forceOff: Boolean) {
        prefs(context).edit().putBoolean(KEY_FORCE_OFF_ON_EXIT, forceOff).apply()
    }

    fun isOffOnScreenOff(context: Context): Boolean =
        prefs(context).getBoolean(KEY_OFF_ON_SCREEN_OFF, true)

    fun setOffOnScreenOff(context: Context, enabled: Boolean) {
        prefs(context).edit().putBoolean(KEY_OFF_ON_SCREEN_OFF, enabled).apply()
    }

    fun getExitDelayMs(context: Context): Long =
        prefs(context).getLong(KEY_EXIT_DELAY_MS, 1200L)

    fun setExitDelayMs(context: Context, delayMs: Long) {
        prefs(context).edit().putLong(KEY_EXIT_DELAY_MS, delayMs).apply()
    }

    /** 取得使用者收藏的「氣泡常用 App」套件名稱清單 */
    fun getBubbleFavoritePackages(context: Context): List<String> {
        val raw = prefs(context).getString(KEY_BUBBLE_FAVORITE_PKGS, "") ?: ""
        if (raw.isBlank()) return emptyList()
        return raw.split(",").map { it.trim() }.filter { it.isNotEmpty() }.distinct()
    }

    fun addBubbleFavoritePackage(context: Context, packageName: String) {
        val current = getBubbleFavoritePackages(context).toMutableList()
        if (packageName !in current) {
            current.add(0, packageName)
            prefs(context).edit().putString(KEY_BUBBLE_FAVORITE_PKGS, current.joinToString(",")).apply()
        }
    }

    fun removeBubbleFavoritePackage(context: Context, packageName: String) {
        val current = getBubbleFavoritePackages(context).toMutableList()
        if (current.remove(packageName)) {
            prefs(context).edit().putString(KEY_BUBBLE_FAVORITE_PKGS, current.joinToString(",")).apply()
        }
    }
}
""")

    # 3.3 NfcController.kt
    files[f"{pkg_path}/NfcController.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.Manifest
import android.app.AppOpsManager
import android.content.ComponentName
import android.content.Context
import android.content.pm.PackageManager
import android.nfc.NfcAdapter
import android.os.Process
import android.service.quicksettings.TileService
import android.util.Log

/**
 * NFC 硬體控制與核心權限檢查模組。
 */
object NfcController {
    private const val TAG = "NfcController"

    fun getAdapter(context: Context): NfcAdapter? =
        NfcAdapter.getDefaultAdapter(context.applicationContext)

    fun isNfcSupported(context: Context): Boolean = getAdapter(context) != null

    fun isNfcEnabled(context: Context): Boolean = getAdapter(context)?.isEnabled == true

    /** 檢查是否已透過 Shizuku / ADB 取得 WRITE_SECURE_SETTINGS 權限 */
    fun hasSecureSettingsPermission(context: Context): Boolean {
        return context.checkSelfPermission(Manifest.permission.WRITE_SECURE_SETTINGS) ==
            PackageManager.PERMISSION_GRANTED
    }

    /** 檢查是否已取得「使用量存取權（PACKAGE_USAGE_STATS）」 */
    fun hasUsageStatsPermission(context: Context): Boolean {
        val appOps = context.getSystemService(Context.APP_OPS_SERVICE) as? AppOpsManager
            ?: return false
        val mode = appOps.unsafeCheckOpNoThrow(
            AppOpsManager.OPSTR_GET_USAGE_STATS,
            Process.myUid(),
            context.packageName
        )
        return mode == AppOpsManager.MODE_ALLOWED
    }

    /** 直接開關 NFC 硬體，絕不開啟系統設定頁面 */
    fun setNfcEnabled(context: Context, enable: Boolean): Boolean {
        val adapter = getAdapter(context) ?: return false
        if (!hasSecureSettingsPermission(context)) return false

        if (adapter.isEnabled == enable) {
            requestTileRefresh(context)
            return true
        }

        return try {
            val result = if (enable) {
                val enableMethod = NfcAdapter::class.java.getMethod("enable")
                enableMethod.invoke(adapter) as? Boolean ?: false
            } else {
                invokeDisable(adapter)
            }
            requestTileRefresh(context)
            result
        } catch (e: Exception) {
            Log.e(TAG, "切換 NFC 失敗", e)
            false
        }
    }

    private fun invokeDisable(adapter: NfcAdapter): Boolean {
        return try {
            val disableMethod = NfcAdapter::class.java.getMethod("disable")
            disableMethod.invoke(adapter) as? Boolean ?: false
        } catch (_: NoSuchMethodException) {
            val disablePersistMethod =
                NfcAdapter::class.java.getMethod("disable", Boolean::class.javaPrimitiveType)
            disablePersistMethod.invoke(adapter, true) as? Boolean ?: false
        }
    }

    fun toggleNfc(context: Context): Boolean = setNfcEnabled(context, !isNfcEnabled(context))

    fun requestTileRefresh(context: Context) {
        try {
            TileService.requestListeningState(
                context.applicationContext,
                ComponentName(context.applicationContext, NfcQuickTileService::class.java)
            )
        } catch (e: Exception) {
            Log.w(TAG, "刷新 NFC 方塊失敗", e)
        }
    }
}
""")

    # 3.4 NfcQuickTileService.kt（功能 1）
    files[f"{pkg_path}/NfcQuickTileService.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.graphics.drawable.Icon
import android.nfc.NfcAdapter
import android.os.Build
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService
import android.util.Log

/**
 * 快捷方塊 1：畫面頂端下拉設定的一鍵 NFC 開關（按一下即開關，絕不跳轉設定頁）。
 */
class NfcQuickTileService : TileService() {

    companion object {
        private const val TAG = "NfcQuickTileService"
    }

    private var receiverRegistered = false

    private val nfcStateReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            if (intent?.action == NfcAdapter.ACTION_ADAPTER_STATE_CHANGED) {
                val state = intent.getIntExtra(NfcAdapter.EXTRA_ADAPTER_STATE, NfcAdapter.STATE_OFF)
                updateTileForState(state)
            }
        }
    }

    override fun onStartListening() {
        super.onStartListening()
        registerNfcReceiver()
        syncCurrentNfcState()
    }

    override fun onStopListening() {
        unregisterNfcReceiver()
        super.onStopListening()
    }

    override fun onClick() {
        super.onClick()
        if (!NfcController.isNfcSupported(this)) {
            updateTileUnavailable()
            return
        }
        if (!NfcController.hasSecureSettingsPermission(this)) {
            openSetupActivity()
            return
        }

        WalletMonitorService.syncServiceState(this)

        val targetEnable = !NfcController.isNfcEnabled(this)
        updateTileForState(
            if (targetEnable) NfcAdapter.STATE_TURNING_ON else NfcAdapter.STATE_TURNING_OFF
        )
        if (!NfcController.setNfcEnabled(this, targetEnable)) {
            syncCurrentNfcState()
        }
    }

    private fun syncCurrentNfcState() {
        if (!NfcController.isNfcSupported(this)) {
            updateTileUnavailable()
            return
        }
        updateTileForState(
            if (NfcController.isNfcEnabled(this)) NfcAdapter.STATE_ON else NfcAdapter.STATE_OFF
        )
    }

    private fun updateTileForState(nfcState: Int) {
        val tile = qsTile ?: return
        tile.label = getString(R.string.tile_label)
        when (nfcState) {
            NfcAdapter.STATE_ON -> {
                tile.state = Tile.STATE_ACTIVE
                tile.icon = Icon.createWithResource(this, R.drawable.ic_nfc_on)
                tile.subtitle = getString(R.string.tile_state_on)
            }
            NfcAdapter.STATE_TURNING_ON -> {
                tile.state = Tile.STATE_ACTIVE
                tile.icon = Icon.createWithResource(this, R.drawable.ic_nfc_on)
                tile.subtitle = getString(R.string.tile_state_turning_on)
            }
            NfcAdapter.STATE_TURNING_OFF -> {
                tile.state = Tile.STATE_INACTIVE
                tile.icon = Icon.createWithResource(this, R.drawable.ic_nfc_off)
                tile.subtitle = getString(R.string.tile_state_turning_off)
            }
            else -> {
                tile.state = Tile.STATE_INACTIVE
                tile.icon = Icon.createWithResource(this, R.drawable.ic_nfc_off)
                tile.subtitle = if (NfcController.hasSecureSettingsPermission(this)) {
                    getString(R.string.tile_state_off)
                } else {
                    getString(R.string.tile_state_need_setup)
                }
            }
        }
        tile.updateTile()
    }

    private fun updateTileUnavailable() {
        val tile = qsTile ?: return
        tile.state = Tile.STATE_UNAVAILABLE
        tile.label = getString(R.string.tile_label)
        tile.subtitle = getString(R.string.tile_state_unavailable)
        tile.icon = Icon.createWithResource(this, R.drawable.ic_nfc_off)
        tile.updateTile()
    }

    private fun openSetupActivity() {
        val intent = Intent(this, MainActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
        }
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                val pendingIntent = PendingIntent.getActivity(
                    this, 1001, intent,
                    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
                )
                startActivityAndCollapse(pendingIntent)
            } else {
                @Suppress("DEPRECATION")
                startActivityAndCollapse(intent)
            }
        } catch (e: Exception) {
            Log.e(TAG, "開啟主畫面失敗", e)
        }
    }

    private fun registerNfcReceiver() {
        if (receiverRegistered) return
        val filter = IntentFilter(NfcAdapter.ACTION_ADAPTER_STATE_CHANGED)
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                registerReceiver(nfcStateReceiver, filter, Context.RECEIVER_EXPORTED)
            } else {
                @Suppress("UnspecifiedRegisterReceiverFlag")
                registerReceiver(nfcStateReceiver, filter)
            }
            receiverRegistered = true
        } catch (e: Exception) {
            Log.e(TAG, "註冊 NFC 廣播失敗", e)
        }
    }

    private fun unregisterNfcReceiver() {
        if (!receiverRegistered) return
        try {
            unregisterReceiver(nfcStateReceiver)
        } catch (_: Exception) {
        } finally {
            receiverRegistered = false
        }
    }
}
""")

    # 3.5 WalletMonitorService.kt（功能 2：免無障礙錢包偵測）
    files[f"{pkg_path}/WalletMonitorService.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.app.usage.UsageEvents
import android.app.usage.UsageStatsManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat

/**
 * 功能 2（免無障礙版）：透過 UsageStatsManager 偵測 Google 錢包開啟與退出並自動開關 NFC。
 * 熄屏即停止輪詢零耗電，完全不宣告無障礙服務，不影響台灣銀行 App 登入。
 */
class WalletMonitorService : Service() {

    companion object {
        private const val TAG = "WalletMonitorService"
        private const val CHANNEL_ID = "wallet_monitor_channel"
        private const val NOTIFICATION_ID = 2001
        private const val POLL_INTERVAL_MS = 550L
        private const val GOOGLE_WALLET_PACKAGE = "com.google.android.apps.walletnfcrel"

        private val TRANSIENT_PACKAGES = setOf(
            "com.google.android.inputmethod.latin",
            "com.google.android.gms",
            "com.android.permissioncontroller",
            "android"
        )

        @Volatile
        var isRunning: Boolean = false
            private set

        fun syncServiceState(context: Context) {
            val appCtx = context.applicationContext
            val shouldRun = AppPrefs.isAutoWalletEnabled(appCtx) &&
                NfcController.hasUsageStatsPermission(appCtx)
            if (shouldRun && !isRunning) {
                start(appCtx)
            } else if (!shouldRun && isRunning) {
                stop(appCtx)
            }
        }

        fun start(context: Context) {
            val appCtx = context.applicationContext
            try {
                ContextCompat.startForegroundService(appCtx, Intent(appCtx, WalletMonitorService::class.java))
            } catch (e: Exception) {
                Log.w(TAG, "無法啟動前景監測服務", e)
            }
        }

        fun stop(context: Context) {
            try {
                context.applicationContext.stopService(Intent(context.applicationContext, WalletMonitorService::class.java))
            } catch (_: Exception) {
            }
        }
    }

    private val mainHandler = Handler(Looper.getMainLooper())
    private lateinit var usageStatsManager: UsageStatsManager
    private lateinit var powerManager: PowerManager

    private var isPolling = false
    private var screenReceiverRegistered = false
    private var lastEventTimestamp = 0L
    private var isWalletActive = false
    private var nfcWasEnabledBeforeWallet = false
    private val activeWalletActivities = mutableSetOf<String>()

    private val pollRunnable = object : Runnable {
        override fun run() {
            if (!isPolling) return
            if (!AppPrefs.isAutoWalletEnabled(this@WalletMonitorService) ||
                !NfcController.hasUsageStatsPermission(this@WalletMonitorService)
            ) {
                stopSelf()
                return
            }
            if (!powerManager.isInteractive) {
                stopPolling()
                return
            }
            try {
                pollUsageEvents()
            } catch (e: Exception) {
                Log.e(TAG, "讀取使用量事件失敗", e)
            }
            mainHandler.postDelayed(this, POLL_INTERVAL_MS)
        }
    }

    private val pendingDisableRunnable = Runnable {
        if (!isWalletActive && AppPrefs.isAutoWalletEnabled(this)) {
            val shouldDisable = AppPrefs.isForceOffOnExit(this) || !nfcWasEnabledBeforeWallet
            if (shouldDisable && NfcController.isNfcEnabled(this)) {
                NfcController.setNfcEnabled(this, false)
            }
        }
    }

    private val screenReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            when (intent?.action) {
                Intent.ACTION_SCREEN_OFF -> {
                    stopPolling()
                    if (isWalletActive &&
                        AppPrefs.isAutoWalletEnabled(this@WalletMonitorService) &&
                        AppPrefs.isOffOnScreenOff(this@WalletMonitorService)
                    ) {
                        activeWalletActivities.clear()
                        onWalletExited(immediate = true)
                    }
                }
                Intent.ACTION_SCREEN_ON, Intent.ACTION_USER_PRESENT -> startPolling()
            }
        }
    }

    override fun onCreate() {
        super.onCreate()
        usageStatsManager = getSystemService(Context.USAGE_STATS_SERVICE) as UsageStatsManager
        powerManager = getSystemService(Context.POWER_SERVICE) as PowerManager
        createNotificationChannel()
        startForegroundSafely()
        registerScreenReceiver()

        isRunning = true
        lastEventTimestamp = System.currentTimeMillis() - 2_000L
        if (powerManager.isInteractive) startPolling()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (!AppPrefs.isAutoWalletEnabled(this) || !NfcController.hasUsageStatsPermission(this)) {
            stopSelf()
            return START_NOT_STICKY
        }
        if (powerManager.isInteractive && !isPolling) startPolling()
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {
        isRunning = false
        stopPolling()
        mainHandler.removeCallbacks(pendingDisableRunnable)
        unregisterScreenReceiver()
        super.onDestroy()
    }

    private fun startPolling() {
        if (isPolling) return
        isPolling = true
        lastEventTimestamp = maxOf(lastEventTimestamp, System.currentTimeMillis() - 1_500L)
        mainHandler.removeCallbacks(pollRunnable)
        mainHandler.post(pollRunnable)
    }

    private fun stopPolling() {
        isPolling = false
        mainHandler.removeCallbacks(pollRunnable)
    }

    private fun pollUsageEvents() {
        val now = System.currentTimeMillis()
        val begin = if (lastEventTimestamp > 0L) {
            maxOf(lastEventTimestamp - 200L, now - 10_000L)
        } else {
            now - 3_000L
        }
        val events = usageStatsManager.queryEvents(begin, now) ?: return
        val event = UsageEvents.Event()
        var newestTimestamp = lastEventTimestamp

        while (events.hasNextEvent()) {
            events.getNextEvent(event)
            if (event.timeStamp <= lastEventTimestamp) continue
            if (event.timeStamp > newestTimestamp) newestTimestamp = event.timeStamp
            handleUsageEvent(event)
        }
        lastEventTimestamp = newestTimestamp
    }

    private fun handleUsageEvent(event: UsageEvents.Event) {
        val pkg = event.packageName ?: return
        val cls = event.className ?: ""

        when (event.eventType) {
            UsageEvents.Event.ACTIVITY_RESUMED -> {
                val isWalletApp = pkg == GOOGLE_WALLET_PACKAGE
                val isPixelQuickWallet = pkg == "com.android.systemui" &&
                    cls.contains("Wallet", ignoreCase = true)

                if (isWalletApp || isPixelQuickWallet) {
                    if (cls.isNotEmpty()) activeWalletActivities.add(cls)
                    onWalletEntered()
                    return
                }
                if (!isWalletActive) return

                if (pkg == "com.android.systemui") {
                    val isReturningToKeyguard = cls.contains("Keyguard", ignoreCase = true) &&
                        !cls.contains("Biometric", ignoreCase = true)
                    if (isReturningToKeyguard) {
                        activeWalletActivities.clear()
                        onWalletExited(immediate = false)
                    }
                    return
                }
                if (pkg in TRANSIENT_PACKAGES) return

                activeWalletActivities.clear()
                onWalletExited(immediate = false)
            }
            UsageEvents.Event.ACTIVITY_STOPPED -> {
                if (pkg == GOOGLE_WALLET_PACKAGE && isWalletActive) {
                    if (cls.isNotEmpty()) activeWalletActivities.remove(cls)
                    if (activeWalletActivities.isEmpty()) {
                        onWalletExited(immediate = false)
                    }
                }
            }
        }
    }

    private fun onWalletEntered() {
        mainHandler.removeCallbacks(pendingDisableRunnable)
        if (!isWalletActive) {
            nfcWasEnabledBeforeWallet = NfcController.isNfcEnabled(this)
            isWalletActive = true
        }
        if (!NfcController.isNfcEnabled(this)) {
            NfcController.setNfcEnabled(this, true)
        }
    }

    private fun onWalletExited(immediate: Boolean) {
        isWalletActive = false
        mainHandler.removeCallbacks(pendingDisableRunnable)
        val delayMs = if (immediate) 0L else AppPrefs.getExitDelayMs(this)
        if (delayMs <= 0L) {
            pendingDisableRunnable.run()
        } else {
            mainHandler.postDelayed(pendingDisableRunnable, delayMs)
        }
    }

    private fun createNotificationChannel() {
        val manager = getSystemService(NotificationManager::class.java) ?: return
        val channel = NotificationChannel(
            CHANNEL_ID,
            getString(R.string.monitor_channel_name),
            NotificationManager.IMPORTANCE_MIN
        ).apply {
            description = getString(R.string.monitor_channel_desc)
            setShowBadge(false)
        }
        manager.createNotificationChannel(channel)
    }

    private fun buildNotification(): Notification {
        val pendingIntent = PendingIntent.getActivity(
            this, 2002,
            Intent(this, MainActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
            },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_nfc_on)
            .setContentTitle(getString(R.string.monitor_notif_title))
            .setContentText(getString(R.string.monitor_notif_text))
            .setPriority(NotificationCompat.PRIORITY_MIN)
            .setOngoing(true)
            .setSilent(true)
            .setContentIntent(pendingIntent)
            .build()
    }

    private fun startForegroundSafely() {
        val notification = buildNotification()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            startForeground(NOTIFICATION_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        } else {
            startForeground(NOTIFICATION_ID, notification)
        }
    }

    private fun registerScreenReceiver() {
        if (screenReceiverRegistered) return
        val filter = IntentFilter().apply {
            addAction(Intent.ACTION_SCREEN_OFF)
            addAction(Intent.ACTION_SCREEN_ON)
            addAction(Intent.ACTION_USER_PRESENT)
        }
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                registerReceiver(screenReceiver, filter, Context.RECEIVER_EXPORTED)
            } else {
                @Suppress("UnspecifiedRegisterReceiverFlag")
                registerReceiver(screenReceiver, filter)
            }
            screenReceiverRegistered = true
        } catch (_: Exception) {
        }
    }

    private fun unregisterScreenReceiver() {
        if (!screenReceiverRegistered) return
        try {
            unregisterReceiver(screenReceiver)
        } catch (_: Exception) {
        } finally {
            screenReceiverRegistered = false
        }
    }
}
""")

    # 3.6 功能 3：IG 連拍靜音截圖（ScreenshotProjectionActivity, BurstScreenshotService, BurstScreenshotTileService）
    files[f"{pkg_path}/ScreenshotProjectionActivity.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.media.projection.MediaProjectionConfig
import android.media.projection.MediaProjectionManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat

/**
 * 功能 3 授權代理視窗：
 * 彈出系統原生的「單一應用程式（如 Instagram）或整個螢幕」擷取確認框。
 * 確認後立即啟動 BurstScreenshotService 並自動關閉自己，不留多工紀錄。
 */
class ScreenshotProjectionActivity : AppCompatActivity() {

    private val projectionLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        if (result.resultCode == Activity.RESULT_OK && result.data != null) {
            val serviceIntent = Intent(this, BurstScreenshotService::class.java).apply {
                action = BurstScreenshotService.ACTION_START
                putExtra(BurstScreenshotService.EXTRA_RESULT_CODE, result.resultCode)
                putExtra(BurstScreenshotService.EXTRA_RESULT_DATA, result.data)
            }
            ContextCompat.startForegroundService(this, serviceIntent)
        } else {
            Toast.makeText(this, "已取消連拍截圖模式", Toast.LENGTH_SHORT).show()
        }
        finish()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // 先檢查「顯示在其他應用程式上層」權限（僅在連拍啟動期間顯示迷你快門鈕）
        if (!Settings.canDrawOverlays(this)) {
            Toast.makeText(
                this,
                "請先允許「顯示在其他應用程式上層」以顯示迷你快門鈕",
                Toast.LENGTH_LONG
            ).show()
            try {
                val intent = Intent(
                    Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    Uri.parse("package:$packageName")
                )
                startActivity(intent)
            } catch (_: Exception) {
            }
            finish()
            return
        }

        val manager = getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
        val captureIntent = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            // 讓使用者自由選擇「單一應用程式（推薦選 Instagram）」或「整個螢幕」
            manager.createScreenCaptureIntent(MediaProjectionConfig.createConfigForUserChoice())
        } else {
            manager.createScreenCaptureIntent()
        }
        projectionLauncher.launch(captureIntent)
    }
}
""")

    files[f"{pkg_path}/BurstScreenshotService.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.app.Activity
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.ComponentName
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.Bitmap
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.Image
import android.media.ImageReader
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Environment
import android.os.Handler
import android.os.HandlerThread
import android.os.IBinder
import android.os.Looper
import android.provider.MediaStore
import android.service.quicksettings.TileService
import android.util.Log
import android.util.TypedValue
import android.view.Gravity
import android.view.HapticFeedbackConstants
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.Toast
import androidx.core.app.NotificationCompat
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.concurrent.Executors
import kotlin.math.abs

/**
 * 功能 3：IG 限時動態極速連拍靜音截圖服務。
 *
 * 技術亮點：
 * - 透過 Android 14–17 單一應用程式 MediaProjection：
 *   1. 完全無左下角分享／編輯／長截圖預覽浮窗。
 *   2. 浮動快門鈕、狀態列與底部小白條自動排除，張張純淨。
 *   3. 100% 絕對靜音，不需切換勿擾模式。
 * - 零延遲影格快取機制：同時支援靜態限動圖片與動態限動影片，1 秒可連拍多張不卡頓。
 * - 關閉後立即移除所有浮動視窗並停止服務（平常 0 常駐、0 懸浮窗，不影響銀行 App）。
 */
class BurstScreenshotService : Service() {

    companion object {
        private const val TAG = "BurstScreenshotService"
        private const val CHANNEL_ID = "burst_screenshot_channel"
        private const val NOTIFICATION_ID = 2101

        const val ACTION_START = "com.pixel.nfchelper.ACTION_START_BURST"
        const val ACTION_STOP = "com.pixel.nfchelper.ACTION_STOP_BURST"
        const val ACTION_CAPTURE_NOW = "com.pixel.nfchelper.ACTION_CAPTURE_NOW"
        const val EXTRA_RESULT_CODE = "extra_result_code"
        const val EXTRA_RESULT_DATA = "extra_result_data"

        @Volatile
        var isRunning: Boolean = false
            private set

        fun stop(context: Context) {
            try {
                context.applicationContext.stopService(
                    Intent(context.applicationContext, BurstScreenshotService::class.java)
                )
            } catch (_: Exception) {
            }
        }

        fun requestTileRefresh(context: Context) {
            try {
                TileService.requestListeningState(
                    context.applicationContext,
                    ComponentName(context.applicationContext, BurstScreenshotTileService::class.java)
                )
            } catch (_: Exception) {
            }
        }
    }

    private val mainHandler = Handler(Looper.getMainLooper())
    private val saveExecutor = Executors.newSingleThreadExecutor()
    private val frameLock = Any()

    private var imageThread: HandlerThread? = null
    private var imageHandler: Handler? = null

    private var mediaProjection: MediaProjection? = null
    private var virtualDisplay: VirtualDisplay? = null
    private var imageReader: ImageReader? = null
    private var latestImage: Image? = null

    private var windowManager: WindowManager? = null
    private var overlayView: View? = null
    private var shutterBackground: GradientDrawable? = null
    private var captureCount = 0

    private var captureWidth = 1080
    private var captureHeight = 2400
    private var captureDpi = 420

    private val projectionCallback = object : MediaProjection.Callback() {
        override fun onStop() {
            Log.i(TAG, "系統已結束螢幕擷取工作階段（可能已鎖屏或手動停止）")
            mainHandler.post { stopSelf() }
        }

        override fun onCapturedContentResize(width: Int, height: Int) {
            if (width <= 0 || height <= 0) return
            if (width == captureWidth && height == captureHeight) return
            Log.i(TAG, "擷取內容尺寸變更：${width}x${height}")
            mainHandler.post {
                captureWidth = width
                captureHeight = height
                recreateImageReader(width, height)
            }
        }
    }

    override fun onCreate() {
        super.onCreate()
        windowManager = getSystemService(Context.WINDOW_SERVICE) as WindowManager
        val bounds = windowManager!!.currentWindowMetrics.bounds
        captureWidth = bounds.width().coerceAtLeast(360)
        captureHeight = bounds.height().coerceAtLeast(640)
        captureDpi = resources.displayMetrics.densityDpi

        imageThread = HandlerThread("BurstImageReader").apply { start() }
        imageHandler = Handler(imageThread!!.looper)
        createNotificationChannel()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_STOP -> {
                stopSelf()
                return START_NOT_STICKY
            }
            ACTION_CAPTURE_NOW -> {
                captureCurrentFrame(null)
                return START_NOT_STICKY
            }
            ACTION_START -> {
                val resultCode = intent.getIntExtra(EXTRA_RESULT_CODE, Activity.RESULT_CANCELED)
                val resultData = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    intent.getParcelableExtra(EXTRA_RESULT_DATA, Intent::class.java)
                } else {
                    @Suppress("DEPRECATION")
                    intent.getParcelableExtra(EXTRA_RESULT_DATA)
                }

                if (resultCode != Activity.RESULT_OK || resultData == null) {
                    stopSelf()
                    return START_NOT_STICKY
                }

                // Android 14+ 規定必須先呼叫帶 mediaProjection 類型的 startForeground，再取得 MediaProjection
                startForeground(
                    NOTIFICATION_ID,
                    buildNotification(),
                    ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION
                )

                try {
                    val manager = getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
                    mediaProjection?.stop()
                    mediaProjection = manager.getMediaProjection(resultCode, resultData)
                    if (mediaProjection == null) {
                        stopSelf()
                        return START_NOT_STICKY
                    }

                    // Android 14+ 強制要求於 createVirtualDisplay 前先註冊 Callback
                    mediaProjection!!.registerCallback(projectionCallback, mainHandler)
                    setupVirtualDisplay(captureWidth, captureHeight)
                    showFloatingShutter()

                    isRunning = true
                    requestTileRefresh(this)
                } catch (e: Exception) {
                    Log.e(TAG, "啟動連拍靜音截圖失敗", e)
                    Toast.makeText(this, "無法啟動截圖工作階段，請再試一次", Toast.LENGTH_SHORT).show()
                    stopSelf()
                }
            }
            else -> {
                if (!isRunning) stopSelf()
            }
        }
        return START_NOT_STICKY
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {
        isRunning = false
        removeFloatingShutter()

        synchronized(frameLock) {
            try { latestImage?.close() } catch (_: Exception) {}
            latestImage = null
        }

        try { virtualDisplay?.release() } catch (_: Exception) {}
        virtualDisplay = null

        try { imageReader?.close() } catch (_: Exception) {}
        imageReader = null

        try {
            mediaProjection?.unregisterCallback(projectionCallback)
            mediaProjection?.stop()
        } catch (_: Exception) {}
        mediaProjection = null

        imageThread?.quitSafely()
        imageThread = null
        imageHandler = null

        saveExecutor.shutdown()
        requestTileRefresh(this)
        super.onDestroy()
    }

    private fun setupVirtualDisplay(width: Int, height: Int) {
        val reader = createImageReader(width, height)
        imageReader = reader
        virtualDisplay = mediaProjection?.createVirtualDisplay(
            "PixelBurstCapture",
            width,
            height,
            captureDpi,
            DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
            reader.surface,
            null,
            mainHandler
        )
    }

    private fun recreateImageReader(width: Int, height: Int) {
        if (virtualDisplay == null) return
        val newReader = createImageReader(width, height)
        val oldReader = imageReader
        synchronized(frameLock) {
            try { latestImage?.close() } catch (_: Exception) {}
            latestImage = null
        }
        imageReader = newReader
        try {
            virtualDisplay?.resize(width, height, captureDpi)
            virtualDisplay?.surface = newReader.surface
        } catch (e: Exception) {
            Log.e(TAG, "重設 VirtualDisplay 尺寸失敗", e)
        }
        try { oldReader?.close() } catch (_: Exception) {}
    }

    private fun createImageReader(width: Int, height: Int): ImageReader {
        val reader = ImageReader.newInstance(width, height, PixelFormat.RGBA_8888, 3)
        reader.setOnImageAvailableListener({ r ->
            try {
                val img = r.acquireLatestImage() ?: return@setOnImageAvailableListener
                synchronized(frameLock) {
                    try { latestImage?.close() } catch (_: Exception) {}
                    latestImage = img
                }
            } catch (e: Exception) {
                Log.w(TAG, "更新影格緩衝時發生例外", e)
            }
        }, imageHandler)
        return reader
    }

    /** 瞬間擷取最新影格並交由背景執行緒靜音存檔至相簿 Screenshots 資料夾 */
    private fun captureCurrentFrame(triggerView: View?) {
        val bitmap: Bitmap? = synchronized(frameLock) {
            // 若緩衝尚未觸發回呼，主動嘗試抓一次最新影格
            if (latestImage == null) {
                try {
                    latestImage = imageReader?.acquireLatestImage()
                } catch (_: Exception) {
                }
            }
            val img = latestImage ?: return@synchronized null
            imageToBitmap(img)
        }

        if (bitmap == null) {
            flashShutterColor(Color.parseColor("#EA4335"))
            return
        }

        triggerView?.performHapticFeedback(HapticFeedbackConstants.CONFIRM)
        flashShutterColor(Color.parseColor("#34A853"))
        captureCount++

        saveExecutor.execute {
            try {
                saveBitmapToGallery(bitmap)
            } catch (e: Exception) {
                Log.e(TAG, "儲存截圖失敗", e)
            } finally {
                if (!bitmap.isRecycled) {
                    bitmap.recycle()
                }
            }
        }
    }

    private fun imageToBitmap(image: Image): Bitmap? {
        return try {
            val plane = image.planes[0]
            val buffer = plane.buffer
            buffer.rewind()

            val width = image.width
            val height = image.height
            val pixelStride = plane.pixelStride
            val rowStride = plane.rowStride
            val rowPadding = rowStride - pixelStride * width
            val paddedWidth = width + rowPadding / pixelStride

            val temp = Bitmap.createBitmap(paddedWidth, height, Bitmap.Config.ARGB_8888)
            temp.copyPixelsFromBuffer(buffer)
            if (paddedWidth != width) {
                val cropped = Bitmap.createBitmap(temp, 0, 0, width, height)
                temp.recycle()
                cropped
            } else {
                temp
            }
        } catch (e: Exception) {
            Log.e(TAG, "轉換影格為 Bitmap 失敗", e)
            null
        }
    }

    private fun saveBitmapToGallery(bitmap: Bitmap) {
        val timeTag = SimpleDateFormat("yyyyMMdd_HHmmss_SSS", Locale.US).format(Date())
        val filename = "Burst_$timeTag.png"
        val values = ContentValues().apply {
            put(MediaStore.Images.Media.DISPLAY_NAME, filename)
            put(MediaStore.Images.Media.MIME_TYPE, "image/png")
            put(MediaStore.Images.Media.RELATIVE_PATH, "${Environment.DIRECTORY_PICTURES}/Screenshots")
            put(MediaStore.Images.Media.IS_PENDING, 1)
        }

        val resolver = contentResolver
        val uri = resolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values) ?: return
        try {
            resolver.openOutputStream(uri)?.use { out ->
                bitmap.compress(Bitmap.CompressFormat.PNG, 100, out)
            }
            values.clear()
            values.put(MediaStore.Images.Media.IS_PENDING, 0)
            resolver.update(uri, values, null, null)
        } catch (e: Exception) {
            resolver.delete(uri, null, null)
            throw e
        }
    }

    /** 顯示可自由拖曳的迷你半透明浮動快門鈕與一鍵關閉鈕 */
    private fun showFloatingShutter() {
        removeFloatingShutter()
        val wm = windowManager ?: return

        val container = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
        }

        // 上方迷你關閉鈕（點一下立刻收工並結束連拍模式）
        val closeSize = dp(28)
        val closeBg = GradientDrawable().apply {
            shape = GradientDrawable.OVAL
            setColor(Color.argb(150, 28, 28, 30))
            setStroke(dp(1), Color.argb(140, 255, 255, 255))
        }
        val closeBtn = ImageView(this).apply {
            setImageResource(R.drawable.ic_close_mini)
            background = closeBg
            setPadding(dp(5), dp(5), dp(5), dp(5))
            contentDescription = "結束連拍截圖"
            setOnClickListener { stopSelf() }
        }
        container.addView(closeBtn, LinearLayout.LayoutParams(closeSize, closeSize).apply {
            bottomMargin = dp(8)
        })

        // 主快門圓鈕（54dp，半透明不擋限動畫面，按一下閃綠框瞬間靜音存圖）
        val shutterSize = dp(54)
        val bg = GradientDrawable().apply {
            shape = GradientDrawable.OVAL
            setColor(Color.argb(165, 20, 20, 24))
            setStroke(dp(2), Color.argb(220, 255, 255, 255))
        }
        shutterBackground = bg

        val shutterBtn = ImageView(this).apply {
            setImageResource(R.drawable.ic_camera_burst)
            background = bg
            setPadding(dp(13), dp(13), dp(13), dp(13))
            contentDescription = "連拍靜音截圖快門"
        }
        container.addView(shutterBtn, LinearLayout.LayoutParams(shutterSize, shutterSize))

        val params = WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = dp(16)
            y = (captureHeight * 0.42f).toInt()
        }

        // 支援流暢拖曳定位，輕點即極速截圖
        var initialX = 0
        var initialY = 0
        var touchStartX = 0f
        var touchStartY = 0f
        var moved = false
        val touchSlop = dp(10)

        shutterBtn.setOnTouchListener { v, event ->
            when (event.action) {
                MotionEvent.ACTION_DOWN -> {
                    initialX = params.x
                    initialY = params.y
                    touchStartX = event.rawX
                    touchStartY = event.rawY
                    moved = false
                    v.animate().scaleX(0.92f).scaleY(0.92f).setDuration(60).start()
                    true
                }
                MotionEvent.ACTION_MOVE -> {
                    val dx = (event.rawX - touchStartX).toInt()
                    val dy = (event.rawY - touchStartY).toInt()
                    if (abs(dx) > touchSlop || abs(dy) > touchSlop) {
                        moved = true
                    }
                    if (moved) {
                        params.x = initialX + dx
                        params.y = initialY + dy
                        try { wm.updateViewLayout(container, params) } catch (_: Exception) {}
                    }
                    true
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    v.animate().scaleX(1f).scaleY(1f).setDuration(80).start()
                    if (!moved && event.action == MotionEvent.ACTION_UP) {
                        captureCurrentFrame(v)
                    }
                    true
                }
                else -> false
            }
        }

        try {
            wm.addView(container, params)
            overlayView = container
        } catch (e: Exception) {
            Log.e(TAG, "顯示浮動快門鈕失敗", e)
        }
    }

    private fun flashShutterColor(strokeColor: Int) {
        val bg = shutterBackground ?: return
        mainHandler.post {
            bg.setStroke(dp(3), strokeColor)
            mainHandler.postDelayed({
                shutterBackground?.setStroke(dp(2), Color.argb(220, 255, 255, 255))
            }, 180L)
        }
    }

    private fun removeFloatingShutter() {
        val view = overlayView ?: return
        try {
            windowManager?.removeView(view)
        } catch (_: Exception) {
        } finally {
            overlayView = null
            shutterBackground = null
        }
    }

    private fun dp(value: Int): Int =
        TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, value.toFloat(), resources.displayMetrics).toInt()

    private fun createNotificationChannel() {
        val manager = getSystemService(NotificationManager::class.java) ?: return
        val channel = NotificationChannel(
            CHANNEL_ID,
            getString(R.string.burst_channel_name),
            NotificationManager.IMPORTANCE_LOW
        ).apply {
            setSound(null, null)
            enableVibration(false)
        }
        manager.createNotificationChannel(channel)
    }

    private fun buildNotification(): Notification {
        val stopIntent = PendingIntent.getService(
            this, 2102,
            Intent(this, BurstScreenshotService::class.java).apply { action = ACTION_STOP },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val shotIntent = PendingIntent.getService(
            this, 2103,
            Intent(this, BurstScreenshotService::class.java).apply { action = ACTION_CAPTURE_NOW },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_camera_burst)
            .setContentTitle(getString(R.string.burst_notif_title))
            .setContentText(getString(R.string.burst_notif_text))
            .setOngoing(true)
            .setSilent(true)
            .addAction(0, "截一張", shotIntent)
            .addAction(0, "結束連拍", stopIntent)
            .build()
    }
}
""")

    files[f"{pkg_path}/BurstScreenshotTileService.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.app.PendingIntent
import android.content.Intent
import android.graphics.drawable.Icon
import android.os.Build
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService
import android.util.Log

/**
 * 快捷方塊 2：一鍵開啟／關閉「IG 連拍靜音截圖模式」。
 */
class BurstScreenshotTileService : TileService() {

    override fun onStartListening() {
        super.onStartListening()
        refreshTile()
    }

    override fun onClick() {
        super.onClick()
        if (BurstScreenshotService.isRunning) {
            BurstScreenshotService.stop(this)
            refreshTile()
            return
        }

        val intent = Intent(this, ScreenshotProjectionActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
        }
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                val pendingIntent = PendingIntent.getActivity(
                    this, 1002, intent,
                    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
                )
                startActivityAndCollapse(pendingIntent)
            } else {
                @Suppress("DEPRECATION")
                startActivityAndCollapse(intent)
            }
        } catch (e: Exception) {
            Log.e("BurstTile", "啟動連拍授權視窗失敗", e)
        }
    }

    private fun refreshTile() {
        val tile = qsTile ?: return
        val active = BurstScreenshotService.isRunning
        tile.label = getString(R.string.tile_screenshot_label)
        tile.icon = Icon.createWithResource(this, R.drawable.ic_camera_burst)
        tile.state = if (active) Tile.STATE_ACTIVE else Tile.STATE_INACTIVE
        tile.subtitle = if (active) "連拍中（點此結束）" else "靜音無預覽"
        tile.updateTile()
    }
}
""")

    # 3.7 功能 4：Niagara 氣泡啟動器（BubbleManager, BubbleHostActivity, BubbleLaunchProxyActivity, BubblePickerActivity, BubbleLauncherTileService）
    files[f"{pkg_path}/BubbleManager.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.drawable.Drawable
import android.os.Build
import android.provider.Settings
import android.util.Log
import android.widget.Toast
import androidx.core.app.NotificationCompat
import androidx.core.app.Person
import androidx.core.content.pm.ShortcutInfoCompat
import androidx.core.content.pm.ShortcutManagerCompat
import androidx.core.graphics.drawable.IconCompat

/**
 * 功能 4：Niagara Launcher 氣泡啟動器核心（App Bubbles via Notification Bubbles API）。
 *
 * 原理與優勢：
 * - 完全免 Root、免無障礙服務，不影響銀行 App。
 * - 利用 Android 對話氣泡標準 API 建立長效快捷並發送自動展開氣泡通知，
 *   再由 BubbleHostActivity 於同一個氣泡視窗工作堆疊中啟動目標 App。
 * - 支援一鍵釘選捷徑到 Niagara Launcher 桌面，點一下直接浮出氣泡視窗！
 */
object BubbleManager {
    private const val TAG = "BubbleManager"
    const val CHANNEL_ID = "niagara_app_bubbles_channel"
    const val ACTION_LAUNCH_BUBBLE = "com.pixel.nfchelper.ACTION_LAUNCH_BUBBLE"
    const val EXTRA_TARGET_PACKAGE = "extra_target_package"

    data class AppEntry(
        val packageName: String,
        val label: String
    )

    /** 檢查是否具備 Android 13+ 通知權限 */
    fun hasNotificationPermission(context: Context): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) ==
                PackageManager.PERMISSION_GRANTED
        } else {
            true
        }
    }

    /** 檢查系統是否已允許本 App 顯示氣泡 */
    fun areBubblesAllowed(context: Context): Boolean {
        val nm = context.getSystemService(NotificationManager::class.java) ?: return false
        return nm.bubblePreference != NotificationManager.BUBBLE_PREFERENCE_NONE
    }

    /** 導引至系統「氣泡設定頁」開啟全部氣泡 */
    fun openBubbleSettings(context: Context) {
        try {
            val intent = Intent(Settings.ACTION_APP_NOTIFICATION_BUBBLE_SETTINGS).apply {
                putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            context.startActivity(intent)
        } catch (_: Exception) {
            try {
                val fallback = Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).apply {
                    putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName)
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                context.startActivity(fallback)
            } catch (_: Exception) {
            }
        }
    }

    /** 列出裝置中所有可啟動的第三方／系統應用程式（排除自身） */
    fun getLaunchableApps(context: Context): List<AppEntry> {
        val pm = context.packageManager
        val queryIntent = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
        val resolved = pm.queryIntentActivities(queryIntent, 0)
        val seen = mutableSetOf<String>()
        val list = mutableListOf<AppEntry>()

        for (info in resolved) {
            val pkg = info.activityInfo?.packageName ?: continue
            if (pkg == context.packageName || !seen.add(pkg)) continue
            val label = info.loadLabel(pm)?.toString()?.trim().orEmpty().ifEmpty { pkg }
            list.add(AppEntry(pkg, label))
        }
        return list.sortedBy { it.label.lowercase() }
    }

    fun getAppLabel(context: Context, packageName: String): String {
        return try {
            val pm = context.packageManager
            val appInfo = pm.getApplicationInfo(packageName, 0)
            pm.getApplicationLabel(appInfo).toString()
        } catch (_: Exception) {
            packageName
        }
    }

    fun getNotificationIdForPackage(packageName: String): Int =
        3000 + (packageName.hashCode() and 0x7FFF)

    fun ensureBubbleChannel(context: Context) {
        val nm = context.getSystemService(NotificationManager::class.java) ?: return
        val channel = NotificationChannel(
            CHANNEL_ID,
            context.getString(R.string.bubble_channel_name),
            NotificationManager.IMPORTANCE_HIGH
        ).apply {
            description = context.getString(R.string.bubble_channel_desc)
            setAllowBubbles(true)
            setSound(null, null)
            enableVibration(false)
            setShowBadge(false)
        }
        nm.createNotificationChannel(channel)
    }

    /**
     * 立即以系統對話氣泡開啟指定 App。
     * 注意：從前景 Activity（如 MainActivity、BubbleLaunchProxyActivity 或 BubblePickerActivity）呼叫時，
     * setAutoExpandBubble(true) 會讓氣泡自動展開顯示！
     */
    fun launchAppInBubble(context: Context, targetPackage: String): Boolean {
        if (!hasNotificationPermission(context)) {
            Toast.makeText(context, "請先允許「通知權限」才能顯示氣泡視窗", Toast.LENGTH_LONG).show()
            return false
        }
        if (!areBubblesAllowed(context)) {
            Toast.makeText(context, "請先在系統設定中開啟「允許所有對話以氣泡顯示」", Toast.LENGTH_LONG).show()
            openBubbleSettings(context)
            return false
        }

        val pm = context.packageManager
        if (pm.getLaunchIntentForPackage(targetPackage) == null) {
            Toast.makeText(context, "找不到此應用程式，可能已移除", Toast.LENGTH_SHORT).show()
            return false
        }

        ensureBubbleChannel(context)

        val appLabel = getAppLabel(context, targetPackage)
        val iconCompat = createAppIconCompat(context, targetPackage)
        val shortcutId = "bubble_shortcut_$targetPackage"
        val notifId = getNotificationIdForPackage(targetPackage)

        val person = Person.Builder()
            .setName(appLabel)
            .setIcon(iconCompat)
            .setImportant(true)
            .build()

        // 建立長效對話捷徑（Android 11–17 顯示氣泡的必要條件）
        val shortcutIntent = Intent(context, BubbleLaunchProxyActivity::class.java).apply {
            action = ACTION_LAUNCH_BUBBLE
            putExtra(EXTRA_TARGET_PACKAGE, targetPackage)
        }
        val shortcut = ShortcutInfoCompat.Builder(context, shortcutId)
            .setShortLabel(appLabel)
            .setLongLived(true)
            .setPerson(person)
            .setIcon(iconCompat)
            .setIntent(shortcutIntent)
            .build()
        ShortcutManagerCompat.pushDynamicShortcut(context, shortcut)

        // 氣泡容器 Activity 的 PendingIntent（Android 12+ 強制要求 FLAG_MUTABLE）
        val bubbleIntent = Intent(context, BubbleHostActivity::class.java).apply {
            action = ACTION_LAUNCH_BUBBLE
            putExtra(EXTRA_TARGET_PACKAGE, targetPackage)
        }
        val bubblePendingIntent = PendingIntent.getActivity(
            context,
            notifId,
            bubbleIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE
        )

        val bubbleMetadata = NotificationCompat.BubbleMetadata.Builder(bubblePendingIntent, iconCompat)
            .setDesiredHeight(640)
            .setAutoExpandBubble(true)
            .setSuppressNotification(true)
            .build()

        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_bubble_launcher)
            .setContentTitle(appLabel)
            .setContentText("點擊氣泡開啟 $appLabel")
            .setShortcutId(shortcutId)
            .setCategory(NotificationCompat.CATEGORY_MESSAGE)
            .setStyle(
                NotificationCompat.MessagingStyle(person)
                    .addMessage("已為您以氣泡視窗開啟 $appLabel", System.currentTimeMillis(), person)
            )
            .setBubbleMetadata(bubbleMetadata)
            .setOnlyAlertOnce(true)
            .setSilent(true)
            .build()

        val nm = context.getSystemService(NotificationManager::class.java) ?: return false
        return try {
            nm.notify(notifId, notification)
            true
        } catch (e: Exception) {
            Log.e(TAG, "發送氣泡通知失敗", e)
            Toast.makeText(context, "啟動氣泡失敗：${e.localizedMessage}", Toast.LENGTH_SHORT).show()
            false
        }
    }

    /**
     * 將指定 App 的「氣泡啟動捷徑」直接釘選到 Niagara Launcher（或其他桌面啟動器）！
     */
    fun pinBubbleShortcutToLauncher(context: Context, targetPackage: String) {
        if (!ShortcutManagerCompat.isRequestPinShortcutSupported(context)) {
            Toast.makeText(context, "目前啟動器不支援釘選桌面捷徑", Toast.LENGTH_SHORT).show()
            return
        }

        val appLabel = getAppLabel(context, targetPackage)
        val iconCompat = createAppIconCompat(context, targetPackage)
        val proxyIntent = Intent(context, BubbleLaunchProxyActivity::class.java).apply {
            action = ACTION_LAUNCH_BUBBLE
            putExtra(EXTRA_TARGET_PACKAGE, targetPackage)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
        }

        val pinShortcut = ShortcutInfoCompat.Builder(context, "pin_bubble_$targetPackage")
            .setShortLabel("氣泡・$appLabel")
            .setIcon(iconCompat)
            .setIntent(proxyIntent)
            .build()

        val requested = ShortcutManagerCompat.requestPinShortcut(context, pinShortcut, null)
        if (requested) {
            Toast.makeText(context, "已送出「氣泡・$appLabel」捷徑至桌面／Niagara", Toast.LENGTH_SHORT).show()
        } else {
            Toast.makeText(context, "無法建立桌面捷徑，請確認啟動器權限", Toast.LENGTH_SHORT).show()
        }
    }

    private fun createAppIconCompat(context: Context, packageName: String): IconCompat {
        return try {
            val drawable = context.packageManager.getApplicationIcon(packageName)
            IconCompat.createWithBitmap(drawableToBitmap(drawable, 128))
        } catch (_: Exception) {
            IconCompat.createWithResource(context, R.drawable.ic_bubble_launcher)
        }
    }

    private fun drawableToBitmap(drawable: Drawable, sizePx: Int): Bitmap {
        val bitmap = Bitmap.createBitmap(sizePx, sizePx, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(bitmap)
        drawable.setBounds(0, 0, sizePx, sizePx)
        drawable.draw(canvas)
        return bitmap
    }
}
""")

    files[f"{pkg_path}/BubbleLaunchProxyActivity.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.os.Bundle
import androidx.appcompat.app.AppCompatActivity

/**
 * 透明啟動代理：
 * 當使用者在 Niagara Launcher 點擊「氣泡・App名」捷徑時，短暫進入前景觸發
 * BubbleManager.launchAppInBubble()，讓系統氣泡立即自動展開，隨即關閉自己不留痕跡。
 */
class BubbleLaunchProxyActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val targetPkg = intent?.getStringExtra(BubbleManager.EXTRA_TARGET_PACKAGE)
        if (!targetPkg.isNullOrBlank()) {
            BubbleManager.launchAppInBubble(this, targetPkg)
        }
        finish()
    }
}
""")

    files[f"{pkg_path}/BubbleHostActivity.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.app.NotificationManager
import android.content.Intent
import android.os.Bundle
import android.widget.ImageView
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import com.google.android.material.button.MaterialButton

/**
 * 系統對話氣泡容器視窗：
 * 以不帶 FLAG_ACTIVITY_NEW_TASK 的方式在同一個氣泡任務堆疊中啟動目標 App，
 * 讓大多數支援多視窗的 App 直接在浮動氣泡視窗內運作。
 */
class BubbleHostActivity : AppCompatActivity() {

    private var targetPackage: String = ""
    private var hasAutoLaunched = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_bubble_host)

        targetPackage = intent?.getStringExtra(BubbleManager.EXTRA_TARGET_PACKAGE).orEmpty()
        if (targetPackage.isBlank()) {
            finish()
            return
        }

        val appLabel = BubbleManager.getAppLabel(this, targetPackage)
        findViewById<TextView>(R.id.tvBubbleAppName).text = appLabel
        try {
            val icon = packageManager.getApplicationIcon(targetPackage)
            findViewById<ImageView>(R.id.ivBubbleAppIcon).setImageDrawable(icon)
        } catch (_: Exception) {
        }

        findViewById<MaterialButton>(R.id.btnReopenInBubble).setOnClickListener {
            launchTargetInsideBubble()
        }

        findViewById<MaterialButton>(R.id.btnCloseBubble).setOnClickListener {
            val nm = getSystemService(NotificationManager::class.java)
            nm?.cancel(BubbleManager.getNotificationIdForPackage(targetPackage))
            finish()
        }

        if (savedInstanceState == null && !hasAutoLaunched) {
            hasAutoLaunched = true
            launchTargetInsideBubble()
        }
    }

    private fun launchTargetInsideBubble() {
        val rawLaunch = packageManager.getLaunchIntentForPackage(targetPackage)
        if (rawLaunch == null) {
            Toast.makeText(this, "無法啟動此應用程式", Toast.LENGTH_SHORT).show()
            return
        }

        // 關鍵：移除 FLAG_ACTIVITY_NEW_TASK，讓目標 Activity 留在目前的氣泡容器工作堆疊內
        val embeddedIntent = if (rawLaunch.component != null) {
            Intent(Intent.ACTION_MAIN).apply {
                addCategory(Intent.CATEGORY_LAUNCHER)
                component = rawLaunch.component
                setPackage(targetPackage)
            }
        } else {
            Intent(rawLaunch).apply {
                flags = flags and Intent.FLAG_ACTIVITY_NEW_TASK.inv()
            }
        }

        try {
            startActivity(embeddedIntent)
        } catch (e: Exception) {
            Toast.makeText(this, "無法於氣泡內嵌開啟，改以標準方式開啟", Toast.LENGTH_SHORT).show()
            try {
                startActivity(rawLaunch)
            } catch (_: Exception) {
            }
        }
    }
}
""")

    files[f"{pkg_path}/BubblePickerActivity.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.content.Intent
import android.os.Bundle
import android.view.View
import android.widget.LinearLayout
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import com.google.android.material.button.MaterialButton

/**
 * 快捷方塊專用的氣泡快速挑選面板：
 * 從任何畫面下拉點「氣泡啟動器」方塊即可彈出，一點立刻用氣泡開啟常用 App。
 */
class BubblePickerActivity : AppCompatActivity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_bubble_picker)

        findViewById<View>(R.id.pickerBackdrop).setOnClickListener { finish() }
        findViewById<MaterialButton>(R.id.btnManageBubbles).setOnClickListener {
            startActivity(Intent(this, MainActivity::class.java).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
            })
            finish()
        }

        val listContainer = findViewById<LinearLayout>(R.id.pickerListContainer)
        val emptyView = findViewById<TextView>(R.id.tvPickerEmpty)
        val favorites = AppPrefs.getBubbleFavoritePackages(this)

        if (favorites.isEmpty()) {
            emptyView.visibility = View.VISIBLE
            return
        }

        emptyView.visibility = View.GONE
        for (pkg in favorites) {
            val label = BubbleManager.getAppLabel(this, pkg)
            val btn = MaterialButton(this, null, com.google.android.material.R.attr.materialButtonOutlinedStyle).apply {
                text = "以氣泡開啟：$label"
                setOnClickListener {
                    BubbleManager.launchAppInBubble(this@BubblePickerActivity, pkg)
                    finish()
                }
            }
            val lp = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply {
                bottomMargin = 16
            }
            listContainer.addView(btn, lp)
        }
    }
}
""")

    files[f"{pkg_path}/BubbleLauncherTileService.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.app.PendingIntent
import android.content.Intent
import android.graphics.drawable.Icon
import android.os.Build
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService
import android.util.Log

/**
 * 快捷方塊 3：隨時隨地下拉喚出「Niagara 氣泡啟動器」快速面板。
 */
class BubbleLauncherTileService : TileService() {

    override fun onStartListening() {
        super.onStartListening()
        val tile = qsTile ?: return
        tile.label = getString(R.string.tile_bubble_label)
        tile.subtitle = "快速開氣泡"
        tile.icon = Icon.createWithResource(this, R.drawable.ic_bubble_launcher)
        tile.state = Tile.STATE_INACTIVE
        tile.updateTile()
    }

    override fun onClick() {
        super.onClick()
        val intent = Intent(this, BubblePickerActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
        }
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                val pendingIntent = PendingIntent.getActivity(
                    this, 1003, intent,
                    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
                )
                startActivityAndCollapse(pendingIntent)
            } else {
                @Suppress("DEPRECATION")
                startActivityAndCollapse(intent)
            }
        } catch (e: Exception) {
            Log.e("BubbleTile", "開啟氣泡面板失敗", e)
        }
    }
}
""")

    # 3.8 BootReceiver.kt
    files[f"{pkg_path}/BootReceiver.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/**
 * 開機或覆蓋安裝更新後，自動恢復 Google 錢包背景監測服務。
 */
class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context?, intent: Intent?) {
        if (context == null || intent == null) return
        when (intent.action) {
            Intent.ACTION_BOOT_COMPLETED,
            Intent.ACTION_MY_PACKAGE_REPLACED -> {
                WalletMonitorService.syncServiceState(context)
            }
        }
    }
}
""")

    # 3.9 MainActivity.kt（整合全部 4 大功能的主控制台）
    files[f"{pkg_path}/MainActivity.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.Manifest
import android.app.StatusBarManager
import android.content.BroadcastReceiver
import android.content.ClipData
import android.content.ClipboardManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.graphics.drawable.Icon
import android.net.Uri
import android.nfc.NfcAdapter
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.view.Gravity
import android.view.View
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import com.google.android.material.button.MaterialButton
import com.google.android.material.chip.ChipGroup
import com.google.android.material.dialog.MaterialAlertDialogBuilder
import com.google.android.material.materialswitch.MaterialSwitch

/**
 * Pixel 11 Pro 全能助手主控制台（v2.0.0 免無障礙・銀行 App 相容版）：
 * 1. NFC 頂端一鍵開關方塊
 * 2. Google 錢包自動開關 NFC（UsageStatsManager）
 * 3. IG 連拍靜音截圖模式（單一 App MediaProjection＋浮動快門鈕）
 * 4. Niagara 氣泡啟動器（App Bubbles＋桌面捷徑＋快捷方塊）
 */
class MainActivity : AppCompatActivity() {

    private lateinit var tvNfcStatus: TextView
    private lateinit var btnToggleNfcTest: MaterialButton
    private lateinit var btnAddTile: MaterialButton

    private lateinit var tvSecurePermBadge: TextView
    private lateinit var tvAdbCommand: TextView
    private lateinit var btnCopyAdb: MaterialButton

    private lateinit var tvUsagePermBadge: TextView
    private lateinit var btnOpenAppInfo: MaterialButton
    private lateinit var btnOpenUsageAccess: MaterialButton

    private lateinit var switchAutoWallet: MaterialSwitch
    private lateinit var switchForceOff: MaterialSwitch
    private lateinit var switchScreenOff: MaterialSwitch
    private lateinit var chipGroupDelay: ChipGroup

    private lateinit var tvBurstStatusBadge: TextView
    private lateinit var btnStartBurstShot: MaterialButton
    private lateinit var btnAddBurstTile: MaterialButton

    private lateinit var tvBubbleStatusBadge: TextView
    private lateinit var btnEnableBubblePerm: MaterialButton
    private lateinit var btnAddBubbleApp: MaterialButton
    private lateinit var btnAddBubbleTile: MaterialButton
    private lateinit var bubbleAppsContainer: LinearLayout
    private lateinit var tvBubbleEmptyHint: TextView

    private var nfcReceiverRegistered = false

    private val requestNotifPermission = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) {
            BubbleManager.ensureBubbleChannel(this)
            if (!BubbleManager.areBubblesAllowed(this)) {
                BubbleManager.openBubbleSettings(this)
            }
        } else {
            Toast.makeText(this, "未授予通知權限，氣泡功能將無法顯示", Toast.LENGTH_LONG).show()
        }
        refreshUiStatus()
    }

    private val nfcStateReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            if (intent?.action == NfcAdapter.ACTION_ADAPTER_STATE_CHANGED) {
                refreshUiStatus()
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContentView(R.layout.activity_main)

        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.mainRoot)) { view, insets ->
            val systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            view.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom)
            insets
        }

        bindViews()
        setupListeners()
        loadPreferences()
    }

    override fun onResume() {
        super.onResume()
        registerNfcReceiver()
        WalletMonitorService.syncServiceState(this)
        refreshUiStatus()
    }

    override fun onPause() {
        unregisterNfcReceiver()
        super.onPause()
    }

    private fun bindViews() {
        tvNfcStatus = findViewById(R.id.tvNfcStatus)
        btnToggleNfcTest = findViewById(R.id.btnToggleNfcTest)
        btnAddTile = findViewById(R.id.btnAddTile)

        tvSecurePermBadge = findViewById(R.id.tvSecurePermBadge)
        tvAdbCommand = findViewById(R.id.tvAdbCommand)
        btnCopyAdb = findViewById(R.id.btnCopyAdb)

        tvUsagePermBadge = findViewById(R.id.tvUsagePermBadge)
        btnOpenAppInfo = findViewById(R.id.btnOpenAppInfo)
        btnOpenUsageAccess = findViewById(R.id.btnOpenUsageAccess)

        switchAutoWallet = findViewById(R.id.switchAutoWallet)
        switchForceOff = findViewById(R.id.switchForceOff)
        switchScreenOff = findViewById(R.id.switchScreenOff)
        chipGroupDelay = findViewById(R.id.chipGroupDelay)

        tvBurstStatusBadge = findViewById(R.id.tvBurstStatusBadge)
        btnStartBurstShot = findViewById(R.id.btnStartBurstShot)
        btnAddBurstTile = findViewById(R.id.btnAddBurstTile)

        tvBubbleStatusBadge = findViewById(R.id.tvBubbleStatusBadge)
        btnEnableBubblePerm = findViewById(R.id.btnEnableBubblePerm)
        btnAddBubbleApp = findViewById(R.id.btnAddBubbleApp)
        btnAddBubbleTile = findViewById(R.id.btnAddBubbleTile)
        bubbleAppsContainer = findViewById(R.id.bubbleAppsContainer)
        tvBubbleEmptyHint = findViewById(R.id.tvBubbleEmptyHint)

        tvAdbCommand.text = "pm grant $packageName android.permission.WRITE_SECURE_SETTINGS"
    }

    private fun setupListeners() {
        // --- NFC 區塊 ---
        btnToggleNfcTest.setOnClickListener {
            if (!NfcController.hasSecureSettingsPermission(this)) {
                Toast.makeText(this, "請先透過 Shizuku（aShell）授予 NFC 權限", Toast.LENGTH_LONG).show()
                return@setOnClickListener
            }
            if (!NfcController.toggleNfc(this)) {
                Toast.makeText(this, "切換失敗，請確認 NFC 硬體與權限狀態", Toast.LENGTH_SHORT).show()
            }
        }

        btnAddTile.setOnClickListener {
            requestAddQuickTile(
                NfcQuickTileService::class.java,
                getString(R.string.tile_label),
                R.drawable.ic_nfc_on
            )
        }

        btnCopyAdb.setOnClickListener {
            val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
            clipboard.setPrimaryClip(ClipData.newPlainText("Shizuku Command", tvAdbCommand.text.toString()))
            Toast.makeText(this, "已複製指令（電腦 ADB 請在最前面加上 adb shell）", Toast.LENGTH_LONG).show()
        }

        btnOpenAppInfo.setOnClickListener {
            try {
                startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                    data = Uri.fromParts("package", packageName, null)
                })
            } catch (_: Exception) {
            }
        }

        btnOpenUsageAccess.setOnClickListener {
            try {
                startActivity(Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS).apply {
                    data = Uri.fromParts("package", packageName, null)
                })
            } catch (_: Exception) {
                try {
                    startActivity(Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS))
                } catch (_: Exception) {
                }
            }
        }

        switchAutoWallet.setOnCheckedChangeListener { _, isChecked ->
            AppPrefs.setAutoWalletEnabled(this, isChecked)
            updateWalletSubOptionsState(isChecked)
            if (isChecked && !NfcController.hasUsageStatsPermission(this)) {
                Toast.makeText(this, "請先開啟「使用量存取權」才能偵測 Google 錢包", Toast.LENGTH_LONG).show()
            }
            WalletMonitorService.syncServiceState(this)
            refreshUiStatus()
        }

        switchForceOff.setOnCheckedChangeListener { _, isChecked ->
            AppPrefs.setForceOffOnExit(this, isChecked)
        }

        switchScreenOff.setOnCheckedChangeListener { _, isChecked ->
            AppPrefs.setOffOnScreenOff(this, isChecked)
        }

        chipGroupDelay.setOnCheckedStateChangeListener { _, checkedIds ->
            val selectedId = checkedIds.firstOrNull() ?: return@setOnCheckedStateChangeListener
            val delayMs = when (selectedId) {
                R.id.chipDelay0 -> 0L
                R.id.chipDelay1200 -> 1200L
                R.id.chipDelay3000 -> 3000L
                R.id.chipDelay5000 -> 5000L
                else -> 1200L
            }
            AppPrefs.setExitDelayMs(this, delayMs)
        }

        // --- 功能 3：IG 連拍靜音截圖 ---
        btnStartBurstShot.setOnClickListener {
            if (BurstScreenshotService.isRunning) {
                BurstScreenshotService.stop(this)
                refreshUiStatus()
            } else {
                startActivity(Intent(this, ScreenshotProjectionActivity::class.java))
            }
        }

        btnAddBurstTile.setOnClickListener {
            requestAddQuickTile(
                BurstScreenshotTileService::class.java,
                getString(R.string.tile_screenshot_label),
                R.drawable.ic_camera_burst
            )
        }

        // --- 功能 4：Niagara 氣泡啟動器 ---
        btnEnableBubblePerm.setOnClickListener {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
                !BubbleManager.hasNotificationPermission(this)
            ) {
                requestNotifPermission.launch(Manifest.permission.POST_NOTIFICATIONS)
            } else {
                BubbleManager.ensureBubbleChannel(this)
                BubbleManager.openBubbleSettings(this)
            }
        }

        btnAddBubbleApp.setOnClickListener {
            showAppSelectionDialog()
        }

        btnAddBubbleTile.setOnClickListener {
            requestAddQuickTile(
                BubbleLauncherTileService::class.java,
                getString(R.string.tile_bubble_label),
                R.drawable.ic_bubble_launcher
            )
        }
    }

    private fun showAppSelectionDialog() {
        val apps = BubbleManager.getLaunchableApps(this)
        if (apps.isEmpty()) {
            Toast.makeText(this, "找不到可挑選的應用程式", Toast.LENGTH_SHORT).show()
            return
        }
        val labels = apps.map { it.label }.toTypedArray()
        MaterialAlertDialogBuilder(this)
            .setTitle("選擇要加入氣泡啟動器的 App")
            .setItems(labels) { _, which ->
                val chosen = apps[which]
                AppPrefs.addBubbleFavoritePackage(this, chosen.packageName)
                renderBubbleFavorites()
                Toast.makeText(this, "已加入「${chosen.label}」", Toast.LENGTH_SHORT).show()
            }
            .setNegativeButton("取消", null)
            .show()
    }

    private fun renderBubbleFavorites() {
        bubbleAppsContainer.removeAllViews()
        val favorites = AppPrefs.getBubbleFavoritePackages(this)
        tvBubbleEmptyHint.visibility = if (favorites.isEmpty()) View.VISIBLE else View.GONE

        for (pkg in favorites) {
            val label = BubbleManager.getAppLabel(this, pkg)
            val row = LinearLayout(this).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
                setPadding(0, 8, 0, 8)
            }

            val tvName = TextView(this).apply {
                text = label
                textSize = 15f
                layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f)
            }

            val btnOpen = MaterialButton(
                this, null, com.google.android.material.R.attr.materialButtonTonalStyle
            ).apply {
                text = "開氣泡"
                setOnClickListener { BubbleManager.launchAppInBubble(this@MainActivity, pkg) }
            }

            val btnPin = MaterialButton(
                this, null, com.google.android.material.R.attr.materialButtonOutlinedStyle
            ).apply {
                text = "釘選"
                setOnClickListener { BubbleManager.pinBubbleShortcutToLauncher(this@MainActivity, pkg) }
            }

            val btnRemove = MaterialButton(
                this, null, com.google.android.material.R.attr.borderlessButtonStyle
            ).apply {
                text = "✕"
                minWidth = 0
                minimumWidth = 0
                setOnClickListener {
                    AppPrefs.removeBubbleFavoritePackage(this@MainActivity, pkg)
                    renderBubbleFavorites()
                }
            }

            row.addView(tvName)
            row.addView(btnOpen, LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply { marginEnd = 8 })
            row.addView(btnPin, LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply { marginEnd = 4 })
            row.addView(btnRemove)

            bubbleAppsContainer.addView(row)
        }
    }

    private fun loadPreferences() {
        val autoEnabled = AppPrefs.isAutoWalletEnabled(this)
        switchAutoWallet.isChecked = autoEnabled
        switchForceOff.isChecked = AppPrefs.isForceOffOnExit(this)
        switchScreenOff.isChecked = AppPrefs.isOffOnScreenOff(this)
        updateWalletSubOptionsState(autoEnabled)

        val delayChipId = when (AppPrefs.getExitDelayMs(this)) {
            0L -> R.id.chipDelay0
            3000L -> R.id.chipDelay3000
            5000L -> R.id.chipDelay5000
            else -> R.id.chipDelay1200
        }
        chipGroupDelay.check(delayChipId)
    }

    private fun updateWalletSubOptionsState(enabled: Boolean) {
        switchForceOff.isEnabled = enabled
        switchScreenOff.isEnabled = enabled
        for (i in 0 until chipGroupDelay.childCount) {
            chipGroupDelay.getChildAt(i).isEnabled = enabled
        }
    }

    private fun refreshUiStatus() {
        val supported = NfcController.isNfcSupported(this)
        val nfcOn = NfcController.isNfcEnabled(this)
        tvNfcStatus.text = when {
            !supported -> "此裝置不支援 NFC"
            nfcOn -> "目前 NFC 狀態：已開啟"
            else -> "目前 NFC 狀態：已關閉"
        }
        btnToggleNfcTest.isEnabled = supported
        btnToggleNfcTest.text = if (nfcOn) "一鍵關閉 NFC" else "一鍵開啟 NFC"

        val hasSecurePerm = NfcController.hasSecureSettingsPermission(this)
        tvSecurePermBadge.text = if (hasSecurePerm) "已授權 ✓" else "尚未授權"
        tvSecurePermBadge.setTextColor(
            ContextCompat.getColor(
                this,
                if (hasSecurePerm) android.R.color.holo_green_dark else android.R.color.holo_orange_dark
            )
        )

        val hasUsagePerm = NfcController.hasUsageStatsPermission(this)
        val autoEnabled = AppPrefs.isAutoWalletEnabled(this)
        tvUsagePermBadge.text = when {
            hasUsagePerm && WalletMonitorService.isRunning -> "偵測中 ✓"
            hasUsagePerm && !autoEnabled -> "已授權（已暫停）"
            hasUsagePerm -> "已授權 ✓"
            else -> "尚未授權"
        }
        tvUsagePermBadge.setTextColor(
            ContextCompat.getColor(
                this,
                if (hasUsagePerm) android.R.color.holo_green_dark else android.R.color.holo_orange_dark
            )
        )

        val burstActive = BurstScreenshotService.isRunning
        val hasOverlay = Settings.canDrawOverlays(this)
        tvBurstStatusBadge.text = when {
            burstActive -> "連拍運作中 ✓"
            hasOverlay -> "就緒（平常 0 常駐）"
            else -> "待授權懸浮快門"
        }
        tvBurstStatusBadge.setTextColor(
            ContextCompat.getColor(
                this,
                if (burstActive || hasOverlay) android.R.color.holo_green_dark else android.R.color.holo_orange_dark
            )
        )
        btnStartBurstShot.text = if (burstActive) "結束連拍模式" else "啟動 IG 連拍截圖"

        val notifOk = BubbleManager.hasNotificationPermission(this)
        val bubbleOk = BubbleManager.areBubblesAllowed(this)
        tvBubbleStatusBadge.text = when {
            notifOk && bubbleOk -> "氣泡就緒 ✓"
            !notifOk -> "待開通知權限"
            else -> "待開系統氣泡"
        }
        tvBubbleStatusBadge.setTextColor(
            ContextCompat.getColor(
                this,
                if (notifOk && bubbleOk) android.R.color.holo_green_dark else android.R.color.holo_orange_dark
            )
        )

        renderBubbleFavorites()
        NfcController.requestTileRefresh(this)
        BurstScreenshotService.requestTileRefresh(this)
    }

    private fun requestAddQuickTile(serviceClass: Class<*>, label: String, iconRes: Int) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            val statusBarManager = getSystemService(StatusBarManager::class.java)
            statusBarManager.requestAddTileService(
                ComponentName(this, serviceClass),
                label,
                Icon.createWithResource(this, iconRes),
                ContextCompat.getMainExecutor(this)
            ) { resultCode ->
                val message = when (resultCode) {
                    StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ADDED ->
                        "已將「$label」加入頂端快速設定！"
                    StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ALREADY_ADDED ->
                        "「$label」已經在您的快速設定面板中了"
                    else ->
                        "未加入方塊（您也可下拉選單按編輯圖示手動加入）"
                }
                Toast.makeText(this, message, Toast.LENGTH_LONG).show()
            }
        } else {
            Toast.makeText(this, "請下拉快速設定面板 → 點編輯圖示 → 拖曳「$label」加入", Toast.LENGTH_LONG).show()
        }
    }

    private fun registerNfcReceiver() {
        if (nfcReceiverRegistered) return
        val filter = IntentFilter(NfcAdapter.ACTION_ADAPTER_STATE_CHANGED)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            registerReceiver(nfcStateReceiver, filter, Context.RECEIVER_EXPORTED)
        } else {
            @Suppress("UnspecifiedRegisterReceiverFlag")
            registerReceiver(nfcStateReceiver, filter)
        }
        nfcReceiverRegistered = true
    }

    private fun unregisterNfcReceiver() {
        if (!nfcReceiverRegistered) return
        try {
            unregisterReceiver(nfcStateReceiver)
        } catch (_: Exception) {
        } finally {
            nfcReceiverRegistered = false
        }
    }
}
""")

    # --------------------------------------------------------------------------
    # 4. XML 資源檔（字串、主題、圖示與介面佈局）
    # --------------------------------------------------------------------------
    files["app/src/main/res/values/strings.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">Pixel 全能助手</string>
    <string name="tile_label">NFC</string>
    <string name="tile_state_on">已開啟</string>
    <string name="tile_state_off">已關閉</string>
    <string name="tile_state_turning_on">開啟中…</string>
    <string name="tile_state_turning_off">關閉中…</string>
    <string name="tile_state_need_setup">點此授權</string>
    <string name="tile_state_unavailable">不支援</string>

    <string name="tile_screenshot_label">連拍截圖</string>
    <string name="tile_bubble_label">氣泡啟動器</string>

    <string name="monitor_channel_name">Google 錢包背景偵測（可關閉通知）</string>
    <string name="monitor_channel_desc">維持 Google 錢包自動開關 NFC 運作，關閉通知不影響功能。</string>
    <string name="monitor_notif_title">Google 錢包 NFC 自動控制運作中</string>
    <string name="monitor_notif_text">長按可關閉此通知，不會影響自動開關 NFC</string>

    <string name="burst_channel_name">連拍靜音截圖工作階段</string>
    <string name="burst_notif_title">連拍靜音截圖運作中</string>
    <string name="burst_notif_text">點擊側邊快門鈕極速靜音存圖，結束請點下方按鈕</string>

    <string name="bubble_channel_name">Niagara 應用程式氣泡</string>
    <string name="bubble_channel_desc">讓任意常用 App 以 Android 原生氣泡視窗開啟。</string>
</resources>
"""

    files["app/src/main/res/values/themes.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.PixelNfcHelper" parent="Theme.Material3.DynamicColors.DayNight.NoActionBar">
        <item name="android:statusBarColor">@android:color/transparent</item>
        <item name="android:navigationBarColor">@android:color/transparent</item>
    </style>

    <style name="Theme.PixelNfcHelper.Transparent" parent="Theme.Material3.DynamicColors.DayNight.NoActionBar">
        <item name="android:windowIsTranslucent">true</item>
        <item name="android:windowBackground">@android:color/transparent</item>
        <item name="android:windowContentOverlay">@null</item>
        <item name="android:windowNoTitle">true</item>
        <item name="android:backgroundDimEnabled">false</item>
    </style>

    <style name="Theme.PixelNfcHelper.TransparentDim" parent="Theme.Material3.DynamicColors.DayNight.NoActionBar">
        <item name="android:windowIsTranslucent">true</item>
        <item name="android:windowBackground">@android:color/transparent</item>
        <item name="android:windowContentOverlay">@null</item>
        <item name="android:windowNoTitle">true</item>
        <item name="android:backgroundDimEnabled">true</item>
    </style>
</resources>
"""

    files["app/src/main/res/drawable/ic_nfc_on.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M20,2H4C2.9,2 2,2.9 2,4v16c0,1.1 0.9,2 2,2h16c1.1,0 2,-0.9 2,-2V4C22,2.9 21.1,2 20,2zM20,20H4V4h16V20zM18,6h-5c-1.1,0 -2,0.9 -2,2v2.28c-0.6,0.35 -1,0.98 -1,1.72 0,1.1 0.9,2 2,2s2,-0.9 2,-2c0,-0.74 -0.4,-1.38 -1,-1.72V8h3v8H8V8h2V6H6v12h12V6z" />
</vector>
"""

    files["app/src/main/res/drawable/ic_nfc_off.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M2.1,3.51L3.51,2.1L21.9,20.49L20.49,21.9L18.59,20H4C2.9,20 2,19.1 2,18V4C2,3.83 2.02,3.67 2.1,3.51zM4,5.41V18h12.59l-2,-2H6V7.41L4,5.41zM20,2H6.83l2,2H20v11.17l2,2V4C22,2.9 21.1,2 20,2zM18,6h-5c-0.62,0 -1.17,0.29 -1.54,0.73l1.46,1.46C12.95,8.07 12.97,8 13,8h3v5.17l2,2V6z" />
</vector>
"""

    files["app/src/main/res/drawable/ic_camera_burst.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M9,2L7.17,4H4C2.9,4 2,4.9 2,6v12c0,1.1 0.9,2 2,2h16c1.1,0 2,-0.9 2,-2V6c0,-1.1 -0.9,-2 -2,-2h-3.17L15,2H9zM12,17c-2.76,0 -5,-2.24 -5,-5s2.24,-5 5,-5 5,2.24 5,5 -2.24,5 -5,5zM12,9c-1.66,0 -3,1.34 -3,3s1.34,3 3,3 3,-1.34 3,-3 -1.34,-3 -3,-3z" />
</vector>
"""

    files["app/src/main/res/drawable/ic_close_mini.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M19,6.41L17.59,5 12,10.59 6.41,5 5,6.41 10.59,12 5,17.59 6.41,19 12,13.41 17.59,19 19,17.59 13.41,12z" />
</vector>
"""

    files["app/src/main/res/drawable/ic_bubble_launcher.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M7.2,14.4m-3.2,0a3.2,3.2 0,1 1,6.4 0a3.2,3.2 0,1 1,-6.4 0" />
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M14.8,18m-2,0a2,2 0,1 1,4 0a2,2 0,1 1,-4 0" />
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M15.2,8.8m-4.8,0a4.8,4.8 0,1 1,9.6 0a4.8,4.8 0,1 1,-9.6 0" />
</vector>
"""

    files["app/src/main/res/drawable/ic_launcher_background.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android"
    android:shape="rectangle">
    <solid android:color="#1A73E8" />
</shape>
"""

    files["app/src/main/res/drawable/ic_launcher_foreground.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <group
        android:scaleX="2.2"
        android:scaleY="2.2"
        android:translateX="27.6"
        android:translateY="27.6">
        <path
            android:fillColor="#FFFFFFFF"
            android:pathData="M20,2H4C2.9,2 2,2.9 2,4v16c0,1.1 0.9,2 2,2h16c1.1,0 2,-0.9 2,-2V4C22,2.9 21.1,2 20,2zM20,20H4V4h16V20zM18,6h-5c-1.1,0 -2,0.9 -2,2v2.28c-0.6,0.35 -1,0.98 -1,1.72 0,1.1 0.9,2 2,2s2,-0.9 2,-2c0,-0.74 -0.4,-1.38 -1,-1.72V8h3v8H8V8h2V6H6v12h12V6z" />
    </group>
</vector>
"""

    adaptive_icon_xml = """\
<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_launcher_background" />
    <foreground android:drawable="@drawable/ic_launcher_foreground" />
    <monochrome android:drawable="@drawable/ic_launcher_foreground" />
</adaptive-icon>
"""
    files["app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml"] = adaptive_icon_xml
    files["app/src/main/res/mipmap-anydpi-v26/ic_launcher_round.xml"] = adaptive_icon_xml

    # 氣泡容器畫面佈局
    files["app/src/main/res/layout/activity_bubble_host.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:background="?attr/colorSurface"
    android:gravity="center"
    android:orientation="vertical"
    android:padding="24dp">

    <ImageView
        android:id="@+id/ivBubbleAppIcon"
        android:layout_width="64dp"
        android:layout_height="64dp"
        android:contentDescription="App 圖示" />

    <TextView
        android:id="@+id/tvBubbleAppName"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:layout_marginTop="12dp"
        android:textAppearance="?attr/textAppearanceTitleLarge"
        android:textStyle="bold" />

    <TextView
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="8dp"
        android:gravity="center"
        android:text="若您剛從該 App 返回，可點下方按鈕重新開啟；少數鎖定單一視窗的 App 會自動以全螢幕執行。"
        android:textAppearance="?attr/textAppearanceBodySmall"
        android:textColor="?attr/colorOnSurfaceVariant" />

    <com.google.android.material.button.MaterialButton
        android:id="@+id/btnReopenInBubble"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="20dp"
        android:text="在氣泡中重新開啟" />

    <com.google.android.material.button.MaterialButton
        android:id="@+id/btnCloseBubble"
        style="@style/Widget.Material3.Button.OutlinedButton"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="8dp"
        android:text="關閉此氣泡" />
</LinearLayout>
"""

    # 快捷方塊氣泡快速挑選面板佈局
    files["app/src/main/res/layout/activity_bubble_picker.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:app="http://schemas.android.com/apk/res-auto"
    android:id="@+id/pickerBackdrop"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:padding="24dp">

    <com.google.android.material.card.MaterialCardView
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_gravity="center"
        app:cardBackgroundColor="?attr/colorSurface"
        app:cardCornerRadius="24dp"
        app:cardElevation="8dp">

        <LinearLayout
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:orientation="vertical"
            android:padding="20dp">

            <TextView
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:text="氣泡快速啟動器"
                android:textAppearance="?attr/textAppearanceTitleLarge"
                android:textStyle="bold" />

            <TextView
                android:id="@+id/tvPickerEmpty"
                android:layout_width="match_parent"
                android:layout_height="wrap_content"
                android:layout_marginTop="12dp"
                android:text="尚未加入任何常用 App，請先點下方按鈕挑選。"
                android:textAppearance="?attr/textAppearanceBodyMedium"
                android:textColor="?attr/colorOnSurfaceVariant"
                android:visibility="gone" />

            <LinearLayout
                android:id="@+id/pickerListContainer"
                android:layout_width="match_parent"
                android:layout_height="wrap_content"
                android:layout_marginTop="14dp"
                android:orientation="vertical" />

            <com.google.android.material.button.MaterialButton
                android:id="@+id/btnManageBubbles"
                style="@style/Widget.Material3.Button.TextButton"
                android:layout_width="match_parent"
                android:layout_height="wrap_content"
                android:layout_marginTop="8dp"
                android:text="管理常用氣泡 App" />
        </LinearLayout>
    </com.google.android.material.card.MaterialCardView>
</FrameLayout>
"""

    # 主畫面 Material 3 介面佈局（整合 4 大功能）
    files["app/src/main/res/layout/activity_main.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<androidx.core.widget.NestedScrollView xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:app="http://schemas.android.com/apk/res-auto"
    android:id="@+id/mainRoot"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:background="?attr/colorSurface"
    android:fillViewport="true">

    <LinearLayout
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:orientation="vertical"
        android:padding="20dp">

        <TextView
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:text="@string/app_name"
            android:textAppearance="?attr/textAppearanceHeadlineMedium"
            android:textColor="?attr/colorOnSurface"
            android:textStyle="bold" />

        <TextView
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:layout_marginTop="4dp"
            android:layout_marginBottom="18dp"
            android:text="v2.0.0 免無障礙全能版（相容銀行 App）：NFC・連拍靜音截圖・Niagara 氣泡"
            android:textAppearance="?attr/textAppearanceBodyMedium"
            android:textColor="?attr/colorOnSurfaceVariant" />

        <!-- 卡片 1：NFC 即時控制與頂端方塊 -->
        <com.google.android.material.card.MaterialCardView
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:layout_marginBottom="16dp"
            app:cardBackgroundColor="?attr/colorPrimaryContainer"
            app:cardCornerRadius="20dp"
            app:strokeWidth="0dp">

            <LinearLayout
                android:layout_width="match_parent"
                android:layout_height="wrap_content"
                android:orientation="vertical"
                android:padding="18dp">

                <TextView
                    android:id="@+id/tvNfcStatus"
                    android:layout_width="wrap_content"
                    android:layout_height="wrap_content"
                    android:text="目前 NFC 狀態：讀取中…"
                    android:textAppearance="?attr/textAppearanceTitleMedium"
                    android:textColor="?attr/colorOnPrimaryContainer"
                    android:textStyle="bold" />

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="14dp"
                    android:orientation="horizontal">

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnToggleNfcTest"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_marginEnd="8dp"
                        android:layout_weight="1"
                        android:text="一鍵切換 NFC" />

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnAddTile"
                        style="@style/Widget.Material3.Button.TonalButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="加入 NFC 方塊" />
                </LinearLayout>
            </LinearLayout>
        </com.google.android.material.card.MaterialCardView>

        <!-- 卡片 2：IG 連拍靜音截圖（新功能） -->
        <com.google.android.material.card.MaterialCardView
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:layout_marginBottom="16dp"
            app:cardCornerRadius="20dp">

            <LinearLayout
                android:layout_width="match_parent"
                android:layout_height="wrap_content"
                android:orientation="vertical"
                android:padding="18dp">

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:gravity="center_vertical"
                    android:orientation="horizontal">

                    <TextView
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="IG 連拍靜音截圖模式"
                        android:textAppearance="?attr/textAppearanceTitleMedium"
                        android:textStyle="bold" />

                    <TextView
                        android:id="@+id/tvBurstStatusBadge"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="就緒"
                        android:textStyle="bold" />
                </LinearLayout>

                <TextView
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="8dp"
                    android:text="看 IG 限動前點啟動並選「單一應用程式 → Instagram」：迷你浮動快門鈕單手極速連拍、100% 絕對靜音、完全沒有左下角預覽浮窗，快門鈕與狀態列也不會入鏡！"
                    android:textAppearance="?attr/textAppearanceBodySmall"
                    android:textColor="?attr/colorOnSurfaceVariant" />

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="12dp"
                    android:orientation="horizontal">

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnStartBurstShot"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_marginEnd="8dp"
                        android:layout_weight="1"
                        android:text="啟動 IG 連拍截圖" />

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnAddBurstTile"
                        style="@style/Widget.Material3.Button.OutlinedButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="加入截圖方塊" />
                </LinearLayout>
            </LinearLayout>
        </com.google.android.material.card.MaterialCardView>

        <!-- 卡片 3：Niagara 氣泡啟動器（新功能） -->
        <com.google.android.material.card.MaterialCardView
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:layout_marginBottom="16dp"
            app:cardCornerRadius="20dp">

            <LinearLayout
                android:layout_width="match_parent"
                android:layout_height="wrap_content"
                android:orientation="vertical"
                android:padding="18dp">

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:gravity="center_vertical"
                    android:orientation="horizontal">

                    <TextView
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="Niagara 氣泡啟動器（App Bubbles）"
                        android:textAppearance="?attr/textAppearanceTitleMedium"
                        android:textStyle="bold" />

                    <TextView
                        android:id="@+id/tvBubbleStatusBadge"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="檢查中"
                        android:textStyle="bold" />
                </LinearLayout>

                <TextView
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="8dp"
                    android:text="突破第三方啟動器限制！挑選常用 App 後點「釘選」可加入 Niagara 桌面一鍵浮出氣泡（請確認 Niagara 沒有隱藏頂端狀態列）。"
                    android:textAppearance="?attr/textAppearanceBodySmall"
                    android:textColor="?attr/colorOnSurfaceVariant" />

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="12dp"
                    android:orientation="horizontal">

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnEnableBubblePerm"
                        style="@style/Widget.Material3.Button.OutlinedButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_marginEnd="6dp"
                        android:layout_weight="1"
                        android:text="氣泡權限" />

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnAddBubbleApp"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_marginEnd="6dp"
                        android:layout_weight="1"
                        android:text="挑選 App" />

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnAddBubbleTile"
                        style="@style/Widget.Material3.Button.TonalButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="氣泡方塊" />
                </LinearLayout>

                <TextView
                    android:id="@+id/tvBubbleEmptyHint"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="12dp"
                    android:text="尚未加入常用 App，請點「挑選 App」新增（例如 LINE、Keep、計算機、Chrome）。"
                    android:textAppearance="?attr/textAppearanceBodySmall"
                    android:textColor="?attr/colorOnSurfaceVariant" />

                <LinearLayout
                    android:id="@+id/bubbleAppsContainer"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="8dp"
                    android:orientation="vertical" />
            </LinearLayout>
        </com.google.android.material.card.MaterialCardView>

        <!-- 卡片 4：步驟一 — 一次性 WRITE_SECURE_SETTINGS 授權 -->
        <com.google.android.material.card.MaterialCardView
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:layout_marginBottom="16dp"
            app:cardCornerRadius="20dp">

            <LinearLayout
                android:layout_width="match_parent"
                android:layout_height="wrap_content"
                android:orientation="vertical"
                android:padding="18dp">

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:gravity="center_vertical"
                    android:orientation="horizontal">

                    <TextView
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="NFC 權限：Shizuku 一次性授權"
                        android:textAppearance="?attr/textAppearanceTitleMedium"
                        android:textStyle="bold" />

                    <TextView
                        android:id="@+id/tvSecurePermBadge"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="檢查中"
                        android:textStyle="bold" />
                </LinearLayout>

                <TextView
                    android:id="@+id/tvAdbCommand"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="10dp"
                    android:background="?attr/colorSurfaceVariant"
                    android:fontFamily="monospace"
                    android:padding="12dp"
                    android:textColor="?attr/colorOnSurfaceVariant"
                    android:textIsSelectable="true"
                    android:textSize="12sp" />

                <com.google.android.material.button.MaterialButton
                    android:id="@+id/btnCopyAdb"
                    style="@style/Widget.Material3.Button.OutlinedButton"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="10dp"
                    android:text="複製授權指令" />
            </LinearLayout>
        </com.google.android.material.card.MaterialCardView>

        <!-- 卡片 5：Google 錢包自動開關 NFC（免無障礙） -->
        <com.google.android.material.card.MaterialCardView
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:layout_marginBottom="24dp"
            app:cardCornerRadius="20dp">

            <LinearLayout
                android:layout_width="match_parent"
                android:layout_height="wrap_content"
                android:orientation="vertical"
                android:padding="18dp">

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:gravity="center_vertical"
                    android:orientation="horizontal">

                    <TextView
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="Google 錢包自動開關 NFC"
                        android:textAppearance="?attr/textAppearanceTitleMedium"
                        android:textStyle="bold" />

                    <TextView
                        android:id="@+id/tvUsagePermBadge"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="檢查中"
                        android:textStyle="bold" />
                </LinearLayout>

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="10dp"
                    android:orientation="horizontal">

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnOpenAppInfo"
                        style="@style/Widget.Material3.Button.OutlinedButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_marginEnd="8dp"
                        android:layout_weight="1"
                        android:text="應用程式資訊" />

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnOpenUsageAccess"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="使用量存取權" />
                </LinearLayout>

                <com.google.android.material.materialswitch.MaterialSwitch
                    android:id="@+id/switchAutoWallet"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="10dp"
                    android:text="開啟 Google 錢包自動開 NFC、退出自動關" />

                <com.google.android.material.materialswitch.MaterialSwitch
                    android:id="@+id/switchForceOff"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="4dp"
                    android:text="退出錢包一律強制關閉 NFC" />

                <com.google.android.material.materialswitch.MaterialSwitch
                    android:id="@+id/switchScreenOff"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="4dp"
                    android:text="在錢包頁面鎖定螢幕時同步關閉 NFC" />

                <TextView
                    android:layout_width="wrap_content"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="10dp"
                    android:text="離開錢包後延遲關閉時間："
                    android:textAppearance="?attr/textAppearanceBodySmall"
                    android:textColor="?attr/colorOnSurfaceVariant" />

                <com.google.android.material.chip.ChipGroup
                    android:id="@+id/chipGroupDelay"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="8dp"
                    app:selectionRequired="true"
                    app:singleSelection="true">

                    <com.google.android.material.chip.Chip
                        android:id="@+id/chipDelay0"
                        style="@style/Widget.Material3.Chip.Filter"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="立即 (0秒)" />

                    <com.google.android.material.chip.Chip
                        android:id="@+id/chipDelay1200"
                        style="@style/Widget.Material3.Chip.Filter"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="1.2 秒（建議）" />

                    <com.google.android.material.chip.Chip
                        android:id="@+id/chipDelay3000"
                        style="@style/Widget.Material3.Chip.Filter"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="3 秒" />

                    <com.google.android.material.chip.Chip
                        android:id="@+id/chipDelay5000"
                        style="@style/Widget.Material3.Chip.Filter"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="5 秒" />
                </com.google.android.material.chip.ChipGroup>
            </LinearLayout>
        </com.google.android.material.card.MaterialCardView>
    </LinearLayout>
</androidx.core.widget.NestedScrollView>
"""

    # --------------------------------------------------------------------------
    # 5. 專案說明檔（使用縮排程式碼區塊避免 Markdown 圍欄衝突）
    # --------------------------------------------------------------------------
    files["README.md"] = with_pkg("""\
# Pixel 全能助手 v2.0.0（免無障礙・銀行 App 相容版）

## 四大核心功能
1. 頂端下拉一鍵 NFC 開關方塊（點一下直接開關，絕不跳系統設定頁）。
2. Google 錢包自動開關 NFC（改用使用量存取權，免無障礙服務，不影響台灣銀行 App）。
3. IG 連拍靜音截圖模式（Android 14-17 單一應用程式擷取：100% 靜音、無左下角預覽浮窗、快門鈕不入鏡）。
4. Niagara 氣泡啟動器（透過原生對話氣泡 API，在第三方啟動器一鍵以浮動氣泡開啟常用 App）。

## 一次性授權指令（透過 Shizuku + aShell 或電腦 adb shell）

    pm grant __PACKAGE_NAME__ android.permission.WRITE_SECURE_SETTINGS
    appops set __PACKAGE_NAME__ GET_USAGE_STATS allow
""")

    return files


def generate_project(output_dir: Path) -> None:
    """將所有 Android 專案檔案安全寫入指定資料夾。"""
    files = get_project_files()
    output_dir.mkdir(parents=True, exist_ok=True)

    for rel_path, content in files.items():
        target_path = output_dir / rel_path
        target_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            target_path.write_text(content, encoding="utf-8", newline="\n")
        except OSError as exc:
            raise RuntimeError(f"寫入檔案失敗：{target_path} -> {exc}") from exc

    print(f"[完成] 已成功建立 Pixel 全能助手 v2.0.0 專案於：{output_dir.resolve()}")
    print(f"[檔案數] 共產生 {len(files)} 個專案檔案。")


def try_build_apk(project_dir: Path, release: bool = False) -> None:
    """若本機已安裝 Gradle 與 Android SDK，嘗試自動編譯 APK。"""
    gradle_cmd = shutil.which("gradle")
    android_home = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")

    if not gradle_cmd or not android_home:
        print("\n[提示] 未偵測到本機 Gradle 或 Android SDK，請使用 GitHub Actions 雲端編譯。")
        return

    task = "assembleRelease" if release else "assembleDebug"
    print(f"\n[建置中] 開始執行 gradle {task} ...")
    try:
        subprocess.run([gradle_cmd, task, "--no-daemon"], cwd=str(project_dir), check=True)
        sub_dir = "release" if release else "debug"
        apk_name = "app-release.apk" if release else "app-debug.apk"
        apk_path = project_dir / "app" / "build" / "outputs" / "apk" / sub_dir / apk_name
        if apk_path.exists():
            print(f"\n[成功] APK 已編譯完成：{apk_path.resolve()}")
    except subprocess.CalledProcessError as exc:
        print(f"\n[錯誤] Gradle 編譯失敗（結束碼：{exc.returncode}）。")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="產生 Pixel 全能助手 v2.0.0（NFC、IG 連拍靜音截圖、Niagara 氣泡）Android 專案。"
    )
    parser.add_argument(
        "--out",
        type=str,
        default=PROJECT_DIR_NAME,
        help=f"輸出專案資料夾路徑（預設：{PROJECT_DIR_NAME}）",
    )
    parser.add_argument(
        "--build",
        action="store_true",
        help="產生專案後自動編譯 Debug APK。",
    )
    parser.add_argument(
        "--release",
        action="store_true",
        help="搭配 --build 時改為編譯 Release 瘦身版 APK。",
    )
    args = parser.parse_args()

    output_dir = Path(args.out)
    try:
        generate_project(output_dir)
        if args.build:
            try_build_apk(output_dir, release=args.release)
        return 0
    except Exception as exc:
        print(f"[發生錯誤] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
