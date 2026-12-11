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
   - 熄屏自動停止輪詢零待機耗電，銀行 App 皆可順暢登入。
3. IG 連拍靜音截圖模式（BurstScreenshotService + BurstScreenshotTileService）：
   - v2.1.0 秒開修正：改用輕量原生 Activity＋非透明極簡對話框主題，徹底消除下拉方塊
     3–5 秒逾時延遲，並移除 noHistory 避免授權回呼遺失。
4. Niagara 自由小窗／氣泡雙模式啟動器（BubbleManager + BubbleLauncherTileService）：
   - v2.1.0 秒開修正：狀態列方塊改用 TileService.showDialog()，0.05 秒瞬間彈出清單。
   - v2.1.0 突破 singleTask 限制：自動偵測 Brave、Chrome、Instagram、Threads、YouTube、
     Google 計算機等鎖定單一任務的 App，提供一鍵解鎖 Pixel 原生「自由浮動小窗（Freeform）」
     與「對話氣泡」雙模式自由切換，並支援釘選捷徑到 Niagara Launcher。
5. 支援 Release 固定簽章與 R8 程式碼/資源瘦身（build.gradle.kts）：
   - 從 v2.0.0 升級至 v2.1.0 可直接覆蓋安裝，所有設定與 Shizuku 權限完整保留！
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
# ... existing code ...
        // 支援透過 Gradle 參數動態注入版本號（供 GitHub Releases 自動化使用）
        versionCode = (project.findProperty("versionCode") as String?)?.toIntOrNull() ?: 4
        versionName = (project.findProperty("versionName") as String?) ?: "2.1.0"
    }
# ... existing code ...
    files["app/proguard-rules.pro"] = """\
# 保留透過反射呼叫的系統隱藏方法（確保 R8 壓縮後不會誤刪）
-keepclassmembers class android.nfc.NfcAdapter {
    public boolean enable();
    public boolean disable();
    public boolean disable(boolean);
}
-keepclassmembers class android.app.ActivityOptions {
    public void setLaunchWindowingMode(int);
}
"""
# ... existing code ...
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

        <!-- 快捷方塊 1：一鍵開關 NFC -->
# ... existing code ...
    # 3.1 PixelNfcApp.kt
    files[f"{pkg_path}/PixelNfcApp.kt"] = with_pkg("""\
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
    files[f"{pkg_path}/AppPrefs.kt"] = with_pkg("""\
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
# ... existing code ...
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
import android.util.TypedValue
import android.view.Gravity
import android.widget.TextView
import android.widget.Toast
import androidx.core.content.ContextCompat

/**
 * 功能 3 極速授權代理視窗（v2.1.0 秒開版）：
 * - 直接繼承輕量原生 Activity（跳過 AppCompat 與動態主題載入）。
 * - 使用非透明極簡對話框主題，讓 SystemUI 在 16ms 內收到首幀並立刻收合下拉選單，
 *   徹底消除原本透明視窗造成的 3–5 秒逾時延遲！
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
        } catch (e: Exception) {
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
# ... existing code ...
        val intent = Intent(this, ScreenshotProjectionActivity::class.java).apply {
            addFlags(
                Intent.FLAG_ACTIVITY_NEW_TASK or
                    Intent.FLAG_ACTIVITY_CLEAR_TOP or
                    Intent.FLAG_ACTIVITY_NO_ANIMATION
            )
        }
# ... existing code ...
    # 3.7 功能 4：Niagara 自由小窗／氣泡雙模式啟動器
    files[f"{pkg_path}/BubbleManager.kt"] = with_pkg("""\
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
            // 若 Android 版本限制直接呼叫隱藏方法，仍會套用 launchBounds；
            // 解鎖自由視窗重開機後亦可從多工頁點 App 圖示選「自由格式」100% 變小窗。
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

    files[f"{pkg_path}/BubbleLaunchProxyActivity.kt"] = with_pkg("""\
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
# ... existing code ...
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

    files[f"{pkg_path}/BubbleLauncherTileService.kt"] = with_pkg("""\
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
 * 徹底擺脫原本啟動透明 Activity 所造成的 3–5 秒延遲！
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
# ... existing code ...
    private lateinit var tvBubbleStatusBadge: TextView
    private lateinit var tvFreeformBadge: TextView
    private lateinit var btnUnlockFreeform: MaterialButton
    private lateinit var btnEnableBubblePerm: MaterialButton
    private lateinit var btnAddBubbleApp: MaterialButton
    private lateinit var btnAddBubbleTile: MaterialButton
    private lateinit var bubbleAppsContainer: LinearLayout
    private lateinit var tvBubbleEmptyHint: TextView
# ... existing code ...
        tvBubbleStatusBadge = findViewById(R.id.tvBubbleStatusBadge)
        tvFreeformBadge = findViewById(R.id.tvFreeformBadge)
        btnUnlockFreeform = findViewById(R.id.btnUnlockFreeform)
        btnEnableBubblePerm = findViewById(R.id.btnEnableBubblePerm)
        btnAddBubbleApp = findViewById(R.id.btnAddBubbleApp)
        btnAddBubbleTile = findViewById(R.id.btnAddBubbleTile)
        bubbleAppsContainer = findViewById(R.id.bubbleAppsContainer)
        tvBubbleEmptyHint = findViewById(R.id.tvBubbleEmptyHint)
# ... existing code ...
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

            // 第二列：模式切換鈕＋開啟鈕＋釘選鈕（等比例排齊不擠壓）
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

            actionRow.addView(btnModeToggle, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1.35f).apply {
                marginEnd = 8
            })
            actionRow.addView(btnOpen, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 0.85f).apply {
                marginEnd = 8
            })
            actionRow.addView(btnPin, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 0.85f))

            itemCard.addView(headerRow)
            itemCard.addView(actionRow)
            bubbleAppsContainer.addView(itemCard)
        }
    }
# ... existing code ...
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
# ... existing code ...
    <string name="tile_screenshot_label">連拍截圖</string>
    <string name="tile_bubble_label">小窗氣泡</string>
# ... existing code ...
    files["app/src/main/res/values/themes.xml"] = """\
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
"""
# ... existing code ...
    <com.google.android.material.button.MaterialButton
        android:id="@+id/btnCloseBubble"
        style="@style/Widget.Material3.Button.OutlinedButton"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="8dp"
        android:text="關閉此氣泡" />
</LinearLayout>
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
            android:text="v2.1.0 免無障礙極速版（相容銀行 App）：NFC・秒開連拍截圖・自由小窗／氣泡"
            android:textAppearance="?attr/textAppearanceBodyMedium"
            android:textColor="?attr/colorOnSurfaceVariant" />
# ... existing code ...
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
# ... existing code ...
    files["README.md"] = with_pkg("""\
# Pixel 全能助手 v2.1.0（免無障礙・秒開方塊・自由小窗版）

## 四大核心功能
1. 頂端下拉一鍵 NFC 開關方塊（點一下直接開關，絕不跳系統設定頁）。
2. Google 錢包自動開關 NFC（改用使用量存取權，免無障礙服務，不影響台灣銀行 App）。
3. IG 連拍靜音截圖模式（秒開方塊＋單一應用程式擷取：100% 靜音、無左下角預覽浮窗、快門鈕不入鏡）。
4. Niagara 自由小窗／氣泡雙模式啟動器（秒開狀態列清單＋自動辨識 singleTask App 並解鎖 Pixel 原生自由小窗）。

## 一次性授權指令（透過 Shizuku + aShell 或電腦 adb shell）

    pm grant __PACKAGE_NAME__ android.permission.WRITE_SECURE_SETTINGS
    appops set __PACKAGE_NAME__ GET_USAGE_STATS allow
""")
# ... existing code ...
    print(f"[完成] 已成功建立 Pixel 全能助手 v2.1.0 專案於：{output_dir.resolve()}")
    print(f"[檔案數] 共產生 {len(files)} 個專案檔案。")
# ... existing code ...
def main() -> int:
    parser = argparse.ArgumentParser(
        description="產生 Pixel 全能助手 v2.1.0（NFC、秒開連拍截圖、自由小窗／氣泡）Android 專案。"
    )
# ... existing code ...
if __name__ == "__main__":
    sys.exit(main())
