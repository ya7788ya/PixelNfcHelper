#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pixel 11 Pro (Android 17) 全能助手 — 完整 Android 專案產生器 (v2.1.0)
================================================================================
v2.1.0 極速方塊＋自由浮動小窗升級版（100% 免無障礙、相容台灣銀行 App）：
1. 頂端下拉一鍵 NFC 開關方塊（NfcQuickTileService）：
   - 按一下直接開/關 NFC，絕不跳轉系統 NFC 設定頁。
2. Google 錢包自動開關 NFC（WalletMonitorService）：
   - 徹底不使用無障礙服務，改用「使用量存取權（UsageStatsManager）」。
   - 熄屏自動停止輪詢零待機耗電，台灣各家銀行 App 皆可順暢登入。
3. IG 連拍靜音截圖模式（BurstScreenshotService + BurstScreenshotTileService）：
   - v2.1.0 秒開修正：改用輕量原生 Activity＋非透明極簡對話框主題，徹底消除下拉方塊
     3–5 秒逾時延遲。
   - 採用單一應用程式擷取（Single-App MediaProjection），100% 無聲、無左下角預覽窗、
     浮動快門鈕與系統條不入鏡、關閉後 0 常駐。
4. Niagara 自由小窗／氣泡雙模式啟動器（BubbleManager + BubbleLauncherTileService）：
   - v2.1.0 秒開修正：狀態列方塊改用 TileService.showDialog()，0.05 秒瞬間彈出清單。
   - v2.1.0 突破 singleTask 限制：自動偵測 Brave、Chrome、Instagram、Threads、YouTube、
     Google 計算機等鎖定單一任務的 App，提供一鍵解鎖 Pixel 原生「自由浮動小窗（Freeform）」
     與「對話氣泡」雙模式自由切換，並支援釘選捷徑到 Niagara Launcher。
5. 支援 Release 固定簽章與 R8 程式碼/資源瘦身（build.gradle.kts）：
   - 從 v2.0.0 升級至 v2.1.0 可直接覆蓋安裝，所有設定與 Shizuku 權限完整保留。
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


def clean(text: str) -> str:
    """移除 raw 多行字串開頭的第一個換行符號。"""
    return text.lstrip("\n")


def with_pkg(text: str) -> str:
    """將樣板中的 __PACKAGE_NAME__ 替換為實際套件名稱。"""
    return clean(text).replace("__PACKAGE_NAME__", PACKAGE_NAME)


def build_project_files() -> Dict[str, str]:
    """回傳完整 Android 專案的相對路徑與檔案內容字典。"""
    files: Dict[str, str] = {}
    pkg_path = "app/src/main/java/" + PACKAGE_NAME.replace(".", "/")

    # --------------------------------------------------------------------------
    # 1. Gradle 建置與專案設定檔
    # --------------------------------------------------------------------------
    files["settings.gradle.kts"] = clean(r"""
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
""")

    files["build.gradle.kts"] = clean(r"""
plugins {
    id("com.android.application") version "8.7.3" apply false
    id("org.jetbrains.kotlin.android") version "2.0.21" apply false
}
""")

    files["gradle.properties"] = clean(r"""
org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
kotlin.code.style=official
android.nonTransitiveRClass=true
""")

    files["app/build.gradle.kts"] = with_pkg(r"""
import java.io.File

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "__PACKAGE_NAME__"
    compileSdk = 35

    defaultConfig {
        applicationId = "__PACKAGE_NAME__"
        minSdk = 31
        targetSdk = 35
        // 支援透過 Gradle 參數動態注入版本號（供 GitHub Releases 自動化使用）
        versionCode = (project.findProperty("versionCode") as String?)?.toIntOrNull() ?: 4
        versionName = (project.findProperty("versionName") as String?) ?: "2.1.0"
    }

    val keystoreFilePath = System.getenv("KEYSTORE_FILE")
    val hasFixedSigning = !keystoreFilePath.isNullOrBlank() && File(keystoreFilePath).exists()

    signingConfigs {
        if (hasFixedSigning) {
            create("release") {
                storeFile = File(keystoreFilePath!!)
                storePassword = System.getenv("KEYSTORE_PASSWORD") ?: ""
                keyAlias = System.getenv("KEY_ALIAS") ?: ""
                keyPassword = System.getenv("KEY_PASSWORD") ?: ""
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
            signingConfig = if (hasFixedSigning) {
                signingConfigs.getByName("release")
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
    implementation("com.google.android.material:material:1.12.0")
    implementation("androidx.activity:activity-ktx:1.9.3")
}
""")

    files["app/proguard-rules.pro"] = clean(r"""
# 保留透過反射呼叫的系統隱藏方法（確保 R8 壓縮後不會誤刪）
-keepclassmembers class android.nfc.NfcAdapter {
    public boolean enable();
    public boolean disable();
    public boolean disable(boolean);
}
-keepclassmembers class android.app.ActivityOptions {
    public void setLaunchWindowingMode(int);
}
""")

    # --------------------------------------------------------------------------
    # 2. AndroidManifest.xml（100% 不含任何無障礙服務宣告）
    # --------------------------------------------------------------------------
    files["app/src/main/AndroidManifest.xml"] = with_pkg(r"""
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">

    <!-- 核心 NFC 與一次性 Shizuku/ADB 系統安全設定權限 -->
    <uses-permission android:name="android.permission.NFC" />
    <uses-permission
        android:name="android.permission.WRITE_SECURE_SETTINGS"
        tools:ignore="ProtectedPermissions" />

    <!-- 功能 2：改用使用量存取權偵測 Google 錢包（徹底免無障礙、相容台灣銀行 App） -->
    <uses-permission
        android:name="android.permission.PACKAGE_USAGE_STATS"
        tools:ignore="ProtectedPermissions" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_SPECIAL_USE" />
    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />

    <!-- 功能 3：IG 連拍靜音截圖（單一應用程式擷取＋迷你快門懸浮鈕） -->
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MEDIA_PROJECTION" />
    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW" />
    <uses-permission android:name="android.permission.VIBRATE" />

    <!-- 功能 4：Niagara 自由小窗／氣泡啟動器 -->
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <uses-permission
        android:name="android.permission.QUERY_ALL_PACKAGES"
        tools:ignore="QueryAllPackagesPermission" />

    <uses-feature
        android:name="android.hardware.nfc"
        android:required="false" />

    <application
        android:name=".PixelNfcApp"
        android:allowBackup="true"
        android:icon="@mipmap/ic_launcher"
        android:label="@string/app_name"
        android:roundIcon="@mipmap/ic_launcher_round"
        android:supportsRtl="true"
        android:theme="@style/Theme.PixelNfcHelper">

        <!-- 主控台畫面 -->
        <activity
            android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>

        <!-- 功能 3：極速授權代理視窗（非透明輕量主題＋獨立任務堆疊，消除下拉方塊 3-5 秒延遲） -->
        <activity
            android:name=".ScreenshotProjectionActivity"
            android:excludeFromRecents="true"
            android:exported="false"
            android:launchMode="singleInstance"
            android:taskAffinity=""
            android:theme="@style/Theme.PixelNfcHelper.FastLaunch" />

        <!-- 功能 4：極速小窗／氣泡啟動代理（支援從 Niagara 桌面捷徑與狀態列方塊秒開） -->
        <activity
            android:name=".BubbleLaunchProxyActivity"
            android:excludeFromRecents="true"
            android:exported="true"
            android:launchMode="singleInstance"
            android:taskAffinity=""
            android:theme="@style/Theme.PixelNfcHelper.FastLaunch">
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

        <!-- 快捷方塊 1：一鍵開關 NFC（不跳設定頁） -->
        <service
            android:name=".NfcQuickTileService"
            android:exported="true"
            android:icon="@drawable/ic_nfc_on"
            android:label="@string/tile_nfc_label"
            android:permission="android.permission.BIND_QUICK_SETTINGS_TILE">
            <intent-filter>
                <action android:name="android.service.quicksettings.action.QS_TILE" />
            </intent-filter>
        </service>

        <!-- 快捷方塊 2：IG 連拍靜音截圖（秒開） -->
        <service
            android:name=".BurstScreenshotTileService"
            android:exported="true"
            android:icon="@drawable/ic_screenshot_burst"
            android:label="@string/tile_screenshot_label"
            android:permission="android.permission.BIND_QUICK_SETTINGS_TILE">
            <intent-filter>
                <action android:name="android.service.quicksettings.action.QS_TILE" />
            </intent-filter>
        </service>

        <!-- 快捷方塊 3：小窗／氣泡快速啟動（原生 showDialog 秒開） -->
        <service
            android:name=".BubbleLauncherTileService"
            android:exported="true"
            android:icon="@drawable/ic_bubble_launcher"
            android:label="@string/tile_bubble_label"
            android:permission="android.permission.BIND_QUICK_SETTINGS_TILE">
            <intent-filter>
                <action android:name="android.service.quicksettings.action.QS_TILE" />
            </intent-filter>
        </service>

        <!-- 功能 2：Google 錢包前景監測服務（熄屏零耗電） -->
        <service
            android:name=".WalletMonitorService"
            android:exported="false"
            android:foregroundServiceType="specialUse">
            <property
                android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="Monitor Google Wallet foreground usage to toggle NFC automatically" />
        </service>

        <!-- 功能 3：IG 連拍靜音截圖前景服務（隨開隨停，平常 0 常駐） -->
        <service
            android:name=".BurstScreenshotService"
            android:exported="false"
            android:foregroundServiceType="mediaProjection" />

        <!-- 開機或覆蓋更新後自動恢復錢包監測服務 -->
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
""")

    # --------------------------------------------------------------------------
    # 3. Kotlin 程式碼
    # --------------------------------------------------------------------------

    # 3.1 PixelNfcApp.kt
    files[f"{pkg_path}/PixelNfcApp.kt"] = with_pkg(r"""
package __PACKAGE_NAME__

import android.app.Application
import androidx.appcompat.app.AppCompatActivity
import com.google.android.material.color.DynamicColors
import com.google.android.material.color.DynamicColorsOptions

/**
 * 應用程式進入點：僅對 AppCompatActivity 套用 Material You 動態取色，
 * 讓極速代理視窗（截圖／小窗）跳過主題重載以達成毫秒級啟動。
 */
class PixelNfcApp : Application() {
    override fun onCreate() {
        super.onCreate()
        val options = DynamicColorsOptions.Builder()
            .setPrecondition { activity, _ -> activity is AppCompatActivity }
            .build()
        DynamicColors.applyToActivitiesIfAvailable(this, options)
    }
}
""")

    # 3.2 AppPrefs.kt
    files[f"{pkg_path}/AppPrefs.kt"] = with_pkg(r"""
package __PACKAGE_NAME__

import android.content.Context
import android.content.SharedPreferences

/**
 * 集中管理偏好設定：涵蓋 Google 錢包自動化、小窗／氣泡收藏清單與個別開啟模式。
 */
object AppPrefs {
    private const val PREF_NAME = "pixel_nfc_helper_prefs"
    private const val KEY_AUTO_WALLET = "auto_wallet_enabled"
    private const val KEY_FORCE_OFF_ON_EXIT = "force_off_on_exit"
    private const val KEY_OFF_ON_SCREEN_OFF = "off_on_screen_off"
    private const val KEY_EXIT_DELAY_MS = "exit_delay_ms"
    private const val KEY_BUBBLE_FAVORITE_PKGS = "bubble_favorite_pkgs"
    private const val KEY_APP_MODE_PREFIX = "app_launch_mode_"

    const val MODE_BUBBLE = "bubble"
    const val MODE_FREEFORM = "freeform"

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

    /** 取得使用者收藏的「小窗／氣泡常用 App」套件名稱清單 */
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
            prefs(context).edit()
                .putString(KEY_BUBBLE_FAVORITE_PKGS, current.joinToString(","))
                .remove(KEY_APP_MODE_PREFIX + packageName)
                .apply()
        }
    }

    /** 讀取使用者指定給該 App 的啟動模式（未設定時回傳 null，由系統依 singleTask 自動決定） */
    fun getSavedAppLaunchMode(context: Context, packageName: String): String? =
        prefs(context).getString(KEY_APP_MODE_PREFIX + packageName, null)

    fun setAppLaunchMode(context: Context, packageName: String, mode: String) {
        prefs(context).edit().putString(KEY_APP_MODE_PREFIX + packageName, mode).apply()
    }
}
""")

    # 3.3 NfcController.kt
    files[f"{pkg_path}/NfcController.kt"] = with_pkg(r"""
package __PACKAGE_NAME__

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.nfc.NfcAdapter
import android.util.Log

/**
 * 核心 NFC 控制器：透過一次性授權的 WRITE_SECURE_SETTINGS 直接開關硬體 NFC，
 * 完全不跳轉系統 NFC 設定頁面。
 */
object NfcController {
    private const val TAG = "NfcController"

    enum class ToggleResult {
        TURNED_ON,
        TURNED_OFF,
        NO_PERMISSION,
        NOT_SUPPORTED,
        FAILED
    }

    fun getAdapter(context: Context): NfcAdapter? = NfcAdapter.getDefaultAdapter(context)

    fun isNfcSupported(context: Context): Boolean = getAdapter(context) != null

    fun isNfcEnabled(context: Context): Boolean = getAdapter(context)?.isEnabled == true

    fun hasSecureSettingsPermission(context: Context): Boolean {
        return context.checkSelfPermission(Manifest.permission.WRITE_SECURE_SETTINGS) ==
            PackageManager.PERMISSION_GRANTED
    }

    /** 直接開啟或關閉 NFC，成功回傳 true */
    fun setNfcEnabled(context: Context, enable: Boolean): Boolean {
        val adapter = getAdapter(context) ?: return false
        if (!hasSecureSettingsPermission(context)) {
            Log.w(TAG, "尚未授予 WRITE_SECURE_SETTINGS 權限")
            return false
        }
        if (adapter.isEnabled == enable) return true

        return try {
            val result = if (enable) {
                val enableMethod = NfcAdapter::class.java.getMethod("enable")
                (enableMethod.invoke(adapter) as? Boolean) ?: true
            } else {
                try {
                    val disableMethod = NfcAdapter::class.java.getMethod("disable")
                    (disableMethod.invoke(adapter) as? Boolean) ?: true
                } catch (_: NoSuchMethodException) {
                    val disableBoolMethod = NfcAdapter::class.java.getMethod(
                        "disable",
                        Boolean::class.javaPrimitiveType
                    )
                    (disableBoolMethod.invoke(adapter, true) as? Boolean) ?: true
                }
            }
            NfcQuickTileService.requestTileUpdate(context)
            result
        } catch (e: Exception) {
            Log.e(TAG, "直接切換 NFC 失敗 (target=$enable)", e)
            false
        }
    }

    /** 一鍵反轉目前 NFC 狀態 */
    fun toggleNfc(context: Context): ToggleResult {
        val adapter = getAdapter(context) ?: return ToggleResult.NOT_SUPPORTED
        if (!hasSecureSettingsPermission(context)) return ToggleResult.NO_PERMISSION
        val targetOn = !adapter.isEnabled
        val ok = setNfcEnabled(context, targetOn)
        return when {
            !ok -> ToggleResult.FAILED
            targetOn -> ToggleResult.TURNED_ON
            else -> ToggleResult.TURNED_OFF
        }
    }
}
""")

    # 3.4 NfcQuickTileService.kt
    files[f"{pkg_path}/NfcQuickTileService.kt"] = with_pkg(r"""
package __PACKAGE_NAME__

import android.content.BroadcastReceiver
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.graphics.drawable.Icon
import android.nfc.NfcAdapter
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService
import android.widget.Toast
import androidx.core.content.ContextCompat

/**
 * 快捷方塊 1：頂端下拉一鍵開關 NFC。
 * 按一下直接切換硬體 NFC，絕不跳轉至系統 NFC 設定頁。
 */
class NfcQuickTileService : TileService() {

    companion object {
        fun requestTileUpdate(context: Context) {
            try {
                requestListeningState(
                    context,
                    ComponentName(context, NfcQuickTileService::class.java)
                )
            } catch (_: Exception) {
            }
        }
    }

    private var receiverRegistered = false

    private val nfcStateReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            if (intent?.action == NfcAdapter.ACTION_ADAPTER_STATE_CHANGED) {
                val state = intent.getIntExtra(
                    NfcAdapter.EXTRA_ADAPTER_STATE,
                    NfcAdapter.STATE_OFF
                )
                when (state) {
                    NfcAdapter.STATE_ON -> updateTileUi(isEnabled = true)
                    NfcAdapter.STATE_OFF -> updateTileUi(isEnabled = false)
                    NfcAdapter.STATE_TURNING_ON -> updateTileUi(isEnabled = true, transitionText = "開啟中…")
                    NfcAdapter.STATE_TURNING_OFF -> updateTileUi(isEnabled = false, transitionText = "關閉中…")
                }
            }
        }
    }

    override fun onStartListening() {
        super.onStartListening()
        if (!receiverRegistered) {
            val filter = IntentFilter(NfcAdapter.ACTION_ADAPTER_STATE_CHANGED)
            ContextCompat.registerReceiver(
                this,
                nfcStateReceiver,
                filter,
                ContextCompat.RECEIVER_NOT_EXPORTED
            )
            receiverRegistered = true
        }
        updateTileUi(NfcController.isNfcEnabled(this))
    }

    override fun onStopListening() {
        super.onStopListening()
        if (receiverRegistered) {
            try {
                unregisterReceiver(nfcStateReceiver)
            } catch (_: Exception) {
            }
            receiverRegistered = false
        }
    }

    override fun onClick() {
        super.onClick()
        if (!NfcController.isNfcSupported(this)) {
            Toast.makeText(this, "此裝置不支援 NFC", Toast.LENGTH_SHORT).show()
            return
        }
        if (!NfcController.hasSecureSettingsPermission(this)) {
            Toast.makeText(
                this,
                "尚未授權 NFC 直接開關，請先打開「Pixel 全能助手」執行 Shizuku 授權指令",
                Toast.LENGTH_LONG
            ).show()
            return
        }

        val targetOn = !NfcController.isNfcEnabled(this)
        // 先即時更新視覺狀態，讓點擊手感零延遲
        updateTileUi(isEnabled = targetOn, transitionText = if (targetOn) "開啟中…" else "關閉中…")
        val ok = NfcController.setNfcEnabled(this, targetOn)
        if (!ok) {
            updateTileUi(isEnabled = NfcController.isNfcEnabled(this))
            Toast.makeText(this, "切換 NFC 失敗，請重新確認授權狀態", Toast.LENGTH_SHORT).show()
        } else {
            updateTileUi(isEnabled = targetOn)
        }
    }

    private fun updateTileUi(isEnabled: Boolean, transitionText: String? = null) {
        val tile = qsTile ?: return
        tile.label = getString(R.string.tile_nfc_label)
        if (!NfcController.isNfcSupported(this)) {
            tile.state = Tile.STATE_UNAVAILABLE
            tile.subtitle = "不支援"
            tile.icon = Icon.createWithResource(this, R.drawable.ic_nfc_off)
        } else {
            tile.state = if (isEnabled) Tile.STATE_ACTIVE else Tile.STATE_INACTIVE
            tile.subtitle = transitionText ?: if (isEnabled) "已開啟" else "已關閉"
            tile.icon = Icon.createWithResource(
                this,
                if (isEnabled) R.drawable.ic_nfc_on else R.drawable.ic_nfc_off
            )
        }
        tile.updateTile()
    }
}
""")

    # 3.5 WalletMonitorService.kt & BootReceiver.kt
    files[f"{pkg_path}/WalletMonitorService.kt"] = with_pkg(r"""
package __PACKAGE_NAME__

import android.app.AppOpsManager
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
import android.os.Process
import android.provider.Settings
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat

/**
 * 功能 2：Google 錢包自動開關 NFC 監測服務（徹底免無障礙，台灣銀行 App 100% 相容）。
 *
 * 省電策略：
 * - 螢幕關閉（ACTION_SCREEN_OFF）時立即暫停輪詢，待機耗電趨近於 0。
 * - 螢幕亮起時僅進行超輕量本機 UsageEvents 查詢（間隔 550ms）。
 * - 內建防抖動延遲與指紋／系統彈窗白名單，結帳驗證時絕不誤關 NFC。
 */
class WalletMonitorService : Service() {

    companion object {
        private const val TAG = "WalletMonitorService"
        const val CHANNEL_ID = "wallet_monitor_channel"
        private const val NOTIF_ID = 2001
        private const val POLL_INTERVAL_MS = 550L

        @Volatile
        var isRunning: Boolean = false
            private set

        /** 觸發自動開啟 NFC 的錢包套件名稱 */
        private val WALLET_PACKAGES = setOf(
            "com.google.android.apps.walletnfcrel",
            "com.google.android.apps.nbu.paisa.user"
        )

        /** 結帳或驗證期間可能短暫覆蓋於上方的系統套件（不視為離開 Google 錢包） */
        private val TRANSIENT_IGNORED_PACKAGES = setOf(
            "com.android.systemui",
            "com.google.android.gms",
            "com.android.permissioncontroller",
            "com.google.android.permissioncontroller",
            "com.google.android.inputmethod.latin",
            "android"
        )

        fun hasUsageStatsPermission(context: Context): Boolean {
            return try {
                val appOps = context.getSystemService(Context.APP_OPS_SERVICE) as AppOpsManager
                val mode = appOps.unsafeCheckOpNoThrow(
                    AppOpsManager.OPSTR_GET_USAGE_STATS,
                    Process.myUid(),
                    context.packageName
                )
                mode == AppOpsManager.MODE_ALLOWED
            } catch (_: Exception) {
                false
            }
        }

        fun openUsageAccessSettings(context: Context) {
            try {
                context.startActivity(
                    Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                )
            } catch (_: Exception) {
            }
        }

        fun syncServiceState(context: Context) {
            val shouldRun = AppPrefs.isAutoWalletEnabled(context) &&
                hasUsageStatsPermission(context) &&
                NfcController.hasSecureSettingsPermission(context)
            if (shouldRun) {
                start(context)
            } else {
                stop(context)
            }
        }

        fun start(context: Context) {
            try {
                ContextCompat.startForegroundService(
                    context,
                    Intent(context, WalletMonitorService::class.java)
                )
            } catch (e: Exception) {
                Log.e(TAG, "啟動錢包監測服務失敗", e)
            }
        }

        fun stop(context: Context) {
            try {
                context.stopService(Intent(context, WalletMonitorService::class.java))
            } catch (_: Exception) {
            }
        }
    }

    private val handler = Handler(Looper.getMainLooper())
    private var isScreenInteractive = true
    private var isInWallet = false
    private var nfcTurnedOnByService = false
    private var lastEventTimestamp = 0L
    private var screenReceiverRegistered = false

    private val exitWalletRunnable = Runnable {
        if (!isInWallet) {
            val shouldTurnOff = AppPrefs.isForceOffOnExit(this) || nfcTurnedOnByService
            if (shouldTurnOff && NfcController.isNfcEnabled(this)) {
                NfcController.setNfcEnabled(this, false)
            }
            nfcTurnedOnByService = false
        }
    }

    private val pollRunnable = object : Runnable {
        override fun run() {
            if (!isScreenInteractive) return
            if (!AppPrefs.isAutoWalletEnabled(this@WalletMonitorService) ||
                !hasUsageStatsPermission(this@WalletMonitorService)
            ) {
                stopSelf()
                return
            }
            checkForegroundApp()
            handler.postDelayed(this, POLL_INTERVAL_MS)
        }
    }

    private val screenReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            when (intent?.action) {
                Intent.ACTION_SCREEN_OFF -> {
                    isScreenInteractive = false
                    handler.removeCallbacks(pollRunnable)
                    if (isInWallet && AppPrefs.isOffOnScreenOff(this@WalletMonitorService)) {
                        isInWallet = false
                        handler.removeCallbacks(exitWalletRunnable)
                        val shouldTurnOff = AppPrefs.isForceOffOnExit(this@WalletMonitorService) ||
                            nfcTurnedOnByService
                        if (shouldTurnOff && NfcController.isNfcEnabled(this@WalletMonitorService)) {
                            NfcController.setNfcEnabled(this@WalletMonitorService, false)
                        }
                        nfcTurnedOnByService = false
                    }
                }
                Intent.ACTION_SCREEN_ON, Intent.ACTION_USER_PRESENT -> {
                    isScreenInteractive = true
                    lastEventTimestamp = System.currentTimeMillis() - 1500L
                    handler.removeCallbacks(pollRunnable)
                    handler.post(pollRunnable)
                }
            }
        }
    }

    override fun onCreate() {
        super.onCreate()
        isRunning = true
        ensureNotificationChannel()
        val notification = buildSilentNotification()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            startForeground(NOTIF_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        } else {
            startForeground(NOTIF_ID, notification)
        }

        val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
        isScreenInteractive = pm.isInteractive
        lastEventTimestamp = System.currentTimeMillis() - 2000L

        val filter = IntentFilter().apply {
            addAction(Intent.ACTION_SCREEN_OFF)
            addAction(Intent.ACTION_SCREEN_ON)
            addAction(Intent.ACTION_USER_PRESENT)
        }
        ContextCompat.registerReceiver(this, screenReceiver, filter, ContextCompat.RECEIVER_NOT_EXPORTED)
        screenReceiverRegistered = true

        if (isScreenInteractive) {
            handler.post(pollRunnable)
        }
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (!AppPrefs.isAutoWalletEnabled(this) || !hasUsageStatsPermission(this)) {
            stopSelf()
            return START_NOT_STICKY
        }
        if (isScreenInteractive) {
            handler.removeCallbacks(pollRunnable)
            handler.post(pollRunnable)
        }
        return START_STICKY
    }

    override fun onDestroy() {
        isRunning = false
        handler.removeCallbacksAndMessages(null)
        if (screenReceiverRegistered) {
            try {
                unregisterReceiver(screenReceiver)
            } catch (_: Exception) {
            }
            screenReceiverRegistered = false
        }
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    private fun checkForegroundApp() {
        val usm = getSystemService(Context.USAGE_STATS_SERVICE) as? UsageStatsManager ?: return
        val now = System.currentTimeMillis()
        val start = (lastEventTimestamp - 200L).coerceAtLeast(now - 5000L)
        val events = try {
            usm.queryEvents(start, now)
        } catch (_: Exception) {
            return
        }

        val event = UsageEvents.Event()
        var latestResumedPkg: String? = null
        var latestResumedTs = lastEventTimestamp

        while (events.hasNextEvent()) {
            events.getNextEvent(event)
            if (event.eventType == UsageEvents.Event.ACTIVITY_RESUMED) {
                val pkg = event.packageName
                if (!pkg.isNullOrBlank() && event.timeStamp >= latestResumedTs) {
                    latestResumedPkg = pkg
                    latestResumedTs = event.timeStamp
                }
            }
        }

        if (latestResumedTs > lastEventTimestamp) {
            lastEventTimestamp = latestResumedTs
        }

        val currentPkg = latestResumedPkg ?: return

        if (currentPkg in WALLET_PACKAGES) {
            handler.removeCallbacks(exitWalletRunnable)
            if (!isInWallet) {
                isInWallet = true
                if (!NfcController.isNfcEnabled(this)) {
                    if (NfcController.setNfcEnabled(this, true)) {
                        nfcTurnedOnByService = true
                    }
                }
            }
        } else if (isInWallet && currentPkg !in TRANSIENT_IGNORED_PACKAGES) {
            isInWallet = false
            handler.removeCallbacks(exitWalletRunnable)
            val delay = AppPrefs.getExitDelayMs(this)
            if (delay <= 0L) {
                exitWalletRunnable.run()
            } else {
                handler.postDelayed(exitWalletRunnable, delay)
            }
        }
    }

    private fun ensureNotificationChannel() {
        val nm = getSystemService(NotificationManager::class.java) ?: return
        val channel = NotificationChannel(
            CHANNEL_ID,
            getString(R.string.wallet_channel_name),
            NotificationManager.IMPORTANCE_MIN
        ).apply {
            description = getString(R.string.wallet_channel_desc)
            setShowBadge(false)
            setSound(null, null)
            enableVibration(false)
        }
        nm.createNotificationChannel(channel)
    }

    private fun buildSilentNotification(): Notification {
        val openAppPi = PendingIntent.getActivity(
            this,
            2001,
            Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_nfc_on)
            .setContentTitle("Google 錢包 NFC 自動控制運作中")
            .setContentText("僅於亮屏時監測，可長按隱藏此靜默通知")
            .setOngoing(true)
            .setSilent(true)
            .setPriority(NotificationCompat.PRIORITY_MIN)
            .setContentIntent(openAppPi)
            .build()
    }
}
""")

    files[f"{pkg_path}/BootReceiver.kt"] = with_pkg(r"""
package __PACKAGE_NAME__

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/**
 * 開機或覆蓋更新完成後，自動恢復 Google 錢包監測服務與刷新 NFC 方塊。
 */
class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        val action = intent?.action ?: return
        if (action == Intent.ACTION_BOOT_COMPLETED || action == Intent.ACTION_MY_PACKAGE_REPLACED) {
            WalletMonitorService.syncServiceState(context)
            NfcQuickTileService.requestTileUpdate(context)
        }
    }
}
""")

    # 3.6 功能 3：IG 連拍靜音截圖（ScreenshotProjectionActivity, BurstScreenshotService, BurstScreenshotTileService）
    files[f"{pkg_path}/ScreenshotProjectionActivity.kt"] = with_pkg(r"""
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
import android.util.TypedValue
import android.view.Gravity
import android.widget.TextView
import android.widget.Toast
import androidx.core.content.ContextCompat

/**
 * 功能 3 極速授權代理視窗（v2.1.0 秒開版）：
 * - 直接繼承輕量原生 Activity（跳過 AppCompat 與動態主題載入）。
 * - 使用非透明極簡對話框主題，讓 SystemUI 在 16ms 內收到首幀並立刻收合下拉選單，
 *   徹底消除原本透明視窗造成的 3–5 秒逾時延遲。
 */
class ScreenshotProjectionActivity : Activity() {

    companion object {
        private const val REQ_PROJECTION = 3001
    }

    private var hasLaunchedPrompt = false

    override fun onCreate(savedInstanceState: Bundle?) {
        disableTransitions()
        super.onCreate(savedInstanceState)

        // 先檢查「顯示在其他應用程式上層」權限
        if (!Settings.canDrawOverlays(this)) {
            Toast.makeText(
                this,
                "請先允許「顯示在其他應用程式上層」以顯示迷你快門鈕",
                Toast.LENGTH_LONG
            ).show()
            try {
                startActivity(
                    Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName"))
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                )
            } catch (_: Exception) {
            }
            finish()
            return
        }

        // 繪製極簡不透明提示框，讓狀態列方塊展開動畫立刻完成不卡等
        val padH = dp(22)
        val padV = dp(16)
        val tv = TextView(this).apply {
            text = "正在準備連拍靜音截圖…"
            textSize = 15f
            gravity = Gravity.CENTER
            setPadding(padH, padV, padH, padV)
        }
        setContentView(tv)

        if (savedInstanceState == null && !hasLaunchedPrompt) {
            hasLaunchedPrompt = true
            window.decorView.post { launchCaptureConsent() }
        }
    }

    @Suppress("DEPRECATION")
    private fun launchCaptureConsent() {
        if (isFinishing || isDestroyed) return
        try {
            val manager = getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
            val captureIntent = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                manager.createScreenCaptureIntent(MediaProjectionConfig.createConfigForUserChoice())
            } else {
                manager.createScreenCaptureIntent()
            }
            startActivityForResult(captureIntent, REQ_PROJECTION)
        } catch (_: Exception) {
            Toast.makeText(this, "無法開啟截圖確認視窗", Toast.LENGTH_SHORT).show()
            finish()
        }
    }

    @Suppress("DEPRECATION")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == REQ_PROJECTION) {
            if (resultCode == RESULT_OK && data != null) {
                val serviceIntent = Intent(this, BurstScreenshotService::class.java).apply {
                    action = BurstScreenshotService.ACTION_START
                    putExtra(BurstScreenshotService.EXTRA_RESULT_CODE, resultCode)
                    putExtra(BurstScreenshotService.EXTRA_RESULT_DATA, data)
                }
                ContextCompat.startForegroundService(this, serviceIntent)
            } else {
                Toast.makeText(this, "已取消連拍截圖模式", Toast.LENGTH_SHORT).show()
            }
            finish()
        }
    }

    private fun disableTransitions() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            overrideActivityTransition(OVERRIDE_TRANSITION_OPEN, 0, 0)
            overrideActivityTransition(OVERRIDE_TRANSITION_CLOSE, 0, 0)
        } else {
            @Suppress("DEPRECATION")
            overridePendingTransition(0, 0)
        }
    }

    private fun dp(value: Int): Int =
        TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, value.toFloat(), resources.displayMetrics).toInt()
}
""")

    files[f"{pkg_path}/BurstScreenshotService.kt"] = with_pkg(r"""
package __PACKAGE_NAME__

import android.app.Activity
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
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
import android.os.Environment
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.VibrationEffect
import android.os.VibratorManager
import android.provider.MediaStore
import android.util.Log
import android.util.TypedValue
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.core.app.NotificationCompat
import androidx.core.content.IntentCompat
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicBoolean
import kotlin.math.abs

/**
 * 功能 3：IG 連拍靜音截圖服務（隨開隨停，平常 0 常駐）。
 * - 透過單一應用程式 MediaProjection 擷取畫面，浮動快門鈕與系統條不會入鏡。
 * - 直接靜默寫入 Pictures/Screenshots 相簿，完全無聲且無左下角系統預覽浮窗。
 */
class BurstScreenshotService : Service() {

    companion object {
        private const val TAG = "BurstScreenshotService"
        const val ACTION_START = "com.pixel.nfchelper.ACTION_BURST_START"
        const val ACTION_STOP = "com.pixel.nfchelper.ACTION_BURST_STOP"
        const val EXTRA_RESULT_CODE = "extra_result_code"
        const val EXTRA_RESULT_DATA = "extra_result_data"

        private const val CHANNEL_ID = "burst_screenshot_channel"
        private const val NOTIF_ID = 2002

        @Volatile
        var isRunning: Boolean = false
            private set

        fun stop(context: Context) {
            try {
                context.startService(
                    Intent(context, BurstScreenshotService::class.java).setAction(ACTION_STOP)
                )
            } catch (_: Exception) {
                try {
                    context.stopService(Intent(context, BurstScreenshotService::class.java))
                } catch (_: Exception) {
                }
            }
        }
    }

    private val mainHandler = Handler(Looper.getMainLooper())
    private val ioExecutor = Executors.newSingleThreadExecutor()
    private val isCapturing = AtomicBoolean(false)

    private var windowManager: WindowManager? = null
    private var floatingRoot: View? = null
    private var shutterButton: TextView? = null
    private var shutterBackground: GradientDrawable? = null

    private var mediaProjection: MediaProjection? = null
    private var imageReader: ImageReader? = null
    private var virtualDisplay: VirtualDisplay? = null
    private var captureWidth = 1080
    private var captureHeight = 2400

    private val projectionCallback = object : MediaProjection.Callback() {
        override fun onStop() {
            mainHandler.post {
                stopSelf()
            }
        }

        override fun onCapturedContentResize(width: Int, height: Int) {
            if (width > 0 && height > 0 && (width != captureWidth || height != captureHeight)) {
                mainHandler.post {
                    recreateSurface(width, height)
                }
            }
        }
    }

    override fun onCreate() {
        super.onCreate()
        windowManager = getSystemService(Context.WINDOW_SERVICE) as WindowManager
        ensureNotificationChannel()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            stopSelf()
            return START_NOT_STICKY
        }

        val resultCode = intent?.getIntExtra(EXTRA_RESULT_CODE, Activity.RESULT_CANCELED)
            ?: Activity.RESULT_CANCELED
        val resultData = intent?.let {
            IntentCompat.getParcelableExtra(it, EXTRA_RESULT_DATA, Intent::class.java)
        }

        if (resultCode != Activity.RESULT_OK || resultData == null) {
            stopSelf()
            return START_NOT_STICKY
        }

        startForeground(
            NOTIF_ID,
            buildNotification(),
            ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION
        )
        isRunning = true
        BurstScreenshotTileService.requestTileUpdate(this)

        releaseProjectionResources()
        val ok = setupMediaProjection(resultCode, resultData)
        if (!ok) {
            Toast.makeText(this, "無法啟動連拍截圖工作階段", Toast.LENGTH_SHORT).show()
            stopSelf()
            return START_NOT_STICKY
        }

        showFloatingShutter()
        Toast.makeText(this, "連拍靜音快門已就緒！點圓鈕即無聲存圖", Toast.LENGTH_SHORT).show()
        return START_NOT_STICKY
    }

    override fun onDestroy() {
        isRunning = false
        BurstScreenshotTileService.requestTileUpdate(this)
        removeFloatingShutter()
        releaseProjectionResources()
        ioExecutor.shutdown()
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    private fun setupMediaProjection(resultCode: Int, data: Intent): Boolean {
        return try {
            val manager = getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
            val projection = manager.getMediaProjection(resultCode, data) ?: return false
            mediaProjection = projection
            // Android 14+ 規定必須先註冊 Callback 再建立 VirtualDisplay
            projection.registerCallback(projectionCallback, mainHandler)

            val bounds = windowManager?.currentWindowMetrics?.bounds
            captureWidth = (bounds?.width() ?: 1080).coerceAtLeast(360)
            captureHeight = (bounds?.height() ?: 2400).coerceAtLeast(640)
            val density = resources.displayMetrics.densityDpi

            imageReader = ImageReader.newInstance(
                captureWidth,
                captureHeight,
                PixelFormat.RGBA_8888,
                2
            )
            virtualDisplay = projection.createVirtualDisplay(
                "PixelBurstCapture",
                captureWidth,
                captureHeight,
                density,
                DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
                imageReader!!.surface,
                null,
                mainHandler
            )
            true
        } catch (e: Exception) {
            Log.e(TAG, "初始化 MediaProjection 失敗", e)
            false
        }
    }

    private fun recreateSurface(newW: Int, newH: Int) {
        val vd = virtualDisplay ?: return
        try {
            captureWidth = newW
            captureHeight = newH
            val oldReader = imageReader
            val newReader = ImageReader.newInstance(newW, newH, PixelFormat.RGBA_8888, 2)
            vd.resize(newW, newH, resources.displayMetrics.densityDpi)
            vd.surface = newReader.surface
            imageReader = newReader
            oldReader?.close()
        } catch (e: Exception) {
            Log.w(TAG, "重新調整擷取解析度失敗", e)
        }
    }

    private fun showFloatingShutter() {
        removeFloatingShutter()
        val wm = windowManager ?: return

        val container = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
        }

        // 上方迷你關閉鈕
        val closeBg = GradientDrawable().apply {
            shape = GradientDrawable.OVAL
            setColor(Color.argb(175, 32, 32, 32))
            setStroke(dp(1), Color.argb(160, 255, 255, 255))
        }
        val btnClose = TextView(this).apply {
            text = "✕"
            textSize = 11f
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER
            background = closeBg
            setOnClickListener { stopSelf() }
        }
        val closeSize = dp(24)
        container.addView(btnClose, LinearLayout.LayoutParams(closeSize, closeSize).apply {
            bottomMargin = dp(6)
        })

        // 主迷你半透明快門鈕
        val normalBg = GradientDrawable().apply {
            shape = GradientDrawable.OVAL
            setColor(Color.argb(165, 24, 24, 28))
            setStroke(dp(3), Color.argb(230, 255, 255, 255))
        }
        shutterBackground = normalBg

        val btnShutter = TextView(this).apply {
            text = "拍"
            textSize = 16f
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER
            background = normalBg
        }
        shutterButton = btnShutter

        val shutterSize = dp(52)
        container.addView(btnShutter, LinearLayout.LayoutParams(shutterSize, shutterSize))

        val bounds = wm.currentWindowMetrics.bounds
        val params = WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = bounds.width() - dp(72)
            y = (bounds.height() * 0.56f).toInt()
        }

        // 支援拖曳與點擊：微小位移視為點擊快門，滑動超過門檻則自由移動位置
        var initialX = 0
        var initialY = 0
        var initialTouchX = 0f
        var initialTouchY = 0f
        var moved = false
        val touchSlop = dp(8)

        btnShutter.setOnTouchListener { _, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    initialX = params.x
                    initialY = params.y
                    initialTouchX = event.rawX
                    initialTouchY = event.rawY
                    moved = false
                    true
                }
                MotionEvent.ACTION_MOVE -> {
                    val dx = (event.rawX - initialTouchX).toInt()
                    val dy = (event.rawY - initialTouchY).toInt()
                    if (abs(dx) > touchSlop || abs(dy) > touchSlop) {
                        moved = true
                    }
                    if (moved) {
                        params.x = initialX + dx
                        params.y = initialY + dy
                        try {
                            wm.updateViewLayout(container, params)
                        } catch (_: Exception) {
                        }
                    }
                    true
                }
                MotionEvent.ACTION_UP -> {
                    if (!moved) {
                        captureSingleShot()
                    }
                    true
                }
                else -> false
            }
        }

        try {
            wm.addView(container, params)
            floatingRoot = container
        } catch (e: Exception) {
            Log.e(TAG, "顯示浮動快門鈕失敗", e)
            Toast.makeText(this, "無法顯示浮動快門鈕，請檢查懸浮窗權限", Toast.LENGTH_LONG).show()
            stopSelf()
        }
    }

    private fun captureSingleShot() {
        val reader = imageReader ?: return
        if (!isCapturing.compareAndSet(false, true)) return

        val image: Image? = try {
            reader.acquireLatestImage()
        } catch (_: Exception) {
            null
        }

        if (image == null) {
            // 若畫面剛啟動尚未刷新影格，短暫重試一次
            mainHandler.postDelayed({
                val retryImg = try {
                    imageReader?.acquireLatestImage()
                } catch (_: Exception) {
                    null
                }
                if (retryImg != null) {
                    processAndSaveImage(retryImg)
                } else {
                    isCapturing.set(false)
                    flashFeedback(success = false)
                }
            }, 90L)
            return
        }

        processAndSaveImage(image)
    }

    private fun processAndSaveImage(image: Image) {
        val bitmap = try {
            imageToBitmap(image)
        } catch (e: Exception) {
            Log.e(TAG, "影像轉換失敗", e)
            null
        } finally {
            try {
                image.close()
            } catch (_: Exception) {
            }
        }

        if (bitmap == null) {
            isCapturing.set(false)
            flashFeedback(success = false)
            return
        }

        // 立刻給予微弱震動與閃綠框視覺回饋，實際存檔在背景執行緒完成
        vibrateSubtle()
        flashFeedback(success = true)

        ioExecutor.execute {
            val saved = saveBitmapToScreenshots(bitmap)
            bitmap.recycle()
            isCapturing.set(false)
            if (!saved) {
                mainHandler.post {
                    Toast.makeText(this, "截圖存檔失敗", Toast.LENGTH_SHORT).show()
                }
            }
        }
    }

    private fun imageToBitmap(image: Image): Bitmap {
        val width = image.width
        val height = image.height
        val plane = image.planes[0]
        val buffer = plane.buffer
        val pixelStride = plane.pixelStride
        val rowStride = plane.rowStride
        val rowPadding = rowStride - pixelStride * width
        val fullWidth = width + rowPadding / pixelStride

        val rawBitmap = Bitmap.createBitmap(fullWidth, height, Bitmap.Config.ARGB_8888)
        rawBitmap.copyPixelsFromBuffer(buffer)
        if (fullWidth == width) return rawBitmap

        val cropped = Bitmap.createBitmap(rawBitmap, 0, 0, width, height)
        rawBitmap.recycle()
        return cropped
    }

    private fun saveBitmapToScreenshots(bitmap: Bitmap): Boolean {
        val stamp = SimpleDateFormat("yyyyMMdd_HHmmss_SSS", Locale.US).format(Date())
        val fileName = "IG_Burst_$stamp.png"
        val values = ContentValues().apply {
            put(MediaStore.Images.Media.DISPLAY_NAME, fileName)
            put(MediaStore.Images.Media.MIME_TYPE, "image/png")
            put(
                MediaStore.Images.Media.RELATIVE_PATH,
                "${Environment.DIRECTORY_PICTURES}/Screenshots"
            )
            put(MediaStore.Images.Media.IS_PENDING, 1)
        }

        val resolver = contentResolver
        val uri = resolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values) ?: return false
        return try {
            resolver.openOutputStream(uri)?.use { out ->
                bitmap.compress(Bitmap.CompressFormat.PNG, 100, out)
            } ?: return false
            values.clear()
            values.put(MediaStore.Images.Media.IS_PENDING, 0)
            resolver.update(uri, values, null, null)
            true
        } catch (e: Exception) {
            Log.e(TAG, "寫入 MediaStore 失敗", e)
            try {
                resolver.delete(uri, null, null)
            } catch (_: Exception) {
            }
            false
        }
    }

    private fun flashFeedback(success: Boolean) {
        val bg = shutterBackground ?: return
        val strokeColor = if (success) Color.rgb(76, 217, 100) else Color.rgb(255, 149, 0)
        bg.setStroke(dp(4), strokeColor)
        shutterButton?.text = if (success) "✓" else "…"
        mainHandler.postDelayed({
            shutterBackground?.setStroke(dp(3), Color.argb(230, 255, 255, 255))
            shutterButton?.text = "拍"
        }, 220L)
    }

    private fun vibrateSubtle() {
        try {
            val vm = getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as VibratorManager
            vm.defaultVibrator.vibrate(
                VibrationEffect.createOneShot(16L, VibrationEffect.DEFAULT_AMPLITUDE)
            )
        } catch (_: Exception) {
        }
    }

    private fun removeFloatingShutter() {
        val view = floatingRoot ?: return
        try {
            windowManager?.removeView(view)
        } catch (_: Exception) {
        }
        floatingRoot = null
        shutterButton = null
        shutterBackground = null
    }

    private fun releaseProjectionResources() {
        try {
            virtualDisplay?.release()
        } catch (_: Exception) {
        }
        virtualDisplay = null

        try {
            imageReader?.close()
        } catch (_: Exception) {
        }
        imageReader = null

        try {
            mediaProjection?.unregisterCallback(projectionCallback)
            mediaProjection?.stop()
        } catch (_: Exception) {
        }
        mediaProjection = null
    }

    private fun ensureNotificationChannel() {
        val nm = getSystemService(NotificationManager::class.java) ?: return
        val channel = NotificationChannel(
            CHANNEL_ID,
            getString(R.string.burst_channel_name),
            NotificationManager.IMPORTANCE_LOW
        ).apply {
            description = getString(R.string.burst_channel_desc)
            setSound(null, null)
            enableVibration(false)
            setShowBadge(false)
        }
        nm.createNotificationChannel(channel)
    }

    private fun buildNotification(): Notification {
        val stopIntent = Intent(this, BurstScreenshotService::class.java).setAction(ACTION_STOP)
        val stopPi = PendingIntent.getService(
            this,
            2002,
            stopIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_screenshot_burst)
            .setContentTitle("IG 連拍靜音截圖待命中")
            .setContentText("點擊浮動圓鈕即無聲存圖；點此處或 ✕ 結束並恢復 0 常駐")
            .setOngoing(true)
            .setSilent(true)
            .addAction(0, "結束連拍", stopPi)
            .setContentIntent(stopPi)
            .build()
    }

    private fun dp(value: Int): Int =
        TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, value.toFloat(), resources.displayMetrics).toInt()
}
""")

    files[f"{pkg_path}/BurstScreenshotTileService.kt"] = with_pkg(r"""
package __PACKAGE_NAME__

import android.app.PendingIntent
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.graphics.drawable.Icon
import android.os.Build
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService
import android.util.Log

/**
 * 快捷方塊 2（v2.1.0 秒開版）：
 * 一鍵啟動或停止「IG 連拍靜音截圖模式」，搭配 FastLaunch 非透明代理視窗，消除 3-5 秒延遲。
 */
class BurstScreenshotTileService : TileService() {

    companion object {
        fun requestTileUpdate(context: Context) {
            try {
                requestListeningState(
                    context,
                    ComponentName(context, BurstScreenshotTileService::class.java)
                )
            } catch (_: Exception) {
            }
        }
    }

    override fun onStartListening() {
        super.onStartListening()
        val tile = qsTile ?: return
        val running = BurstScreenshotService.isRunning
        tile.label = getString(R.string.tile_screenshot_label)
        tile.subtitle = if (running) "連拍中（點此關閉）" else "靜音無預覽"
        tile.icon = Icon.createWithResource(this, R.drawable.ic_screenshot_burst)
        tile.state = if (running) Tile.STATE_ACTIVE else Tile.STATE_INACTIVE
        tile.updateTile()
    }

    override fun onClick() {
        super.onClick()
        if (BurstScreenshotService.isRunning) {
            BurstScreenshotService.stop(this)
            qsTile?.apply {
                state = Tile.STATE_INACTIVE
                subtitle = "已關閉"
                updateTile()
            }
            return
        }

        val intent = Intent(this, ScreenshotProjectionActivity::class.java).apply {
            addFlags(
                Intent.FLAG_ACTIVITY_NEW_TASK or
                    Intent.FLAG_ACTIVITY_CLEAR_TOP or
                    Intent.FLAG_ACTIVITY_NO_ANIMATION
            )
        }
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                val pendingIntent = PendingIntent.getActivity(
                    this,
                    1003,
                    intent,
                    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
                )
                startActivityAndCollapse(pendingIntent)
            } else {
                @Suppress("DEPRECATION")
                startActivityAndCollapse(intent)
            }
        } catch (e: Exception) {
            Log.e("BurstTile", "啟動連拍截圖方塊失敗", e)
        }
    }
}
""")

    # 3.7 功能 4：Niagara 自由小窗／氣泡雙模式啟動器
    files[f"{pkg_path}/BubbleManager.kt"] = with_pkg(r"""
package __PACKAGE_NAME__

import android.Manifest
import android.app.ActivityOptions
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.ActivityInfo
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Rect
import android.graphics.drawable.Drawable
import android.os.Build
import android.provider.Settings
import android.util.Log
import android.view.WindowManager
import android.widget.Toast
import androidx.core.app.NotificationCompat
import androidx.core.app.Person
import androidx.core.content.pm.ShortcutInfoCompat
import androidx.core.content.pm.ShortcutManagerCompat
import androidx.core.graphics.drawable.IconCompat

/**
 * 功能 4（v2.1.0 雙模式升級）：Niagara 自由浮動小窗（Freeform）＋對話氣泡（Bubbles）啟動器。
 *
 * - 自動辨識 Brave、Chrome、Instagram、Threads、YouTube、Google 計算機等 singleTask 應用程式，
 *   預設改用 Pixel 原生自由浮動小窗（Freeform），不再被系統強制彈回全螢幕。
 * - 內建一鍵解鎖 Pixel 原生 Freeform 系統開關（沿用 WRITE_SECURE_SETTINGS，免無障礙、相容銀行 App）。
 */
object BubbleManager {
    private const val TAG = "BubbleManager"
    const val CHANNEL_ID = "niagara_app_bubbles_channel"
    const val ACTION_LAUNCH_BUBBLE = "com.pixel.nfchelper.ACTION_LAUNCH_BUBBLE"
    const val EXTRA_TARGET_PACKAGE = "extra_target_package"
    const val EXTRA_LAUNCH_MODE = "extra_launch_mode"

    private const val WINDOWING_MODE_FREEFORM = 5

    /** 常見於啟動跳板內部寫死 singleTask 的主流 App（系統禁止塞入公開對話氣泡） */
    private val KNOWN_BUBBLE_RESTRICTED_PACKAGES = setOf(
        "com.android.chrome",
        "com.brave.browser",
        "org.mozilla.firefox",
        "com.microsoft.emmx",
        "com.opera.browser",
        "com.vivaldi.browser",
        "com.instagram.android",
        "com.instagram.barcelona",
        "com.google.android.youtube",
        "com.google.android.calculator",
        "com.google.android.apps.maps",
        "com.spotify.music"
    )

    enum class FreeformUnlockResult {
        ALREADY_UNLOCKED,
        SUCCESS_NEED_REBOOT,
        NO_SECURE_PERMISSION,
        NEED_MANUAL_SHELL
    }

    data class AppEntry(
        val packageName: String,
        val label: String,
        val isBubbleRestricted: Boolean
    )

    /** 檢查 Pixel 系統是否已解鎖原生「自由浮動小窗（Freeform）」 */
    fun isFreeformUnlocked(context: Context): Boolean {
        return try {
            val cr = context.contentResolver
            val freeform = Settings.Global.getInt(cr, "enable_freeform_support", 0)
            val resizable = Settings.Global.getInt(cr, "force_resizable_activities", 0)
            freeform == 1 && resizable == 1
        } catch (_: Exception) {
            false
        }
    }

    /** 透過現有 WRITE_SECURE_SETTINGS 權限一鍵解鎖 Pixel 原生自由小窗（需重開機一次生效） */
    fun unlockFreeformSupport(context: Context): FreeformUnlockResult {
        if (isFreeformUnlocked(context)) return FreeformUnlockResult.ALREADY_UNLOCKED
        if (!NfcController.hasSecureSettingsPermission(context)) {
            return FreeformUnlockResult.NO_SECURE_PERMISSION
        }
        return try {
            val cr = context.contentResolver
            Settings.Global.putInt(cr, "enable_freeform_support", 1)
            Settings.Global.putInt(cr, "force_resizable_activities", 1)
            try {
                Settings.Global.putInt(cr, "enable_non_resizable_multi_window", 1)
            } catch (_: Exception) {
            }
            if (isFreeformUnlocked(context)) {
                FreeformUnlockResult.SUCCESS_NEED_REBOOT
            } else {
                FreeformUnlockResult.NEED_MANUAL_SHELL
            }
        } catch (e: SecurityException) {
            Log.w(TAG, "系統限制寫入全域自由視窗參數，需改由 aShell 執行", e)
            FreeformUnlockResult.NEED_MANUAL_SHELL
        } catch (e: Exception) {
            Log.e(TAG, "解鎖自由視窗失敗", e)
            FreeformUnlockResult.NEED_MANUAL_SHELL
        }
    }

    /** 偵測指定 App 是否屬於 singleTask / 禁止內嵌進公開對話氣泡的類型 */
    fun isBubbleRestrictedApp(context: Context, packageName: String): Boolean {
        if (packageName in KNOWN_BUBBLE_RESTRICTED_PACKAGES) return true
        return try {
            val pm = context.packageManager
            val launchIntent = pm.getLaunchIntentForPackage(packageName) ?: return false
            val resolveInfo = pm.resolveActivity(launchIntent, 0) ?: return false
            val launchMode = resolveInfo.activityInfo?.launchMode ?: ActivityInfo.LAUNCH_MULTIPLE
            launchMode >= ActivityInfo.LAUNCH_SINGLE_TASK
        } catch (_: Exception) {
            false
        }
    }

    /** 取得該 App 實際採用的開啟模式（若使用者未手動覆寫，依 singleTask 自動選擇最佳模式） */
    fun getEffectiveLaunchMode(context: Context, packageName: String): String {
        AppPrefs.getSavedAppLaunchMode(context, packageName)?.let { return it }
        return if (isBubbleRestrictedApp(context, packageName)) {
            AppPrefs.MODE_FREEFORM
        } else {
            AppPrefs.MODE_BUBBLE
        }
    }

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

    /** 列出裝置中所有可啟動的第三方／系統應用程式（排除自身），並自動標記 singleTask 限制 */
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
            val launchMode = info.activityInfo?.launchMode ?: ActivityInfo.LAUNCH_MULTIPLE
            val restricted = pkg in KNOWN_BUBBLE_RESTRICTED_PACKAGES ||
                launchMode >= ActivityInfo.LAUNCH_SINGLE_TASK
            list.add(AppEntry(pkg, label, restricted))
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

    /** 智慧雙模式啟動入口：自動依設定以「自由浮動小窗」或「對話氣泡」開啟指定 App */
    fun launchAppSmart(context: Context, targetPackage: String, forcedMode: String? = null): Boolean {
        val mode = forcedMode ?: getEffectiveLaunchMode(context, targetPackage)
        return if (mode == AppPrefs.MODE_FREEFORM) {
            launchAppInFreeform(context, targetPackage)
        } else {
            launchAppInBubble(context, targetPackage)
        }
    }

    /** 以 Pixel 原生自由浮動小窗（Freeform）開啟指定 App（支援 Brave / Chrome / IG / Threads / YT / 計算機） */
    fun launchAppInFreeform(context: Context, targetPackage: String): Boolean {
        val pm = context.packageManager
        val launchIntent = pm.getLaunchIntentForPackage(targetPackage)
        if (launchIntent == null) {
            Toast.makeText(context, "找不到此應用程式，可能已移除", Toast.LENGTH_SHORT).show()
            return false
        }

        if (!isFreeformUnlocked(context)) {
            Toast.makeText(
                context,
                "請先在「Pixel 全能助手」點「解鎖自由小窗」並重開機一次以啟用小窗",
                Toast.LENGTH_LONG
            ).show()
        }

        val wm = context.getSystemService(Context.WINDOW_SERVICE) as WindowManager
        val screen = wm.currentWindowMetrics.bounds
        val winW = (screen.width() * 0.84f).toInt().coerceAtLeast(360)
        val winH = (screen.height() * 0.62f).toInt().coerceAtLeast(480)
        val left = (screen.width() - winW) / 2
        val top = ((screen.height() - winH) * 0.35f).toInt().coerceAtLeast(80)
        val launchBounds = Rect(left, top, left + winW, top + winH)

        val options = ActivityOptions.makeBasic().apply {
            setLaunchBounds(launchBounds)
        }
        try {
            val method = ActivityOptions::class.java.getMethod(
                "setLaunchWindowingMode",
                Int::class.javaPrimitiveType
            )
            method.invoke(options, WINDOWING_MODE_FREEFORM)
        } catch (_: Throwable) {
            // 若系統版本限制隱藏方法，仍保留 launchBounds；解鎖自由視窗重開機後亦可從多工頁選「自由格式」
        }

        launchIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        return try {
            context.startActivity(launchIntent, options.toBundle())
            true
        } catch (e: Exception) {
            Log.e(TAG, "以自由小窗開啟 App 失敗", e)
            try {
                context.startActivity(launchIntent)
                true
            } catch (_: Exception) {
                false
            }
        }
    }

    /** 立即以系統對話氣泡開啟指定 App（適用非 singleTask 的 App） */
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

    /** 將指定 App 的「小窗／氣泡捷徑」直接釘選到 Niagara Launcher（或桌面） */
    fun pinBubbleShortcutToLauncher(context: Context, targetPackage: String) {
        if (!ShortcutManagerCompat.isRequestPinShortcutSupported(context)) {
            Toast.makeText(context, "目前啟動器不支援釘選桌面捷徑", Toast.LENGTH_SHORT).show()
            return
        }

        val appLabel = getAppLabel(context, targetPackage)
        val mode = getEffectiveLaunchMode(context, targetPackage)
        val prefix = if (mode == AppPrefs.MODE_FREEFORM) "小窗" else "氣泡"
        val iconCompat = createAppIconCompat(context, targetPackage)

        val proxyIntent = Intent(context, BubbleLaunchProxyActivity::class.java).apply {
            action = ACTION_LAUNCH_BUBBLE
            putExtra(EXTRA_TARGET_PACKAGE, targetPackage)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NO_ANIMATION)
        }

        val pinShortcut = ShortcutInfoCompat.Builder(context, "pin_bubble_$targetPackage")
            .setShortLabel("$prefix・$appLabel")
            .setIcon(iconCompat)
            .setIntent(proxyIntent)
            .build()

        val requested = ShortcutManagerCompat.requestPinShortcut(context, pinShortcut, null)
        if (requested) {
            Toast.makeText(context, "已送出「$prefix・$appLabel」捷徑至桌面／Niagara", Toast.LENGTH_SHORT).show()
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

    files[f"{pkg_path}/BubbleLaunchProxyActivity.kt"] = with_pkg(r"""
package __PACKAGE_NAME__

import android.app.Activity
import android.os.Build
import android.os.Bundle
import android.util.TypedValue
import android.view.Gravity
import android.widget.TextView

/**
 * 極速小窗／氣泡啟動代理（v2.1.0 秒開版）：
 * 採用輕量原生 Activity＋非透明極簡視窗，確保從 Niagara 捷徑或狀態列方塊觸發時
 * 毫秒級收合狀態列並立即展開目標 App，完全不觸發 3–5 秒動畫逾時。
 */
class BubbleLaunchProxyActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        disableTransitions()
        super.onCreate(savedInstanceState)

        val targetPkg = intent?.getStringExtra(BubbleManager.EXTRA_TARGET_PACKAGE)
        val forcedMode = intent?.getStringExtra(BubbleManager.EXTRA_LAUNCH_MODE)
        if (targetPkg.isNullOrBlank()) {
            finish()
            return
        }

        val padH = dp(20)
        val padV = dp(14)
        setContentView(TextView(this).apply {
            text = "正在開啟…"
            textSize = 14f
            gravity = Gravity.CENTER
            setPadding(padH, padV, padH, padV)
        })

        window.decorView.post {
            BubbleManager.launchAppSmart(this, targetPkg, forcedMode)
            finish()
        }
    }

    private fun disableTransitions() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            overrideActivityTransition(OVERRIDE_TRANSITION_OPEN, 0, 0)
            overrideActivityTransition(OVERRIDE_TRANSITION_CLOSE, 0, 0)
        } else {
            @Suppress("DEPRECATION")
            overridePendingTransition(0, 0)
        }
    }

    private fun dp(value: Int): Int =
        TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, value.toFloat(), resources.displayMetrics).toInt()
}
""")

    files[f"{pkg_path}/BubbleHostActivity.kt"] = with_pkg(r"""
package __PACKAGE_NAME__

import android.app.NotificationManager
import android.content.Intent
import android.os.Bundle
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import com.google.android.material.button.MaterialButton

/**
 * 對話氣泡容器視窗：負責將支援內嵌的目標 App 載入到系統對話氣泡中，
 * 若目標 App 宣告 singleTask 被系統彈出，亦提供改以自由小窗開啟的按鈕。
 */
class BubbleHostActivity : AppCompatActivity() {

    private var targetPkg: String? = null
    private var launchedOnce = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_bubble_host)

        targetPkg = intent?.getStringExtra(BubbleManager.EXTRA_TARGET_PACKAGE)
        val pkg = targetPkg
        if (pkg.isNullOrBlank()) {
            finish()
            return
        }

        val label = BubbleManager.getAppLabel(this, pkg)
        findViewById<TextView>(R.id.tvBubbleAppTitle).text = "$label（氣泡容器）"

        findViewById<MaterialButton>(R.id.btnReopenInBubble).setOnClickListener {
            launchEmbedded(pkg)
        }

        findViewById<MaterialButton>(R.id.btnOpenFreeform).setOnClickListener {
            BubbleManager.launchAppInFreeform(this, pkg)
        }

        findViewById<MaterialButton>(R.id.btnCloseBubble).setOnClickListener {
            val nm = getSystemService(NotificationManager::class.java)
            nm?.cancel(BubbleManager.getNotificationIdForPackage(pkg))
            finish()
        }

        if (savedInstanceState == null && !launchedOnce) {
            launchedOnce = true
            launchEmbedded(pkg)
        }
    }

    private fun launchEmbedded(pkg: String) {
        val rawLaunch = packageManager.getLaunchIntentForPackage(pkg)
        if (rawLaunch == null) {
            Toast.makeText(this, "找不到該應用程式", Toast.LENGTH_SHORT).show()
            return
        }

        // 移除 FLAG_ACTIVITY_NEW_TASK 讓非 singleTask 的 App 盡可能嵌在氣泡任務內
        val embedIntent = Intent(rawLaunch).apply {
            flags = flags and Intent.FLAG_ACTIVITY_NEW_TASK.inv()
            flags = flags and Intent.FLAG_ACTIVITY_CLEAR_TASK.inv()
        }
        try {
            startActivity(embedIntent)
        } catch (_: Exception) {
            Toast.makeText(this, "無法於氣泡內嵌開啟，改以標準方式開啟", Toast.LENGTH_SHORT).show()
            try {
                startActivity(rawLaunch)
            } catch (_: Exception) {
            }
        }
    }
}
""")

    files[f"{pkg_path}/BubbleLauncherTileService.kt"] = with_pkg(r"""
package __PACKAGE_NAME__

import android.app.AlertDialog
import android.app.PendingIntent
import android.content.Intent
import android.graphics.drawable.Icon
import android.os.Build
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService
import android.util.Log

/**
 * 快捷方塊 3（v2.1.0 秒開版）：
 * 改用 TileService.showDialog() 直接於狀態列上方 0.05 秒瞬間彈出常用清單，
 * 徹底擺脫原本啟動透明 Activity 所造成的 3–5 秒延遲。
 */
class BubbleLauncherTileService : TileService() {

    override fun onStartListening() {
        super.onStartListening()
        val tile = qsTile ?: return
        tile.label = getString(R.string.tile_bubble_label)
        tile.subtitle = if (BubbleManager.isFreeformUnlocked(this)) "小窗／氣泡" else "快速啟動"
        tile.icon = Icon.createWithResource(this, R.drawable.ic_bubble_launcher)
        tile.state = Tile.STATE_INACTIVE
        tile.updateTile()
    }

    override fun onClick() {
        super.onClick()
        val favorites = AppPrefs.getBubbleFavoritePackages(this)
        val builder = AlertDialog.Builder(this, android.R.style.Theme_DeviceDefault_Dialog_Alert)
            .setTitle("小窗／氣泡快速啟動")
            .setNegativeButton("關閉", null)
            .setNeutralButton("管理清單") { _, _ ->
                openActivityAndCollapse(
                    Intent(this, MainActivity::class.java).apply {
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
                    },
                    1004
                )
            }

        if (favorites.isEmpty()) {
            builder.setMessage("尚未加入任何常用 App。\n請點下方「管理清單」挑選您想以小窗或氣泡開啟的 App。")
        } else {
            val items = favorites.map { pkg ->
                val label = BubbleManager.getAppLabel(this, pkg)
                val mode = BubbleManager.getEffectiveLaunchMode(this, pkg)
                val modeTag = if (mode == AppPrefs.MODE_FREEFORM) "自由小窗" else "對話氣泡"
                "$label  [$modeTag]"
            }.toTypedArray()

            builder.setItems(items) { dialog, which ->
                dialog.dismiss()
                val pkg = favorites[which]
                val mode = BubbleManager.getEffectiveLaunchMode(this, pkg)
                val proxyIntent = Intent(this, BubbleLaunchProxyActivity::class.java).apply {
                    action = BubbleManager.ACTION_LAUNCH_BUBBLE
                    putExtra(BubbleManager.EXTRA_TARGET_PACKAGE, pkg)
                    putExtra(BubbleManager.EXTRA_LAUNCH_MODE, mode)
                    addFlags(
                        Intent.FLAG_ACTIVITY_NEW_TASK or
                            Intent.FLAG_ACTIVITY_CLEAR_TOP or
                            Intent.FLAG_ACTIVITY_NO_ANIMATION
                    )
                }
                openActivityAndCollapse(proxyIntent, 1010 + which)
            }
        }

        try {
            showDialog(builder.create())
        } catch (e: Exception) {
            Log.e("BubbleTile", "顯示小窗快速啟動面板失敗", e)
        }
    }

    private fun openActivityAndCollapse(intent: Intent, requestCode: Int) {
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                val pendingIntent = PendingIntent.getActivity(
                    this, requestCode, intent,
                    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
                )
                startActivityAndCollapse(pendingIntent)
            } else {
                @Suppress("DEPRECATION")
                startActivityAndCollapse(intent)
            }
        } catch (e: Exception) {
            Log.e("BubbleTile", "開啟目標視窗失敗", e)
        }
    }
}
""")

    # 3.8 MainActivity.kt
    files[f"{pkg_path}/MainActivity.kt"] = with_pkg(r"""
package __PACKAGE_NAME__

import android.Manifest
import android.app.StatusBarManager
import android.content.ClipData
import android.content.ClipboardManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.graphics.drawable.Icon
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.view.Gravity
import android.view.View
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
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
 * Pixel 全能助手 v2.1.0 主控台：
 * 整合四大模組（NFC 一鍵方塊、IG 連拍靜音截圖、Niagara 自由小窗／氣泡、Google 錢包自動 NFC）。
 */
class MainActivity : AppCompatActivity() {

    private lateinit var tvNfcState: TextView
    private lateinit var tvSecurePermBadge: TextView
    private lateinit var btnToggleNfc: MaterialButton
    private lateinit var btnAddNfcTile: MaterialButton
    private lateinit var btnCopyAdbCmd: MaterialButton
    private lateinit var btnOpenAppInfo: MaterialButton

    private lateinit var tvBurstStatusBadge: TextView
    private lateinit var btnStartStopBurst: MaterialButton
    private lateinit var btnAddBurstTile: MaterialButton

    private lateinit var tvBubbleStatusBadge: TextView
    private lateinit var tvFreeformBadge: TextView
    private lateinit var btnUnlockFreeform: MaterialButton
    private lateinit var btnEnableBubblePerm: MaterialButton
    private lateinit var btnAddBubbleApp: MaterialButton
    private lateinit var btnAddBubbleTile: MaterialButton
    private lateinit var bubbleAppsContainer: LinearLayout
    private lateinit var tvBubbleEmptyHint: TextView

    private lateinit var tvWalletStatusBadge: TextView
    private lateinit var switchAutoWallet: MaterialSwitch
    private lateinit var switchForceOffExit: MaterialSwitch
    private lateinit var switchOffScreenOff: MaterialSwitch
    private lateinit var btnGrantUsageStats: MaterialButton
    private lateinit var chipGroupDelay: ChipGroup

    private var updatingUi = false

    private val requestNotifPermission = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) {
            BubbleManager.ensureBubbleChannel(this)
            BubbleManager.openBubbleSettings(this)
        } else {
            Toast.makeText(this, "需要通知權限才能建立對話氣泡視窗", Toast.LENGTH_LONG).show()
        }
        refreshUiStatus()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        // 適配 Android 15–17 Edge-to-Edge 安全邊距，避免內容被狀態列或小白條遮擋
        val root = findViewById<View>(R.id.mainRoot)
        ViewCompat.setOnApplyWindowInsetsListener(root) { view, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            view.setPadding(bars.left, bars.top, bars.right, bars.bottom)
            insets
        }

        bindViews()
        setupListeners()
    }

    override fun onResume() {
        super.onResume()
        WalletMonitorService.syncServiceState(this)
        refreshUiStatus()
    }

    private fun bindViews() {
        tvNfcState = findViewById(R.id.tvNfcState)
        tvSecurePermBadge = findViewById(R.id.tvSecurePermBadge)
        btnToggleNfc = findViewById(R.id.btnToggleNfc)
        btnAddNfcTile = findViewById(R.id.btnAddNfcTile)
        btnCopyAdbCmd = findViewById(R.id.btnCopyAdbCmd)
        btnOpenAppInfo = findViewById(R.id.btnOpenAppInfo)

        tvBurstStatusBadge = findViewById(R.id.tvBurstStatusBadge)
        btnStartStopBurst = findViewById(R.id.btnStartStopBurst)
        btnAddBurstTile = findViewById(R.id.btnAddBurstTile)

        tvBubbleStatusBadge = findViewById(R.id.tvBubbleStatusBadge)
        tvFreeformBadge = findViewById(R.id.tvFreeformBadge)
        btnUnlockFreeform = findViewById(R.id.btnUnlockFreeform)
        btnEnableBubblePerm = findViewById(R.id.btnEnableBubblePerm)
        btnAddBubbleApp = findViewById(R.id.btnAddBubbleApp)
        btnAddBubbleTile = findViewById(R.id.btnAddBubbleTile)
        bubbleAppsContainer = findViewById(R.id.bubbleAppsContainer)
        tvBubbleEmptyHint = findViewById(R.id.tvBubbleEmptyHint)

        tvWalletStatusBadge = findViewById(R.id.tvWalletStatusBadge)
        switchAutoWallet = findViewById(R.id.switchAutoWallet)
        switchForceOffExit = findViewById(R.id.switchForceOffExit)
        switchOffScreenOff = findViewById(R.id.switchOffScreenOff)
        btnGrantUsageStats = findViewById(R.id.btnGrantUsageStats)
        chipGroupDelay = findViewById(R.id.chipGroupDelay)
    }

    private fun setupListeners() {
        // --- 功能 1：NFC 一鍵開關與授權 ---
        btnToggleNfc.setOnClickListener {
            when (NfcController.toggleNfc(this)) {
                NfcController.ToggleResult.TURNED_ON ->
                    Toast.makeText(this, "NFC 已開啟", Toast.LENGTH_SHORT).show()
                NfcController.ToggleResult.TURNED_OFF ->
                    Toast.makeText(this, "NFC 已關閉", Toast.LENGTH_SHORT).show()
                NfcController.ToggleResult.NO_PERMISSION ->
                    Toast.makeText(this, "尚未授權，請先複製指令到 aShell 執行一次", Toast.LENGTH_LONG).show()
                NfcController.ToggleResult.NOT_SUPPORTED ->
                    Toast.makeText(this, "此裝置不支援 NFC", Toast.LENGTH_SHORT).show()
                NfcController.ToggleResult.FAILED ->
                    Toast.makeText(this, "切換失敗，請確認授權是否生效", Toast.LENGTH_SHORT).show()
            }
            refreshUiStatus()
        }

        btnAddNfcTile.setOnClickListener {
            requestAddQuickTile(
                NfcQuickTileService::class.java,
                getString(R.string.tile_nfc_label),
                R.drawable.ic_nfc_on
            )
        }

        btnCopyAdbCmd.setOnClickListener {
            val cmd = "pm grant $packageName android.permission.WRITE_SECURE_SETTINGS"
            val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
            clipboard.setPrimaryClip(ClipData.newPlainText("Shizuku NFC Grant", cmd))
            Toast.makeText(this, "已複製指令！請貼到 aShell 執行（免打 adb shell）", Toast.LENGTH_LONG).show()
        }

        btnOpenAppInfo.setOnClickListener {
            try {
                startActivity(
                    Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:$packageName"))
                )
            } catch (_: Exception) {
            }
        }

        // --- 功能 3：IG 連拍靜音截圖 ---
        btnStartStopBurst.setOnClickListener {
            if (BurstScreenshotService.isRunning) {
                BurstScreenshotService.stop(this)
                Toast.makeText(this, "已結束連拍靜音截圖，恢復 0 常駐", Toast.LENGTH_SHORT).show()
                btnStartStopBurst.postDelayed({ refreshUiStatus() }, 250L)
            } else {
                startActivity(Intent(this, ScreenshotProjectionActivity::class.java))
            }
        }

        btnAddBurstTile.setOnClickListener {
            requestAddQuickTile(
                BurstScreenshotTileService::class.java,
                getString(R.string.tile_screenshot_label),
                R.drawable.ic_screenshot_burst
            )
        }

        // --- 功能 4：Niagara 自由小窗／氣泡啟動器 ---
        btnUnlockFreeform.setOnClickListener {
            handleFreeformUnlockClick()
        }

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

        // --- 功能 2：Google 錢包自動開關 NFC（免無障礙） ---
        btnGrantUsageStats.setOnClickListener {
            WalletMonitorService.openUsageAccessSettings(this)
        }

        switchAutoWallet.setOnCheckedChangeListener { _, isChecked ->
            if (updatingUi) return@setOnCheckedChangeListener
            AppPrefs.setAutoWalletEnabled(this, isChecked)
            if (isChecked && !WalletMonitorService.hasUsageStatsPermission(this)) {
                Toast.makeText(this, "請先允許「使用量存取權」以啟用免無障礙偵測", Toast.LENGTH_LONG).show()
                WalletMonitorService.openUsageAccessSettings(this)
            }
            WalletMonitorService.syncServiceState(this)
            refreshUiStatus()
        }

        switchForceOffExit.setOnCheckedChangeListener { _, isChecked ->
            if (updatingUi) return@setOnCheckedChangeListener
            AppPrefs.setForceOffOnExit(this, isChecked)
        }

        switchOffScreenOff.setOnCheckedChangeListener { _, isChecked ->
            if (updatingUi) return@setOnCheckedChangeListener
            AppPrefs.setOffOnScreenOff(this, isChecked)
        }

        chipGroupDelay.setOnCheckedStateChangeListener { _, checkedIds ->
            if (updatingUi || checkedIds.isEmpty()) return@setOnCheckedStateChangeListener
            val delay = when (checkedIds.first()) {
                R.id.chipDelay0 -> 0L
                R.id.chipDelay2500 -> 2500L
                else -> 1200L
            }
            AppPrefs.setExitDelayMs(this, delay)
        }
    }

    private fun handleFreeformUnlockClick() {
        val manualCmd = "settings put global enable_freeform_support 1 && settings put global force_resizable_activities 1"
        when (BubbleManager.unlockFreeformSupport(this)) {
            BubbleManager.FreeformUnlockResult.ALREADY_UNLOCKED -> {
                MaterialAlertDialogBuilder(this)
                    .setTitle("Pixel 自由浮動小窗已解鎖 ✓")
                    .setMessage(
                        "系統已開啟自由視窗支援（適用 Brave、Chrome、Instagram、Threads、YouTube、Google 計算機等）。\n\n" +
                            "兩種開啟方式：\n" +
                            "1. 點下方清單的「開啟」或狀態列「小窗氣泡」方塊。\n" +
                            "2. 最穩 100% 原生招：底部上滑進多工頁 → 點上方 App 圖示 → 點「自由格式（Freeform）」即可瞬間變浮動小窗（支援 Niagara Launcher）！"
                    )
                    .setPositiveButton("了解", null)
                    .show()
            }
            BubbleManager.FreeformUnlockResult.SUCCESS_NEED_REBOOT -> {
                refreshUiStatus()
                MaterialAlertDialogBuilder(this)
                    .setTitle("解鎖成功！請重新開機一次")
                    .setMessage(
                        "已自動寫入 Pixel 自由視窗系統開關（enable_freeform_support 與 force_resizable_activities）。\n\n" +
                            "請將手機「重新開機」一次即可永久生效！重開機後一樣可關閉開發人員選項，完全不影響銀行 App。"
                    )
                    .setPositiveButton("我知道了", null)
                    .show()
            }
            BubbleManager.FreeformUnlockResult.NO_SECURE_PERMISSION,
            BubbleManager.FreeformUnlockResult.NEED_MANUAL_SHELL -> {
                MaterialAlertDialogBuilder(this)
                    .setTitle("請透過 aShell 執行一行指令解鎖")
                    .setMessage(
                        "系統需要透過 Shizuku（aShell）寫入自由視窗設定，複製下方指令貼到 aShell 執行後「重新開機」即可永久生效：\n\n$manualCmd"
                    )
                    .setPositiveButton("複製指令") { _, _ ->
                        val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                        clipboard.setPrimaryClip(ClipData.newPlainText("Freeform Unlock", manualCmd))
                        Toast.makeText(this, "已複製解鎖指令！請貼到 aShell 執行並重開機", Toast.LENGTH_LONG).show()
                    }
                    .setNegativeButton("取消", null)
                    .show()
            }
        }
    }

    private fun showAppSelectionDialog() {
        val apps = BubbleManager.getLaunchableApps(this)
        if (apps.isEmpty()) {
            Toast.makeText(this, "找不到可挑選的應用程式", Toast.LENGTH_SHORT).show()
            return
        }
        val labels = apps.map { app ->
            if (app.isBubbleRestricted) "${app.label}（建議自由小窗）" else "${app.label}（支援對話氣泡）"
        }.toTypedArray()
        MaterialAlertDialogBuilder(this)
            .setTitle("選擇要加入小窗／氣泡啟動器的 App")
            .setItems(labels) { _, which ->
                val chosen = apps[which]
                AppPrefs.addBubbleFavoritePackage(this, chosen.packageName)
                val defaultMode = if (chosen.isBubbleRestricted) {
                    AppPrefs.MODE_FREEFORM
                } else {
                    AppPrefs.MODE_BUBBLE
                }
                AppPrefs.setAppLaunchMode(this, chosen.packageName, defaultMode)
                renderBubbleFavorites()
                val modeName = if (defaultMode == AppPrefs.MODE_FREEFORM) "自由小窗" else "對話氣泡"
                Toast.makeText(this, "已加入「${chosen.label}」（預設：$modeName）", Toast.LENGTH_SHORT).show()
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
            val currentMode = BubbleManager.getEffectiveLaunchMode(this, pkg)
            val isFreeform = currentMode == AppPrefs.MODE_FREEFORM
            val restricted = BubbleManager.isBubbleRestrictedApp(this, pkg)

            val itemCard = LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(0, 12, 0, 12)
            }

            // 第一列：App 名稱＋相容提示＋刪除鈕
            val headerRow = LinearLayout(this).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
            }
            val tvName = TextView(this).apply {
                text = if (restricted) "$label  • 建議小窗" else label
                textSize = 15f
                layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f)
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
            headerRow.addView(tvName)
            headerRow.addView(btnRemove)

            // 第二列：模式切換鈕＋開啟鈕＋釘選鈕
            val actionRow = LinearLayout(this).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
            }

            val btnModeToggle = MaterialButton(
                this, null, com.google.android.material.R.attr.materialButtonOutlinedStyle
            ).apply {
                text = if (isFreeform) "自由小窗 ⇄" else "對話氣泡 ⇄"
                setOnClickListener {
                    val nextMode = if (isFreeform) AppPrefs.MODE_BUBBLE else AppPrefs.MODE_FREEFORM
                    AppPrefs.setAppLaunchMode(this@MainActivity, pkg, nextMode)
                    renderBubbleFavorites()
                    val nextName = if (nextMode == AppPrefs.MODE_FREEFORM) "自由小窗" else "對話氣泡"
                    Toast.makeText(this@MainActivity, "$label 已切換為「$nextName」", Toast.LENGTH_SHORT).show()
                }
            }

            val btnOpen = MaterialButton(
                this, null, com.google.android.material.R.attr.materialButtonStyle
            ).apply {
                text = "開啟"
                setOnClickListener { BubbleManager.launchAppSmart(this@MainActivity, pkg, currentMode) }
            }

            val btnPin = MaterialButton(
                this, null, com.google.android.material.R.attr.materialButtonOutlinedStyle
            ).apply {
                text = "釘選"
                setOnClickListener { BubbleManager.pinBubbleShortcutToLauncher(this@MainActivity, pkg) }
            }

            actionRow.addView(
                btnModeToggle,
                LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1.35f).apply {
                    marginEnd = 8
                }
            )
            actionRow.addView(
                btnOpen,
                LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 0.85f).apply {
                    marginEnd = 8
                }
            )
            actionRow.addView(
                btnPin,
                LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 0.85f)
            )

            itemCard.addView(headerRow)
            itemCard.addView(actionRow)
            bubbleAppsContainer.addView(itemCard)
        }
    }

    private fun requestAddQuickTile(serviceClass: Class<*>, label: String, iconRes: Int) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            val sbm = getSystemService(StatusBarManager::class.java)
            if (sbm != null) {
                sbm.requestAddTileService(
                    ComponentName(this, serviceClass),
                    label,
                    Icon.createWithResource(this, iconRes),
                    mainExecutor
                ) { resultCode ->
                    val msg = when (resultCode) {
                        StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ADDED ->
                            "已將「$label」加入頂端快速設定！"
                        StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ALREADY_ADDED ->
                            "「$label」已經在您的快速設定中囉！"
                        else -> "您可從頂端下拉 → 點右下角鉛筆手動拖曳「$label」"
                    }
                    Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()
                }
                return
            }
        }
        Toast.makeText(this, "請從螢幕頂端下拉兩次 → 點鉛筆將「$label」拖進面板", Toast.LENGTH_LONG).show()
    }

    private fun refreshUiStatus() {
        updatingUi = true

        // 1. NFC 狀態與權限
        val nfcSupported = NfcController.isNfcSupported(this)
        val nfcOn = NfcController.isNfcEnabled(this)
        val hasSecure = NfcController.hasSecureSettingsPermission(this)

        tvNfcState.text = when {
            !nfcSupported -> "目前 NFC 狀態：不支援硬體"
            nfcOn -> "目前 NFC 狀態：已開啟"
            else -> "目前 NFC 狀態：已關閉"
        }
        btnToggleNfc.text = if (nfcOn) "一鍵關閉 NFC" else "一鍵開啟 NFC"

        tvSecurePermBadge.text = if (hasSecure) "已授權 ✓" else "待授權"
        tvSecurePermBadge.setTextColor(
            ContextCompat.getColor(
                this,
                if (hasSecure) android.R.color.holo_green_dark else android.R.color.holo_orange_dark
            )
        )

        // 2. IG 連拍截圖狀態
        val overlayOk = Settings.canDrawOverlays(this)
        val burstRunning = BurstScreenshotService.isRunning
        tvBurstStatusBadge.text = when {
            burstRunning -> "連拍中 ●"
            overlayOk -> "就緒（平常 0 常駐）"
            else -> "待開懸浮窗權限"
        }
        tvBurstStatusBadge.setTextColor(
            ContextCompat.getColor(
                this,
                when {
                    burstRunning -> android.R.color.holo_blue_dark
                    overlayOk -> android.R.color.holo_green_dark
                    else -> android.R.color.holo_orange_dark
                }
            )
        )
        btnStartStopBurst.text = if (burstRunning) "結束連拍截圖" else "啟動 IG 連拍截圖"

        // 3. Niagara 自由小窗／氣泡狀態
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

        val freeformOk = BubbleManager.isFreeformUnlocked(this)
        tvFreeformBadge.text = if (freeformOk) "自由小窗：已解鎖 ✓" else "自由小窗：未解鎖"
        tvFreeformBadge.setTextColor(
            ContextCompat.getColor(
                this,
                if (freeformOk) android.R.color.holo_green_dark else android.R.color.holo_orange_dark
            )
        )
        btnUnlockFreeform.text = if (freeformOk) "自由小窗用法" else "解鎖自由小窗"

        renderBubbleFavorites()

        // 4. Google 錢包自動開關狀態
        val usageOk = WalletMonitorService.hasUsageStatsPermission(this)
        val autoWallet = AppPrefs.isAutoWalletEnabled(this)
        tvWalletStatusBadge.text = when {
            !autoWallet -> "已關閉（0 耗電）"
            !hasSecure -> "待授權 NFC"
            !usageOk -> "待開使用量存取"
            else -> "偵測中 ✓"
        }
        tvWalletStatusBadge.setTextColor(
            ContextCompat.getColor(
                this,
                if (autoWallet && usageOk && hasSecure) {
                    android.R.color.holo_green_dark
                } else {
                    android.R.color.holo_orange_dark
                }
            )
        )

        switchAutoWallet.isChecked = autoWallet
        switchForceOffExit.isChecked = AppPrefs.isForceOffOnExit(this)
        switchOffScreenOff.isChecked = AppPrefs.isOffOnScreenOff(this)

        val delayChipId = when (AppPrefs.getExitDelayMs(this)) {
            0L -> R.id.chipDelay0
            2500L -> R.id.chipDelay2500
            else -> R.id.chipDelay1200
        }
        chipGroupDelay.check(delayChipId)

        updatingUi = false
    }
}
""")

    # --------------------------------------------------------------------------
    # 4. 資源檔案（strings, themes, drawables, mipmaps, layouts）
    # --------------------------------------------------------------------------
    files["app/src/main/res/values/strings.xml"] = clean(r"""
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">Pixel 全能助手</string>
    <string name="tile_nfc_label">NFC</string>
    <string name="tile_screenshot_label">連拍截圖</string>
    <string name="tile_bubble_label">小窗氣泡</string>

    <string name="wallet_channel_name">Google 錢包背景偵測</string>
    <string name="wallet_channel_desc">僅在螢幕亮起時偵測 Google 錢包以自動開關 NFC，可安心關閉此通知顯示。</string>

    <string name="burst_channel_name">IG 連拍靜音截圖</string>
    <string name="burst_channel_desc">進行單一應用程式靜音連拍截圖時顯示。</string>

    <string name="bubble_channel_name">Niagara 小窗氣泡</string>
    <string name="bubble_channel_desc">用於以系統氣泡視窗開啟指定應用程式。</string>
</resources>
""")

    files["app/src/main/res/values/themes.xml"] = clean(r"""
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.PixelNfcHelper" parent="Theme.Material3.DynamicColors.DayNight.NoActionBar">
        <item name="android:statusBarColor">@android:color/transparent</item>
        <item name="android:navigationBarColor">@android:color/transparent</item>
    </style>

    <!-- v2.1.0 極速代理視窗主題：非透明且無動畫，徹底消除狀態列方塊 3–5 秒逾時延遲 -->
    <style name="Theme.PixelNfcHelper.FastLaunch" parent="@android:style/Theme.DeviceDefault.Dialog.NoActionBar">
        <item name="android:windowIsTranslucent">false</item>
        <item name="android:windowAnimationStyle">@null</item>
        <item name="android:windowCloseOnTouchOutside">true</item>
    </style>
</resources>
""")

    # Vector Drawables
    files["app/src/main/res/drawable/ic_nfc_on.xml"] = clean(r"""
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFF"
        android:pathData="M20,2L4,2c-1.1,0 -2,0.9 -2,2v16c0,1.1 0.9,2 2,2h16c1.1,0 2,-0.9 2,-2L22,4c0,-1.1 -0.9,-2 -2,-2zM20,20L4,20L4,4h16v16zM18,6h-5c-1.1,0 -2,0.9 -2,2v2.28c-0.6,0.35 -1,0.98 -1,1.72 0,1.1 0.9,2 2,2s2,-0.9 2,-2c0,-0.74 -0.4,-1.38 -1,-1.72L13,8h3v8L8,16L8,8h2L10,6L6,6v12h12L18,6z" />
</vector>
""")

    files["app/src/main/res/drawable/ic_nfc_off.xml"] = clean(r"""
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFF"
        android:pathData="M2.81,2.81L1.39,4.22L2.18,5.01C2.07,5.32 2,5.65 2,6v14c0,1.1 0.9,2 2,2h14c0.35,0 0.68,-0.07 0.99,-0.18l0.79,0.79l1.41,-1.41L2.81,2.81zM4,20V6.83L6,8.83V18h9.17l2,2H4zM20,2H6.83l2,2H20v11.17l2,2V4C22,2.9 21.1,2 20,2zM18,6h-5c-0.96,0 -1.75,0.68 -1.94,1.58l1.94,1.94V8h3v4.52l2,2V6z" />
</vector>
""")

    files["app/src/main/res/drawable/ic_screenshot_burst.xml"] = clean(r"""
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFF"
        android:pathData="M9,3L7.17,5H4C2.9,5 2,5.9 2,7v12c0,1.1 0.9,2 2,2h16c1.1,0 2,-0.9 2,-2V7c0,-1.1 -0.9,-2 -2,-2h-3.17L15,3H9zM12,18c-2.76,0 -5,-2.24 -5,-5s2.24,-5 5,-5 5,2.24 5,5 -2.24,5 -5,5zM12,10c-1.66,0 -3,1.34 -3,3s1.34,3 3,3 3,-1.34 3,-3 -1.34,-3 -3,-3z" />
</vector>
""")

    files["app/src/main/res/drawable/ic_bubble_launcher.xml"] = clean(r"""
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFF"
        android:pathData="M7.2,14.4m-3.2,0a3.2,3.2 0,1 1,6.4 0a3.2,3.2 0,1 1,-6.4 0" />
    <path
        android:fillColor="#FFFFFF"
        android:pathData="M14.8,18m-2,0a2,2 0,1 1,4 0a2,2 0,1 1,-4 0" />
    <path
        android:fillColor="#FFFFFF"
        android:pathData="M15.2,8.8m-4.8,0a4.8,4.8 0,1 1,9.6 0a4.8,4.8 0,1 1,-9.6 0" />
</vector>
""")

    files["app/src/main/res/drawable/ic_launcher_background.xml"] = clean(r"""
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#1B6EF3"
        android:pathData="M0,0h108v108h-108z" />
</vector>
""")

    files["app/src/main/res/drawable/ic_launcher_foreground.xml"] = clean(r"""
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <group
        android:scaleX="2.5"
        android:scaleY="2.5"
        android:translateX="24"
        android:translateY="24">
        <path
            android:fillColor="#FFFFFF"
            android:pathData="M20,2L4,2c-1.1,0 -2,0.9 -2,2v16c0,1.1 0.9,2 2,2h16c1.1,0 2,-0.9 2,-2L22,4c0,-1.1 -0.9,-2 -2,-2zM20,20L4,20L4,4h16v16zM18,6h-5c-1.1,0 -2,0.9 -2,2v2.28c-0.6,0.35 -1,0.98 -1,1.72 0,1.1 0.9,2 2,2s2,-0.9 2,-2c0,-0.74 -0.4,-1.38 -1,-1.72L13,8h3v8L8,16L8,8h2L10,6L6,6v12h12L18,6z" />
    </group>
</vector>
""")

    files["app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml"] = clean(r"""
<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_launcher_background" />
    <foreground android:drawable="@drawable/ic_launcher_foreground" />
    <monochrome android:drawable="@drawable/ic_launcher_foreground" />
</adaptive-icon>
""")

    files["app/src/main/res/mipmap-anydpi-v26/ic_launcher_round.xml"] = clean(r"""
<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_launcher_background" />
    <foreground android:drawable="@drawable/ic_launcher_foreground" />
    <monochrome android:drawable="@drawable/ic_launcher_foreground" />
</adaptive-icon>
""")

    # 對話氣泡容器佈局
    files["app/src/main/res/layout/activity_bubble_host.xml"] = clean(r"""
<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:background="?attr/colorSurface"
    android:gravity="center"
    android:orientation="vertical"
    android:padding="24dp">

    <TextView
        android:id="@+id/tvBubbleAppTitle"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:text="氣泡啟動器"
        android:textAppearance="?attr/textAppearanceTitleLarge"
        android:textStyle="bold" />

    <TextView
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="8dp"
        android:gravity="center"
        android:text="若目標 App 因 singleTask 限制自動跳出氣泡，請改點下方「以自由小窗開啟」。"
        android:textAppearance="?attr/textAppearanceBodySmall"
        android:textColor="?attr/colorOnSurfaceVariant" />

    <com.google.android.material.button.MaterialButton
        android:id="@+id/btnReopenInBubble"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="20dp"
        android:text="重新在氣泡中開啟" />

    <com.google.android.material.button.MaterialButton
        android:id="@+id/btnOpenFreeform"
        style="@style/Widget.Material3.Button.TonalButton"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="8dp"
        android:text="改以自由浮動小窗開啟" />

    <com.google.android.material.button.MaterialButton
        android:id="@+id/btnCloseBubble"
        style="@style/Widget.Material3.Button.OutlinedButton"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="8dp"
        android:text="關閉此氣泡" />
</LinearLayout>
""")

    # 主畫面 Material 3 介面佈局（整合 4 大功能）
    files["app/src/main/res/layout/activity_main.xml"] = clean(r"""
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
            android:text="v2.1.0 免無障礙極速版（相容銀行 App）：NFC・秒開連拍截圖・自由小窗／氣泡"
            android:textAppearance="?attr/textAppearanceBodyMedium"
            android:textColor="?attr/colorOnSurfaceVariant" />

        <!-- 卡片 1：頂端下拉一鍵開關 NFC -->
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
                        android:text="一鍵開關 NFC（免跳設定頁）"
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
                    android:id="@+id/tvNfcState"
                    android:layout_width="wrap_content"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="6dp"
                    android:text="目前 NFC 狀態：檢查中"
                    android:textAppearance="?attr/textAppearanceBodyMedium" />

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="12dp"
                    android:orientation="horizontal">

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnToggleNfc"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_marginEnd="8dp"
                        android:layout_weight="1"
                        android:text="一鍵切換 NFC" />

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnAddNfcTile"
                        style="@style/Widget.Material3.Button.TonalButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="加入 NFC 方塊" />
                </LinearLayout>

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="8dp"
                    android:orientation="horizontal">

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnCopyAdbCmd"
                        style="@style/Widget.Material3.Button.OutlinedButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_marginEnd="8dp"
                        android:layout_weight="1"
                        android:text="複製授權指令" />

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnOpenAppInfo"
                        style="@style/Widget.Material3.Button.OutlinedButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="應用程式資訊" />
                </LinearLayout>
            </LinearLayout>
        </com.google.android.material.card.MaterialCardView>

        <!-- 卡片 2：IG 連拍靜音截圖模式 -->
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
                        android:text="檢查中"
                        android:textStyle="bold" />
                </LinearLayout>

                <TextView
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="6dp"
                    android:text="選「單一應用程式 → Instagram」啟動浮動快門鈕：100% 靜音、絕不跳左下角預覽視窗、快門鈕與系統條不入鏡、用完點 ✕ 立即恢復 0 常駐。"
                    android:textAppearance="?attr/textAppearanceBodySmall"
                    android:textColor="?attr/colorOnSurfaceVariant" />

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="12dp"
                    android:orientation="horizontal">

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnStartStopBurst"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_marginEnd="8dp"
                        android:layout_weight="1"
                        android:text="啟動 IG 連拍截圖" />

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnAddBurstTile"
                        style="@style/Widget.Material3.Button.TonalButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="加入截圖方塊" />
                </LinearLayout>
            </LinearLayout>
        </com.google.android.material.card.MaterialCardView>

        <!-- 卡片 3：Niagara 自由小窗／氣泡啟動器（v2.1.0 雙模式） -->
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
                        android:text="Niagara 自由小窗／氣泡啟動器"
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
                    android:id="@+id/tvFreeformBadge"
                    android:layout_width="wrap_content"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="4dp"
                    android:text="自由小窗：檢查中"
                    android:textSize="13sp"
                    android:textStyle="bold" />

                <TextView
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="6dp"
                    android:text="Brave、Chrome、IG、Threads、YouTube、計算機因系統限制不支援公開對話氣泡；點下方「解鎖自由小窗」並重開機一次即可全面啟用浮動小窗（亦可從多工頁點 App 圖示選「自由格式」）。"
                    android:textAppearance="?attr/textAppearanceBodySmall"
                    android:textColor="?attr/colorOnSurfaceVariant" />

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="12dp"
                    android:orientation="horizontal">

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnUnlockFreeform"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_marginEnd="8dp"
                        android:layout_weight="1"
                        android:text="解鎖自由小窗" />

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnEnableBubblePerm"
                        style="@style/Widget.Material3.Button.OutlinedButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="對話氣泡權限" />
                </LinearLayout>

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="8dp"
                    android:orientation="horizontal">

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnAddBubbleApp"
                        style="@style/Widget.Material3.Button.TonalButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_marginEnd="8dp"
                        android:layout_weight="1"
                        android:text="挑選常用 App" />

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnAddBubbleTile"
                        style="@style/Widget.Material3.Button.OutlinedButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="加入小窗方塊" />
                </LinearLayout>

                <TextView
                    android:id="@+id/tvBubbleEmptyHint"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="12dp"
                    android:text="尚未加入常用 App，請點「挑選常用 App」新增，系統會自動標記建議模式。"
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

        <!-- 卡片 4：Google 錢包自動開關 NFC（免無障礙） -->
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
                        android:id="@+id/tvWalletStatusBadge"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="檢查中"
                        android:textStyle="bold" />
                </LinearLayout>

                <TextView
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="6dp"
                    android:text="徹底移除無障礙服務，改採使用量存取權且熄屏即休眠零耗電，台灣各大銀行 App 皆可順暢登入。"
                    android:textAppearance="?attr/textAppearanceBodySmall"
                    android:textColor="?attr/colorOnSurfaceVariant" />

                <com.google.android.material.button.MaterialButton
                    android:id="@+id/btnGrantUsageStats"
                    style="@style/Widget.Material3.Button.TonalButton"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="10dp"
                    android:text="前往使用量存取權設定" />

                <com.google.android.material.materialswitch.MaterialSwitch
                    android:id="@+id/switchAutoWallet"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="8dp"
                    android:text="開啟 Google 錢包自動開 NFC、退出自動關" />

                <com.google.android.material.materialswitch.MaterialSwitch
                    android:id="@+id/switchForceOffExit"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:text="離開錢包一律關閉 NFC（即使原本就開著）" />

                <com.google.android.material.materialswitch.MaterialSwitch
                    android:id="@+id/switchOffScreenOff"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:text="停在錢包畫面直接鎖屏時自動關閉 NFC" />

                <TextView
                    android:layout_width="wrap_content"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="10dp"
                    android:text="離開錢包關閉延遲（防止驗證跳窗誤關）"
                    android:textAppearance="?attr/textAppearanceBodySmall" />

                <com.google.android.material.chip.ChipGroup
                    android:id="@+id/chipGroupDelay"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="6dp"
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
                        android:id="@+id/chipDelay2500"
                        style="@style/Widget.Material3.Chip.Filter"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="2.5 秒" />
                </com.google.android.material.chip.ChipGroup>
            </LinearLayout>
        </com.google.android.material.card.MaterialCardView>
    </LinearLayout>
</androidx.core.widget.NestedScrollView>
""")

    files["README.md"] = with_pkg(r"""
# Pixel 全能助手 v2.1.0（免無障礙・秒開方塊・自由小窗版）

## 四大核心功能
1. 頂端下拉一鍵 NFC 開關方塊（點一下直接開關，絕不跳系統設定頁）。
2. Google 錢包自動開關 NFC（改用使用量存取權，免無障礙服務，不影響台灣銀行 App）。
3. IG 連拍靜音截圖模式（秒開方塊＋單一應用程式擷取：100% 靜音、無左下角預覽浮窗、快門鈕不入鏡）。
4. Niagara 自由小窗／氣泡雙模式啟動器（秒開狀態列清單＋自動辨識 singleTask App 並解鎖 Pixel 原生自由小窗）。

## 一次性授權指令（透過 Shizuku + aShell 或電腦 adb shell）

    pm grant __PACKAGE_NAME__ android.permission.WRITE_SECURE_SETTINGS
    appops set __PACKAGE_NAME__ GET_USAGE_STATS allow
    appops set __PACKAGE_NAME__ SYSTEM_ALERT_WINDOW allow
""")

    return files


def write_project(output_dir: Path, force: bool = False) -> None:
    """將完整專案寫入指定資料夾。"""
    if output_dir.exists() and force:
        shutil.rmtree(output_dir)

    files = build_project_files()
    for rel_path, content in files.items():
        full_path = output_dir / rel_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding="utf-8", newline="\n")

    print(f"[完成] 已成功建立 Pixel 全能助手 v2.1.0 專案於：{output_dir.resolve()}")
    print(f"[檔案數] 共產生 {len(files)} 個專案檔案。")


def run_gradle_build(project_dir: Path, release: bool = False) -> int:
    """嘗試在本機呼叫 gradle 編譯 APK。"""
    gradle_cmd = shutil.which("gradle")
    if not gradle_cmd:
        print("[提示] 本機找不到 gradle 指令，請使用 Android Studio 或 GitHub Actions 編譯 APK。")
        return 1
    task = "assembleRelease" if release else "assembleDebug"
    print(f"[建置] 正在執行：{gradle_cmd} {task} --no-daemon")
    completed = subprocess.run(
        [gradle_cmd, task, "--no-daemon"],
        cwd=str(project_dir),
        check=False,
    )
    return completed.returncode


def main() -> int:
    parser = argparse.ArgumentParser(
        description="產生 Pixel 全能助手 v2.1.0（NFC、秒開連拍截圖、自由小窗／氣泡）Android 專案。"
    )
    parser.add_argument(
        "-o", "--output",
        default=PROJECT_DIR_NAME,
        help=f"輸出的 Android 專案資料夾名稱（預設：{PROJECT_DIR_NAME}）",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="若輸出資料夾已存在，先清空再重新產生",
    )
    parser.add_argument(
        "--build",
        action="store_true",
        help="產生專案後嘗試於本機直接編譯 Debug APK",
    )
    parser.add_argument(
        "--release",
        action="store_true",
        help="搭配 --build 使用，改編譯 Release APK",
    )
    args = parser.parse_args()

    out_dir = Path(args.output)
    write_project(out_dir, force=args.force)

    if args.build:
        return run_gradle_build(out_dir, release=args.release)
    return 0


if __name__ == "__main__":
    sys.exit(main())
