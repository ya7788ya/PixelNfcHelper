#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pixel 11 Pro (Android 17) 全能助手 — 完整 Android 專案產生器 (v2.5.0)
================================================================================
v2.5.0 升級重點：
1. 「連拍靜音截圖模式」全面通用化（支援任意 App）：
   - 正式更名為「連拍靜音截圖模式」，檔名前綴改為 Burst_。
   - 新增「挑選自動開啟的 App」按鈕，可任選 Instagram、Threads、X、瀏覽器等任意 App，
     或選擇「不自動開啟（停留在目前畫面）」。
   - 狀態列「連拍截圖」方塊副標題即時顯示已選擇的目標 App（例如「直啟・Instagram」）。
   - 「釘選零延遲捷徑到桌面」會直接綁定目前選擇的 App（附 App 圖示＋相機小徽章，
     例如「連拍・Instagram」、「連拍・Threads」），可同時釘選多個不同 App 的專屬連拍捷徑！
2. 修復主畫面「目前 NFC 狀態」未即時更新問題：
   - MainActivity 正式註冊系統 NFC 狀態廣播接收器（RECEIVER_EXPORTED），並於點擊一鍵開關時
     立即顯示「開啟中…／關閉中…」過渡狀態與 +350ms／+900ms 硬體複查，徹底解決非同步切換造成
     畫面停留在「已關閉」的問題。
3. 氣泡啟動器徹底移除預設限制黑名單與誤標：
   - 移除 Google Authenticator 等預先猜測的系統限制黑名單與阻擋確認窗，所有 App 皆可 1 鍵加入
     直接測試開啟氣泡，徹底杜絕誤判（若個別 App 受系統限制跳回全螢幕，按 ✕ 移除即可）。
"""

import argparse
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
        versionCode = (project.findProperty("versionCode") as String?)?.toIntOrNull() ?: 9
        versionName = (project.findProperty("versionName") as String?) ?: "2.5.0"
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

    <!-- 功能 3：連拍靜音截圖模式（支援任意 App 免確認直啟＆單一應用程式擷取） -->
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MEDIA_PROJECTION" />
    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW" />
    <uses-permission android:name="android.permission.VIBRATE" />

    <!-- 功能 4：氣泡啟動器 -->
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

        <!-- 功能 3：極速授權代理視窗（支援從狀態列方塊與各 App 專屬桌面捷徑啟動） -->
        <activity
            android:name=".ScreenshotProjectionActivity"
            android:excludeFromRecents="true"
            android:exported="true"
            android:launchMode="singleTask"
            android:taskAffinity=""
            android:theme="@style/Theme.PixelNfcHelper.FastLaunch">
            <intent-filter>
                <action android:name="com.pixel.nfchelper.ACTION_START_BURST_SCREENSHOT" />
                <category android:name="android.intent.category.DEFAULT" />
            </intent-filter>
        </activity>

        <!-- 功能 4：極速氣泡啟動代理（供桌面捷徑秒開） -->
        <activity
            android:name=".BubbleLaunchProxyActivity"
            android:excludeFromRecents="true"
            android:exported="true"
            android:launchMode="singleTask"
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

        <!-- 快捷方塊 1：一鍵開關 NFC（不跳設定頁・即時同步狀態） -->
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

        <!-- 快捷方塊 2：連拍靜音截圖模式 -->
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

        <!-- 快捷方塊 3：氣泡啟動器（原生 showDialog 直發氣泡通知，0 延遲） -->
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

        <!-- 功能 2：Google 錢包前景監測服務（熄屏零耗電・鎖屏防護） -->
        <service
            android:name=".WalletMonitorService"
            android:exported="false"
            android:foregroundServiceType="specialUse">
            <property
                android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="Monitor Google Wallet foreground usage to toggle NFC automatically" />
        </service>

        <!-- 功能 3：連拍靜音截圖前景服務（隨開隨停，平常 0 常駐） -->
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
 * 讓極速代理視窗（截圖／氣泡）跳過主題重載以達成毫秒級啟動。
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
 * 集中管理偏好設定：涵蓋 Google 錢包自動化、連拍靜音截圖目標 App 與氣泡常用 App 清單。
 */
object AppPrefs {
    private const val PREF_NAME = "pixel_nfc_helper_prefs"
    private const val KEY_AUTO_WALLET = "auto_wallet_enabled"
    private const val KEY_REQUIRE_UNLOCK_FOR_WALLET = "require_unlock_for_wallet"
    private const val KEY_FORCE_OFF_ON_EXIT = "force_off_on_exit"
    private const val KEY_OFF_ON_SCREEN_OFF = "off_on_screen_off"
    private const val KEY_EXIT_DELAY_MS = "exit_delay_ms"
    private const val KEY_BUBBLE_FAVORITE_PKGS = "bubble_favorite_pkgs"

    // 連拍靜音截圖進階設定
    private const val KEY_BURST_SKIP_CONSENT = "burst_skip_consent_enabled"
    private const val KEY_BURST_AUTO_OPEN_TARGET = "burst_auto_open_ig"
    private const val KEY_BURST_TARGET_PKG = "burst_target_package"
    private const val KEY_BURST_CROP_SYSTEM_BARS = "burst_crop_system_bars"
    private const val KEY_PROJECT_MEDIA_VERIFIED = "project_media_verified"

    private const val DEFAULT_IG_PACKAGE = "com.instagram.android"

    private fun prefs(context: Context): SharedPreferences =
        context.getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE)

    fun isAutoWalletEnabled(context: Context): Boolean =
        prefs(context).getBoolean(KEY_AUTO_WALLET, true)

    fun setAutoWalletEnabled(context: Context, enabled: Boolean) {
        prefs(context).edit().putBoolean(KEY_AUTO_WALLET, enabled).apply()
    }

    /** 鎖定畫面開啟 Google 錢包時先保持關閉 NFC，等解鎖螢幕後才自動開啟（預設開啟） */
    fun isRequireUnlockForWallet(context: Context): Boolean =
        prefs(context).getBoolean(KEY_REQUIRE_UNLOCK_FOR_WALLET, true)

    fun setRequireUnlockForWallet(context: Context, requireUnlock: Boolean) {
        prefs(context).edit().putBoolean(KEY_REQUIRE_UNLOCK_FOR_WALLET, requireUnlock).apply()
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

    /** 已授與 PROJECT_MEDIA 時，點連拍截圖直接免確認啟動（預設開啟） */
    fun isBurstSkipConsentEnabled(context: Context): Boolean =
        prefs(context).getBoolean(KEY_BURST_SKIP_CONSENT, true)

    fun setBurstSkipConsentEnabled(context: Context, enabled: Boolean) {
        prefs(context).edit().putBoolean(KEY_BURST_SKIP_CONSENT, enabled).apply()
    }

    /** 免確認直啟連拍時，自動開啟／切回已選擇的目標 App（預設開啟） */
    fun isBurstAutoOpenTarget(context: Context): Boolean =
        prefs(context).getBoolean(KEY_BURST_AUTO_OPEN_TARGET, true)

    fun setBurstAutoOpenTarget(context: Context, enabled: Boolean) {
        prefs(context).edit().putBoolean(KEY_BURST_AUTO_OPEN_TARGET, enabled).apply()
    }

    /**
     * 取得連拍截圖要自動啟動的目標 App 套件名稱。
     * 空字串代表「不自動開啟（停留在目前畫面）」。
     * 首次升級若尚未設定，且裝置有安裝 Instagram 則預設帶入 Instagram。
     */
    fun getBurstTargetPackage(context: Context): String {
        val p = prefs(context)
        if (p.contains(KEY_BURST_TARGET_PKG)) {
            return p.getString(KEY_BURST_TARGET_PKG, "") ?: ""
        }
        return if (context.packageManager.getLaunchIntentForPackage(DEFAULT_IG_PACKAGE) != null) {
            DEFAULT_IG_PACKAGE
        } else {
            ""
        }
    }

    fun setBurstTargetPackage(context: Context, packageName: String) {
        prefs(context).edit().putString(KEY_BURST_TARGET_PKG, packageName.trim()).apply()
    }

    /** 免確認直啟（全螢幕）截圖時，自動裁切掉頂端狀態列與底部小白條（預設開啟） */
    fun isBurstCropSystemBars(context: Context): Boolean =
        prefs(context).getBoolean(KEY_BURST_CROP_SYSTEM_BARS, true)

    fun setBurstCropSystemBars(context: Context, enabled: Boolean) {
        prefs(context).edit().putBoolean(KEY_BURST_CROP_SYSTEM_BARS, enabled).apply()
    }

    /** 記錄實測已確認系統免確認放行 PROJECT_MEDIA（輔助 Android 17 隱藏 AppOps 讀取限制） */
    fun isProjectMediaVerified(context: Context): Boolean =
        prefs(context).getBoolean(KEY_PROJECT_MEDIA_VERIFIED, false)

    fun setProjectMediaVerified(context: Context, verified: Boolean) {
        prefs(context).edit().putBoolean(KEY_PROJECT_MEDIA_VERIFIED, verified).apply()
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
            prefs(context).edit()
                .putString(KEY_BUBBLE_FAVORITE_PKGS, current.joinToString(","))
                .apply()
        }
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
import android.os.Handler
import android.os.Looper
import android.util.Log

/**
 * 核心 NFC 控制器（即時同步強化版）：
 * - 透過一次性授權的 WRITE_SECURE_SETTINGS 直接開關硬體 NFC，絕不跳系統設定頁。
 * - 每次切換後立刻推送狀態給正在顯示中的狀態列方塊，並於 +350ms、+900ms 補發
 *   requestTileUpdate，確保非同步硬體切換完成後狀態列圖示 100% 精準同步。
 */
object NfcController {
    private const val TAG = "NfcController"
    private val mainHandler = Handler(Looper.getMainLooper())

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

    /** 直接開啟或關閉 NFC，並同步更新快捷方塊 UI */
    fun setNfcEnabled(context: Context, enable: Boolean): Boolean {
        val appCtx = context.applicationContext
        val adapter = getAdapter(appCtx) ?: return false
        if (!hasSecureSettingsPermission(appCtx)) {
            Log.w(TAG, "尚未授予 WRITE_SECURE_SETTINGS 權限")
            return false
        }
        if (adapter.isEnabled == enable) {
            NfcQuickTileService.syncTileNow(appCtx, enable)
            return true
        }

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

            if (result) {
                NfcQuickTileService.syncTileNow(appCtx, enable)
                mainHandler.postDelayed({
                    NfcQuickTileService.syncTileFromHardware(appCtx)
                }, 350L)
                mainHandler.postDelayed({
                    NfcQuickTileService.syncTileFromHardware(appCtx)
                }, 900L)
            } else {
                NfcQuickTileService.syncTileFromHardware(appCtx)
            }
            result
        } catch (e: Exception) {
            Log.e(TAG, "直接切換 NFC 失敗 (target=$enable)", e)
            NfcQuickTileService.syncTileFromHardware(appCtx)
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
import android.os.Handler
import android.os.Looper
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService
import android.widget.Toast
import androidx.core.content.ContextCompat
import java.lang.ref.WeakReference

/**
 * 快捷方塊 1（即時同步版）：
 * - 透過 RECEIVER_EXPORTED 接收 com.android.nfc（UID 1027）的狀態廣播。
 * - 搭配活躍實例直推更新與硬體複查，不論下拉選單原本是開著或收著，
 *   NFC 開關狀態都能即時精準亮滅。
 */
class NfcQuickTileService : TileService() {

    companion object {
        private val mainHandler = Handler(Looper.getMainLooper())

        @Volatile
        private var activeTileRef: WeakReference<NfcQuickTileService>? = null

        fun requestTileUpdate(context: Context) {
            try {
                requestListeningState(
                    context.applicationContext,
                    ComponentName(context.applicationContext, NfcQuickTileService::class.java)
                )
            } catch (_: Exception) {
            }
        }

        fun syncTileNow(context: Context, isEnabled: Boolean, transitionText: String? = null) {
            mainHandler.post {
                activeTileRef?.get()?.updateTileUi(isEnabled, transitionText)
                requestTileUpdate(context)
            }
        }

        fun syncTileFromHardware(context: Context) {
            val enabled = NfcController.isNfcEnabled(context)
            mainHandler.post {
                activeTileRef?.get()?.updateTileUi(enabled)
                requestTileUpdate(context)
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
        activeTileRef = WeakReference(this)
        if (!receiverRegistered) {
            val filter = IntentFilter(NfcAdapter.ACTION_ADAPTER_STATE_CHANGED)
            ContextCompat.registerReceiver(
                this,
                nfcStateReceiver,
                filter,
                ContextCompat.RECEIVER_EXPORTED
            )
            receiverRegistered = true
        }
        updateTileUi(NfcController.isNfcEnabled(this))
    }

    override fun onStopListening() {
        super.onStopListening()
        if (activeTileRef?.get() === this) {
            activeTileRef = null
        }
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
        updateTileUi(isEnabled = targetOn, transitionText = if (targetOn) "開啟中…" else "關閉中…")
        val ok = NfcController.setNfcEnabled(this, targetOn)
        if (!ok) {
            updateTileUi(isEnabled = NfcController.isNfcEnabled(this))
            Toast.makeText(this, "切換 NFC 失敗，請重新確認授權狀態", Toast.LENGTH_SHORT).show()
        } else {
            updateTileUi(isEnabled = targetOn)
        }
    }

    internal fun updateTileUi(isEnabled: Boolean, transitionText: String? = null) {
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
import android.app.KeyguardManager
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
import android.nfc.NfcAdapter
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
 * 功能 2（鎖屏防護＋方塊即時同步版）：
 * Google 錢包自動開關 NFC 監測服務（徹底免無障礙，台灣銀行 App 100% 相容）。
 */
class WalletMonitorService : Service() {

    companion object {
        private const val TAG = "WalletMonitorService"
        const val CHANNEL_ID = "wallet_monitor_channel"
        private const val NOTIF_ID = 2001
        private const val POLL_INTERVAL_MS = 500L

        @Volatile
        var isRunning: Boolean = false
            private set

        private val WALLET_PACKAGES = setOf(
            "com.google.android.apps.walletnfcrel",
            "com.google.android.apps.nbu.paisa.user"
        )

        private val TRANSIENT_IGNORED_PACKAGES = setOf(
            "com.android.systemui",
            "com.google.android.gms",
            "com.android.permissioncontroller",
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
    private var walletVisibleInForeground = false
    private var isWalletNfcActive = false
    private var nfcTurnedOnByService = false
    private var lastEventTimestamp = 0L
    private var receiversRegistered = false

    private val exitWalletRunnable = Runnable {
        if (!isWalletNfcActive) {
            val shouldTurnOff = AppPrefs.isForceOffOnExit(this) || nfcTurnedOnByService
            if (shouldTurnOff && NfcController.isNfcEnabled(this)) {
                NfcController.setNfcEnabled(this, false)
            }
            nfcTurnedOnByService = false
        }
    }

    private val unlockCheckRunnable = Runnable {
        if (isScreenInteractive) {
            checkForegroundApp()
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

    private val systemEventReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            when (intent?.action) {
                Intent.ACTION_SCREEN_OFF -> {
                    isScreenInteractive = false
                    walletVisibleInForeground = false
                    handler.removeCallbacks(pollRunnable)
                    handler.removeCallbacks(unlockCheckRunnable)
                    if (isWalletNfcActive && AppPrefs.isOffOnScreenOff(this@WalletMonitorService)) {
                        isWalletNfcActive = false
                        handler.removeCallbacks(exitWalletRunnable)
                        val shouldTurnOff = AppPrefs.isForceOffOnExit(this@WalletMonitorService) ||
                            nfcTurnedOnByService
                        if (shouldTurnOff && NfcController.isNfcEnabled(this@WalletMonitorService)) {
                            NfcController.setNfcEnabled(this@WalletMonitorService, false)
                        }
                        nfcTurnedOnByService = false
                    }
                }
                Intent.ACTION_SCREEN_ON -> {
                    isScreenInteractive = true
                    lastEventTimestamp = System.currentTimeMillis() - 1500L
                    handler.removeCallbacks(pollRunnable)
                    handler.post(pollRunnable)
                }
                Intent.ACTION_USER_PRESENT -> {
                    isScreenInteractive = true
                    handler.removeCallbacks(unlockCheckRunnable)
                    handler.postDelayed(unlockCheckRunnable, 120L)
                    handler.removeCallbacks(pollRunnable)
                    handler.postDelayed(pollRunnable, POLL_INTERVAL_MS)
                }
                NfcAdapter.ACTION_ADAPTER_STATE_CHANGED -> {
                    val state = intent.getIntExtra(
                        NfcAdapter.EXTRA_ADAPTER_STATE,
                        NfcAdapter.STATE_OFF
                    )
                    when (state) {
                        NfcAdapter.STATE_ON ->
                            NfcQuickTileService.syncTileNow(this@WalletMonitorService, true)
                        NfcAdapter.STATE_OFF ->
                            NfcQuickTileService.syncTileNow(this@WalletMonitorService, false)
                    }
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
            addAction(NfcAdapter.ACTION_ADAPTER_STATE_CHANGED)
        }
        ContextCompat.registerReceiver(
            this,
            systemEventReceiver,
            filter,
            ContextCompat.RECEIVER_EXPORTED
        )
        receiversRegistered = true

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
        if (receiversRegistered) {
            try {
                unregisterReceiver(systemEventReceiver)
            } catch (_: Exception) {
            }
            receiversRegistered = false
        }
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    private fun isDeviceLocked(): Boolean {
        val km = getSystemService(Context.KEYGUARD_SERVICE) as? KeyguardManager ?: return false
        return km.isKeyguardLocked
    }

    private fun checkForegroundApp() {
        val usm = getSystemService(Context.USAGE_STATS_SERVICE) as? UsageStatsManager ?: return
        val now = System.currentTimeMillis()
        val start = (lastEventTimestamp - 200L).coerceAtLeast(now - 5000L)
        val events = try {
            usm.queryEvents(start, now)
        } catch (_: Exception) {
            return
        }

        val locked = isDeviceLocked()
        val event = UsageEvents.Event()
        var newestTs = lastEventTimestamp

        while (events.hasNextEvent()) {
            events.getNextEvent(event)
            if (event.timeStamp < lastEventTimestamp) continue
            val pkg = event.packageName ?: continue

            when (event.eventType) {
                UsageEvents.Event.ACTIVITY_RESUMED -> {
                    if (event.timeStamp >= newestTs) newestTs = event.timeStamp
                    if (pkg in WALLET_PACKAGES) {
                        walletVisibleInForeground = true
                    } else if (pkg !in TRANSIENT_IGNORED_PACKAGES) {
                        walletVisibleInForeground = false
                    }
                }
                UsageEvents.Event.ACTIVITY_STOPPED -> {
                    if (event.timeStamp >= newestTs) newestTs = event.timeStamp
                    if (pkg in WALLET_PACKAGES && locked) {
                        walletVisibleInForeground = false
                    }
                }
            }
        }

        if (newestTs > lastEventTimestamp) {
            lastEventTimestamp = newestTs
        }

        evaluateWalletNfcState(locked)
    }

    private fun evaluateWalletNfcState(locked: Boolean) {
        val requireUnlock = AppPrefs.isRequireUnlockForWallet(this)

        if (requireUnlock && locked) {
            handler.removeCallbacks(exitWalletRunnable)
            isWalletNfcActive = false
            if (walletVisibleInForeground && NfcController.isNfcEnabled(this)) {
                NfcController.setNfcEnabled(this, false)
            }
            return
        }

        if (walletVisibleInForeground) {
            handler.removeCallbacks(exitWalletRunnable)
            if (!isWalletNfcActive) {
                isWalletNfcActive = true
                if (!NfcController.isNfcEnabled(this)) {
                    if (NfcController.setNfcEnabled(this, true)) {
                        nfcTurnedOnByService = true
                    }
                }
            }
            return
        }

        if (isWalletNfcActive) {
            isWalletNfcActive = false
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
            NfcQuickTileService.syncTileFromHardware(context)
        }
    }
}
""")

    # 3.6 功能 3：連拍靜音截圖模式（v2.5.0 支援任意 App 與多捷徑）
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
import android.os.SystemClock
import android.provider.Settings
import android.util.TypedValue
import android.view.Gravity
import android.view.WindowInsets
import android.widget.TextView
import android.widget.Toast
import androidx.core.content.ContextCompat

/**
 * 功能 3 極速授權代理視窗（v2.5.0 通用全 App 版）：
 * 1. 支援透過 EXTRA_TARGET_PACKAGE 指定任意自動開啟的 App（供各 App 專屬桌面捷徑使用），
 *    未指定時則套用使用者於主畫面設定的預設目標 App（供狀態列方塊與 App 內按鈕使用）。
 * 2. 雙重偵測免確認直啟（AppOps 查詢＋授權耗時 < 1100ms 實測判定）。
 * 3. 直接在前景 Activity 尚未結束前啟動／切回目標 App，避開 Android 14–17 BAL 背景啟動限制。
 * 4. 在前景 Activity 讀取真實狀態列／挖孔與底部小白條高度傳入截圖服務，確保精準裁切。
 */
class ScreenshotProjectionActivity : Activity() {

    companion object {
        const val ACTION_START_BURST = "com.pixel.nfchelper.ACTION_START_BURST_SCREENSHOT"
        const val EXTRA_TARGET_PACKAGE = "extra_burst_target_package"
        private const val REQ_PROJECTION = 3001
    }

    private var waitingForResult = false
    private var launchedFullScreenSkipMode = false
    private var consentStartElapsedMs = 0L
    private var explicitTargetPackage: String? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        disableTransitions()
        super.onCreate(savedInstanceState)

        val padH = dp(22)
        val padV = dp(16)
        val tv = TextView(this).apply {
            text = "正在準備連拍靜音截圖…"
            textSize = 15f
            gravity = Gravity.CENTER
            setPadding(padH, padV, padH, padV)
        }
        setContentView(tv)

        extractExplicitTarget(intent)
        if (savedInstanceState == null) {
            handleStartRequest()
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        extractExplicitTarget(intent)
        waitingForResult = false
        handleStartRequest()
    }

    private fun extractExplicitTarget(srcIntent: Intent?) {
        explicitTargetPackage = if (srcIntent != null && srcIntent.hasExtra(EXTRA_TARGET_PACKAGE)) {
            srcIntent.getStringExtra(EXTRA_TARGET_PACKAGE).orEmpty()
        } else {
            null
        }
    }

    private fun handleStartRequest() {
        if (BurstScreenshotService.isRunning) {
            BurstScreenshotService.stop(this)
            Toast.makeText(this, "已結束連拍截圖，恢復 0 常駐", Toast.LENGTH_SHORT).show()
            finish()
            return
        }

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

        if (!waitingForResult) {
            waitingForResult = true
            window.decorView.post {
                launchCaptureConsent()
            }
        }
    }

    @Suppress("DEPRECATION")
    private fun launchCaptureConsent() {
        if (isFinishing || isDestroyed) return
        try {
            val manager = getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
            val useSkipMode = BurstScreenshotService.isProjectMediaReady(this) &&
                AppPrefs.isBurstSkipConsentEnabled(this)
            launchedFullScreenSkipMode = useSkipMode
            consentStartElapsedMs = SystemClock.elapsedRealtime()

            val captureIntent = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                val config = if (useSkipMode) {
                    MediaProjectionConfig.createConfigForDefaultDisplay()
                } else {
                    MediaProjectionConfig.createConfigForUserChoice()
                }
                manager.createScreenCaptureIntent(config)
            } else {
                manager.createScreenCaptureIntent()
            }
            startActivityForResult(captureIntent, REQ_PROJECTION)
        } catch (_: Exception) {
            waitingForResult = false
            Toast.makeText(this, "無法開啟截圖工作階段", Toast.LENGTH_SHORT).show()
            finish()
        }
    }

    @Suppress("DEPRECATION")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == REQ_PROJECTION) {
            waitingForResult = false
            if (resultCode == RESULT_OK && data != null) {
                val elapsedMs = SystemClock.elapsedRealtime() - consentStartElapsedMs
                val autoGrantedFullScreen = launchedFullScreenSkipMode || elapsedMs < 1100L
                if (autoGrantedFullScreen) {
                    AppPrefs.setProjectMediaVerified(this, true)
                } else if (!BurstScreenshotService.hasProjectMediaPermission(this)) {
                    AppPrefs.setProjectMediaVerified(this, false)
                }

                val (topInset, bottomInset) = resolveSystemBarInsets()

                val serviceIntent = Intent(this, BurstScreenshotService::class.java).apply {
                    action = BurstScreenshotService.ACTION_START
                    putExtra(BurstScreenshotService.EXTRA_RESULT_CODE, resultCode)
                    putExtra(BurstScreenshotService.EXTRA_RESULT_DATA, data)
                    putExtra(BurstScreenshotService.EXTRA_FULLSCREEN_MODE, autoGrantedFullScreen)
                    putExtra(BurstScreenshotService.EXTRA_TOP_INSET, topInset)
                    putExtra(BurstScreenshotService.EXTRA_BOTTOM_INSET, bottomInset)
                }
                ContextCompat.startForegroundService(this, serviceIntent)

                if (autoGrantedFullScreen) {
                    val targetPkg = when {
                        explicitTargetPackage != null -> explicitTargetPackage!!
                        AppPrefs.isBurstAutoOpenTarget(this) -> AppPrefs.getBurstTargetPackage(this)
                        else -> ""
                    }
                    if (targetPkg.isNotBlank()) {
                        openTargetAppFromForeground(targetPkg)
                    }
                }
            } else {
                Toast.makeText(this, "已取消連拍截圖模式", Toast.LENGTH_SHORT).show()
            }
            finish()
        }
    }

    private fun openTargetAppFromForeground(targetPkg: String) {
        try {
            val rawIntent = packageManager.getLaunchIntentForPackage(targetPkg)
            if (rawIntent != null) {
                val resumeIntent = Intent(rawIntent).apply {
                    // 僅帶 NEW_TASK，避免重置正在瀏覽的頁面或限時動態
                    flags = Intent.FLAG_ACTIVITY_NEW_TASK
                }
                startActivity(resumeIntent)
            } else {
                Toast.makeText(this, "找不到目標應用程式，請重新挑選", Toast.LENGTH_SHORT).show()
            }
        } catch (_: Exception) {
        }
    }

    private fun resolveSystemBarInsets(): Pair<Int, Int> {
        var top = 0
        var bottom = 0
        try {
            val insets = windowManager.maximumWindowMetrics.windowInsets
                .getInsetsIgnoringVisibility(
                    WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout()
                )
            top = insets.top.coerceAtLeast(0)
            bottom = insets.bottom.coerceAtLeast(0)
        } catch (_: Exception) {
        }
        if (top <= 0) {
            val resId = resources.getIdentifier("status_bar_height", "dimen", "android")
            if (resId > 0) top = resources.getDimensionPixelSize(resId)
        }
        if (bottom <= 0) {
            val navId = resources.getIdentifier("navigation_bar_height", "dimen", "android")
            if (navId > 0) bottom = resources.getDimensionPixelSize(navId)
        }
        return Pair(top, bottom)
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
import android.app.AppOpsManager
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
import android.os.Process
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
 * 功能 3（v2.5.0 通用版）：連拍靜音截圖服務（隨開隨停，平常 0 常駐）。
 * 1. ImageReader 緩衝區 4 格，拍照瞬間先清空舊影格（保留 1 格靜態安全備援）。
 * 2. 透過 WindowManager.updateViewLayout(alpha = 0f) + View.INVISIBLE 在合成器層級
 *    徹底隱藏浮動快門鈕，等待 140ms 抓全新影格後立即恢復，確保 100% 不入鏡！
 * 3. 採用前景 Activity 傳入的真實系統條高度（含系統 dimen 雙重保底）精準裁切頂端狀態列與底部小白條。
 */
class BurstScreenshotService : Service() {

    companion object {
        private const val TAG = "BurstScreenshotService"
        const val ACTION_START = "com.pixel.nfchelper.ACTION_BURST_START"
        const val ACTION_STOP = "com.pixel.nfchelper.ACTION_BURST_STOP"
        const val EXTRA_RESULT_CODE = "extra_result_code"
        const val EXTRA_RESULT_DATA = "extra_result_data"
        const val EXTRA_FULLSCREEN_MODE = "extra_fullscreen_mode"
        const val EXTRA_TOP_INSET = "extra_top_inset"
        const val EXTRA_BOTTOM_INSET = "extra_bottom_inset"

        private const val CHANNEL_ID = "burst_screenshot_channel"
        private const val NOTIF_ID = 2002

        @Volatile
        var isRunning: Boolean = false
            private set

        /** 嘗試透過 AppOpsManager 查詢 PROJECT_MEDIA 權限 */
        fun hasProjectMediaPermission(context: Context): Boolean {
            return try {
                val appOps = context.getSystemService(Context.APP_OPS_SERVICE) as AppOpsManager
                val mode = appOps.unsafeCheckOpNoThrow(
                    "android:project_media",
                    Process.myUid(),
                    context.packageName
                )
                mode == AppOpsManager.MODE_ALLOWED
            } catch (_: Exception) {
                false
            }
        }

        /** 綜合 AppOps 查詢與實測驗證紀錄，判斷免確認直啟是否已就緒 */
        fun isProjectMediaReady(context: Context): Boolean =
            hasProjectMediaPermission(context) || AppPrefs.isProjectMediaVerified(context)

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
    private var floatingParams: WindowManager.LayoutParams? = null
    private var shutterButton: TextView? = null
    private var shutterBackground: GradientDrawable? = null

    private var mediaProjection: MediaProjection? = null
    private var imageReader: ImageReader? = null
    private var virtualDisplay: VirtualDisplay? = null
    private var captureWidth = 1080
    private var captureHeight = 2400
    private var isFullScreenMode = false
    private var cachedTopInset = 0
    private var cachedBottomInset = 0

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
        isFullScreenMode = intent?.getBooleanExtra(EXTRA_FULLSCREEN_MODE, false) ?: false
        cachedTopInset = intent?.getIntExtra(EXTRA_TOP_INSET, 0) ?: 0
        cachedBottomInset = intent?.getIntExtra(EXTRA_BOTTOM_INSET, 0) ?: 0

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
        Toast.makeText(
            this,
            if (isFullScreenMode) "免確認連拍快門已就緒！點圓鈕無聲存圖" else "連拍靜音快門已就緒！點圓鈕即無聲存圖",
            Toast.LENGTH_SHORT
        ).show()
        return START_NOT_STICKY
    }

    override fun onDestroy() {
        isRunning = false
        mainHandler.removeCallbacksAndMessages(null)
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
            projection.registerCallback(projectionCallback, mainHandler)

            val bounds = windowManager?.maximumWindowMetrics?.bounds
                ?: windowManager?.currentWindowMetrics?.bounds
            captureWidth = (bounds?.width() ?: 1080).coerceAtLeast(360)
            captureHeight = (bounds?.height() ?: 2400).coerceAtLeast(640)
            val density = resources.displayMetrics.densityDpi

            imageReader = ImageReader.newInstance(
                captureWidth,
                captureHeight,
                PixelFormat.RGBA_8888,
                4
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
            val newReader = ImageReader.newInstance(newW, newH, PixelFormat.RGBA_8888, 4)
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

        val bounds = wm.maximumWindowMetrics.bounds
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
            alpha = 1f
        }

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
            floatingParams = params
        } catch (e: Exception) {
            Log.e(TAG, "顯示浮動快門鈕失敗", e)
            Toast.makeText(this, "無法顯示浮動快門鈕，請檢查懸浮窗權限", Toast.LENGTH_LONG).show()
            stopSelf()
        }
    }

    private fun hideFloatingShutterTemporarily() {
        val root = floatingRoot ?: return
        root.visibility = View.INVISIBLE
        val params = floatingParams ?: return
        params.alpha = 0f
        try {
            windowManager?.updateViewLayout(root, params)
        } catch (_: Exception) {
        }
    }

    private fun restoreFloatingShutter() {
        val root = floatingRoot ?: return
        root.visibility = View.VISIBLE
        val params = floatingParams ?: return
        params.alpha = 1f
        try {
            windowManager?.updateViewLayout(root, params)
        } catch (_: Exception) {
        }
    }

    private fun captureSingleShot() {
        val reader = imageReader ?: return
        if (!isCapturing.compareAndSet(false, true)) return

        val fallbackImage: Image? = try {
            reader.acquireLatestImage()
        } catch (_: Exception) {
            null
        }

        hideFloatingShutterTemporarily()

        mainHandler.postDelayed({
            acquireCleanShot(reader, fallbackImage, retryLeft = 2)
        }, 140L)
    }

    private fun acquireCleanShot(reader: ImageReader, fallbackImage: Image?, retryLeft: Int) {
        val freshImage: Image? = try {
            reader.acquireLatestImage()
        } catch (_: Exception) {
            null
        }

        if (freshImage != null) {
            try {
                fallbackImage?.close()
            } catch (_: Exception) {
            }
            restoreFloatingShutter()
            processAndSaveImage(freshImage)
            return
        }

        if (retryLeft > 0) {
            mainHandler.postDelayed({
                acquireCleanShot(reader, fallbackImage, retryLeft - 1)
            }, 70L)
            return
        }

        restoreFloatingShutter()
        if (fallbackImage != null) {
            processAndSaveImage(fallbackImage)
        } else {
            isCapturing.set(false)
            flashFeedback(success = false)
        }
    }

    private fun processAndSaveImage(image: Image) {
        val rawBitmap = try {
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

        if (rawBitmap == null) {
            isCapturing.set(false)
            flashFeedback(success = false)
            return
        }

        val finalBitmap = if (isFullScreenMode && AppPrefs.isBurstCropSystemBars(this)) {
            cropSystemBarsIfApplicable(rawBitmap)
        } else {
            rawBitmap
        }

        vibrateSubtle()
        flashFeedback(success = true)

        ioExecutor.execute {
            val saved = saveBitmapToScreenshots(finalBitmap)
            finalBitmap.recycle()
            isCapturing.set(false)
            if (!saved) {
                mainHandler.post {
                    Toast.makeText(this, "截圖存檔失敗", Toast.LENGTH_SHORT).show()
                }
            }
        }
    }

    private fun cropSystemBarsIfApplicable(source: Bitmap): Bitmap {
        return try {
            var top = cachedTopInset
            var bottom = cachedBottomInset

            if (top <= 0) {
                val resId = resources.getIdentifier("status_bar_height", "dimen", "android")
                if (resId > 0) top = resources.getDimensionPixelSize(resId)
            }
            if (bottom <= 0) {
                val navId = resources.getIdentifier("navigation_bar_height", "dimen", "android")
                if (navId > 0) bottom = resources.getDimensionPixelSize(navId)
            }

            val displayH = windowManager?.maximumWindowMetrics?.bounds?.height() ?: source.height
            if (displayH > 0 && source.height != displayH) {
                val scale = source.height.toFloat() / displayH.toFloat()
                top = (top * scale).toInt()
                bottom = (bottom * scale).toInt()
            }

            val targetH = source.height - top - bottom
            if ((top > 0 || bottom > 0) && targetH > 300 && top >= 0 && top + targetH <= source.height) {
                val cropped = Bitmap.createBitmap(source, 0, top, source.width, targetH)
                source.recycle()
                cropped
            } else {
                source
            }
        } catch (e: Exception) {
            Log.w(TAG, "裁切系統條失敗", e)
            source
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
        val fileName = "Burst_$stamp.png"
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
        floatingParams = null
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
            .setContentTitle("連拍靜音截圖待命中")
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
import android.widget.Toast

/**
 * 快捷方塊 2：連拍靜音截圖（會自動套用使用者挑選的目標 App 並在副標題顯示）。
 */
class BurstScreenshotTileService : TileService() {

    companion object {
        fun requestTileUpdate(context: Context) {
            try {
                requestListeningState(
                    context.applicationContext,
                    ComponentName(context.applicationContext, BurstScreenshotTileService::class.java)
                )
            } catch (_: Exception) {
            }
        }
    }

    override fun onStartListening() {
        super.onStartListening()
        val tile = qsTile ?: return
        val running = BurstScreenshotService.isRunning
        val skipReady = BurstScreenshotService.isProjectMediaReady(this) &&
            AppPrefs.isBurstSkipConsentEnabled(this)
        val targetPkg = if (AppPrefs.isBurstAutoOpenTarget(this)) {
            AppPrefs.getBurstTargetPackage(this)
        } else {
            ""
        }

        tile.label = getString(R.string.tile_screenshot_label)
        tile.subtitle = when {
            running -> "連拍中（點此關閉）"
            skipReady && targetPkg.isNotBlank() ->
                "直啟・${BubbleManager.getAppLabel(this, targetPkg)}"
            skipReady -> "一鍵免確認直啟"
            else -> "靜音無預覽"
        }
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
            action = ScreenshotProjectionActivity.ACTION_START_BURST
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
            try {
                startActivity(intent)
            } catch (_: Exception) {
                Toast.makeText(this, "無法啟動連拍截圖，請改用桌面捷徑或 App 內啟動", Toast.LENGTH_SHORT).show()
            }
        }
    }
}
""")

    # 3.7 功能 4：氣泡啟動器與桌面捷徑工具（v2.5.0 徹底移除誤標黑名單）
    files[f"{pkg_path}/BubbleManager.kt"] = with_pkg(r"""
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
import android.graphics.Color
import android.graphics.Paint
import android.graphics.drawable.Drawable
import android.os.Build
import android.provider.Settings
import android.util.Log
import android.widget.Toast
import androidx.core.app.NotificationCompat
import androidx.core.app.Person
import androidx.core.content.ContextCompat
import androidx.core.content.pm.ShortcutInfoCompat
import androidx.core.content.pm.ShortcutManagerCompat
import androidx.core.graphics.drawable.IconCompat

/**
 * 功能 4（v2.5.0）：通用「氣泡啟動器」＋「釘選捷徑到桌面」工具。
 * 已徹底移除預設限制黑名單，讓所有 App 都能零阻礙直接實測，杜絕誤標（如 Google Authenticator）。
 */
object BubbleManager {
    private const val TAG = "BubbleManager"
    const val CHANNEL_ID = "app_bubbles_launcher_channel"
    const val ACTION_LAUNCH_BUBBLE = "com.pixel.nfchelper.ACTION_LAUNCH_BUBBLE"
    const val EXTRA_TARGET_PACKAGE = "extra_target_package"

    data class AppEntry(
        val packageName: String,
        val label: String
    )

    fun hasNotificationPermission(context: Context): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) ==
                PackageManager.PERMISSION_GRANTED
        } else {
            true
        }
    }

    fun areBubblesAllowed(context: Context): Boolean {
        val nm = context.getSystemService(NotificationManager::class.java) ?: return false
        return nm.bubblePreference != NotificationManager.BUBBLE_PREFERENCE_NONE
    }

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

    /** 立即以系統對話氣泡開啟指定 App（純通知呼叫，0 延遲、不撞 5 秒冷卻鎖） */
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

    /**
     * 將「連拍截圖」零延遲捷徑釘選到桌面：
     * - 若指定了 targetPackage，會建立專屬捷徑（例如「連拍・Threads」並加上 App 圖示＋相機徽章），
     *   可同時在桌面釘選多個不同 App 的專屬連拍捷徑！
     * - 若 targetPackage 為空字串，則建立通用「連拍截圖」捷徑（不自動切換 App）。
     */
    fun pinBurstScreenshotShortcutToLauncher(context: Context, targetPackage: String) {
        if (!ShortcutManagerCompat.isRequestPinShortcutSupported(context)) {
            Toast.makeText(context, "目前桌面啟動器不支援釘選捷徑", Toast.LENGTH_SHORT).show()
            return
        }

        val hasTarget = targetPackage.isNotBlank()
        val label = if (hasTarget) "連拍・${getAppLabel(context, targetPackage)}" else "連拍截圖"
        val shortcutId = if (hasTarget) "pin_burst_target_$targetPackage" else "pin_burst_screenshot_any"
        val icon = if (hasTarget) {
            createBurstTargetShortcutIconCompat(context, targetPackage)
        } else {
            createBurstShortcutIconCompat(context)
        }

        val launchIntent = Intent(context, ScreenshotProjectionActivity::class.java).apply {
            action = ScreenshotProjectionActivity.ACTION_START_BURST
            putExtra(ScreenshotProjectionActivity.EXTRA_TARGET_PACKAGE, targetPackage)
            addFlags(
                Intent.FLAG_ACTIVITY_NEW_TASK or
                    Intent.FLAG_ACTIVITY_CLEAR_TOP or
                    Intent.FLAG_ACTIVITY_NO_ANIMATION
            )
        }

        val pinShortcut = ShortcutInfoCompat.Builder(context, shortcutId)
            .setShortLabel(label)
            .setIcon(icon)
            .setIntent(launchIntent)
            .build()

        val requested = ShortcutManagerCompat.requestPinShortcut(context, pinShortcut, null)
        if (requested) {
            Toast.makeText(context, "已送出「$label」零延遲捷徑至桌面", Toast.LENGTH_LONG).show()
        } else {
            Toast.makeText(context, "無法建立桌面捷徑，請確認桌面啟動器權限", Toast.LENGTH_SHORT).show()
        }
    }

    /** 將指定 App 的「氣泡捷徑」直接釘選到桌面 */
    fun pinBubbleShortcutToLauncher(context: Context, targetPackage: String) {
        if (!ShortcutManagerCompat.isRequestPinShortcutSupported(context)) {
            Toast.makeText(context, "目前桌面啟動器不支援釘選捷徑", Toast.LENGTH_SHORT).show()
            return
        }

        val appLabel = getAppLabel(context, targetPackage)
        val iconCompat = createAppIconCompat(context, targetPackage)

        val proxyIntent = Intent(context, BubbleLaunchProxyActivity::class.java).apply {
            action = ACTION_LAUNCH_BUBBLE
            putExtra(EXTRA_TARGET_PACKAGE, targetPackage)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NO_ANIMATION)
        }

        val pinShortcut = ShortcutInfoCompat.Builder(context, "pin_bubble_$targetPackage")
            .setShortLabel("氣泡・$appLabel")
            .setIcon(iconCompat)
            .setIntent(proxyIntent)
            .build()

        val requested = ShortcutManagerCompat.requestPinShortcut(context, pinShortcut, null)
        if (requested) {
            Toast.makeText(context, "已送出「氣泡・$appLabel」捷徑至桌面", Toast.LENGTH_SHORT).show()
        } else {
            Toast.makeText(context, "無法建立桌面捷徑，請確認桌面啟動器權限", Toast.LENGTH_SHORT).show()
        }
    }

    private fun createBurstTargetShortcutIconCompat(context: Context, targetPackage: String): IconCompat {
        val size = 128
        val bitmap = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(bitmap)
        try {
            val appDrawable = context.packageManager.getApplicationIcon(targetPackage)
            appDrawable.setBounds(4, 4, size - 4, size - 4)
            appDrawable.draw(canvas)
        } catch (_: Exception) {
            return createBurstShortcutIconCompat(context)
        }

        // 在右下角疊加藍色相機圓形小徽章，方便在桌面分辨各 App 的連拍捷徑
        val cx = 96f
        val cy = 96f
        val borderPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.WHITE }
        val badgePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.parseColor("#1B6EF3") }
        canvas.drawCircle(cx, cy, 30f, borderPaint)
        canvas.drawCircle(cx, cy, 26f, badgePaint)

        val camDrawable = ContextCompat.getDrawable(context, R.drawable.ic_screenshot_burst)
        if (camDrawable != null) {
            camDrawable.setBounds(79, 79, 113, 113)
            camDrawable.draw(canvas)
        }
        return IconCompat.createWithBitmap(bitmap)
    }

    private fun createBurstShortcutIconCompat(context: Context): IconCompat {
        val size = 128
        val bitmap = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(bitmap)
        val bgPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.parseColor("#1B6EF3")
        }
        canvas.drawCircle(size / 2f, size / 2f, size / 2f, bgPaint)
        val drawable = ContextCompat.getDrawable(context, R.drawable.ic_screenshot_burst)
        if (drawable != null) {
            val pad = 28
            drawable.setBounds(pad, pad, size - pad, size - pad)
            drawable.draw(canvas)
        }
        return IconCompat.createWithBitmap(bitmap)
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
import android.content.Intent
import android.os.Build
import android.os.Bundle

/**
 * 極速氣泡啟動代理（供桌面捷徑前景觸發，毫秒級發出氣泡通知並立即關閉）。
 */
class BubbleLaunchProxyActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        disableTransitions()
        super.onCreate(savedInstanceState)
        handleLaunch(intent)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleLaunch(intent)
    }

    private fun handleLaunch(srcIntent: Intent?) {
        val targetPkg = srcIntent?.getStringExtra(BubbleManager.EXTRA_TARGET_PACKAGE)
        if (!targetPkg.isNullOrBlank()) {
            BubbleManager.launchAppInBubble(this, targetPkg)
        }
        finish()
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
 * 對話氣泡容器視窗：負責將目標 App 載入到系統對話氣泡中。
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

        val embedIntent = Intent(rawLaunch).apply {
            flags = flags and Intent.FLAG_ACTIVITY_NEW_TASK.inv()
            flags = flags and Intent.FLAG_ACTIVITY_CLEAR_TASK.inv()
        }
        try {
            startActivity(embedIntent)
        } catch (_: Exception) {
            Toast.makeText(this, "此 App 無法於氣泡內嵌開啟，改以標準方式開啟", Toast.LENGTH_SHORT).show()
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
 * 快捷方塊 3：氣泡啟動器（原生 showDialog 直發氣泡通知，0 延遲）。
 */
class BubbleLauncherTileService : TileService() {

    override fun onStartListening() {
        super.onStartListening()
        val tile = qsTile ?: return
        tile.label = getString(R.string.tile_bubble_label)
        tile.subtitle = "快速開啟氣泡"
        tile.icon = Icon.createWithResource(this, R.drawable.ic_bubble_launcher)
        tile.state = Tile.STATE_INACTIVE
        tile.updateTile()
    }

    override fun onClick() {
        super.onClick()
        val favorites = AppPrefs.getBubbleFavoritePackages(this)
        val builder = AlertDialog.Builder(this, android.R.style.Theme_DeviceDefault_Dialog_Alert)
            .setTitle("氣泡啟動器")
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
            builder.setMessage("尚未加入任何常用 App。\n請點下方「管理清單」挑選要以氣泡開啟的 App。")
        } else {
            val items = favorites.map { pkg ->
                BubbleManager.getAppLabel(this, pkg)
            }.toTypedArray()

            builder.setItems(items) { dialog, which ->
                dialog.dismiss()
                BubbleManager.launchAppInBubble(this, favorites[which])
            }
        }

        try {
            showDialog(builder.create())
        } catch (e: Exception) {
            Log.e("BubbleTile", "顯示氣泡啟動器面板失敗", e)
        }
    }

    private fun openActivityAndCollapse(intent: Intent, requestCode: Int) {
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                val pendingIntent = PendingIntent.getActivity(
                    this,
                    requestCode,
                    intent,
                    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
                )
                startActivityAndCollapse(pendingIntent)
            } else {
                @Suppress("DEPRECATION")
                startActivityAndCollapse(intent)
            }
        } catch (e: Exception) {
            Log.e("BubbleTile", "開啟管理頁面失敗", e)
        }
    }
}
""")

    # 3.8 MainActivity.kt
    files[f"{pkg_path}/MainActivity.kt"] = with_pkg(r"""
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
import android.os.Handler
import android.os.Looper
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
import com.google.android.material.card.MaterialCardView
import com.google.android.material.chip.ChipGroup
import com.google.android.material.dialog.MaterialAlertDialogBuilder
import com.google.android.material.materialswitch.MaterialSwitch

/**
 * Pixel 全能助手 v2.5.0 主控台：
 * 1. 即時同步主畫面 NFC 真實開關狀態（BroadcastReceiver＋非同步複查）。
 * 2. 「連拍靜音截圖模式」支援任選任意 App 自動啟動、狀態列顯示目標並可釘選各 App 專屬桌面捷徑。
 * 3. 氣泡啟動器徹底移除誤標黑名單，所有 App 皆可 1 鍵加入直接測試。
 * 4. Google 錢包鎖屏防護自動 NFC 與多工頁異常修復工具。
 */
class MainActivity : AppCompatActivity() {

    private lateinit var cardRecentsRepair: MaterialCardView
    private lateinit var tvRecentsRepairDesc: TextView
    private lateinit var btnResetFreeformFlags: MaterialButton
    private lateinit var btnOpenPixelLauncherInfo: MaterialButton

    private lateinit var tvNfcState: TextView
    private lateinit var tvSecurePermBadge: TextView
    private lateinit var btnToggleNfc: MaterialButton
    private lateinit var btnAddNfcTile: MaterialButton
    private lateinit var btnCopyAdbCmd: MaterialButton
    private lateinit var btnOpenAppInfo: MaterialButton

    private lateinit var tvBurstStatusBadge: TextView
    private lateinit var tvBurstTargetApp: TextView
    private lateinit var btnSelectBurstTarget: MaterialButton
    private lateinit var tvBurstProjectMediaHint: TextView
    private lateinit var btnStartStopBurst: MaterialButton
    private lateinit var btnAddBurstTile: MaterialButton
    private lateinit var btnPinBurstShortcut: MaterialButton
    private lateinit var btnCopyProjectMediaCmd: MaterialButton
    private lateinit var switchBurstSkipConsent: MaterialSwitch
    private lateinit var switchBurstAutoOpenTarget: MaterialSwitch
    private lateinit var switchBurstCropBars: MaterialSwitch

    private lateinit var tvBubbleStatusBadge: TextView
    private lateinit var btnEnableBubblePerm: MaterialButton
    private lateinit var btnAddBubbleApp: MaterialButton
    private lateinit var btnAddBubbleTile: MaterialButton
    private lateinit var bubbleAppsContainer: LinearLayout
    private lateinit var tvBubbleEmptyHint: TextView

    private lateinit var tvWalletStatusBadge: TextView
    private lateinit var switchAutoWallet: MaterialSwitch
    private lateinit var switchRequireUnlockWallet: MaterialSwitch
    private lateinit var switchForceOffExit: MaterialSwitch
    private lateinit var switchOffScreenOff: MaterialSwitch
    private lateinit var btnGrantUsageStats: MaterialButton
    private lateinit var chipGroupDelay: ChipGroup

    private val mainHandler = Handler(Looper.getMainLooper())
    private var updatingUi = false
    private var nfcReceiverRegistered = false

    private val nfcRecheckRunnable = Runnable {
        updateNfcCardUi()
    }

    private val nfcStateReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            if (intent?.action == NfcAdapter.ACTION_ADAPTER_STATE_CHANGED) {
                val state = intent.getIntExtra(
                    NfcAdapter.EXTRA_ADAPTER_STATE,
                    NfcAdapter.STATE_OFF
                )
                updateNfcCardUi(state)
            }
        }
    }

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
        if (!nfcReceiverRegistered) {
            ContextCompat.registerReceiver(
                this,
                nfcStateReceiver,
                IntentFilter(NfcAdapter.ACTION_ADAPTER_STATE_CHANGED),
                ContextCompat.RECEIVER_EXPORTED
            )
            nfcReceiverRegistered = true
        }
        WalletMonitorService.syncServiceState(this)
        NfcQuickTileService.syncTileFromHardware(this)
        BurstScreenshotTileService.requestTileUpdate(this)
        refreshUiStatus()
    }

    override fun onPause() {
        super.onPause()
        mainHandler.removeCallbacks(nfcRecheckRunnable)
        if (nfcReceiverRegistered) {
            try {
                unregisterReceiver(nfcStateReceiver)
            } catch (_: Exception) {
            }
            nfcReceiverRegistered = false
        }
    }

    override fun onDestroy() {
        mainHandler.removeCallbacksAndMessages(null)
        super.onDestroy()
    }

    private fun bindViews() {
        cardRecentsRepair = findViewById(R.id.cardRecentsRepair)
        tvRecentsRepairDesc = findViewById(R.id.tvRecentsRepairDesc)
        btnResetFreeformFlags = findViewById(R.id.btnResetFreeformFlags)
        btnOpenPixelLauncherInfo = findViewById(R.id.btnOpenPixelLauncherInfo)

        tvNfcState = findViewById(R.id.tvNfcState)
        tvSecurePermBadge = findViewById(R.id.tvSecurePermBadge)
        btnToggleNfc = findViewById(R.id.btnToggleNfc)
        btnAddNfcTile = findViewById(R.id.btnAddNfcTile)
        btnCopyAdbCmd = findViewById(R.id.btnCopyAdbCmd)
        btnOpenAppInfo = findViewById(R.id.btnOpenAppInfo)

        tvBurstStatusBadge = findViewById(R.id.tvBurstStatusBadge)
        tvBurstTargetApp = findViewById(R.id.tvBurstTargetApp)
        btnSelectBurstTarget = findViewById(R.id.btnSelectBurstTarget)
        tvBurstProjectMediaHint = findViewById(R.id.tvBurstProjectMediaHint)
        btnStartStopBurst = findViewById(R.id.btnStartStopBurst)
        btnAddBurstTile = findViewById(R.id.btnAddBurstTile)
        btnPinBurstShortcut = findViewById(R.id.btnPinBurstShortcut)
        btnCopyProjectMediaCmd = findViewById(R.id.btnCopyProjectMediaCmd)
        switchBurstSkipConsent = findViewById(R.id.switchBurstSkipConsent)
        switchBurstAutoOpenTarget = findViewById(R.id.switchBurstAutoOpenTarget)
        switchBurstCropBars = findViewById(R.id.switchBurstCropBars)

        tvBubbleStatusBadge = findViewById(R.id.tvBubbleStatusBadge)
        btnEnableBubblePerm = findViewById(R.id.btnEnableBubblePerm)
        btnAddBubbleApp = findViewById(R.id.btnAddBubbleApp)
        btnAddBubbleTile = findViewById(R.id.btnAddBubbleTile)
        bubbleAppsContainer = findViewById(R.id.bubbleAppsContainer)
        tvBubbleEmptyHint = findViewById(R.id.tvBubbleEmptyHint)

        tvWalletStatusBadge = findViewById(R.id.tvWalletStatusBadge)
        switchAutoWallet = findViewById(R.id.switchAutoWallet)
        switchRequireUnlockWallet = findViewById(R.id.switchRequireUnlockWallet)
        switchForceOffExit = findViewById(R.id.switchForceOffExit)
        switchOffScreenOff = findViewById(R.id.switchOffScreenOff)
        btnGrantUsageStats = findViewById(R.id.btnGrantUsageStats)
        chipGroupDelay = findViewById(R.id.chipGroupDelay)
    }

    private fun hasResidualFreeformFlags(): Boolean {
        return try {
            val freeform = Settings.Global.getInt(contentResolver, "enable_freeform_support", 0)
            val resizable = Settings.Global.getInt(contentResolver, "force_resizable_activities", 0)
            freeform != 0 || resizable != 0
        } catch (_: Exception) {
            false
        }
    }

    private fun resetResidualFreeformFlags() {
        val resetOk = try {
            val ok1 = Settings.Global.putInt(contentResolver, "enable_freeform_support", 0)
            val ok2 = Settings.Global.putInt(contentResolver, "force_resizable_activities", 0)
            ok1 && ok2
        } catch (_: Exception) {
            false
        }

        if (resetOk) {
            Toast.makeText(
                this,
                "已將 v2.1 自由小窗殘留旗標全數歸零！請接著點「強制停止 Pixel 啟動器」或重開機一次即可恢復正常。",
                Toast.LENGTH_LONG
            ).show()
            refreshUiStatus()
        } else {
            val cmd = "settings put global enable_freeform_support 0 && settings put global force_resizable_activities 0"
            val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
            clipboard.setPrimaryClip(ClipData.newPlainText("Reset Freeform Flags", cmd))
            Toast.makeText(
                this,
                "系統限制寫入，已將 1 行還原指令複製到剪貼簿，請貼至 aShell 執行後重開機。",
                Toast.LENGTH_LONG
            ).show()
        }
    }

    private fun updateNfcCardUi(adapterState: Int? = null) {
        val nfcSupported = NfcController.isNfcSupported(this)
        val hasSecure = NfcController.hasSecureSettingsPermission(this)

        if (!nfcSupported) {
            tvNfcState.text = "目前 NFC 狀態：不支援硬體"
            btnToggleNfc.text = "不支援 NFC"
            btnToggleNfc.isEnabled = false
        } else {
            btnToggleNfc.isEnabled = true
            when (adapterState) {
                NfcAdapter.STATE_TURNING_ON -> {
                    tvNfcState.text = "目前 NFC 狀態：開啟中…"
                    btnToggleNfc.text = "NFC 開啟中…"
                }
                NfcAdapter.STATE_TURNING_OFF -> {
                    tvNfcState.text = "目前 NFC 狀態：關閉中…"
                    btnToggleNfc.text = "NFC 關閉中…"
                }
                NfcAdapter.STATE_ON -> {
                    tvNfcState.text = "目前 NFC 狀態：已開啟"
                    btnToggleNfc.text = "一鍵關閉 NFC"
                }
                NfcAdapter.STATE_OFF -> {
                    tvNfcState.text = "目前 NFC 狀態：已關閉"
                    btnToggleNfc.text = "一鍵開啟 NFC"
                }
                else -> {
                    val nfcOn = NfcController.isNfcEnabled(this)
                    tvNfcState.text = if (nfcOn) "目前 NFC 狀態：已開啟" else "目前 NFC 狀態：已關閉"
                    btnToggleNfc.text = if (nfcOn) "一鍵關閉 NFC" else "一鍵開啟 NFC"
                }
            }
        }

        tvSecurePermBadge.text = if (hasSecure) "已授權 ✓" else "待授權"
        tvSecurePermBadge.setTextColor(
            ContextCompat.getColor(
                this,
                if (hasSecure) android.R.color.holo_green_dark else android.R.color.holo_orange_dark
            )
        )
    }

    private fun setupListeners() {
        // --- 多工頁異常修復工具 ---
        btnResetFreeformFlags.setOnClickListener {
            resetResidualFreeformFlags()
        }

        btnOpenPixelLauncherInfo.setOnClickListener {
            try {
                startActivity(
                    Intent(
                        Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                        Uri.parse("package:com.google.android.apps.nexuslauncher")
                    )
                )
                Toast.makeText(this, "請點右上／下方「強制停止」即可立即重置多工選單", Toast.LENGTH_LONG).show()
            } catch (_: Exception) {
                Toast.makeText(this, "找不到 Pixel 啟動器，請直接重新開機一次", Toast.LENGTH_SHORT).show()
            }
        }

        // --- 功能 1：NFC 一鍵開關與即時狀態更新 ---
        btnToggleNfc.setOnClickListener {
            mainHandler.removeCallbacks(nfcRecheckRunnable)
            when (NfcController.toggleNfc(this)) {
                NfcController.ToggleResult.TURNED_ON -> {
                    updateNfcCardUi(NfcAdapter.STATE_TURNING_ON)
                    mainHandler.postDelayed(nfcRecheckRunnable, 350L)
                    mainHandler.postDelayed(nfcRecheckRunnable, 900L)
                    Toast.makeText(this, "NFC 開啟中…", Toast.LENGTH_SHORT).show()
                }
                NfcController.ToggleResult.TURNED_OFF -> {
                    updateNfcCardUi(NfcAdapter.STATE_TURNING_OFF)
                    mainHandler.postDelayed(nfcRecheckRunnable, 350L)
                    mainHandler.postDelayed(nfcRecheckRunnable, 900L)
                    Toast.makeText(this, "NFC 關閉中…", Toast.LENGTH_SHORT).show()
                }
                NfcController.ToggleResult.NO_PERMISSION -> {
                    updateNfcCardUi()
                    Toast.makeText(this, "尚未授權，請先複製指令到 aShell 執行一次", Toast.LENGTH_LONG).show()
                }
                NfcController.ToggleResult.NOT_SUPPORTED -> {
                    updateNfcCardUi()
                    Toast.makeText(this, "此裝置不支援 NFC", Toast.LENGTH_SHORT).show()
                }
                NfcController.ToggleResult.FAILED -> {
                    updateNfcCardUi()
                    Toast.makeText(this, "切換失敗，請確認授權是否生效", Toast.LENGTH_SHORT).show()
                }
            }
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

        // --- 功能 3：連拍靜音截圖模式（支援任意 App） ---
        btnSelectBurstTarget.setOnClickListener {
            showBurstTargetSelectionDialog()
        }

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

        btnPinBurstShortcut.setOnClickListener {
            val targetPkg = if (AppPrefs.isBurstAutoOpenTarget(this)) {
                AppPrefs.getBurstTargetPackage(this)
            } else {
                ""
            }
            BubbleManager.pinBurstScreenshotShortcutToLauncher(this, targetPkg)
        }

        btnCopyProjectMediaCmd.setOnClickListener {
            val cmd = "appops set $packageName PROJECT_MEDIA allow"
            val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
            clipboard.setPrimaryClip(ClipData.newPlainText("Project Media Grant", cmd))
            Toast.makeText(
                this,
                "已複製免確認直啟指令！請貼到 aShell 執行（電腦端請在前方加 adb shell）",
                Toast.LENGTH_LONG
            ).show()
        }

        switchBurstSkipConsent.setOnCheckedChangeListener { _, isChecked ->
            if (updatingUi) return@setOnCheckedChangeListener
            AppPrefs.setBurstSkipConsentEnabled(this, isChecked)
            BurstScreenshotTileService.requestTileUpdate(this)
            refreshUiStatus()
        }

        switchBurstAutoOpenTarget.setOnCheckedChangeListener { _, isChecked ->
            if (updatingUi) return@setOnCheckedChangeListener
            AppPrefs.setBurstAutoOpenTarget(this, isChecked)
            BurstScreenshotTileService.requestTileUpdate(this)
            refreshUiStatus()
        }

        switchBurstCropBars.setOnCheckedChangeListener { _, isChecked ->
            if (updatingUi) return@setOnCheckedChangeListener
            AppPrefs.setBurstCropSystemBars(this, isChecked)
        }

        // --- 功能 4：氣泡啟動器 ---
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
            showBubbleAppSelectionDialog()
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

        switchRequireUnlockWallet.setOnCheckedChangeListener { _, isChecked ->
            if (updatingUi) return@setOnCheckedChangeListener
            AppPrefs.setRequireUnlockForWallet(this, isChecked)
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

    private fun showBurstTargetSelectionDialog() {
        val apps = BubbleManager.getLaunchableApps(this)
        val currentPkg = AppPrefs.getBurstTargetPackage(this)
        val items = mutableListOf<String>()
        items.add(
            if (currentPkg.isBlank()) "✓ 不自動開啟（停留在目前畫面）" else "不自動開啟（停留在目前畫面）"
        )
        for (app in apps) {
            items.add(if (app.packageName == currentPkg) "✓ ${app.label}" else app.label)
        }

        MaterialAlertDialogBuilder(this)
            .setTitle("挑選連拍時要自動開啟的 App")
            .setItems(items.toTypedArray()) { _, which ->
                if (which == 0) {
                    AppPrefs.setBurstTargetPackage(this, "")
                    Toast.makeText(this, "已設為不自動切換 App（停留在目前畫面）", Toast.LENGTH_SHORT).show()
                } else {
                    val chosen = apps[which - 1]
                    AppPrefs.setBurstTargetPackage(this, chosen.packageName)
                    AppPrefs.setBurstAutoOpenTarget(this, true)
                    Toast.makeText(
                        this,
                        "已設為「${chosen.label}」，現在可加入狀態列方塊或釘選專屬桌面捷徑！",
                        Toast.LENGTH_LONG
                    ).show()
                }
                BurstScreenshotTileService.requestTileUpdate(this)
                refreshUiStatus()
            }
            .setNegativeButton("取消", null)
            .show()
    }

    private fun showBubbleAppSelectionDialog() {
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
                Toast.makeText(this, "已加入「${chosen.label}」至氣泡清單", Toast.LENGTH_SHORT).show()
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
                setPadding(0, 10, 0, 10)
            }

            val tvName = TextView(this).apply {
                text = label
                textSize = 14f
                layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f)
            }

            val btnOpen = MaterialButton(
                this, null, com.google.android.material.R.attr.materialButtonStyle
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
            ).apply { marginEnd = 6 })
            row.addView(btnPin, LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply { marginEnd = 2 })
            row.addView(btnRemove)
            bubbleAppsContainer.addView(row)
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

        // 0. 檢查是否有 v2.1 自由小窗殘留系統旗標
        val residual = hasResidualFreeformFlags()
        cardRecentsRepair.visibility = View.VISIBLE
        if (residual) {
            tvRecentsRepairDesc.text =
                "偵測到系統仍留有先前 v2.1 寫入的自由小窗旗標（enable_freeform_support / force_resizable_activities = 1），這會導致 Android 17 多工頁 App 圖示下拉選單異常卡住。請點下方按鈕一鍵歸零，再強制停止 Pixel 啟動器或重開機一次！"
        } else {
            tvRecentsRepairDesc.text =
                "系統自由小窗旗標目前為正常預設值（0）。若多工頁下拉選單仍卡住，點右側「強制停止 Pixel 啟動器」或重開機即可立即恢復正常。"
        }
        btnResetFreeformFlags.isEnabled = residual

        // 1. NFC 狀態與權限
        val hasSecure = NfcController.hasSecureSettingsPermission(this)
        updateNfcCardUi()

        // 2. 連拍靜音截圖模式狀態與目標 App
        val overlayOk = Settings.canDrawOverlays(this)
        val projectMediaOk = BurstScreenshotService.isProjectMediaReady(this)
        val skipEnabled = AppPrefs.isBurstSkipConsentEnabled(this)
        val autoOpenTarget = AppPrefs.isBurstAutoOpenTarget(this)
        val targetPkg = AppPrefs.getBurstTargetPackage(this)
        val targetLabel = if (targetPkg.isNotBlank()) BubbleManager.getAppLabel(this, targetPkg) else ""
        val burstRunning = BurstScreenshotService.isRunning

        tvBurstStatusBadge.text = when {
            burstRunning -> "連拍中 ●"
            !overlayOk -> "待開懸浮窗權限"
            projectMediaOk && skipEnabled -> "免確認直啟就緒 ✓"
            else -> "就緒（單一 App 模式）"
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
        btnStartStopBurst.text = if (burstRunning) "結束連拍截圖" else "啟動連拍截圖"

        tvBurstTargetApp.text = when {
            !autoOpenTarget || targetPkg.isBlank() ->
                "自動開啟目標：不自動切換（停留在目前畫面）"
            else ->
                "自動開啟目標：$targetLabel"
        }
        btnPinBurstShortcut.text = if (autoOpenTarget && targetPkg.isNotBlank()) {
            "釘選「連拍・$targetLabel」零延遲捷徑到桌面"
        } else {
            "釘選零延遲「連拍截圖」捷徑到桌面"
        }

        tvBurstProjectMediaHint.text = if (projectMediaOk) {
            "免確認直啟授權（PROJECT_MEDIA）：已生效 ✓ — 切換不同目標 App 後，可各別釘選多個專屬連拍捷徑到桌面！"
        } else {
            "選用升級：複製下方直啟指令到 aShell 執行一次，即可跳過系統選擇視窗並自動開啟已選 App（執行完啟動一次即自動標記生效）。"
        }

        switchBurstSkipConsent.isChecked = skipEnabled
        switchBurstAutoOpenTarget.isChecked = autoOpenTarget
        switchBurstCropBars.isChecked = AppPrefs.isBurstCropSystemBars(this)

        // 3. 氣泡啟動器狀態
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
        switchRequireUnlockWallet.isChecked = AppPrefs.isRequireUnlockForWallet(this)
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
    <string name="tile_bubble_label">氣泡啟動器</string>

    <string name="wallet_channel_name">Google 錢包背景偵測</string>
    <string name="wallet_channel_desc">僅在螢幕亮起時偵測 Google 錢包以自動開關 NFC，可安心關閉此通知顯示。</string>

    <string name="burst_channel_name">連拍靜音截圖模式</string>
    <string name="burst_channel_desc">進行靜音連拍截圖時顯示。</string>

    <string name="bubble_channel_name">氣泡啟動器</string>
    <string name="bubble_channel_desc">用於以系統對話氣泡開啟指定應用程式。</string>
</resources>
""")

    files["app/src/main/res/values/themes.xml"] = clean(r"""
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.PixelNfcHelper" parent="Theme.Material3.DynamicColors.DayNight.NoActionBar">
        <item name="android:statusBarColor">@android:color/transparent</item>
        <item name="android:navigationBarColor">@android:color/transparent</item>
    </style>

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
        android:text="若目標 App 自動跳回全螢幕，表示該 App 受 Android 系統多視窗、獨立任務或安全驗證機制限制，無法停留在公開對話氣泡中（建議改用原生分割畫面）。"
        android:textAppearance="?attr/textAppearanceBodySmall"
        android:textColor="?attr/colorOnSurfaceVariant" />

    <com.google.android.material.button.MaterialButton
        android:id="@+id/btnReopenInBubble"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="20dp"
        android:text="重新在氣泡中開啟" />

    <com.google.android.material.button.MaterialButton
        android:id="@+id/btnCloseBubble"
        style="@style/Widget.Material3.Button.OutlinedButton"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="8dp"
        android:text="關閉此氣泡" />
</LinearLayout>
""")

    # 主畫面 Material 3 介面佈局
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
            android:text="v2.5.0 全能升級版（免無障礙・相容銀行 App）：即時 NFC・全 App 連拍靜音截圖・氣泡啟動器・鎖屏錢包防護"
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
                        android:text="一鍵開關 NFC（即時同步）"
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

        <!-- 卡片 2：連拍靜音截圖模式（支援任意 App） -->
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
                        android:text="連拍靜音截圖模式"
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
                    android:text="適用 Instagram、Threads、瀏覽器等任意 App：100% 靜音、零左下角預覽窗、快門瞬隱不入鏡、可裁切系統條，用完點 ✕ 恢復 0 常駐。"
                    android:textAppearance="?attr/textAppearanceBodySmall"
                    android:textColor="?attr/colorOnSurfaceVariant" />

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="10dp"
                    android:gravity="center_vertical"
                    android:orientation="horizontal">

                    <TextView
                        android:id="@+id/tvBurstTargetApp"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="自動開啟目標：檢查中"
                        android:textAppearance="?attr/textAppearanceBodyMedium"
                        android:textStyle="bold" />

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnSelectBurstTarget"
                        style="@style/Widget.Material3.Button.TonalButton"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="挑選 App" />
                </LinearLayout>

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="10dp"
                    android:orientation="horizontal">

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnStartStopBurst"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_marginEnd="8dp"
                        android:layout_weight="1"
                        android:text="啟動連拍截圖" />

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnAddBurstTile"
                        style="@style/Widget.Material3.Button.TonalButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="加入截圖方塊" />
                </LinearLayout>

                <com.google.android.material.button.MaterialButton
                    android:id="@+id/btnPinBurstShortcut"
                    style="@style/Widget.Material3.Button.OutlinedButton"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="8dp"
                    android:text="釘選零延遲「連拍截圖」捷徑到桌面" />

                <TextView
                    android:id="@+id/tvBurstProjectMediaHint"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="10dp"
                    android:text="檢查免確認直啟授權中…"
                    android:textAppearance="?attr/textAppearanceBodySmall"
                    android:textColor="?attr/colorOnSurfaceVariant" />

                <com.google.android.material.button.MaterialButton
                    android:id="@+id/btnCopyProjectMediaCmd"
                    style="@style/Widget.Material3.Button.OutlinedButton"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="6dp"
                    android:text="複製免確認直啟授權指令（PROJECT_MEDIA）" />

                <com.google.android.material.materialswitch.MaterialSwitch
                    android:id="@+id/switchBurstSkipConsent"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="6dp"
                    android:text="已授權時跳過選擇確認窗，點了直接開始連拍" />

                <com.google.android.material.materialswitch.MaterialSwitch
                    android:id="@+id/switchBurstAutoOpenTarget"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:text="免確認直啟時自動開啟／切回已挑選的 App" />

                <com.google.android.material.materialswitch.MaterialSwitch
                    android:id="@+id/switchBurstCropBars"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:text="免確認直啟截圖自動裁切頂端狀態列與底部小白條" />
            </LinearLayout>
        </com.google.android.material.card.MaterialCardView>

        <!-- 卡片 3：氣泡啟動器 -->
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
                        android:text="氣泡啟動器"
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
                    android:layout_marginTop="6dp"
                    android:text="免無障礙、狀態列直發氣泡 0 延遲，支援釘選捷徑到桌面。註：若個別 App 點開後自動跳回全螢幕，代表該 App 受 Android 系統限制無法停留在公開氣泡中，按 ✕ 移除即可。"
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
                        style="@style/Widget.Material3.Button.TonalButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_marginEnd="6dp"
                        android:layout_weight="1"
                        android:text="挑選 App" />

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnAddBubbleTile"
                        style="@style/Widget.Material3.Button.OutlinedButton"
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
                    android:text="尚未加入常用 App，請點「挑選 App」新增。"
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

        <!-- 卡片 4：Google 錢包自動開關 NFC（免無障礙＋鎖屏防護） -->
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
                    android:id="@+id/switchRequireUnlockWallet"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:text="鎖定畫面雙擊電源開錢包時先保持關閉 NFC（解鎖後才自動開啟）" />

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

        <!-- 卡片 5：多工頁下拉選單異常修復工具（清除 v2.1 自由小窗殘留旗標） -->
        <com.google.android.material.card.MaterialCardView
            android:id="@+id/cardRecentsRepair"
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
                    android:text="系統多工頁修復工具"
                    android:textAppearance="?attr/textAppearanceTitleMedium"
                    android:textStyle="bold" />

                <TextView
                    android:id="@+id/tvRecentsRepairDesc"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="6dp"
                    android:text="檢查中…"
                    android:textAppearance="?attr/textAppearanceBodySmall"
                    android:textColor="?attr/colorOnSurfaceVariant" />

                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:layout_marginTop="12dp"
                    android:orientation="horizontal">

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnResetFreeformFlags"
                        style="@style/Widget.Material3.Button.TonalButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_marginEnd="8dp"
                        android:layout_weight="1"
                        android:text="清除 v2.1 殘留旗標" />

                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/btnOpenPixelLauncherInfo"
                        style="@style/Widget.Material3.Button.OutlinedButton"
                        android:layout_width="0dp"
                        android:layout_height="wrap_content"
                        android:layout_weight="1"
                        android:text="強制停止 Pixel 啟動器" />
                </LinearLayout>
            </LinearLayout>
        </com.google.android.material.card.MaterialCardView>
    </LinearLayout>
</androidx.core.widget.NestedScrollView>
""")

    files["README.md"] = with_pkg(r"""
# Pixel 全能助手 v2.5.0（全 App 連拍截圖・即時 NFC・無誤標氣泡版）

## v2.5.0 升級重點
1. 「連拍靜音截圖模式」正式支援任意 App：可自選自動啟動的 App（或不自動切換），狀態列方塊即時顯示目標 App，並可釘選多個不同 App 的專屬連拍桌面捷徑（附 App 圖示＋相機徽章）。
2. 修復主畫面「目前 NFC 狀態」未即時更新問題（加入系統 NFC 廣播監聽與非同步複查）。
3. 氣泡啟動器徹底移除預設限制黑名單，解決 Google Authenticator 等誤標問題，所有 App 皆可 1 鍵加入直接測試。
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

    print(f"[完成] 已成功建立 Pixel 全能助手 v2.5.0 專案於：{output_dir.resolve()}")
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
        description="產生 Pixel 全能助手 v2.5.0（即時 NFC、全 App 連拍靜音截圖、無誤標氣泡啟動器、鎖屏錢包防護）Android 專案。"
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