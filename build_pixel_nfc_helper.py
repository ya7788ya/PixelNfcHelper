#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pixel 11 Pro (Android 17) NFC 快捷開關 & Google 錢包自動開關 NFC — 完整 Android 專案產生器 (v1.1.0)
================================================================================
v1.1.0 重大更新（銀行 App 100% 相容版）：
- 徹底移除無障礙服務（AccessibilityService），改用 Android 原生「使用量存取權（UsageStatsManager）」
  搭配輕量級螢幕亮起偵測服務，徹底解決台灣各家銀行 App 因偵測無障礙服務而拒絕登入的問題。
- 螢幕關閉時自動停止偵測迴圈，日常耗電極低；並支援鎖屏立即關閉 NFC。
- 狀態機精準追蹤 Google 錢包內部頁面切換與指紋驗證彈窗，結帳過程不閃斷。

核心功能：
1. 頂端下拉「快速設定方塊（Quick Settings Tile）」：
   - 點一下直接切換 NFC 開/關（不跳轉系統 NFC 設定頁、不需多按一次、不需再跳出）。
   - 支援長按開啟設定頁面，並即時同步系統 NFC 狀態與圖示。
2. Google 錢包（Google Wallet）自動開關 NFC（免無障礙服務）：
   - 開啟 Google 錢包（com.google.android.apps.walletnfcrel）自動開啟 NFC。
   - 離開 Google 錢包頁面（返回桌面、切換其他 App 或鎖定螢幕）自動關閉 NFC。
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
    回傳完整 Android 專案的所有檔案路徑與內容對照表（v1.1.0 免無障礙版）。
    設計相容於 Pixel 11 Pro（Android 17 / API 37）與 Android 12–17。
    """
    files: Dict[str, str] = {}

    def with_pkg(template: str) -> str:
        return template.replace("__PACKAGE_NAME__", PACKAGE_NAME)

    # --------------------------------------------------------------------------
    # 1. Gradle 建置與設定檔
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
        versionCode = 2
        versionName = "1.1.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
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
# 保留透過反射呼叫的 NfcAdapter 隱藏系統方法
-keepclassmembers class android.nfc.NfcAdapter {
    public boolean enable();
    public boolean disable();
    public boolean disable(boolean);
}
"""

    # --------------------------------------------------------------------------
    # 2. AndroidManifest.xml（完全不含無障礙服務宣告，改用使用量存取權）
    # --------------------------------------------------------------------------
    files["app/src/main/AndroidManifest.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">

    <!-- 讀取 NFC 狀態與硬體控制權限 -->
    <uses-permission android:name="android.permission.NFC" />
    <!-- 一鍵直接開關 NFC 必備的系統安全設定權限（透過 ADB 或 Shizuku 一次性授權） -->
    <uses-permission
        android:name="android.permission.WRITE_SECURE_SETTINGS"
        tools:ignore="ProtectedPermissions" />
    <!-- 使用量存取權：取代無障礙服務以偵測 Google 錢包開啟與退出（銀行 App 友善） -->
    <uses-permission
        android:name="android.permission.PACKAGE_USAGE_STATS"
        tools:ignore="ProtectedPermissions" />
    <!-- 輕量前景服務權限（僅於螢幕亮起時監測前景 App，不需無障礙權限） -->
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_SPECIAL_USE" />
    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />

    <uses-feature
        android:name="android.hardware.nfc"
        android:required="true" />

    <application
        android:name=".PixelNfcApp"
        android:allowBackup="true"
        android:icon="@mipmap/ic_launcher"
        android:label="@string/app_name"
        android:roundIcon="@mipmap/ic_launcher_round"
        android:supportsRtl="true"
        android:theme="@style/Theme.PixelNfcHelper">

        <!-- 主控台與權限引導畫面（同時支援長按快速設定方塊開啟） -->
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

        <!-- 功能 1：頂端下拉設定面板的一鍵 NFC 開關方塊 -->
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

        <!-- 功能 2：免無障礙的 Google 錢包監測服務（使用 UsageStatsManager） -->
        <service
            android:name=".WalletMonitorService"
            android:exported="false"
            android:foregroundServiceType="specialUse">
            <property
                android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="Monitors Google Wallet launch and exit via UsageStatsManager to automatically toggle NFC without using AccessibilityService." />
        </service>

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

    # 3.1 Application
    files[f"{pkg_path}/PixelNfcApp.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.app.Application
import com.google.android.material.color.DynamicColors

/**
 * 應用程式進入點：
 * 自動套用 Pixel 原生 Material You 動態取色，完整支援淺色與深色模式。
 */
class PixelNfcApp : Application() {
    override fun onCreate() {
        super.onCreate()
        DynamicColors.applyToActivitiesIfAvailable(this)
    }
}
""")

    # 3.2 AppPrefs
    files[f"{pkg_path}/AppPrefs.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.content.Context
import android.content.SharedPreferences

/**
 * 集中管理偏好設定，控制 Google 錢包自動開關 NFC 的行為細節。
 */
object AppPrefs {
    private const val PREF_NAME = "pixel_nfc_helper_prefs"
    private const val KEY_AUTO_WALLET = "auto_wallet_enabled"
    private const val KEY_FORCE_OFF_ON_EXIT = "force_off_on_exit"
    private const val KEY_OFF_ON_SCREEN_OFF = "off_on_screen_off"
    private const val KEY_EXIT_DELAY_MS = "exit_delay_ms"

    private fun prefs(context: Context): SharedPreferences =
        context.getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE)

    /** 是否啟用「開啟 Google 錢包自動開 NFC、退出自動關 NFC」 */
    fun isAutoWalletEnabled(context: Context): Boolean =
        prefs(context).getBoolean(KEY_AUTO_WALLET, true)

    fun setAutoWalletEnabled(context: Context, enabled: Boolean) {
        prefs(context).edit().putBoolean(KEY_AUTO_WALLET, enabled).apply()
    }

    /**
     * 退出 Google 錢包時是否強制關閉 NFC：
     * - true（預設）：無論進錢包前 NFC 是否原本已開，離開錢包一律自動關閉。
     * - false：僅當 NFC 是由本程式自動開啟時才於離開後關閉。
     */
    fun isForceOffOnExit(context: Context): Boolean =
        prefs(context).getBoolean(KEY_FORCE_OFF_ON_EXIT, true)

    fun setForceOffOnExit(context: Context, forceOff: Boolean) {
        prefs(context).edit().putBoolean(KEY_FORCE_OFF_ON_EXIT, forceOff).apply()
    }

    /** 在 Google 錢包畫面直接按電源鍵鎖定螢幕時，是否同步自動關閉 NFC */
    fun isOffOnScreenOff(context: Context): Boolean =
        prefs(context).getBoolean(KEY_OFF_ON_SCREEN_OFF, true)

    fun setOffOnScreenOff(context: Context, enabled: Boolean) {
        prefs(context).edit().putBoolean(KEY_OFF_ON_SCREEN_OFF, enabled).apply()
    }

    /** 離開 Google 錢包後的延遲關閉毫秒數（預設 1200ms，避免結帳畫面跳轉中斷感應） */
    fun getExitDelayMs(context: Context): Long =
        prefs(context).getLong(KEY_EXIT_DELAY_MS, 1200L)

    fun setExitDelayMs(context: Context, delayMs: Long) {
        prefs(context).edit().putLong(KEY_EXIT_DELAY_MS, delayMs).apply()
    }
}
""")

    # 3.3 NfcController（含 NFC 控制與 UsageStats 權限檢查）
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
 * NFC 硬體控制與權限檢查核心：
 * - 利用 NfcAdapter.enable() / disable() 搭配 WRITE_SECURE_SETTINGS 免 Root 直接開關 NFC。
 * - 提供 UsageStats（使用量存取權）檢查，取代容易被銀行 App 攔截的無障礙服務。
 */
object NfcController {
    private const val TAG = "NfcController"

    fun getAdapter(context: Context): NfcAdapter? =
        NfcAdapter.getDefaultAdapter(context.applicationContext)

    fun isNfcSupported(context: Context): Boolean = getAdapter(context) != null

    fun isNfcEnabled(context: Context): Boolean = getAdapter(context)?.isEnabled == true

    /** 檢查是否已透過 ADB / Shizuku 取得 WRITE_SECURE_SETTINGS 權限 */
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

    /** 直接設定 NFC 開啟或關閉 */
    fun setNfcEnabled(context: Context, enable: Boolean): Boolean {
        val adapter = getAdapter(context) ?: run {
            Log.w(TAG, "裝置不支援 NFC 或無法取得 NfcAdapter")
            return false
        }

        if (!hasSecureSettingsPermission(context)) {
            Log.w(TAG, "尚未授予 WRITE_SECURE_SETTINGS 權限，無法直接切換 NFC")
            return false
        }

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
            Log.i(TAG, "設定 NFC 狀態 -> $enable，結果：$result")
            requestTileRefresh(context)
            result
        } catch (e: SecurityException) {
            Log.e(TAG, "權限不足，無法切換 NFC", e)
            false
        } catch (e: Exception) {
            Log.e(TAG, "呼叫系統 NFC 切換方法時發生例外", e)
            false
        }
    }

    private fun invokeDisable(adapter: NfcAdapter): Boolean {
        return try {
            val disableMethod = NfcAdapter::class.java.getMethod("disable")
            disableMethod.invoke(adapter) as? Boolean ?: false
        } catch (e: NoSuchMethodException) {
            val disablePersistMethod =
                NfcAdapter::class.java.getMethod("disable", Boolean::class.javaPrimitiveType)
            disablePersistMethod.invoke(adapter, true) as? Boolean ?: false
        }
    }

    fun toggleNfc(context: Context): Boolean {
        val targetState = !isNfcEnabled(context)
        return setNfcEnabled(context, targetState)
    }

    fun requestTileRefresh(context: Context) {
        try {
            TileService.requestListeningState(
                context.applicationContext,
                ComponentName(context.applicationContext, NfcQuickTileService::class.java)
            )
        } catch (e: Exception) {
            Log.w(TAG, "要求刷新快速設定方塊失敗", e)
        }
    }
}
""")

    # 3.4 NfcQuickTileService：功能 1 — 頂端下拉一鍵開關 NFC 方塊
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
 * 功能 1：畫面頂端下拉設定面板的一鍵 NFC 開關方塊。
 * - 已授權時：按一下直接開/關 NFC，不跳轉設定頁面、不收合下拉選單。
 * - 未授權時：開啟本 App 的設定教學頁面，協助使用者完成一次性權限授權。
 */
class NfcQuickTileService : TileService() {

    companion object {
        private const val TAG = "NfcQuickTileService"
    }

    private var receiverRegistered = false

    private val nfcStateReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            if (intent?.action == NfcAdapter.ACTION_ADAPTER_STATE_CHANGED) {
                val state = intent.getIntExtra(
                    NfcAdapter.EXTRA_ADAPTER_STATE,
                    NfcAdapter.STATE_OFF
                )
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

        // 若背景錢包監測服務尚未啟動且使用者有啟用，順便喚醒確保穩定
        WalletMonitorService.syncServiceState(this)

        val targetEnable = !NfcController.isNfcEnabled(this)
        updateTileForState(
            if (targetEnable) NfcAdapter.STATE_TURNING_ON else NfcAdapter.STATE_TURNING_OFF
        )

        val success = NfcController.setNfcEnabled(this, targetEnable)
        if (!success) {
            syncCurrentNfcState()
        }
    }

    private fun syncCurrentNfcState() {
        if (!NfcController.isNfcSupported(this)) {
            updateTileUnavailable()
            return
        }
        val currentState = if (NfcController.isNfcEnabled(this)) {
            NfcAdapter.STATE_ON
        } else {
            NfcAdapter.STATE_OFF
        }
        updateTileForState(currentState)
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
                    this,
                    1001,
                    intent,
                    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
                )
                startActivityAndCollapse(pendingIntent)
            } else {
                @Suppress("DEPRECATION")
                startActivityAndCollapse(intent)
            }
        } catch (e: Exception) {
            Log.e(TAG, "開啟設定畫面失敗", e)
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
            Log.e(TAG, "註冊 NFC 狀態廣播失敗", e)
        }
    }

    private fun unregisterNfcReceiver() {
        if (!receiverRegistered) return
        try {
            unregisterReceiver(nfcStateReceiver)
        } catch (e: Exception) {
            Log.w(TAG, "取消註冊 NFC 狀態廣播失敗", e)
        } finally {
            receiverRegistered = false
        }
    }
}
""")

    # 3.5 WalletMonitorService：功能 2 — 免無障礙的 Google 錢包監測服務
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
 * 功能 2（免無障礙版）：透過 UsageStatsManager（使用量存取權）偵測 Google 錢包開啟與退出。
 *
 * 銀行 App 相容性：
 * - 完全不使用 AccessibilityService，避免台灣銀行 App 防詐騙機制阻擋登入。
 *
 * 省電與精準度設計：
 * - 螢幕關閉（ACTION_SCREEN_OFF）時立即停止輪詢迴圈，待機零耗電。
 * - 追蹤 Google 錢包內所有活躍頁面（activeWalletActivities），
 *   內部切換卡片頁或彈出指紋辨識視窗時絕不會誤關 NFC。
 */
class WalletMonitorService : Service() {

    companion object {
        private const val TAG = "WalletMonitorService"
        private const val CHANNEL_ID = "wallet_monitor_channel"
        private const val NOTIFICATION_ID = 2001

        /** 螢幕亮起時的偵測間隔（毫秒）：兼顧即時反應與極低耗電 */
        private const val POLL_INTERVAL_MS = 550L

        /** Google 錢包官方套件名稱 */
        private const val GOOGLE_WALLET_PACKAGE = "com.google.android.apps.walletnfcrel"

        /** 暫態系統浮層白名單（不視為離開 Google 錢包） */
        private val TRANSIENT_PACKAGES = setOf(
            "com.google.android.inputmethod.latin",   // Gboard 鍵盤
            "com.google.android.gms",                 // Google Play 服務（支付/身分驗證彈窗）
            "com.android.permissioncontroller",       // 系統權限對話框
            "android"                                 // 系統選擇器/自動填入浮層
        )

        @Volatile
        var isRunning: Boolean = false
            private set

        /** 依據使用者設定與權限狀態，自動啟動或停止監測服務 */
        fun syncServiceState(context: Context) {
            val appCtx = context.applicationContext
            val shouldRun = AppPrefs.isAutoWalletEnabled(appCtx) &&
                NfcController.hasUsageStatsPermission(appCtx)

            if (shouldRun) {
                if (!isRunning) {
                    start(appCtx)
                }
            } else {
                if (isRunning) {
                    stop(appCtx)
                }
            }
        }

        fun start(context: Context) {
            val appCtx = context.applicationContext
            val intent = Intent(appCtx, WalletMonitorService::class.java)
            try {
                ContextCompat.startForegroundService(appCtx, intent)
            } catch (e: Exception) {
                Log.w(TAG, "無法從目前狀態啟動前景監測服務", e)
            }
        }

        fun stop(context: Context) {
            val appCtx = context.applicationContext
            try {
                appCtx.stopService(Intent(appCtx, WalletMonitorService::class.java))
            } catch (e: Exception) {
                Log.w(TAG, "停止監測服務失敗", e)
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

    /** 輪詢前景切換事件的排程工作 */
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
                Log.e(TAG, "讀取使用量事件時發生例外", e)
            }

            mainHandler.postDelayed(this, POLL_INTERVAL_MS)
        }
    }

    /** 延遲關閉 NFC 的排程工作（防抖動，避免感應跳轉中斷） */
    private val pendingDisableRunnable = Runnable {
        if (!isWalletActive && AppPrefs.isAutoWalletEnabled(this)) {
            val shouldDisable = AppPrefs.isForceOffOnExit(this) || !nfcWasEnabledBeforeWallet
            if (shouldDisable && NfcController.isNfcEnabled(this)) {
                Log.i(TAG, "已離開 Google 錢包，自動關閉 NFC")
                NfcController.setNfcEnabled(this, false)
            }
        }
    }

    /** 監聽螢幕亮起與關閉：熄屏停止輪詢省電，亮屏立刻恢復監測 */
    private val screenReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            when (intent?.action) {
                Intent.ACTION_SCREEN_OFF -> {
                    stopPolling()
                    if (isWalletActive &&
                        AppPrefs.isAutoWalletEnabled(this@WalletMonitorService) &&
                        AppPrefs.isOffOnScreenOff(this@WalletMonitorService)
                    ) {
                        Log.i(TAG, "於 Google 錢包畫面鎖定螢幕，立即關閉 NFC")
                        activeWalletActivities.clear()
                        onWalletExited(immediate = true)
                    }
                }
                Intent.ACTION_SCREEN_ON,
                Intent.ACTION_USER_PRESENT -> {
                    startPolling()
                }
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

        if (powerManager.isInteractive) {
            startPolling()
        }
        Log.i(TAG, "Google 錢包監測服務（免無障礙版）已啟動")
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (!AppPrefs.isAutoWalletEnabled(this) || !NfcController.hasUsageStatsPermission(this)) {
            stopSelf()
            return START_NOT_STICKY
        }
        if (powerManager.isInteractive && !isPolling) {
            startPolling()
        }
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {
        isRunning = false
        stopPolling()
        mainHandler.removeCallbacks(pendingDisableRunnable)
        unregisterScreenReceiver()
        super.onDestroy()
        Log.i(TAG, "Google 錢包監測服務已停止")
    }

    private fun startPolling() {
        if (isPolling) return
        isPolling = true
        // 重新開始輪詢時，只讀取最近 1.5 秒內的新事件，避免誤觸舊紀錄
        lastEventTimestamp = maxOf(lastEventTimestamp, System.currentTimeMillis() - 1_500L)
        mainHandler.removeCallbacks(pollRunnable)
        mainHandler.post(pollRunnable)
    }

    private fun stopPolling() {
        isPolling = false
        mainHandler.removeCallbacks(pollRunnable)
    }

    /** 透過 UsageStatsManager 取得最新 App 切換事件 */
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
            if (event.timeStamp > newestTimestamp) {
                newestTimestamp = event.timeStamp
            }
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
                    if (cls.isNotEmpty()) {
                        activeWalletActivities.add(cls)
                    }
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

                if (pkg in TRANSIENT_PACKAGES) {
                    return
                }

                // 使用者已切回桌面（Pixel Launcher）或開啟其他 App
                Log.d(TAG, "偵測到離開 Google 錢包，切換至：$pkg ($cls)")
                activeWalletActivities.clear()
                onWalletExited(immediate = false)
            }

            UsageEvents.Event.ACTIVITY_STOPPED -> {
                // 處理鎖屏快捷錢包直接關閉回到鎖屏（沒有其他 Activity 啟動）的情境
                if (pkg == GOOGLE_WALLET_PACKAGE && isWalletActive) {
                    if (cls.isNotEmpty()) {
                        activeWalletActivities.remove(cls)
                    }
                    if (activeWalletActivities.isEmpty()) {
                        Log.d(TAG, "Google 錢包所有前景頁面皆已退至背景")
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
            Log.i(TAG, "偵測到開啟 Google 錢包（進入前 NFC 狀態：$nfcWasEnabledBeforeWallet）")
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
        val openAppIntent = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val pendingIntent = PendingIntent.getActivity(
            this,
            2002,
            openAppIntent,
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
            startForeground(
                NOTIFICATION_ID,
                notification,
                ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE
            )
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
        } catch (e: Exception) {
            Log.e(TAG, "註冊螢幕狀態廣播失敗", e)
        }
    }

    private fun unregisterScreenReceiver() {
        if (!screenReceiverRegistered) return
        try {
            unregisterReceiver(screenReceiver)
        } catch (e: Exception) {
            Log.w(TAG, "取消註冊螢幕狀態廣播失敗", e)
        } finally {
            screenReceiverRegistered = false
        }
    }
}
""")

    # 3.6 BootReceiver：開機自動恢復背景監測
    files[f"{pkg_path}/BootReceiver.kt"] = with_pkg("""\
package __PACKAGE_NAME__

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/**
 * 手機重新開機或 App 更新後，自動恢復 Google 錢包監測服務。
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

    # 3.7 MainActivity：主介面與權限設定中心（免無障礙版）
    files[f"{pkg_path}/MainActivity.kt"] = with_pkg("""\
package __PACKAGE_NAME__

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
import android.widget.TextView
import android.widget.Toast
import androidx.activity.enableEdgeToEdge
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import com.google.android.material.button.MaterialButton
import com.google.android.material.chip.ChipGroup
import com.google.android.material.materialswitch.MaterialSwitch

/**
 * 主控制介面（v1.1.0 免無障礙・銀行 App 相容版）：
 * 1. 即時檢視與測試 NFC 一鍵開關。
 * 2. 檢查 WRITE_SECURE_SETTINGS 權限，並提供一鍵複製 ADB / Shizuku 授權指令。
 * 3. 改用「使用量存取權（PACKAGE_USAGE_STATS）」偵測 Google 錢包，完全不需無障礙服務。
 * 4. 支援 Android 13–17「一鍵加入頂端快速設定方塊」。
 */
class MainActivity : AppCompatActivity() {

    private lateinit var tvNfcStatus: TextView
    private lateinit var btnToggleNfcTest: MaterialButton
    private lateinit var tvSecurePermBadge: TextView
    private lateinit var tvAdbCommand: TextView
    private lateinit var btnCopyAdb: MaterialButton
    private lateinit var tvUsagePermBadge: TextView
    private lateinit var btnOpenAppInfo: MaterialButton
    private lateinit var btnOpenUsageAccess: MaterialButton
    private lateinit var btnAddTile: MaterialButton
    private lateinit var switchAutoWallet: MaterialSwitch
    private lateinit var switchForceOff: MaterialSwitch
    private lateinit var switchScreenOff: MaterialSwitch
    private lateinit var chipGroupDelay: ChipGroup

    private var nfcReceiverRegistered = false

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
        // 每次回到 App 時自動同步啟動或停止背景錢包監測服務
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
        tvSecurePermBadge = findViewById(R.id.tvSecurePermBadge)
        tvAdbCommand = findViewById(R.id.tvAdbCommand)
        btnCopyAdb = findViewById(R.id.btnCopyAdb)
        tvUsagePermBadge = findViewById(R.id.tvUsagePermBadge)
        btnOpenAppInfo = findViewById(R.id.btnOpenAppInfo)
        btnOpenUsageAccess = findViewById(R.id.btnOpenUsageAccess)
        btnAddTile = findViewById(R.id.btnAddTile)
        switchAutoWallet = findViewById(R.id.switchAutoWallet)
        switchForceOff = findViewById(R.id.switchForceOff)
        switchScreenOff = findViewById(R.id.switchScreenOff)
        chipGroupDelay = findViewById(R.id.chipGroupDelay)

        val adbCmd = "pm grant $packageName android.permission.WRITE_SECURE_SETTINGS"
        tvAdbCommand.text = adbCmd
    }

    private fun setupListeners() {
        btnToggleNfcTest.setOnClickListener {
            if (!NfcController.hasSecureSettingsPermission(this)) {
                Toast.makeText(
                    this,
                    "請先透過 Shizuku（aShell）或電腦 ADB 授予 NFC 切換權限",
                    Toast.LENGTH_LONG
                ).show()
                return@setOnClickListener
            }
            val ok = NfcController.toggleNfc(this)
            if (!ok) {
                Toast.makeText(this, "切換失敗，請確認裝置支援 NFC 與權限狀態", Toast.LENGTH_SHORT).show()
            }
        }

        btnCopyAdb.setOnClickListener {
            val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
            val clip = ClipData.newPlainText("Shizuku Command", tvAdbCommand.text.toString())
            clipboard.setPrimaryClip(clip)
            Toast.makeText(this, "已複製授權指令（電腦 ADB 請於最前方加上 adb shell）", Toast.LENGTH_LONG).show()
        }

        // 開啟應用程式資訊（供允許受限制的設定，或自由關閉靜默背景通知）
        btnOpenAppInfo.setOnClickListener {
            try {
                val intent = Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                    data = Uri.fromParts("package", packageName, null)
                }
                startActivity(intent)
            } catch (e: Exception) {
                Toast.makeText(this, "無法開啟應用程式資訊", Toast.LENGTH_SHORT).show()
            }
        }

        // 前往系統「使用量存取權」設定頁
        btnOpenUsageAccess.setOnClickListener {
            try {
                val directIntent = Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS).apply {
                    data = Uri.fromParts("package", packageName, null)
                }
                startActivity(directIntent)
            } catch (_: Exception) {
                try {
                    startActivity(Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS))
                } catch (_: Exception) {
                    Toast.makeText(this, "無法開啟使用量存取權設定", Toast.LENGTH_SHORT).show()
                }
            }
        }

        btnAddTile.setOnClickListener {
            requestAddQuickTile()
        }

        switchAutoWallet.setOnCheckedChangeListener { _, isChecked ->
            AppPrefs.setAutoWalletEnabled(this, isChecked)
            updateWalletSubOptionsState(isChecked)
            if (isChecked && !NfcController.hasUsageStatsPermission(this)) {
                Toast.makeText(this, "請先開啟「使用量存取權」才能自動偵測 Google 錢包", Toast.LENGTH_LONG).show()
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
        tvSecurePermBadge.text = if (hasSecurePerm) "已授權 ✓" else "尚未授權（需執行一次）"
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
            hasUsagePerm && !autoEnabled -> "已授權（功能已暫停）"
            hasUsagePerm -> "已授權 ✓"
            else -> "尚未授權"
        }
        tvUsagePermBadge.setTextColor(
            ContextCompat.getColor(
                this,
                if (hasUsagePerm) android.R.color.holo_green_dark else android.R.color.holo_orange_dark
            )
        )

        NfcController.requestTileRefresh(this)
    }

    private fun requestAddQuickTile() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            val statusBarManager = getSystemService(StatusBarManager::class.java)
            statusBarManager.requestAddTileService(
                ComponentName(this, NfcQuickTileService::class.java),
                getString(R.string.tile_label),
                Icon.createWithResource(this, R.drawable.ic_nfc_on),
                ContextCompat.getMainExecutor(this)
            ) { resultCode ->
                val message = when (resultCode) {
                    StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ADDED ->
                        "已將「NFC 開關」加入頂端快速設定！"
                    StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ALREADY_ADDED ->
                        "「NFC 開關」已經在您的快速設定面板中了"
                    else ->
                        "未加入方塊（您也可以下拉選單後按編輯圖示手動拖曳加入）"
                }
                Toast.makeText(this, message, Toast.LENGTH_LONG).show()
            }
        } else {
            Toast.makeText(
                this,
                "請下拉頂端快速設定面板 → 點擊鉛筆編輯圖示 → 拖曳「NFC」方塊到上方",
                Toast.LENGTH_LONG
            ).show()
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
    # 4. XML 資源檔（UI 版面、字串、主題與向量圖示）
    # --------------------------------------------------------------------------
    files["app/src/main/res/values/strings.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">Pixel NFC 助手</string>
    <string name="tile_label">NFC</string>
    <string name="tile_state_on">已開啟</string>
    <string name="tile_state_off">已關閉</string>
    <string name="tile_state_turning_on">開啟中…</string>
    <string name="tile_state_turning_off">關閉中…</string>
    <string name="tile_state_need_setup">點此授權</string>
    <string name="tile_state_unavailable">不支援</string>
    <string name="monitor_channel_name">Google 錢包背景偵測（可關閉通知）</string>
    <string name="monitor_channel_desc">維持 Google 錢包自動開關 NFC 運作，關閉此通知不會影響自動開關功能。</string>
    <string name="monitor_notif_title">Google 錢包 NFC 自動控制運作中</string>
    <string name="monitor_notif_text">長按可關閉此通知，不會影響自動開關 NFC</string>
</resources>
"""

    files["app/src/main/res/values/themes.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.PixelNfcHelper" parent="Theme.Material3.DynamicColors.DayNight.NoActionBar">
        <item name="android:statusBarColor">@android:color/transparent</item>
        <item name="android:navigationBarColor">@android:color/transparent</item>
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

    # 主畫面 Material 3 介面佈局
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

        <!-- 標題區 -->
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
            android:layout_marginBottom="20dp"
            android:text="v1.1.0 免無障礙版（相容銀行 App）：一鍵快捷開關 &amp; 錢包自動控制"
            android:textAppearance="?attr/textAppearanceBodyMedium"
            android:textColor="?attr/colorOnSurfaceVariant" />

        <!-- 卡片 1：即時狀態與一鍵測試 -->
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
                        android:text="加入頂端方塊" />
                </LinearLayout>
            </LinearLayout>
        </com.google.android.material.card.MaterialCardView>

        <!-- 卡片 2：步驟一 — 一次性 WRITE_SECURE_SETTINGS 授權 -->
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
                        android:text="步驟 1：直接開關 NFC 權限"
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
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="8dp"
                    android:text="請透過手機端 Shizuku + aShell 執行下方指令一次即可（用電腦請在前面加上 adb shell）。設定完成後可安全關閉開發人員選項，避免銀行 App 警告："
                    android:textAppearance="?attr/textAppearanceBodySmall"
                    android:textColor="?attr/colorOnSurfaceVariant" />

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

        <!-- 卡片 3：步驟二 — 使用量存取權（免無障礙，不影響銀行 App） -->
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
                        android:text="步驟 2：使用量存取權（免無障礙）"
                        android:textAppearance="?attr/textAppearanceTitleMedium"
                        android:textStyle="bold" />

                    <TextView
                        android:id="@+id/tvUsagePermBadge"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="檢查中"
                        android:textStyle="bold" />
                </LinearLayout>

                <TextView
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="8dp"
                    android:text="本版完全移除無障礙服務，改用「使用量存取權」偵測 Google 錢包，銀行 App 皆可正常登入！若設定頁開關反灰，請先點「應用程式資訊」→ 右上角「⋮」→「允許受限制的設定」。"
                    android:textAppearance="?attr/textAppearanceBodySmall"
                    android:textColor="?attr/colorOnSurfaceVariant" />

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="12dp"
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
                        android:text="前往使用量存取權" />
                </LinearLayout>
            </LinearLayout>
        </com.google.android.material.card.MaterialCardView>

        <!-- 卡片 4：Google 錢包自動化細部設定 -->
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

                <TextView
                    android:layout_width="wrap_content"
                    android:layout_height="wrap_content"
                    android:text="Google 錢包自動化偏好"
                    android:textAppearance="?attr/textAppearanceTitleMedium"
                    android:textStyle="bold" />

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
                    android:text="退出錢包一律強制關閉 NFC（即使先前已手動開啟）" />

                <com.google.android.material.materialswitch.MaterialSwitch
                    android:id="@+id/switchScreenOff"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="4dp"
                    android:text="在錢包頁面直接關閉螢幕時同步關閉 NFC" />

                <TextView
                    android:layout_width="wrap_content"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="12dp"
                    android:text="離開錢包後延遲關閉時間（避免感應跳轉中斷）："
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
    # 5. GitHub Actions 自動編譯工作流程
    # --------------------------------------------------------------------------
    files[".github/workflows/build-apk.yml"] = """\
name: Build Pixel NFC Helper APK

on:
  push:
    branches: [ main, master ]
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout source
        uses: actions/checkout@v4

      - name: Set up JDK 17
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: '17'

      - name: Setup Gradle 8.11.1
        uses: gradle/actions/setup-gradle@v4
        with:
          gradle-version: '8.11.1'

      - name: Build Debug APK
        run: gradle assembleDebug --no-daemon

      - name: Upload APK Artifact
        uses: actions/upload-artifact@v4
        with:
          name: PixelNfcHelper-APK
          path: app/build/outputs/apk/debug/app-debug.apk
"""

    # --------------------------------------------------------------------------
    # 6. 專案 README 完整教學文件
    # --------------------------------------------------------------------------
    files["README.md"] = with_pkg("""\
# Pixel NFC 助手 v1.1.0（免無障礙・銀行 App 相容版）

## 核心功能
1. **頂端下拉一鍵 NFC 開關方塊**：點擊一下直接開啟/關閉 NFC，**絕不跳轉至系統 NFC 設定頁面**。
2. **Google 錢包自動開關 NFC（免無障礙）**：改用 Android 原生「使用量存取權（UsageStatsManager）」，徹底避開銀行 App 因無障礙服務拒絕登入的問題。

## 安裝至 Pixel 後的 2 個一次性設定（免 Root）
### 1. 授予直接開關 NFC 權限（重開機不失效）
透過手機 **Shizuku + aShell**（或電腦 `adb shell`）執行：
```bash
pm grant __PACKAGE_NAME__ android.permission.WRITE_SECURE_SETTINGS
```
*(選用：您也可以順便用 aShell 執行 `appops set __PACKAGE_NAME__ GET_USAGE_STATS allow` 直接開啟使用量存取權！)*

### 2. 開啟「使用量存取權」
1. 打開「Pixel NFC 助手」App → 點擊 **「前往使用量存取權」** → 開啟 **`Pixel NFC 助手`**。
2. 若開關反灰無法點擊，請先點 App 內的 **「應用程式資訊」** → 右上角 **「⋮」→「允許受限制的設定」**，再回去開啟即可。
3. 最後建議把「開發人員選項」關閉，確保所有銀行 App 順暢登入！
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

    print(f"[完成] 已成功建立 Pixel NFC 助手 v1.1.0（免無障礙版）專案於：{output_dir.resolve()}")
    print(f"[檔案數] 共產生 {len(files)} 個專案檔案。")


def try_build_apk(project_dir: Path) -> None:
    """若本機已安裝 Gradle 與 Android SDK，嘗試自動編譯 Debug APK。"""
    gradle_cmd = shutil.which("gradle")
    android_home = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")

    if not gradle_cmd or not android_home:
        print("\n[提示] 未偵測到本機 Gradle 或 Android SDK，請使用 Android Studio 或 GitHub Actions 編譯 APK。")
        return

    print("\n[建置中] 偵測到本機 Gradle 與 Android SDK，開始編譯 APK...")
    try:
        subprocess.run(
            [gradle_cmd, "assembleDebug", "--no-daemon"],
            cwd=str(project_dir),
            check=True,
        )
        apk_path = project_dir / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
        if apk_path.exists():
            print(f"\n[成功] APK 已編譯完成：{apk_path.resolve()}")
        else:
            print("\n[警告] 編譯結束但找不到預設路徑的 APK，請檢查 Gradle 輸出訊息。")
    except subprocess.CalledProcessError as exc:
        print(f"\n[錯誤] Gradle 編譯失敗（結束碼：{exc.returncode}），建議改用 Android Studio 或 GitHub Actions 編譯。")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="產生 Pixel NFC 助手 v1.1.0（免無障礙・銀行 App 相容版）Android 專案。"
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
        help="產生專案後，若本機已備妥 Gradle 與 Android SDK，自動執行編譯產出 APK。",
    )
    args = parser.parse_args()

    output_dir = Path(args.out)
    try:
        generate_project(output_dir)
        if args.build:
            try_build_apk(output_dir)
        return 0
    except Exception as exc:
        print(f"[發生錯誤] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
