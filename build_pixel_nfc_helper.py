```python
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
package {PACKAGE_NA
