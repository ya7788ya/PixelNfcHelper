#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pixel 11 Pro (Android 17) NFC 快捷開關 & Google 錢包自動開關 NFC — 完整 Android 專案產生器
================================================================================
功能說明：
1. 頂端下拉「快速設定方塊（Quick Settings Tile）」：
   - 點一下直接切換 NFC 開/關（不跳轉系統 NFC 設定頁、不需多按一次、不需再跳出）。
   - 支援長按開啟設定頁面，並即時同步系統 NFC 狀態與圖示。
   - 內建 Android 13–17「一鍵加入快速設定方塊」按鈕。
2. Google 錢包（Google Wallet）自動開關 NFC：
   - 透過輕量級、不讀取螢幕文字的無障礙服務（AccessibilityService）偵測前景 App。
   - 開啟 Google 錢包（com.google.android.apps.walletnfcrel）或 Pixel 快捷錢包時，自動開啟 NFC。
   - 離開 Google 錢包頁面（返回桌面、切換其他 App 或鎖定螢幕）時，自動關閉 NFC。
   - 智慧忽略指紋/生物辨識視窗、鍵盤與系統浮層，避免感應結帳驗證到一半 NFC 被誤關。

使用方式：
  python build_pixel_nfc_helper.py
  python build_pixel_nfc_helper.py --build   # 若本機已安裝 Gradle 與 Android SDK，自動編譯 APK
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
    回傳完整 Android 專案的所有檔案路徑與內容對照表。
    設計相容於 Pixel 11 Pro（Android 17 / API 37）與 Android 12–17。
    """
    files: Dict[str, str] = {}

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

    files["app/build.gradle.kts"] = f"""\
plugins {{
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}}

android {{
    namespace = "{PACKAGE_NAME}"
    compileSdk = 36

    defaultConfig {{
        applicationId = "{PACKAGE_NAME}"
        minSdk = 31
        targetSdk = 36
        versionCode = 1
        versionName = "1.0.0"
    }}

    buildTypes {{
        release {{
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }}
        debug {{
            isMinifyEnabled = false
        }}
    }}

    compileOptions {{
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }}

    kotlinOptions {{
        jvmTarget = "17"
    }}
}}

dependencies {{
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("androidx.activity:activity-ktx:1.10.1")
    implementation("com.google.android.material:material:1.12.0")
}}
"""

    files["app/proguard-rules.pro"] = """\
# 保留透過反射呼叫的 NfcAdapter 隱藏系統方法
-keepclassmembers class android.nfc.NfcAdapter {
    public boolean enable();
    public boolean disable();
    public boolean disable(boolean);
}
"""

    # --------------------------------------------------------------------------
    # 2. AndroidManifest.xml（宣告 NFC、受保護權限、快捷方塊服務與無障礙服務）
    # --------------------------------------------------------------------------
    files["app/src/main/AndroidManifest.xml"] = f"""\
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">

    <!-- 讀取 NFC 狀態與硬體控制權限 -->
    <uses-permission android:name="android.permission.NFC" />
    <!-- 一鍵直接開關 NFC 必備的系統安全設定權限（需透過 ADB 或 Shizuku 一次性授權） -->
    <uses-permission
        android:name="android.permission.WRITE_SECURE_SETTINGS"
        tools:ignore="ProtectedPermissions" />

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
            <!-- 告知 Pixel 系統此方塊為直接切換型開關 -->
            <meta-data
                android:name="android.service.quicksettings.TOGGLEABLE_TILE"
                android:value="true" />
            <!-- false 讓系統於每次下拉狀態列時自動同步最新 NFC 狀態 -->
            <meta-data
                android:name="android.service.quicksettings.ACTIVE_TILE"
                android:value="false" />
        </service>

        <!-- 功能 2：監測 Google 錢包進入與退出的無障礙服務 -->
        <service
            android:name=".WalletAccessibilityService"
            android:exported="true"
            android:label="@string/accessibility_service_label"
            android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE">
            <intent-filter>
                <action android:name="android.accessibilityservice.AccessibilityService" />
            </intent-filter>
            <meta-data
                android:name="android.accessibilityservice"
                android:resource="@xml/wallet_accessibility_config" />
        </service>

    </application>
</manifest>
"""

    # --------------------------------------------------------------------------
    # 3. Kotlin 原始碼
    # --------------------------------------------------------------------------
    pkg_path = "app/src/main/java/" + PACKAGE_NAME.replace(".", "/")

    # 3.1 Application：啟用 Pixel 原生 Material You 動態配色
    files[f"{pkg_path}/PixelNfcApp.kt"] = f"""\
package {PACKAGE_NAME}

import android.app.Application
import com.google.android.material.color.DynamicColors

/**
 * 應用程式進入點：
 * 自動套用 Pixel 原生 Material You 動態取色，完整支援淺色與深色模式。
 */
class PixelNfcApp : Application() {{
    override fun onCreate() {{
        super.onCreate()
        DynamicColors.applyToActivitiesIfAvailable(this)
    }}
}}
"""

    # 3.2 AppPrefs：儲存使用者設定
    files[f"{pkg_path}/AppPrefs.kt"] = f"""\
package {PACKAGE_NAME}

import android.content.Context
import android.content.SharedPreferences

/**
 * 集中管理偏好設定，控制 Google 錢包自動開關 NFC 的行為細節。
 */
object AppPrefs {{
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

    fun setAutoWalletEnabled(context: Context, enabled: Boolean) {{
        prefs(context).edit().putBoolean(KEY_AUTO_WALLET, enabled).apply()
    }}

    /**
     * 退出 Google 錢包時是否強制關閉 NFC：
     * - true（預設）：無論進錢包前 NFC 是否原本已開，離開錢包一律自動關閉。
     * - false：僅當 NFC 是由本程式自動開啟時才於離開後關閉。
     */
    fun isForceOffOnExit(context: Context): Boolean =
        prefs(context).getBoolean(KEY_FORCE_OFF_ON_EXIT, true)

    fun setForceOffOnExit(context: Context, forceOff: Boolean) {{
        prefs(context).edit().putBoolean(KEY_FORCE_OFF_ON_EXIT, forceOff).apply()
    }}

    /** 在 Google 錢包畫面直接按電源鍵鎖定螢幕時，是否同步自動關閉 NFC */
    fun isOffOnScreenOff(context: Context): Boolean =
        prefs(context).getBoolean(KEY_OFF_ON_SCREEN_OFF, true)

    fun setOffOnScreenOff(context: Context, enabled: Boolean) {{
        prefs(context).edit().putBoolean(KEY_OFF_ON_SCREEN_OFF, enabled).apply()
    }}

    /** 離開 Google 錢包後的延遲關閉毫秒數（預設 1200ms，避免結帳畫面跳轉中斷感應） */
    fun getExitDelayMs(context: Context): Long =
        prefs(context).getLong(KEY_EXIT_DELAY_MS, 1200L)

    fun setExitDelayMs(context: Context, delayMs: Long) {{
        prefs(context).edit().putLong(KEY_EXIT_DELAY_MS, delayMs).apply()
    }}
}}
"""

    # 3.3 NfcController：核心 NFC 硬體開關控制器
    files[f"{pkg_path}/NfcController.kt"] = f"""\
package {PACKAGE_NAME}

import android.Manifest
import android.content.ComponentName
import android.content.Context
import android.content.pm.PackageManager
import android.nfc.NfcAdapter
import android.service.quicksettings.TileService
import android.util.Log

/**
 * NFC 硬體控制核心：
 * 利用 Android @SystemApi 方法 NfcAdapter.enable() / disable()，
 * 搭配一次性授權的 WRITE_SECURE_SETTINGS 權限，免 Root 直接開關 NFC。
 */
object NfcController {{
    private const val TAG = "NfcController"

    /** 取得裝置預設 NFC 介面卡 */
    fun getAdapter(context: Context): NfcAdapter? =
        NfcAdapter.getDefaultAdapter(context.applicationContext)

    /** 檢查硬體是否支援 NFC */
    fun isNfcSupported(context: Context): Boolean = getAdapter(context) != null

    /** 讀取目前 NFC 是否為開啟狀態 */
    fun isNfcEnabled(context: Context): Boolean = getAdapter(context)?.isEnabled == true

    /** 檢查是否已透過 ADB / Shizuku 取得 WRITE_SECURE_SETTINGS 權限 */
    fun hasSecureSettingsPermission(context: Context): Boolean {{
        return context.checkSelfPermission(Manifest.permission.WRITE_SECURE_SETTINGS) ==
            PackageManager.PERMISSION_GRANTED
    }}

    /**
     * 直接設定 NFC 開啟或關閉。
     * @param enable true 為開啟 NFC，false 為關閉 NFC
     * @return 指令是否成功送出至系統 NFC 服務
     */
    fun setNfcEnabled(context: Context, enable: Boolean): Boolean {{
        val adapter = getAdapter(context) ?: run {{
            Log.w(TAG, "裝置不支援 NFC 或無法取得 NfcAdapter")
            return false
        }}

        if (!hasSecureSettingsPermission(context)) {{
            Log.w(TAG, "尚未授予 WRITE_SECURE_SETTINGS 權限，無法直接切換 NFC")
            return false
        }}

        // 若目前已經是目標狀態，無需重複呼叫系統服務
        if (adapter.isEnabled == enable) {{
            requestTileRefresh(context)
            return true
        }}

        return try {{
            val result = if (enable) {{
                val enableMethod = NfcAdapter::class.java.getMethod("enable")
                enableMethod.invoke(adapter) as? Boolean ?: false
            }} else {{
                invokeDisable(adapter)
            }}
            Log.i(TAG, "設定 NFC 狀態 -> $enable，結果：$result")
            requestTileRefresh(context)
            result
        }} catch (e: SecurityException) {{
            Log.e(TAG, "權限不足，無法切換 NFC", e)
            false
        }} catch (e: Exception) {{
            Log.e(TAG, "呼叫系統 NFC 切換方法時發生例外", e)
            false
        }}
    }}

    /**
     * 嘗試呼叫 NfcAdapter.disable()，並提供 disable(boolean persist) 備援。
     */
    private fun invokeDisable(adapter: NfcAdapter): Boolean {{
        return try {{
            val disableMethod = NfcAdapter::class.java.getMethod("disable")
            disableMethod.invoke(adapter) as? Boolean ?: false
        }} catch (e: NoSuchMethodException) {{
            val disablePersistMethod =
                NfcAdapter::class.java.getMethod("disable", Boolean::class.javaPrimitiveType)
            disablePersistMethod.invoke(adapter, true) as? Boolean ?: false
        }}
    }}

    /** 一鍵反轉目前的 NFC 開關狀態 */
    fun toggleNfc(context: Context): Boolean {{
        val targetState = !isNfcEnabled(context)
        return setNfcEnabled(context, targetState)
    }}

    /** 主動通知系統刷新頂端下拉的快速設定方塊狀態 */
    fun requestTileRefresh(context: Context) {{
        try {{
            TileService.requestListeningState(
                context.applicationContext,
                ComponentName(context.applicationContext, NfcQuickTileService::class.java)
            )
        }} catch (e: Exception) {{
            Log.w(TAG, "要求刷新快速設定方塊失敗", e)
        }}
    }}
}}
"""

    # 3.4 NfcQuickTileService：功能 1 — 頂端下拉一鍵開關 NFC 方塊
    files[f"{pkg_path}/NfcQuickTileService.kt"] = f"""\
package {PACKAGE_NAME}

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
class NfcQuickTileService : TileService() {{

    companion object {{
        private const val TAG = "NfcQuickTileService"
    }}

    private var receiverRegistered = false

    /** 監聽系統 NFC 狀態變更廣播，確保下拉方塊圖示與文字即時同步 */
    private val nfcStateReceiver = object : BroadcastReceiver() {{
        override fun onReceive(context: Context?, intent: Intent?) {{
            if (intent?.action == NfcAdapter.ACTION_ADAPTER_STATE_CHANGED) {{
                val state = intent.getIntExtra(
                    NfcAdapter.EXTRA_ADAPTER_STATE,
                    NfcAdapter.STATE_OFF
                )
                updateTileForState(state)
            }}
        }}
    }}

    override fun onStartListening() {{
        super.onStartListening()
        registerNfcReceiver()
        syncCurrentNfcState()
    }}

    override fun onStopListening() {{
        unregisterNfcReceiver()
        super.onStopListening()
    }}

    override fun onClick() {{
        super.onClick()
        if (!NfcController.isNfcSupported(this)) {{
            updateTileUnavailable()
            return
        }}

        // 尚未授予 WRITE_SECURE_SETTINGS 時，引導至 App 內完成一次性授權
        if (!NfcController.hasSecureSettingsPermission(this)) {{
            openSetupActivity()
            return
        }}

        // 直接執行一鍵切換（完全不開啟系統 NFC 設定頁）
        val targetEnable = !NfcController.isNfcEnabled(this)

        // 先行更新過渡態提供即時觸控回饋，再呼叫硬體切換
        updateTileForState(
            if (targetEnable) NfcAdapter.STATE_TURNING_ON else NfcAdapter.STATE_TURNING_OFF
        )

        val success = NfcController.setNfcEnabled(this, targetEnable)
        if (!success) {{
            // 若呼叫失敗，恢復顯示實際硬體狀態
            syncCurrentNfcState()
        }}
    }}

    /** 讀取目前硬體狀態並更新方塊顯示 */
    private fun syncCurrentNfcState() {{
        if (!NfcController.isNfcSupported(this)) {{
            updateTileUnavailable()
            return
        }}
        val currentState = if (NfcController.isNfcEnabled(this)) {{
            NfcAdapter.STATE_ON
        }} else {{
            NfcAdapter.STATE_OFF
        }}
        updateTileForState(currentState)
    }}

    /** 依據系統 NFC 四種狀態更新方塊高亮、圖示與副標題 */
    private fun updateTileForState(nfcState: Int) {{
        val tile = qsTile ?: return
        tile.label = getString(R.string.tile_label)

        when (nfcState) {{
            NfcAdapter.STATE_ON -> {{
                tile.state = Tile.STATE_ACTIVE
                tile.icon = Icon.createWithResource(this, R.drawable.ic_nfc_on)
                tile.subtitle = getString(R.string.tile_state_on)
            }}
            NfcAdapter.STATE_TURNING_ON -> {{
                tile.state = Tile.STATE_ACTIVE
                tile.icon = Icon.createWithResource(this, R.drawable.ic_nfc_on)
                tile.subtitle = getString(R.string.tile_state_turning_on)
            }}
            NfcAdapter.STATE_TURNING_OFF -> {{
                tile.state = Tile.STATE_INACTIVE
                tile.icon = Icon.createWithResource(this, R.drawable.ic_nfc_off)
                tile.subtitle = getString(R.string.tile_state_turning_off)
            }}
            else -> {{
                tile.state = Tile.STATE_INACTIVE
                tile.icon = Icon.createWithResource(this, R.drawable.ic_nfc_off)
                tile.subtitle = if (NfcController.hasSecureSettingsPermission(this)) {{
                    getString(R.string.tile_state_off)
                }} else {{
                    getString(R.string.tile_state_need_setup)
                }}
            }}
        }}
        tile.updateTile()
    }}

    private fun updateTileUnavailable() {{
        val tile = qsTile ?: return
        tile.state = Tile.STATE_UNAVAILABLE
        tile.label = getString(R.string.tile_label)
        tile.subtitle = getString(R.string.tile_state_unavailable)
        tile.icon = Icon.createWithResource(this, R.drawable.ic_nfc_off)
        tile.updateTile()
    }}

    /** 相容 Android 14–17 規範：使用 PendingIntent 開啟主畫面 */
    private fun openSetupActivity() {{
        val intent = Intent(this, MainActivity::class.java).apply {{
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
        }}
        try {{
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {{
                val pendingIntent = PendingIntent.getActivity(
                    this,
                    1001,
                    intent,
                    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
                )
                startActivityAndCollapse(pendingIntent)
            }} else {{
                @Suppress("DEPRECATION")
                startActivityAndCollapse(intent)
            }}
        }} catch (e: Exception) {{
            Log.e(TAG, "開啟設定畫面失敗", e)
        }}
    }}

    private fun registerNfcReceiver() {{
        if (receiverRegistered) return
        val filter = IntentFilter(NfcAdapter.ACTION_ADAPTER_STATE_CHANGED)
        try {{
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {{
                registerReceiver(nfcStateReceiver, filter, Context.RECEIVER_EXPORTED)
            }} else {{
                @Suppress("UnspecifiedRegisterReceiverFlag")
                registerReceiver(nfcStateReceiver, filter)
            }}
            receiverRegistered = true
        }} catch (e: Exception) {{
            Log.e(TAG, "註冊 NFC 狀態廣播失敗", e)
        }}
    }}

    private fun unregisterNfcReceiver() {{
        if (!receiverRegistered) return
        try {{
            unregisterReceiver(nfcStateReceiver)
        }} catch (e: Exception) {{
            Log.w(TAG, "取消註冊 NFC 狀態廣播失敗", e)
        }} finally {{
            receiverRegistered = false
        }}
    }}
}}
"""

    # 3.5 WalletAccessibilityService：功能 2 — Google 錢包自動開關 NFC 服務
    files[f"{pkg_path}/WalletAccessibilityService.kt"] = f"""\
package {PACKAGE_NAME}

import android.accessibilityservice.AccessibilityService
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.util.Log
import android.view.accessibility.AccessibilityEvent

/**
 * 功能 2：監控 Google 錢包開啟與退出，自動控制 NFC 開關。
 *
 * 隱私保護設計：
 * - canRetrieveWindowContent="false"，完全不讀取畫面文字、卡片資訊或密碼。
 * - 僅接收前景視窗切換的套件名稱（packageName）與類別名稱（className）。
 *
 * 穩定度設計：
 * - 自動忽略指紋驗證視窗、輸入法、Google Play 服務驗證彈窗與系統通知列，
 *   避免使用者正在驗證身分結帳時 NFC 被誤判退出而提前關閉。
 * - 支援鎖定螢幕（ACTION_SCREEN_OFF）時同步關閉 NFC。
 */
class WalletAccessibilityService : AccessibilityService() {{

    companion object {{
        private const val TAG = "WalletA11yService"

        /** Google 錢包官方套件名稱 */
        private const val GOOGLE_WALLET_PACKAGE = "com.google.android.apps.walletnfcrel"

        /** 暫態系統浮層白名單（不視為離開 Google 錢包） */
        private val TRANSIENT_PACKAGES = setOf(
            "com.google.android.inputmethod.latin",   // Gboard 鍵盤
            "com.google.android.gms",                 // Google Play 服務（支付/身分驗證彈窗）
            "com.android.permissioncontroller",       // 系統權限對話框
            "android"                                 // 系統選擇器/自動填入浮層
        )
    }}

    private val mainHandler = Handler(Looper.getMainLooper())
    private var isWalletActive = false
    private var nfcWasEnabledBeforeWallet = false
    private var screenReceiverRegistered = false

    /** 延遲關閉 NFC 的排程工作（防抖動，避免錢包內部切頁閃斷） */
    private val pendingDisableRunnable = Runnable {{
        if (!isWalletActive && AppPrefs.isAutoWalletEnabled(this)) {{
            val shouldDisable = AppPrefs.isForceOffOnExit(this) || !nfcWasEnabledBeforeWallet
            if (shouldDisable && NfcController.isNfcEnabled(this)) {{
                Log.i(TAG, "已離開 Google 錢包，自動關閉 NFC")
                NfcController.setNfcEnabled(this, false)
            }}
        }}
    }}

    /** 監聽螢幕關閉事件：若在 Google 錢包畫面直接鎖屏，同步關閉 NFC */
    private val screenOffReceiver = object : BroadcastReceiver() {{
        override fun onReceive(context: Context?, intent: Intent?) {{
            if (intent?.action == Intent.ACTION_SCREEN_OFF) {{
                if (isWalletActive && AppPrefs.isAutoWalletEnabled(this@WalletAccessibilityService) &&
                    AppPrefs.isOffOnScreenOff(this@WalletAccessibilityService)
                ) {{
                    Log.i(TAG, "於 Google 錢包畫面鎖定螢幕，自動關閉 NFC")
                    onWalletExited(immediate = true)
                }}
            }}
        }}
    }}

    override fun onServiceConnected() {{
        super.onServiceConnected()
        registerScreenOffReceiver()
        Log.i(TAG, "Google 錢包 NFC 自動控制服務已啟動")
    }}

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {{
        if (event == null) return
        if (event.eventType != AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED) return
        if (!AppPrefs.isAutoWalletEnabled(this)) return

        val packageName = event.packageName?.toString() ?: return
        val className = event.className?.toString() ?: ""

        // 1. 判斷是否進入 Google 錢包（包含 Pixel 系統的快速存取錢包）
        val isWalletApp = packageName == GOOGLE_WALLET_PACKAGE
        val isPixelQuickWallet = packageName == "com.android.systemui" &&
            className.contains("Wallet", ignoreCase = true)

        if (isWalletApp || isPixelQuickWallet) {{
            onWalletEntered()
            return
        }}

        // 2. 若目前不在錢包狀態中，其他 App 切換不需處理
        if (!isWalletActive) return

        // 3. 若為系統 UI（例如指紋辨識彈窗、音量條、下拉狀態列）
        if (packageName == "com.android.systemui") {{
            // 若使用者在鎖定畫面關閉快捷錢包回到鎖屏主畫面，才視為退出
            val isReturningToKeyguard = className.contains("Keyguard", ignoreCase = true) &&
                !className.contains("Biometric", ignoreCase = true)
            if (isReturningToKeyguard) {{
                onWalletExited(immediate = false)
            }}
            return
        }}

        // 4. 忽略常見暫態浮層（鍵盤、驗證視窗等）
        if (packageName in TRANSIENT_PACKAGES) {{
            return
        }}

        // 5. 已切換至其他 App 或 Pixel 桌面（com.google.android.apps.nexuslauncher）
        Log.d(TAG, "偵測到離開錢包，切換至：$packageName ($className)")
        onWalletExited(immediate = false)
    }}

    /** 進入 Google 錢包頁面：取消任何待關閉任務並立即開啟 NFC */
    private fun onWalletEntered() {{
        mainHandler.removeCallbacks(pendingDisableRunnable)

        if (!isWalletActive) {{
            nfcWasEnabledBeforeWallet = NfcController.isNfcEnabled(this)
            isWalletActive = true
            Log.i(TAG, "開啟 Google 錢包（進入前 NFC 狀態：$nfcWasEnabledBeforeWallet）")
        }}

        if (!NfcController.isNfcEnabled(this)) {{
            NfcController.setNfcEnabled(this, true)
        }}
    }}

    /** 退出 Google 錢包頁面：依照設定延遲或立即關閉 NFC */
    private fun onWalletExited(immediate: Boolean) {{
        isWalletActive = false
        mainHandler.removeCallbacks(pendingDisableRunnable)

        val delayMs = if (immediate) 0L else AppPrefs.getExitDelayMs(this)
        if (delayMs <= 0L) {{
            pendingDisableRunnable.run()
        }} else {{
            mainHandler.postDelayed(pendingDisableRunnable, delayMs)
        }}
    }}

    override fun onInterrupt() {{
        mainHandler.removeCallbacks(pendingDisableRunnable)
    }}

    override fun onDestroy() {{
        mainHandler.removeCallbacks(pendingDisableRunnable)
        unregisterScreenOffReceiver()
        super.onDestroy()
    }}

    private fun registerScreenOffReceiver() {{
        if (screenReceiverRegistered) return
        val filter = IntentFilter(Intent.ACTION_SCREEN_OFF)
        try {{
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {{
                registerReceiver(screenOffReceiver, filter, Context.RECEIVER_EXPORTED)
            }} else {{
                @Suppress("UnspecifiedRegisterReceiverFlag")
                registerReceiver(screenOffReceiver, filter)
            }}
            screenReceiverRegistered = true
        }} catch (e: Exception) {{
            Log.e(TAG, "註冊螢幕關閉廣播失敗", e)
        }}
    }}

    private fun unregisterScreenOffReceiver() {{
        if (!screenReceiverRegistered) return
        try {{
            unregisterReceiver(screenOffReceiver)
        }} catch (e: Exception) {{
            Log.w(TAG, "取消註冊螢幕關閉廣播失敗", e)
        }} finally {{
            screenReceiverRegistered = false
        }}
    }}
}}
"""

    # 3.6 MainActivity：主介面與權限設定中心
    files[f"{pkg_path}/MainActivity.kt"] = f"""\
package {PACKAGE_NAME}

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
import android.text.TextUtils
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
 * 主控制介面：
 * 1. 即時檢視與測試 NFC 一鍵開關。
 * 2. 檢查 WRITE_SECURE_SETTINGS 權限狀態，並提供一鍵複製 ADB 授權指令。
 * 3. 檢查無障礙服務狀態，提供開啟「應用程式資訊（允許受限制的設定）」與「無障礙設定」捷徑。
 * 4. 支援 Android 13–17「一鍵加入頂端快速設定方塊」。
 * 5. 自訂 Google 錢包自動開關 NFC 的細節與關閉延遲時間。
 */
class MainActivity : AppCompatActivity() {{

    private lateinit var tvNfcStatus: TextView
    private lateinit var btnToggleNfcTest: MaterialButton
    private lateinit var tvSecurePermBadge: TextView
    private lateinit var tvAdbCommand: TextView
    private lateinit var btnCopyAdb: MaterialButton
    private lateinit var tvA11yBadge: TextView
    private lateinit var btnOpenAppInfo: MaterialButton
    private lateinit var btnOpenAccessibility: MaterialButton
    private lateinit var btnAddTile: MaterialButton
    private lateinit var switchAutoWallet: MaterialSwitch
    private lateinit var switchForceOff: MaterialSwitch
    private lateinit var switchScreenOff: MaterialSwitch
    private lateinit var chipGroupDelay: ChipGroup

    private var nfcReceiverRegistered = false

    private val nfcStateReceiver = object : BroadcastReceiver() {{
        override fun onReceive(context: Context?, intent: Intent?) {{
            if (intent?.action == NfcAdapter.ACTION_ADAPTER_STATE_CHANGED) {{
                refreshUiStatus()
            }}
        }}
    }}

    override fun onCreate(savedInstanceState: Bundle?) {{
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContentView(R.layout.activity_main)

        // 適配 Pixel 11 Pro 滿版邊到邊（Edge-to-Edge）顯示安全區域
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.mainRoot)) {{ view, insets ->
            val systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            view.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom)
            insets
        }}

        bindViews()
        setupListeners()
        loadPreferences()
    }}

    override fun onResume() {{
        super.onResume()
        registerNfcReceiver()
        refreshUiStatus()
    }}

    override fun onPause() {{
        unregisterNfcReceiver()
        super.onPause()
    }}

    private fun bindViews() {{
        tvNfcStatus = findViewById(R.id.tvNfcStatus)
        btnToggleNfcTest = findViewById(R.id.btnToggleNfcTest)
        tvSecurePermBadge = findViewById(R.id.tvSecurePermBadge)
        tvAdbCommand = findViewById(R.id.tvAdbCommand)
        btnCopyAdb = findViewById(R.id.btnCopyAdb)
        tvA11yBadge = findViewById(R.id.tvA11yBadge)
        btnOpenAppInfo = findViewById(R.id.btnOpenAppInfo)
        btnOpenAccessibility = findViewById(R.id.btnOpenAccessibility)
        btnAddTile = findViewById(R.id.btnAddTile)
        switchAutoWallet = findViewById(R.id.switchAutoWallet)
        switchForceOff = findViewById(R.id.switchForceOff)
        switchScreenOff = findViewById(R.id.switchScreenOff)
        chipGroupDelay = findViewById(R.id.chipGroupDelay)

        val adbCmd = "adb shell pm grant $packageName android.permission.WRITE_SECURE_SETTINGS"
        tvAdbCommand.text = adbCmd
    }}

    private fun setupListeners() {{
        // 測試一鍵切換 NFC
        btnToggleNfcTest.setOnClickListener {{
            if (!NfcController.hasSecureSettingsPermission(this)) {{
                Toast.makeText(
                    this,
                    "請先透過 ADB 或 Shizuku 授予 WRITE_SECURE_SETTINGS 權限",
                    Toast.LENGTH_LONG
                ).show()
                return@setOnClickListener
            }}
            val ok = NfcController.toggleNfc(this)
            if (!ok) {{
                Toast.makeText(this, "切換失敗，請確認裝置支援 NFC 與權限狀態", Toast.LENGTH_SHORT).show()
            }}
        }}

        // 複製 ADB 指令
        btnCopyAdb.setOnClickListener {{
            val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
            val clip = ClipData.newPlainText("ADB Command", tvAdbCommand.text.toString())
            clipboard.setPrimaryClip(clip)
            Toast.makeText(this, "已複製 ADB 授權指令", Toast.LENGTH_SHORT).show()
        }}

        // 開啟應用程式資訊（供 Android 13–17 點右上角「⋮ → 允許受限制的設定」）
        btnOpenAppInfo.setOnClickListener {{
            try {{
                val intent = Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {{
                    data = Uri.fromParts("package", packageName, null)
                }}
                startActivity(intent)
            }} catch (e: Exception) {{
                Toast.makeText(this, "無法開啟應用程式資訊", Toast.LENGTH_SHORT).show()
            }}
        }}

        // 前往無障礙設定啟用 Google 錢包偵測服務
        btnOpenAccessibility.setOnClickListener {{
            try {{
                startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
            }} catch (e: Exception) {{
                Toast.makeText(this, "無法開啟無障礙設定", Toast.LENGTH_SHORT).show()
            }}
        }}

        // 一鍵加入頂端快速設定方塊（Android 13+ 原生 API）
        btnAddTile.setOnClickListener {{
            requestAddQuickTile()
        }}

        // 自動控制開關設定
        switchAutoWallet.setOnCheckedChangeListener {{ _, isChecked ->
            AppPrefs.setAutoWalletEnabled(this, isChecked)
            updateWalletSubOptionsState(isChecked)
        }}

        switchForceOff.setOnCheckedChangeListener {{ _, isChecked ->
            AppPrefs.setForceOffOnExit(this, isChecked)
        }}

        switchScreenOff.setOnCheckedChangeListener {{ _, isChecked ->
            AppPrefs.setOffOnScreenOff(this, isChecked)
        }}

        chipGroupDelay.setOnCheckedStateChangeListener {{ _, checkedIds ->
            val selectedId = checkedIds.firstOrNull() ?: return@setOnCheckedStateChangeListener
            val delayMs = when (selectedId) {{
                R.id.chipDelay0 -> 0L
                R.id.chipDelay1200 -> 1200L
                R.id.chipDelay3000 -> 3000L
                R.id.chipDelay5000 -> 5000L
                else -> 1200L
            }}
            AppPrefs.setExitDelayMs(this, delayMs)
        }}
    }}

    private fun loadPreferences() {{
        val autoEnabled = AppPrefs.isAutoWalletEnabled(this)
        switchAutoWallet.isChecked = autoEnabled
        switchForceOff.isChecked = AppPrefs.isForceOffOnExit(this)
        switchScreenOff.isChecked = AppPrefs.isOffOnScreenOff(this)
        updateWalletSubOptionsState(autoEnabled)

        val delayChipId = when (AppPrefs.getExitDelayMs(this)) {{
            0L -> R.id.chipDelay0
            3000L -> R.id.chipDelay3000
            5000L -> R.id.chipDelay5000
            else -> R.id.chipDelay1200
        }}
        chipGroupDelay.check(delayChipId)
    }}

    private fun updateWalletSubOptionsState(enabled: Boolean) {{
        switchForceOff.isEnabled = enabled
        switchScreenOff.isEnabled = enabled
        for (i in 0 until chipGroupDelay.childCount) {{
            chipGroupDelay.getChildAt(i).isEnabled = enabled
        }}
    }}

    /** 刷新目前 NFC 狀態、WRITE_SECURE_SETTINGS 權限與無障礙服務啟用狀態 */
    private fun refreshUiStatus() {{
        val supported = NfcController.isNfcSupported(this)
        val nfcOn = NfcController.isNfcEnabled(this)
        tvNfcStatus.text = when {{
            !supported -> "此裝置不支援 NFC"
            nfcOn -> "目前 NFC 狀態：已開啟"
            else -> "目前 NFC 狀態：已關閉"
        }}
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

        val a11yEnabled = isAccessibilityServiceEnabled()
        tvA11yBadge.text = if (a11yEnabled) "執行中 ✓" else "尚未啟用"
        tvA11yBadge.setTextColor(
            ContextCompat.getColor(
                this,
                if (a11yEnabled) android.R.color.holo_green_dark else android.R.color.holo_orange_dark
            )
        )

        NfcController.requestTileRefresh(this)
    }}

    /** 檢查 WalletAccessibilityService 是否已在系統無障礙設定中啟用 */
    private fun isAccessibilityServiceEnabled(): Boolean {{
        val expectedComponent = ComponentName(this, WalletAccessibilityService::class.java)
            .flattenToString()
        val enabledServices = Settings.Secure.getString(
            contentResolver,
            Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES
        ) ?: return false

        val splitter = TextUtils.SimpleStringSplitter(':')
        splitter.setString(enabledServices)
        while (splitter.hasNext()) {{
            val component = splitter.next()
            if (component.equals(expectedComponent, ignoreCase = true)) {{
                return true
            }}
        }}
        return false
    }}

    /** 透過 Android 13+ StatusBarManager 彈出系統視窗，一鍵加入快速設定方塊 */
    private fun requestAddQuickTile() {{
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {{
            val statusBarManager = getSystemService(StatusBarManager::class.java)
            statusBarManager.requestAddTileService(
                ComponentName(this, NfcQuickTileService::class.java),
                getString(R.string.tile_label),
                Icon.createWithResource(this, R.drawable.ic_nfc_on),
                ContextCompat.getMainExecutor(this)
            ) {{ resultCode ->
                val message = when (resultCode) {{
                    StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ADDED ->
                        "已將「NFC 開關」加入頂端快速設定！"
                    StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ALREADY_ADDED ->
                        "「NFC 開關」已經在您的快速設定面板中了"
                    else ->
                        "未加入方塊（您也可以下拉選單後按編輯圖示手動拖曳加入）"
                }}
                Toast.makeText(this, message, Toast.LENGTH_LONG).show()
            }}
        }} else {{
            Toast.makeText(
                this,
                "請下拉頂端快速設定面板 → 點擊鉛筆編輯圖示 → 拖曳「NFC」方塊到上方",
                Toast.LENGTH_LONG
            ).show()
        }}
    }}

    private fun registerNfcReceiver() {{
        if (nfcReceiverRegistered) return
        val filter = IntentFilter(NfcAdapter.ACTION_ADAPTER_STATE_CHANGED)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {{
            registerReceiver(nfcStateReceiver, filter, Context.RECEIVER_EXPORTED)
        }} else {{
            @Suppress("UnspecifiedRegisterReceiverFlag")
            registerReceiver(nfcStateReceiver, filter)
        }}
        nfcReceiverRegistered = true
    }}

    private fun unregisterNfcReceiver() {{
        if (!nfcReceiverRegistered) return
        try {{
            unregisterReceiver(nfcStateReceiver)
        }} catch (_: Exception) {{
        }} finally {{
            nfcReceiverRegistered = false
        }}
    }}
}}
"""

    # --------------------------------------------------------------------------
    # 4. XML 資源檔（UI 版面、字串、主題、無障礙設定與向量圖示）
    # --------------------------------------------------------------------------
    files["app/src/main/res/xml/wallet_accessibility_config.xml"] = """\
<?xml version="1.0" encoding="utf-8"?>
<accessibility-service xmlns:android="http://schemas.android.com/apk/res/android"
    android:accessibilityEventTypes="typeWindowStateChanged"
    android:accessibilityFeedbackType="feedbackGeneric"
    android:accessibilityFlags="flagDefault"
    android:canRetrieveWindowContent="false"
    android:description="@string/accessibility_service_description"
    android:notificationTimeout="100" />
"""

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
    <string name="accessibility_service_label">Google 錢包自動開關 NFC</string>
    <string name="accessibility_service_description">僅偵測您是否開啟或離開 Google 錢包頁面，以自動開啟與關閉 NFC。本服務不會讀取任何螢幕文字、卡片號碼或隱私資料。</string>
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

    # NFC 開啟圖示（原生 Material 風格）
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

    # NFC 關閉圖示（帶斜線，直覺辨識已關閉狀態）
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
            android:text="專為 Pixel 11 Pro 設計：一鍵快捷開關 &amp; Google 錢包自動控制"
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
                    android:text="Android 基於安全性不允許一般 App 直接切換 NFC。請透過電腦 USB ADB（或手機端 Shizuku + aShell）執行下方指令一次即可，重新開機也不會失效："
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
                    android:text="複製 ADB 授權指令" />
            </LinearLayout>
        </com.google.android.material.card.MaterialCardView>

        <!-- 卡片 3：步驟二 — 無障礙服務（Google 錢包自動開關） -->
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
                        android:text="步驟 2：Google 錢包偵測服務"
                        android:textAppearance="?attr/textAppearanceTitleMedium"
                        android:textStyle="bold" />

                    <TextView
                        android:id="@+id/tvA11yBadge"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="檢查中"
                        android:textStyle="bold" />
                </LinearLayout>

                <TextView
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="8dp"
                    android:text="手動安裝 APK 時，Android 17 預設會鎖定無障礙權限。若無法開啟，請先點「應用程式資訊」→ 右上角「⋮」→「允許受限制的設定」，再前往啟用無障礙服務。"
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
                        android:id="@+id/btnOpenAccessibility"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="前往無障礙設定" />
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
    # 5. GitHub Actions 免安裝自動雲端編譯 APK 工作流程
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
    files["README.md"] = f"""\
# Pixel NFC 助手（專為 Google Pixel 11 Pro / Android 17 設計）

## 核心功能
1. **頂端下拉一鍵 NFC 開關方塊**：點擊一下直接開啟/關閉 NFC，**絕不跳轉至系統 NFC 設定頁面**。
2. **Google 錢包自動開關 NFC**：開啟 Google 錢包（`com.google.android.apps.walletnfcrel`）自動開 NFC；退出頁面或鎖定螢幕自動關 NFC，並智慧忽略指紋驗證與系統浮層。

## 如何產生 APK 檔案？
### 方法 A（最簡單，免裝 Android Studio — 使用 GitHub Actions 雲端編譯）
1. 在 GitHub 建立一個免費新儲存庫（可設為 Private）。
2. 將本資料夾所有檔案上傳（push）至該儲存庫。
3. 點擊上方 **Actions** 分頁，等待約 1–2 分鐘即可直接下載編譯好的 `PixelNfcHelper-APK`（內含 `app-debug.apk`）。

### 方法 B（本機 Android Studio 編譯）
1. 開啟 Android Studio → **Open** 選擇本 `PixelNfcHelper` 資料夾。
2. 等待 Gradle Sync 完成。
3. 點擊上方選單 **Build → Build Bundle(s) / APK(s) → Build APK(s)**。
4. 產出的 APK 位於 `app/build/outputs/apk/debug/app-debug.apk`。

## 安裝至 Pixel 11 Pro 後的 2 個一次性設定（免 Root）
### 1. 授予直接開關 NFC 權限（重開機後依然有效）
- 開啟 Pixel 的「開發人員選項 → USB 偵錯」，接上電腦後執行：
  ```bash
  adb shell pm grant {PACKAGE_NAME} android.permission.WRITE_SECURE_SETTINGS
  ```
- 若不想接電腦，也可以用手機端的 **Shizuku + aShell（無線偵錯）** 執行同一條 `pm grant` 指令。

### 2. 啟用 Google 錢包偵測無障礙服務
1. 打開「Pixel NFC 助手」App → 點擊 **「應用程式資訊」** → 點右上角 **「⋮」→「允許受限制的設定」**（Android 13–17 保護機制）。
2. 回到 App 點擊 **「前往無障礙設定」** → 開啟 **「Google 錢包自動開關 NFC」**。
3. 點擊 **「加入頂端方塊」**，即可一鍵將 NFC 方塊加到頂端下拉設定面板！
"""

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

    print(f"[完成] 已成功建立 Pixel 11 Pro NFC 助手專案於：{output_dir.resolve()}")
    print(f"[檔案數] 共產生 {len(files)} 個專案檔案。")


def try_build_apk(project_dir: Path) -> None:
    """若本機已安裝 Gradle 與 Android SDK，嘗試自動編譯 Debug APK。"""
    gradle_cmd = shutil.which("gradle")
    android_home = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")

    if not gradle_cmd:
        print("\n[提示] 系統尚未安裝全域 gradle 指令，略過本機自動編譯。")
        print("請使用 Android Studio 開啟專案，或上傳至 GitHub 透過 Actions 雲端編譯 APK。")
        return

    if not android_home:
        print("\n[提示] 尚未設定 ANDROID_HOME / ANDROID_SDK_ROOT 環境變數，略過本機自動編譯。")
        print("請使用 Android Studio 開啟專案，或上傳至 GitHub 透過 Actions 雲端編譯 APK。")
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
        description="產生專為 Google Pixel 11 Pro (Android 17) 設計的 NFC 一鍵開關與 Google 錢包自動化 Android 專案。"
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
        else:
            print("\n下一步建議：")
            print(f"  1. 若電腦沒有 Android Studio：將 {output_dir} 資料夾推上 GitHub，直接從 Actions 下載 APK。")
            print(f"  2. 若已安裝 Android Studio：開啟 {output_dir} 後點選 Build -> Build APK(s)。")
            print("  3. 安裝後請依 App 內畫面完成一次性 ADB 授權與無障礙服務啟用。")
        return 0
    except Exception as exc:
        print(f"[發生錯誤] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
