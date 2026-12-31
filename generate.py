import os, shutil, zlib, struct, math, subprocess

def wf(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

def make_icon(path, sz=192):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = bytearray()
    c, ro, ri = sz / 2.0, sz * 0.46, sz * 0.39
    for y in range(sz):
        raw.append(0)
        for x in range(sz):
            d = math.hypot(x - c, y - c)
            if d > ro: raw.extend((0, 0, 0, 0))
            elif d >= ri:
                a = math.degrees(math.atan2(y - c, x - c))
                if -120 <= a <= 40: raw.extend((34, 197, 94, 255))
                elif 50 <= a <= 130: raw.extend((239, 68, 68, 255))
                else: raw.extend((48, 54, 64, 255))
            else:
                nx, ny = (x - c) / ri, (y - c) / ri
                if math.hypot(nx, ny) < 0.17: raw.extend((248, 250, 252, 255))
                elif abs(math.hypot(nx, ny) - 0.48) < 0.06 and (abs(nx) > 0.15 or abs(ny) > 0.15): raw.extend((56, 189, 248, 255))
                else: raw.extend((14, 16, 20, 255))
    def ch(t, d): return struct.pack("!I", len(d)) + t + d + struct.pack("!I", zlib.crc32(t + d) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack("!IIBBBBB", sz, sz, 8, 6, 0, 0, 0)) + ch(b"IDAT", zlib.compress(bytes(raw), 9)) + ch(b"IEND", b"")
    with open(path, "wb") as f: f.write(png)

has_ks = subprocess.run(["git", "ls-files", "--error-unmatch", "release.keystore"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
if not has_ks: open(".need_keystore_export", "w").close()
elif os.path.exists(".need_keystore_export"): os.remove(".need_keystore_export")

for d in ("app/src/main/java", "app/src/main/res"):
    if os.path.exists(d): shutil.rmtree(d)

wf("build.gradle.kts", """plugins {
    id("com.android.application") version "8.4.1" apply false
    id("org.jetbrains.kotlin.android") version "1.9.23" apply false
}
""")

wf("settings.gradle.kts", """pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories { google(); mavenCentral() }
}
rootProject.name = "RybinskYearLog"
include(":app")
""")

wf("gradle.properties", """org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
android.nonTransitiveRClass=true
""")

wf("app/build.gradle.kts", """plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}
android {
    namespace = "com.rybinsk.yearlog"
    compileSdk = 34
    defaultConfig {
        applicationId = "com.rybinsk.yearlog"
        minSdk = 30
        targetSdk = 34
        versionCode = 2
        versionName = "1.1.0"
    }
    signingConfigs {
        create("release") {
            storeFile = rootProject.file("release.keystore")
            storePassword = "123456"
            keyAlias = "watchkey"
            keyPassword = "123456"
            enableV1Signing = true; enableV2Signing = true; enableV3Signing = false
        }
    }
    buildTypes { release { isMinifyEnabled = false; signingConfig = signingConfigs.getByName("release") } }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
    lint { checkReleaseBuilds = false }
}
dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.wear:wear:1.3.0")
    implementation("androidx.activity:activity-ktx:1.9.0")
}
tasks.configureEach {
    if (name == "assembleRelease") {
        doLast {
            val outDir = layout.buildDirectory.dir("outputs/apk/release").get().asFile
            outDir.mkdirs()
            val ks = rootProject.file("release.keystore")
            if (ks.exists() && rootProject.file(".need_keystore_export").exists()) {
                ks.copyTo(outDir.resolve("RENAME_TO_release.keystore.apk"), overwrite = true)
            }
        }
    }
}
""")

make_icon("app/src/main/res/drawable-nodpi/ic_launcher.png")
wf("app/src/main/res/values/strings.xml", '<?xml version="1.0" encoding="utf-8"?>\n<resources><string name="app_name">Логгер</string></resources>\n')

wf("app/src/main/AndroidManifest.xml", """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-feature android:name="android.hardware.type.watch" />
    <uses-permission android:name="android.permission.WAKE_LOCK" />
    <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
    <uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />
    <uses-permission android:name="android.permission.ACCESS_BACKGROUND_LOCATION" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_LOCATION" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <uses-permission android:name="android.permission.SCHEDULE_EXACT_ALARM" />
    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />
    <application android:allowBackup="true" android:icon="@drawable/ic_launcher" android:label="@string/app_name">
        <uses-library android:name="com.google.android.wearable" android:required="false" />
        <meta-data android:name="com.google.android.wearable.standalone" android:value="true" />
        <activity android:name=".MainActivity" android:exported="true" android:launchMode="singleInstance" android:label="@string/app_name" android:theme="@android:style/Theme.DeviceDefault.NoActionBar">
            <intent-filter><action android:name="android.intent.action.MAIN" /><category android:name="android.intent.category.LAUNCHER" /></intent-filter>
        </activity>
        <service android:name=".SampleService" android:exported="false" android:foregroundServiceType="location" />
        <receiver android:name=".AlarmReceiver" android:exported="false" />
        <receiver android:name=".BootReceiver" android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.intent.action.MY_PACKAGE_REPLACED" />
                <action android:name="android.intent.action.TIME_SET" />
                <action android:name="android.intent.action.TIMEZONE_CHANGED" />
            </intent-filter>
        </receiver>
    </application>
</manifest>
""")

wf("app/src/main/java/com/rybinsk/yearlog/LogStore.kt", r"""package com.rybinsk.yearlog

import android.content.Context
import java.io.File
import java.util.*
import kotlin.math.*

enum class PointStatus { OK, SPOOF, LOW_ACC, NO_FIX }
enum class DayTier { EMPTY, GREEN, YELLOW, ORANGE, RED, GRAY }

data class LogEntry(val tMs: Long, val dateKey: String, val slot48: Int, val lat: Double, val lon: Double, val altM: Double, val accM: Float, val speedMs: Float, val bearing: Float, val batPct: Int, val status: PointStatus, val source: String)
data class DaySummary(val dateKey: String, val ok: Int, val spoof: Int, val lowAcc: Int, val noFix: Int, val slots: Array<PointStatus?>, val tier: DayTier)

object SpoofZone {
    const val SOUTH = 58.14697; const val NORTH = 58.17196
    const val WEST = 38.98618; const val EAST = 39.03219
    fun contains(lat: Double, lon: Double) = !lat.isNaN() && !lon.isNaN() && lat in SOUTH..NORTH && lon in WEST..EAST
}

object GeoMath {
    fun distM(a1: Double, o1: Double, a2: Double, o2: Double): Double {
        val dA = Math.toRadians(a2 - a1); val dO = Math.toRadians(o2 - o1)
        val a = sin(dA / 2).pow(2) + cos(Math.toRadians(a1)) * cos(Math.toRadians(a2)) * sin(dO / 2).pow(2)
        return 12742000.0 * atan2(sqrt(a), sqrt(1 - a))
    }
}

object DateUtil {
    val MONTHS_NOM = arrayOf("Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь")
    val MONTHS_SHORT = arrayOf("янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек")
    val WEEKDAYS_SHORT = arrayOf("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс")

    fun dateKeyOf(ms: Long): String {
        val c = Calendar.getInstance().apply { timeInMillis = ms }
        return String.format(Locale.US, "%04d-%02d-%02d", c.get(Calendar.YEAR), c.get(Calendar.MONTH) + 1, c.get(Calendar.DAY_OF_MONTH))
    }
    fun slot48Of(ms: Long): Int {
        val c = Calendar.getInstance().apply { timeInMillis = ms }
        return ((c.get(Calendar.HOUR_OF_DAY) * 60 + c.get(Calendar.MINUTE)) / 30).coerceIn(0, 47)
    }
    fun parseKey(k: String): Triple<Int, Int, Int>? {
        val p = k.split("-"); if (p.size != 3) return null
        val y = p[0].toIntOrNull() ?: return null; val m = p[1].toIntOrNull() ?: return null; val d = p[2].toIntOrNull() ?: return null
        return Triple(y, m, d)
    }
    fun keyFromYmd(y: Int, m1: Int, d: Int) = String.format(Locale.US, "%04d-%02d-%02d", y, m1, d)
    fun formatDayTitle(k: String): String {
        val ymd = parseKey(k) ?: return k; val cy = Calendar.getInstance().get(Calendar.YEAR)
        val mon = MONTHS_SHORT[(ymd.second - 1).coerceIn(0, 11)]
        return if (ymd.first == cy) "${ymd.third} $mon" else "${ymd.third} $mon ${ymd.first % 100}"
    }
    fun mondayKeyOf(k: String): String {
        val ymd = parseKey(k) ?: return k
        val c = Calendar.getInstance().apply { firstDayOfWeek = Calendar.MONDAY; set(ymd.first, ymd.second - 1, ymd.third, 12, 0, 0); set(Calendar.MILLISECOND, 0) }
        c.add(Calendar.DAY_OF_YEAR, -((c.get(Calendar.DAY_OF_WEEK) - Calendar.MONDAY + 7) % 7))
        return dateKeyOf(c.timeInMillis)
    }
    fun addDays(k: String, d: Int): String {
        val ymd = parseKey(k) ?: return k
        val c = Calendar.getInstance().apply { set(ymd.first, ymd.second - 1, ymd.third, 12, 0, 0); set(Calendar.MILLISECOND, 0); add(Calendar.DAY_OF_YEAR, d) }
        return dateKeyOf(c.timeInMillis)
    }
    fun formatWeekRange(mon: String): String {
        val a = parseKey(mon) ?: return mon; val b = parseKey(addDays(mon, 6)) ?: return mon
        val m1 = MONTHS_SHORT[(a.second - 1).coerceIn(0, 11)]; val m2 = MONTHS_SHORT[(b.second - 1).coerceIn(0, 11)]
        return if (a.second == b.second) "${a.third}–${b.third} $m2" else "${a.third} $m1 – ${b.third} $m2"
    }
    fun formatMonthTitle(ym: String): String {
        val p = ym.split("-"); val y = p.getOrNull(0)?.toIntOrNull() ?: return ym; val m = (p.getOrNull(1)?.toIntOrNull() ?: 1).coerceIn(1, 12)
        return "${MONTHS_NOM[m - 1]} $y"
    }
    fun addMonths(ym: String, d: Int): String {
        val p = ym.split("-"); val y = p.getOrNull(0)?.toIntOrNull() ?: return ym; val m = p.getOrNull(1)?.toIntOrNull() ?: return ym
        val c = Calendar.getInstance().apply { set(y, m - 1, 1, 12, 0, 0); set(Calendar.MILLISECOND, 0); add(Calendar.MONTH, d) }
        return String.format(Locale.US, "%04d-%02d", c.get(Calendar.YEAR), c.get(Calendar.MONTH) + 1)
    }
    fun daysInMonth(ym: String): Int {
        val p = ym.split("-"); val y = p.getOrNull(0)?.toIntOrNull() ?: return 30; val m = p.getOrNull(1)?.toIntOrNull() ?: return 30
        return Calendar.getInstance().apply { set(y, m - 1, 1, 12, 0, 0) }.getActualMaximum(Calendar.DAY_OF_MONTH)
    }
    fun firstWeekdayIndex(ym: String): Int {
        val p = ym.split("-"); val y = p.getOrNull(0)?.toIntOrNull() ?: return 0; val m = p.getOrNull(1)?.toIntOrNull() ?: return 0
        val c = Calendar.getInstance().apply { set(y, m - 1, 1, 12, 0, 0) }
        return (c.get(Calendar.DAY_OF_WEEK) - Calendar.MONDAY + 7) % 7
    }
}

object LogStore {
    private val lock = Any()
    @Volatile var onDataChanged: (() -> Unit)? = null
    fun csvFile(ctx: Context) = File(ctx.filesDir, "points.csv")

    fun append(ctx: Context, e: LogEntry) {
        synchronized(lock) {
            val f = csvFile(ctx)
            if (!f.exists()) f.writeText("t_ms,lat,lon,alt_m,acc_m,speed_ms,bearing,bat_pct,status,source\n")
            f.appendText(String.format(Locale.US, "%d,%.7f,%.7f,%.1f,%.1f,%.2f,%.1f,%d,%s,%s\n", e.tMs, e.lat, e.lon, e.altM, e.accM, e.speedMs, e.bearing, e.batPct, e.status.name, e.source))
        }
        onDataChanged?.invoke()
    }

    fun loadAll(ctx: Context): List<LogEntry> = synchronized(lock) {
        val f = csvFile(ctx); if (!f.exists()) return emptyList()
        val out = ArrayList<LogEntry>(512)
        f.forEachLine { l ->
            if (l.isBlank() || l.startsWith("t_ms")) return@forEachLine
            val p = l.split(",")
            if (p.size >= 9) try {
                val t = p[0].toLong()
                out.add(LogEntry(t, DateUtil.dateKeyOf(t), DateUtil.slot48Of(t), p[1].toDouble(), p[2].toDouble(), p[3].toDouble(), p[4].toFloat(), p[5].toFloat(), p[6].toFloat(), p[7].toInt(), PointStatus.valueOf(p[8].trim()), p.getOrElse(9) { "AUTO" }.trim()))
            } catch (_: Exception) {}
        }
        out.sortBy { it.tMs }; out
    }

    private fun prio(s: PointStatus) = when (s) { PointStatus.SPOOF -> 4; PointStatus.OK -> 3; PointStatus.LOW_ACC -> 2; PointStatus.NO_FIX -> 1 }

    fun buildDaySummaries(entries: List<LogEntry>): Map<String, DaySummary> {
        val res = LinkedHashMap<String, DaySummary>()
        for ((k, list) in entries.groupBy { it.dateKey }) {
            var ok = 0; var sp = 0; var la = 0; var nf = 0
            val slots = arrayOfNulls<PointStatus>(48)
            for (e in list) {
                when (e.status) { PointStatus.OK -> ok++; PointStatus.SPOOF -> sp++; PointStatus.LOW_ACC -> la++; PointStatus.NO_FIX -> nf++ }
                val cur = slots[e.slot48]; if (cur == null || prio(e.status) > prio(cur)) slots[e.slot48] = e.status
            }
            val spSlots = slots.count { it == PointStatus.SPOOF }
            val tier = when { spSlots >= 11 -> DayTier.RED; spSlots in 5..10 -> DayTier.ORANGE; spSlots in 1..4 -> DayTier.YELLOW; ok + la > 0 -> DayTier.GREEN; nf > 0 -> DayTier.GRAY; else -> DayTier.EMPTY }
            res[k] = DaySummary(k, ok, sp, la, nf, slots, tier)
        }
        return res
    }
}
""")

wf("app/src/main/java/com/rybinsk/yearlog/Sampler.kt", r"""package com.rybinsk.yearlog

import android.Manifest
import android.app.*
import android.content.*
import android.content.pm.*
import android.location.*
import android.os.*
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import androidx.core.content.ContextCompat
import java.util.*
import java.util.concurrent.*

object LocationSampler {
    @Volatile var isSamplingNow = false
    fun batteryPct(ctx: Context) = try { (ctx.getSystemService(Context.BATTERY_SERVICE) as BatteryManager).getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY).coerceIn(0, 100) } catch (_: Exception) { -1 }
    fun hasFineLocation(ctx: Context) = ctx.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
    fun hasBackgroundLocation(ctx: Context) = ctx.checkSelfPermission(Manifest.permission.ACCESS_BACKGROUND_LOCATION) == PackageManager.PERMISSION_GRANTED

    fun acquireAndLog(ctx: Context, source: String): LogEntry {
        isSamplingNow = true; LogStore.onDataChanged?.invoke()
        try {
            val bat = batteryPct(ctx); val now = System.currentTimeMillis()
            if (!hasFineLocation(ctx)) { val e = noFix(now, bat, source); LogStore.append(ctx, e); return e }
            val lm = ctx.getSystemService(Context.LOCATION_SERVICE) as LocationManager
            if (!lm.isProviderEnabled(LocationManager.GPS_PROVIDER)) { val e = noFix(now, bat, source); LogStore.append(ctx, e); return e }
            try {
                val last = lm.getLastKnownLocation(LocationManager.GPS_PROVIDER)
                if (last != null) {
                    val age = SystemClock.elapsedRealtimeNanos() - last.elapsedRealtimeNanos
                    if (age in 0L..10_000_000_000L && (!last.hasAccuracy() || last.accuracy <= 60f || SpoofZone.contains(last.latitude, last.longitude))) {
                        val e = toEntry(last, bat, source); LogStore.append(ctx, e); return e
                    }
                }
            } catch (_: SecurityException) {}

            val latch = CountDownLatch(1); val mh = Handler(Looper.getMainLooper())
            var best: Location? = null; var acc: Location? = null; val lock = Any()
            val lis = object : LocationListener {
                override fun onLocationChanged(loc: Location) {
                    if (SystemClock.elapsedRealtimeNanos() - loc.elapsedRealtimeNanos > 15_000_000_000L) return
                    synchronized(lock) {
                        val b = best
                        if (b == null || (loc.hasAccuracy() && (!b.hasAccuracy() || loc.accuracy < b.accuracy))) best = loc
                        if (SpoofZone.contains(loc.latitude, loc.longitude) || (loc.hasAccuracy() && loc.accuracy <= 60f)) { acc = loc; latch.countDown() }
                    }
                }
                override fun onProviderDisabled(p: String) {}
                override fun onProviderEnabled(p: String) {}
                @Deprecated("Deprecated in Java") override fun onStatusChanged(p: String?, s: Int, e: Bundle?) {}
            }
            mh.post { try { lm.requestLocationUpdates(LocationManager.GPS_PROVIDER, 1000L, 0f, lis, Looper.getMainLooper()) } catch (_: Exception) { latch.countDown() } }
            try { latch.await(35L, TimeUnit.SECONDS) } catch (_: InterruptedException) {} finally { mh.post { try { lm.removeUpdates(lis) } catch (_: Exception) {} } }
            val chosen = synchronized(lock) { acc ?: best }
            val e = if (chosen != null) toEntry(chosen, bat, source) else noFix(System.currentTimeMillis(), bat, source)
            LogStore.append(ctx, e); return e
        } finally { isSamplingNow = false; LogStore.onDataChanged?.invoke() }
    }

    private fun toEntry(l: Location, bat: Int, src: String): LogEntry {
        val acc = if (l.hasAccuracy()) l.accuracy else 999f
        val st = when { SpoofZone.contains(l.latitude, l.longitude) -> PointStatus.SPOOF; acc <= 100f -> PointStatus.OK; else -> PointStatus.LOW_ACC }
        val t = System.currentTimeMillis()
        return LogEntry(t, DateUtil.dateKeyOf(t), DateUtil.slot48Of(t), l.latitude, l.longitude, if (l.hasAltitude()) l.altitude else Double.NaN, acc, if (l.hasSpeed()) l.speed else 0f, if (l.hasBearing()) l.bearing else 0f, bat, st, src)
    }
    fun noFix(t: Long, bat: Int, src: String) = LogEntry(t, DateUtil.dateKeyOf(t), DateUtil.slot48Of(t), Double.NaN, Double.NaN, Double.NaN, 999f, 0f, 0f, bat, PointStatus.NO_FIX, src)
}

object AlarmScheduler {
    fun canExact(ctx: Context): Boolean {
        val am = ctx.getSystemService(Context.ALARM_SERVICE) as AlarmManager
        return if (Build.VERSION.SDK_INT >= 31) am.canScheduleExactAlarms() else true
    }

    fun scheduleNext(ctx: Context) {
        val am = ctx.getSystemService(Context.ALARM_SERVICE) as AlarmManager
        val now = System.currentTimeMillis()
        val cal = Calendar.getInstance().apply {
            timeInMillis = now
            val m = get(Calendar.MINUTE)
            if (m < 30) set(Calendar.MINUTE, 30) else { set(Calendar.MINUTE, 0); add(Calendar.HOUR_OF_DAY, 1) }
            set(Calendar.SECOND, 20); set(Calendar.MILLISECOND, 0)
            if (timeInMillis - now < 5 * 60_000L) add(Calendar.MINUTE, 30)
        }
        val pi = PendingIntent.getBroadcast(ctx, 701, Intent(ctx, AlarmReceiver::class.java), PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        val t = cal.timeInMillis
        try {
            if (Build.VERSION.SDK_INT >= 31 && am.canScheduleExactAlarms()) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, t, pi)
            else am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, t, pi)
        } catch (_: SecurityException) {
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, t, pi)
        }
    }
}

class AlarmReceiver : BroadcastReceiver() {
    override fun onReceive(ctx: Context, intent: Intent) {
        AlarmScheduler.scheduleNext(ctx)
        val pm = ctx.getSystemService(Context.POWER_SERVICE) as PowerManager
        val wl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "YearLog::AlarmHandoff").apply { acquire(12_000L) }
        if (!LocationSampler.hasFineLocation(ctx)) {
            val pending = goAsync()
            Thread {
                try { LogStore.append(ctx.applicationContext, LocationSampler.noFix(System.currentTimeMillis(), LocationSampler.batteryPct(ctx), "AUTO")) }
                finally { if (wl.isHeld) wl.release(); pending.finish() }
            }.start()
            return
        }
        try { ContextCompat.startForegroundService(ctx, Intent(ctx, SampleService::class.java)) } catch (_: Exception) {
            val pending = goAsync()
            Thread {
                try { LocationSampler.acquireAndLog(ctx.applicationContext, "AUTO") }
                finally { if (wl.isHeld) wl.release(); pending.finish() }
            }.start()
        }
    }
}

class BootReceiver : BroadcastReceiver() {
    override fun onReceive(ctx: Context, intent: Intent) { AlarmScheduler.scheduleNext(ctx) }
}

class SampleService : Service() {
    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= 26) nm.createNotificationChannel(NotificationChannel("yearlog_gps", "Фоновый замер GPS", NotificationManager.IMPORTANCE_LOW))
        val notif = NotificationCompat.Builder(this, "yearlog_gps").setSmallIcon(R.drawable.ic_launcher).setContentTitle("Логгер координат").setContentText("Определение координат...").setOngoing(true).setSilent(true).build()
        try {
            if (!LocationSampler.hasFineLocation(this)) { stopSelf(startId); return START_NOT_STICKY }
            ServiceCompat.startForeground(this, 71, notif, ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION)
        } catch (_: Exception) { stopSelf(startId); return START_NOT_STICKY }

        val wl = (getSystemService(Context.POWER_SERVICE) as PowerManager).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "YearLog::GpsFix").apply { acquire(55_000L) }
        Thread {
            try {
                if (!LocationSampler.isSamplingNow) LocationSampler.acquireAndLog(applicationContext, "AUTO")
                if (ExportManager.needsDailyExport(applicationContext)) ExportManager.exportAll(applicationContext)
            } finally {
                if (wl.isHeld) wl.release()
                try { stopForeground(STOP_FOREGROUND_REMOVE) } catch (_: Exception) {}
                stopSelf(startId)
            }
        }.start()
        return START_NOT_STICKY
    }
}
""")

wf("app/src/main/java/com/rybinsk/yearlog/ExportManager.kt", r"""package com.rybinsk.yearlog

import android.content.*
import android.os.*
import android.provider.MediaStore
import java.io.File
import java.text.SimpleDateFormat
import java.util.*
import kotlin.math.roundToInt

object ExportManager {
    private data class SpoofEpisode(val startMs: Long, val endMs: Long, val count: Int, val distM: Double)

    fun needsDailyExport(ctx: Context): Boolean {
        val today = DateUtil.dateKeyOf(System.currentTimeMillis())
        return ctx.getSharedPreferences("yearlog_prefs", Context.MODE_PRIVATE).getString("last_exp", "") != today && LogStore.csvFile(ctx).exists()
    }

    fun exportAll(ctx: Context): Pair<Boolean, String> = try {
        val all = LogStore.loadAll(ctx)
        if (all.isEmpty()) false to "Нет данных" else {
            var n = 0
            for ((ym, list) in all.groupBy { it.dateKey.substring(0, 7) }) {
                val ok = list.filter { it.status == PointStatus.OK && !it.lat.isNaN() && !it.lon.isNaN() }
                if (ok.isNotEmpty()) { save(ctx, "track_$ym.gpx", "application/gpx+xml", buildGpx("Track $ym", ok, false)); n++ }
                val sp = list.filter { it.status == PointStatus.SPOOF && !it.lat.isNaN() && !it.lon.isNaN() }
                if (sp.isNotEmpty()) { save(ctx, "spoof_$ym.gpx", "application/gpx+xml", buildGpx("Spoof $ym", sp, true)); n++ }
                save(ctx, "stats_$ym.json", "application/json", buildStats(ym, list)); n++
            }
            val csv = LogStore.csvFile(ctx)
            if (csv.exists()) { save(ctx, "raw_log.csv", "text/csv", csv.readBytes()); n++ }
            ctx.getSharedPreferences("yearlog_prefs", Context.MODE_PRIVATE).edit().putString("last_exp", DateUtil.dateKeyOf(System.currentTimeMillis())).apply()
            true to "Сохранено файлов: $n"
        }
    } catch (e: Exception) { false to (e.message ?: "Ошибка экспорта") }

    private fun buildGpx(name: String, pts: List<LogEntry>, breaks: Boolean): ByteArray {
        val df = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US).apply { timeZone = TimeZone.getTimeZone("UTC") }
        val sb = StringBuilder(pts.size * 140 + 512)
        sb.append("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<gpx version=\"1.1\" creator=\"RybinskYearLog\" xmlns=\"http://www.topografix.com/GPX/1/1\">\n")
        for (p in pts) {
            sb.append(String.format(Locale.US, "<wpt lat=\"%.7f\" lon=\"%.7f\">", p.lat, p.lon))
            if (!p.altM.isNaN()) sb.append(String.format(Locale.US, "<ele>%.1f</ele>", p.altM))
            sb.append("<time>${df.format(Date(p.tMs))}</time><name>${p.status.name}</name></wpt>\n")
        }
        sb.append("<trk><name>$name</name><trkseg>\n")
        var prevT = -1L
        for (p in pts) {
            if (breaks && prevT > 0 && p.tMs - prevT > 75 * 60_000L) sb.append("</trkseg><trkseg>\n")
            sb.append(String.format(Locale.US, "<trkpt lat=\"%.7f\" lon=\"%.7f\">", p.lat, p.lon))
            if (!p.altM.isNaN()) sb.append(String.format(Locale.US, "<ele>%.1f</ele>", p.altM))
            sb.append("<time>${df.format(Date(p.tMs))}</time></trkpt>\n"); prevT = p.tMs
        }
        sb.append("</trkseg></trk></gpx>\n"); return sb.toString().toByteArray(Charsets.UTF_8)
    }

    private fun buildStats(ym: String, list: List<LogEntry>): ByteArray {
        val iso = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX", Locale.US)
        val ok = list.count { it.status == PointStatus.OK }; val sp = list.count { it.status == PointStatus.SPOOF }
        val la = list.count { it.status == PointStatus.LOW_ACC }; val nf = list.count { it.status == PointStatus.NO_FIX }
        val days = LogStore.buildDaySummaries(list).values.sortedBy { it.dateKey }
        val estSpHrs = days.sumOf { d -> d.slots.count { it == PointStatus.SPOOF } } * 0.5
        val eps = ArrayList<SpoofEpisode>()
        var sT = 0L; var eT = 0L; var cnt = 0; var dist = 0.0; var prev: LogEntry? = null
        for (e in list) {
            if (e.status == PointStatus.SPOOF) {
                if (prev != null && e.tMs - prev.tMs <= 75 * 60_000L) {
                    eT = e.tMs; cnt++; if (!prev.lat.isNaN() && !e.lat.isNaN()) dist += GeoMath.distM(prev.lat, prev.lon, e.lat, e.lon)
                } else { if (cnt > 0) eps.add(SpoofEpisode(sT, eT, cnt, dist)); sT = e.tMs; eT = e.tMs; cnt = 1; dist = 0.0 }
                prev = e
            } else { if (cnt > 0) { eps.add(SpoofEpisode(sT, eT, cnt, dist)); cnt = 0 }; prev = null }
        }
        if (cnt > 0) eps.add(SpoofEpisode(sT, eT, cnt, dist))
        val sb = StringBuilder(4096)
        sb.append("{\n  \"month\": \"$ym\",\n  \"totals\": {\"ok\": $ok, \"spoof\": $sp, \"low_acc\": $la, \"no_fix\": $nf, \"est_spoof_hours\": ${String.format(Locale.US, "%.1f", estSpHrs)}},\n  \"episodes\": [\n")
        eps.forEachIndexed { i, ep ->
            val dur = ((ep.endMs - ep.startMs) / 60_000.0).roundToInt().coerceAtLeast(1)
            val kmh = if (ep.endMs > ep.startMs) (ep.distM / 1000.0) / ((ep.endMs - ep.startMs) / 3_600_000.0) else 0.0
            sb.append(String.format(Locale.US, "    {\"start\": \"%s\", \"end\": \"%s\", \"points\": %d, \"span_min\": %d, \"approx_kmh\": %.1f}%s\n", iso.format(Date(ep.startMs)), iso.format(Date(ep.endMs)), ep.count, dur, kmh, if (i < eps.lastIndex) "," else ""))
        }
        sb.append("  ],\n  \"daily\": [\n")
        days.forEachIndexed { i, d -> sb.append("    {\"date\": \"${d.dateKey}\", \"ok\": ${d.ok}, \"spoof\": ${d.spoof}, \"low_acc\": ${d.lowAcc}, \"no_fix\": ${d.noFix}, \"tier\": \"${d.tier.name}\"}${if (i < days.lastIndex) "," else ""}\n") }
        sb.append("  ]\n}\n"); return sb.toString().toByteArray(Charsets.UTF_8)
    }

    private fun save(ctx: Context, name: String, mime: String, bytes: ByteArray) {
        if (Build.VERSION.SDK_INT >= 29) {
            val r = ctx.contentResolver; val col = MediaStore.Downloads.EXTERNAL_CONTENT_URI
            val uri = r.query(col, arrayOf(MediaStore.MediaColumns._ID), "${MediaStore.MediaColumns.DISPLAY_NAME} = ? AND ${MediaStore.MediaColumns.RELATIVE_PATH} LIKE ?", arrayOf(name, "Download/GPS_Tracks%"), null)?.use { c -> if (c.moveToFirst()) ContentUris.withAppendedId(col, c.getLong(0)) else null }
            if (uri != null) {
                try { r.openOutputStream(uri, "wt")?.use { it.write(bytes) }; return } catch (_: Exception) { try { r.delete(uri, null, null) } catch (_: Exception) {} }
            }
            val cv = ContentValues().apply { put(MediaStore.MediaColumns.DISPLAY_NAME, name); put(MediaStore.MediaColumns.MIME_TYPE, mime); put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/GPS_Tracks") }
            r.insert(col, cv)?.let { u -> r.openOutputStream(u, "wt")?.use { it.write(bytes) } }
        } else {
            val dir = File(ctx.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS), "GPS_Tracks").apply { mkdirs() }
            File(dir, name).writeBytes(bytes)
        }
    }
}
""")

wf("app/src/main/java/com/rybinsk/yearlog/MainActivity.kt", r"""package com.rybinsk.yearlog

import android.Manifest
import android.animation.*
import android.content.*
import android.content.pm.PackageManager
import android.graphics.*
import android.net.Uri
import android.os.*
import android.provider.Settings
import android.view.*
import android.view.animation.DecelerateInterpolator
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import java.text.SimpleDateFormat
import java.util.*
import kotlin.math.*

class MainActivity : ComponentActivity() {
    private enum class CalMode { DAY, WEEK, MONTH }
    private var page = 0; private var calMode = CalMode.DAY
    private var entries = emptyList<LogEntry>(); private var dayMap = emptyMap<String, DaySummary>(); private var dataDates = emptyList<String>()
    private var selDayKey = DateUtil.dateKeyOf(System.currentTimeMillis())
    private var selWeekMonKey = DateUtil.mondayKeyOf(selDayKey)
    private var selMonthYm = selDayKey.substring(0, 7)
    private var bat = 100; private var lastBatCheck = 0L
    private val tFmt = SimpleDateFormat("HH:mm", Locale.getDefault())
    private lateinit var uiView: UIView

    override fun onCreate(b: Bundle?) {
        super.onCreate(b)
        uiView = UIView(this); setContentView(uiView)
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() { if (page == 1) uiView.goToPage(0) else finish() }
        })
        LogStore.onDataChanged = { runOnUiThread { reloadData(true); uiView.invalidate() } }
        reloadData(false); AlarmScheduler.scheduleNext(this); reqBasePerms()
    }

    override fun onResume() { super.onResume(); reloadData(true); AlarmScheduler.scheduleNext(this); uiView.requestFocus(); uiView.invalidate() }
    override fun onDestroy() { LogStore.onDataChanged = null; super.onDestroy() }

    @Deprecated("Deprecated in Java")
    override fun onRequestPermissionsResult(rc: Int, p: Array<String>, g: IntArray) {
        super.onRequestPermissionsResult(rc, p, g)
        if (rc == 101 && LocationSampler.hasFineLocation(this) && !LocationSampler.hasBackgroundLocation(this)) {
            try { requestPermissions(arrayOf(Manifest.permission.ACCESS_BACKGROUND_LOCATION), 102) } catch (_: Exception) {}
        }
        uiView.invalidate()
    }

    private fun reloadData(keep: Boolean) {
        entries = LogStore.loadAll(this); dayMap = LogStore.buildDaySummaries(entries); dataDates = dayMap.keys.sorted()
        if (!keep) { selDayKey = dataDates.lastOrNull() ?: DateUtil.dateKeyOf(System.currentTimeMillis()); selWeekMonKey = DateUtil.mondayKeyOf(selDayKey); selMonthYm = selDayKey.substring(0, 7) }
    }

    private fun reqBasePerms() {
        val r = ArrayList<String>()
        if (!LocationSampler.hasFineLocation(this)) { r.add(Manifest.permission.ACCESS_FINE_LOCATION); r.add(Manifest.permission.ACCESS_COARSE_LOCATION) }
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) r.add(Manifest.permission.POST_NOTIFICATIONS)
        if (r.isNotEmpty()) requestPermissions(r.toTypedArray(), 101)
    }

    private fun fixPerms() {
        if (!LocationSampler.hasFineLocation(this)) { reqBasePerms(); return }
        if (!LocationSampler.hasBackgroundLocation(this)) {
            try { requestPermissions(arrayOf(Manifest.permission.ACCESS_BACKGROUND_LOCATION), 102) } catch (_: Exception) { openDetails() }
            return
        }
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 103); return
        }
        if (Build.VERSION.SDK_INT >= 31 && !AlarmScheduler.canExact(this)) {
            try { startActivity(Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM, Uri.fromParts("package", packageName, null))) } catch (_: Exception) { openDetails() }
        }
    }

    private fun openDetails() = startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", packageName, null)))
    private fun permsOk() = LocationSampler.hasFineLocation(this) && LocationSampler.hasBackgroundLocation(this) && (Build.VERSION.SDK_INT < 33 || checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED) && AlarmScheduler.canExact(this)
    private fun permWarn() = when { !LocationSampler.hasFineLocation(this) -> "Нет доступа к GPS"; !LocationSampler.hasBackgroundLocation(this) -> "Нужен фон: Всегда"; Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED -> "Разрешить уведомления"; else -> "Нужны точные таймеры" }

    private fun batPct(): Int {
        val now = System.currentTimeMillis()
        if (now - lastBatCheck > 30_000L) { lastBatCheck = now; val v = (getSystemService(BATTERY_SERVICE) as BatteryManager).getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY); if (v in 1..100) bat = v }
        return bat
    }

    private fun manualSample() {
        if (LocationSampler.isSamplingNow) return
        if (!LocationSampler.hasFineLocation(this)) { fixPerms(); return }
        Toast.makeText(this, "Поиск GPS...", Toast.LENGTH_SHORT).show()
        Thread {
            val res = LocationSampler.acquireAndLog(applicationContext, "MANUAL")
            runOnUiThread { Toast.makeText(this, when (res.status) { PointStatus.OK -> "OK (±${res.accM.roundToInt()} м)"; PointStatus.SPOOF -> "Подмена (лес)"; PointStatus.LOW_ACC -> "Неточно (±${res.accM.roundToInt()} м)"; PointStatus.NO_FIX -> "Нет GPS" }, Toast.LENGTH_SHORT).show() }
        }.start()
    }

    private fun doExport() {
        Toast.makeText(this, "Экспорт...", Toast.LENGTH_SHORT).show()
        Thread {
            val (ok, m) = ExportManager.exportAll(applicationContext)
            runOnUiThread { Toast.makeText(this, if (ok) "Готово: Download/GPS_Tracks" else m, Toast.LENGTH_SHORT).show() }
        }.start()
    }

    private fun stepPeriod(dir: Int) {
        when (calMode) {
            CalMode.DAY -> {
                if (dataDates.isEmpty()) selDayKey = DateUtil.addDays(selDayKey, dir)
                else if (dir < 0) dataDates.lastOrNull { it < selDayKey }?.let { selDayKey = it }
                else dataDates.firstOrNull { it > selDayKey }?.let { selDayKey = it }
                selWeekMonKey = DateUtil.mondayKeyOf(selDayKey); selMonthYm = selDayKey.substring(0, 7)
            }
            CalMode.WEEK -> {
                val lo = dataDates.firstOrNull()?.let { DateUtil.mondayKeyOf(it) } ?: selWeekMonKey
                val hi = DateUtil.mondayKeyOf(DateUtil.dateKeyOf(System.currentTimeMillis()))
                val c = DateUtil.addDays(selWeekMonKey, dir * 7); if (c in lo..hi) selWeekMonKey = c
            }
            CalMode.MONTH -> {
                val lo = dataDates.firstOrNull()?.substring(0, 7) ?: selMonthYm
                val hi = DateUtil.dateKeyOf(System.currentTimeMillis()).substring(0, 7)
                val c = DateUtil.addMonths(selMonthYm, dir); if (c in lo..hi) selMonthYm = c
            }
        }
        uiView.invalidate()
    }

    private inner class UIView(ctx: Context) : View(ctx) {
        private val pf = Paint(Paint.ANTI_ALIAS_FLAG)
        private val ps = Paint(Paint.ANTI_ALIAS_FLAG).apply { style = Paint.Style.STROKE; strokeCap = Paint.Cap.ROUND; strokeJoin = Paint.Join.ROUND }
        private val pt = Paint(Paint.ANTI_ALIAS_FLAG).apply { textAlign = Paint.Align.CENTER; typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD) }
        private val pu = Paint(Paint.ANTI_ALIAS_FLAG).apply { textAlign = Paint.Align.CENTER; typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.NORMAL) }
        private val sampleR = RectF(); private val exportR = RectF(); private val permR = RectF()
        private val tabDayR = RectF(); private val tabWeekR = RectF(); private val tabMonthR = RectF()
        private val prevR = RectF(); private val nextR = RectF(); private val weekRows = Array(7) { RectF() }
        private val monthCells = ArrayList<Pair<RectF, String>>(31); private val barRect = RectF(); private val barClip = Path()
        private val slop = ViewConfiguration.get(ctx).scaledTouchSlop.toFloat().coerceAtLeast(14f)
        private var vt: VelocityTracker? = null; private var anim: ValueAnimator? = null; private var commit: (() -> Unit)? = null
        private var downX = 0f; private var downY = 0f; private var dragAxis = 0; private var dragX = 0f; private var rot = 0f

        init { isFocusable = true; isFocusableInTouchMode = true }
        fun goToPage(t: Int) { if (t == page || t !in 0..1) return; cancelAnim(); animX(dragX, if (t > page) -width.toFloat() else width.toFloat()) { page = t; dragX = 0f; invalidate() } }
        private fun cancelAnim() { val c = commit; commit = null; anim?.cancel(); anim = null; c?.invoke() }
        private fun animX(from: Float, to: Float, onEnd: () -> Unit) {
            anim?.cancel(); commit = onEnd; var cancelled = false
            anim = ValueAnimator.ofFloat(from, to).apply {
                duration = 190L; interpolator = DecelerateInterpolator()
                addUpdateListener { dragX = it.animatedValue as Float; invalidate() }
                addListener(object : AnimatorListenerAdapter() {
                    override fun onAnimationCancel(a: Animator) { cancelled = true }
                    override fun onAnimationEnd(a: Animator) { if (!cancelled) { val c = commit; commit = null; c?.invoke() } }
                }); start()
            }
        }

        override fun onTouchEvent(e: MotionEvent): Boolean {
            if (vt == null) vt = VelocityTracker.obtain(); vt?.addMovement(e)
            when (e.actionMasked) {
                MotionEvent.ACTION_DOWN -> { cancelAnim(); downX = e.x; downY = e.y; dragAxis = 0 }
                MotionEvent.ACTION_MOVE -> {
                    val dx = e.x - downX; val dy = e.y - downY
                    if (dragAxis == 0) { if (hypot(dx, dy) > slop) dragAxis = if (abs(dx) >= abs(dy)) 1 else 2 else return true }
                    if (dragAxis == 1) { dragX = if ((page == 0 && dx > 0) || (page == 1 && dx < 0)) dx * 0.28f else dx; invalidate() }
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    vt?.computeCurrentVelocity(1000); val vx = vt?.xVelocity ?: 0f; vt?.recycle(); vt = null
                    if (e.actionMasked == MotionEvent.ACTION_UP && dragAxis == 0) onTap(e.x, e.y)
                    else if (dragAxis == 1) {
                        val th = width * 0.22f
                        when {
                            page == 0 && (dragX < -th || vx < -550f) -> animX(dragX, -width.toFloat()) { page = 1; dragX = 0f; invalidate() }
                            page == 1 && (dragX > th || vx > 550f) -> animX(dragX, width.toFloat()) { page = 0; dragX = 0f; invalidate() }
                            else -> animX(dragX, 0f) { dragX = 0f; invalidate() }
                        }
                    }
                    dragAxis = 0
                }
            }
            return true
        }

        override fun onGenericMotionEvent(e: MotionEvent): Boolean {
            if (e.action == MotionEvent.ACTION_SCROLL && e.isFromSource(InputDevice.SOURCE_ROTARY_ENCODER) && page == 1) {
                rot += -e.getAxisValue(MotionEvent.AXIS_SCROLL)
                if (abs(rot) >= 0.45f) { val d = if (rot > 0) 1 else -1; rot = 0f; performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK); stepPeriod(d) }
                return true
            }
            return super.onGenericMotionEvent(e)
        }

        private fun onTap(x: Float, y: Float) {
            if (page == 0) {
                when { !permsOk() && permR.contains(x, y) -> fixPerms(); sampleR.contains(x, y) -> manualSample(); exportR.contains(x, y) -> doExport() }
            } else {
                when {
                    tabDayR.contains(x, y) -> { calMode = CalMode.DAY; invalidate() }
                    tabWeekR.contains(x, y) -> { calMode = CalMode.WEEK; invalidate() }
                    tabMonthR.contains(x, y) -> { calMode = CalMode.MONTH; invalidate() }
                    prevR.contains(x, y) -> stepPeriod(-1); nextR.contains(x, y) -> stepPeriod(1)
                    calMode == CalMode.WEEK -> for (i in 0..6) if (weekRows[i].contains(x, y)) { selDayKey = DateUtil.addDays(selWeekMonKey, i); selMonthYm = selDayKey.substring(0, 7); calMode = CalMode.DAY; invalidate(); break }
                    calMode == CalMode.MONTH -> for ((r, k) in monthCells) if (r.contains(x, y)) { selDayKey = k; selWeekMonKey = DateUtil.mondayKeyOf(k); calMode = CalMode.DAY; invalidate(); break }
                }
            }
        }

        override fun onDraw(c: Canvas) {
            c.drawColor(Color.BLACK); val s = min(width, height).toFloat(); val cx = width / 2f; val wf = width.toFloat()
            if (abs(dragX) > 0.5f) {
                c.save(); c.translate(dragX, 0f); if (page == 0) dHome(c, cx, s) else dCal(c, cx, s); c.restore()
                if (dragX < 0 && page == 0) { c.save(); c.translate(dragX + wf, 0f); dCal(c, cx, s); c.restore() }
                else if (dragX > 0 && page == 1) { c.save(); c.translate(dragX - wf, 0f); dHome(c, cx, s); c.restore() }
                return
            }
            if (page == 0) dHome(c, cx, s) else dCal(c, cx, s)
        }

        private fun stCol(st: PointStatus) = when (st) { PointStatus.OK -> 0xFF22C55E.toInt(); PointStatus.SPOOF -> 0xFFEF4444.toInt(); PointStatus.LOW_ACC -> 0xFFF59E0B.toInt(); PointStatus.NO_FIX -> 0xFF475569.toInt() }
        private fun dots(c: Canvas, cx: Float, s: Float, a: Int) {
            val y = s * 0.935f; val dx = s * 0.017f
            pf.color = if (a == 0) 0xFFF8FAFC.toInt() else 0xFF3F4752.toInt(); c.drawCircle(cx - dx, y, if (a == 0) s * 0.008f else s * 0.0055f, pf)
            pf.color = if (a == 1) 0xFFF8FAFC.toInt() else 0xFF3F4752.toInt(); c.drawCircle(cx + dx, y, if (a == 1) s * 0.008f else s * 0.0055f, pf)
        }

        private fun dHome(c: Canvas, cx: Float, s: Float) {
            pu.color = 0xFF64748B.toInt(); pu.textSize = s * 0.039f; c.drawText("${tFmt.format(Date())} · ${batPct()}%", cx, s * 0.116f, pu)
            val last = entries.lastOrNull()
            if (last != null) {
                val lbl = when (last.status) { PointStatus.OK, PointStatus.LOW_ACC -> "${tFmt.format(Date(last.tMs))}  ±${last.accM.roundToInt()} м"; PointStatus.SPOOF -> "${tFmt.format(Date(last.tMs))}  Подмена"; PointStatus.NO_FIX -> "${tFmt.format(Date(last.tMs))}  Нет GPS" }
                pu.textSize = s * 0.039f; val tw = pu.measureText(lbl)
                pf.color = stCol(last.status); c.drawCircle(cx - tw / 2f - s * 0.028f, s * 0.180f, s * 0.009f, pf)
                pu.color = 0xFFCBD5E1.toInt(); c.drawText(lbl, cx + s * 0.012f, s * 0.193f, pu)
            } else { pu.color = 0xFF64748B.toInt(); pu.textSize = s * 0.039f; c.drawText("Ожидание первого замера", cx, s * 0.193f, pu) }

            ps.color = 0xFF1E242E.toInt(); ps.strokeWidth = 2f; c.drawLine(cx - s * 0.25f, s * 0.240f, cx + s * 0.25f, s * 0.240f, ps)
            val ts = dayMap[DateUtil.dateKeyOf(System.currentTimeMillis())]
            val tot = (ts?.ok ?: 0) + (ts?.spoof ?: 0) + (ts?.lowAcc ?: 0) + (ts?.noFix ?: 0)
            pt.color = 0xFFF8FAFC.toInt(); pt.textSize = s * 0.120f; c.drawText("$tot", cx, s * 0.378f, pt)
            pu.color = 0xFF64748B.toInt(); pu.textSize = s * 0.032f; c.drawText("замеров сегодня", cx, s * 0.429f, pu)

            val c1 = cx - s * 0.225f; val c3 = cx + s * 0.225f; pt.textSize = s * 0.052f; pu.textSize = s * 0.028f; pu.color = 0xFF64748B.toInt()
            pt.color = 0xFF22C55E.toInt(); c.drawText("${ts?.ok ?: 0}", c1, s * 0.528f, pt); c.drawText("Чисто", c1, s * 0.571f, pu)
            pt.color = 0xFFEF4444.toInt(); c.drawText("${ts?.spoof ?: 0}", cx, s * 0.528f, pt); c.drawText("Подмена", cx, s * 0.571f, pu)
            pt.color = 0xFF94A3B8.toInt(); c.drawText("${ts?.noFix ?: 0}", c3, s * 0.528f, pt); c.drawText("Нет GPS", c3, s * 0.571f, pu)

            if (!permsOk()) {
                permR.set(cx - s * 0.27f, s * 0.600f, cx + s * 0.27f, s * 0.658f)
                pf.color = 0xFF3D1619.toInt(); c.drawRoundRect(permR, permR.height() / 2f, permR.height() / 2f, pf)
                pt.color = 0xFFF87171.toInt(); pt.textSize = s * 0.029f; c.drawText(permWarn(), cx, permR.centerY() + s * 0.010f, pt)
            } else { permR.setEmpty(); ps.color = 0xFF1E242E.toInt(); ps.strokeWidth = 2f; c.drawLine(cx - s * 0.29f, s * 0.618f, cx + s * 0.29f, s * 0.618f, ps) }

            val br = s * 0.067f; val by = s * 0.734f; val bx1 = cx - s * 0.146f; val bx2 = cx + s * 0.146f
            sampleR.set(bx1 - br * 1.35f, by - br * 1.35f, bx1 + br * 1.35f, by + br * 1.95f)
            exportR.set(bx2 - br * 1.35f, by - br * 1.35f, bx2 + br * 1.35f, by + br * 1.95f)

            pf.color = if (LocationSampler.isSamplingNow) 0xFF14532D.toInt() else 0xFF16A34A.toInt(); c.drawCircle(bx1, by, br, pf)
            ps.color = Color.WHITE; ps.strokeWidth = s * 0.0055f; val ir = br * 0.28f; c.drawCircle(bx1, by, ir, ps)
            c.drawLine(bx1, by - br * 0.45f, bx1, by - ir, ps); c.drawLine(bx1, by + ir, bx1, by + br * 0.45f, ps)
            c.drawLine(bx1 - br * 0.45f, by, bx1 - ir, by, ps); c.drawLine(bx1 + ir, by, bx1 + br * 0.45f, by, ps)
            pf.color = Color.WHITE; c.drawCircle(bx1, by, s * 0.0045f, pf)
            pu.color = 0xFF94A3B8.toInt(); pu.textSize = s * 0.030f; c.drawText(if (LocationSampler.isSamplingNow) "Поиск..." else "Замер", bx1, by + br + s * 0.045f, pu)

            pf.color = 0xFF1F242D.toInt(); c.drawCircle(bx2, by, br, pf); ps.color = 0xFF38BDF8.toInt()
            c.drawLine(bx2, by - br * 0.38f, bx2, by + br * 0.16f, ps); c.drawLine(bx2 - br * 0.20f, by - br * 0.02f, bx2, by + br * 0.18f, ps); c.drawLine(bx2 + br * 0.20f, by - br * 0.02f, bx2, by + br * 0.18f, ps)
            c.drawLine(bx2 - br * 0.34f, by + br * 0.22f, bx2 - br * 0.34f, by + br * 0.38f, ps); c.drawLine(bx2 - br * 0.34f, by + br * 0.38f, bx2 + br * 0.34f, by + br * 0.38f, ps); c.drawLine(bx2 + br * 0.34f, by + br * 0.38f, bx2 + br * 0.34f, by + br * 0.22f, ps)
            c.drawText("Экспорт", bx2, by + br + s * 0.045f, pu)
            dots(c, cx, s, 0)
        }

        private fun chev(c: Canvas, x: Float, y: Float, s: Float, right: Boolean) {
            ps.color = 0xFF64748B.toInt(); ps.strokeWidth = s * 0.0055f
            val dx = if (right) -s * 0.014f else s * 0.014f; val dy = s * 0.014f
            c.drawLine(x + dx, y - dy, x, y, ps); c.drawLine(x, y, x + dx, y + dy, ps)
        }

        private fun dCal(c: Canvas, cx: Float, s: Float) {
            val ty = s * 0.120f; val x1 = cx - s * 0.182f; val x3 = cx + s * 0.182f
            tabDayR.set(x1 - s * 0.08f, s * 0.06f, x1 + s * 0.08f, s * 0.16f)
            tabWeekR.set(cx - s * 0.09f, s * 0.06f, cx + s * 0.09f, s * 0.16f)
            tabMonthR.set(x3 - s * 0.08f, s * 0.06f, x3 + s * 0.08f, s * 0.16f)
            fun tab(t: String, tx: Float, act: Boolean) {
                if (act) { pt.color = 0xFFF8FAFC.toInt(); pt.textSize = s * 0.032f; c.drawText(t, tx, ty, pt); val hw = pt.measureText(t) / 2f + s * 0.008f; ps.color = 0xFF38BDF8.toInt(); ps.strokeWidth = 3f; c.drawLine(tx - hw, ty + s * 0.018f, tx + hw, ty + s * 0.018f, ps) }
                else { pu.color = 0xFF64748B.toInt(); pu.textSize = s * 0.032f; c.drawText(t, tx, ty, pu) }
            }
            tab("День", x1, calMode == CalMode.DAY); tab("Неделя", cx, calMode == CalMode.WEEK); tab("Месяц", x3, calMode == CalMode.MONTH)

            val ny = s * 0.217f; val co = when (calMode) { CalMode.DAY -> s * 0.255f; CalMode.WEEK -> s * 0.305f; CalMode.MONTH -> s * 0.268f }
            chev(c, cx - co, ny, s, false); chev(c, cx + co, ny, s, true)
            prevR.set(cx - co - s * 0.08f, ny - s * 0.055f, cx - co + s * 0.08f, ny + s * 0.055f)
            nextR.set(cx + co - s * 0.08f, ny - s * 0.055f, cx + co + s * 0.08f, ny + s * 0.055f)
            pt.color = 0xFFF8FAFC.toInt(); pt.textSize = if (calMode == CalMode.DAY) s * 0.054f else s * 0.047f
            c.drawText(when (calMode) { CalMode.DAY -> DateUtil.formatDayTitle(selDayKey); CalMode.WEEK -> DateUtil.formatWeekRange(selWeekMonKey); CalMode.MONTH -> DateUtil.formatMonthTitle(selMonthYm) }, cx, ny + s * 0.017f, pt)
            when (calMode) { CalMode.DAY -> dDay(c, cx, s); CalMode.WEEK -> dWeek(c, cx, s); CalMode.MONTH -> dMonth(c, cx, s) }
            dots(c, cx, s, 1)
        }

        private fun dSlots(c: Canvas, l: Float, t: Float, w: Float, h: Float, slots: Array<PointStatus?>?) {
            val rx = h / 2f; barRect.set(l, t, l + w, t + h); pf.color = 0xFF1F242D.toInt(); c.drawRoundRect(barRect, rx, rx, pf)
            if (slots == null) return
            barClip.reset(); barClip.addRoundRect(barRect, rx, rx, Path.Direction.CW); c.save(); c.clipPath(barClip)
            val sw = w / 48f
            for (i in 0 until 48) { val st = slots[i] ?: continue; pf.color = stCol(st); c.drawRect(l + i * sw, t, l + (i + 1) * sw + 0.5f, t + h, pf) }
            c.restore()
        }

        private fun dDay(c: Canvas, cx: Float, s: Float) {
            val ds = dayMap[selDayKey]; val bw = s * 0.794f; val bx = cx - bw / 2f; val by = s * 0.365f; val bh = s * 0.026f
            dSlots(c, bx, by, bw, bh, ds?.slots)
            val tt = by + bh + s * 0.008f; val tb = tt + s * 0.013f; val ly = tb + s * 0.034f
            ps.color = 0xFF334155.toInt(); ps.strokeWidth = 1.5f; pu.color = 0xFF64748B.toInt(); pu.textSize = s * 0.028f
            val lbls = arrayOf("00", "06", "12", "18", "24")
            for (i in 0..4) { val tx = bx + bw * (i / 4f); c.drawLine(tx, tt, tx, tb, ps); c.drawText(lbls[i], when (i) { 0 -> tx + s * 0.010f; 4 -> tx - s * 0.010f; else -> tx }, ly, pu) }
            ps.color = 0xFF1E242E.toInt(); ps.strokeWidth = 2f
            c.drawLine(cx - s * 0.31f, s * 0.506f, cx + s * 0.31f, s * 0.506f, ps); c.drawLine(cx - s * 0.31f, s * 0.670f, cx + s * 0.31f, s * 0.670f, ps); c.drawLine(cx, s * 0.523f, cx, s * 0.811f, ps)
            val lx = cx - s * 0.16f; val rx = cx + s * 0.16f; pu.color = 0xFF64748B.toInt(); pu.textSize = s * 0.028f
            pt.color = 0xFF22C55E.toInt(); pt.textSize = s * 0.060f; c.drawText("${ds?.ok ?: 0}", lx, s * 0.596f, pt); c.drawText("Чисто", lx, s * 0.640f, pu)
            val sp = ds?.spoof ?: 0; val spSlots = ds?.slots?.count { it == PointStatus.SPOOF } ?: 0; val sh = spSlots * 0.5f
            val sl = if (sp == 0) "0" else "$sp · ~${if (sh % 1f == 0f) "${sh.toInt()}" else String.format(Locale.US, "%.1f", sh)}ч"
            pt.color = 0xFFEF4444.toInt(); pt.textSize = if (sp == 0) s * 0.060f else s * 0.050f; c.drawText(sl, rx, s * 0.596f, pt); c.drawText("Подмена", rx, s * 0.640f, pu)
            pt.color = 0xFFF59E0B.toInt(); pt.textSize = s * 0.052f; c.drawText("${ds?.lowAcc ?: 0}", lx, s * 0.747f, pt); c.drawText("Неточно", lx, s * 0.790f, pu)
            pt.color = 0xFF94A3B8.toInt(); c.drawText("${ds?.noFix ?: 0}", rx, s * 0.747f, pt); c.drawText("Нет GPS", rx, s * 0.790f, pu)
        }

        private fun dWeek(c: Canvas, cx: Float, s: Float) {
            val lx = cx - s * 0.341f; val bx = cx - s * 0.208f; val bw = s * 0.550f; val bh = s * 0.017f; val t0 = s * 0.305f; val st = s * 0.068f
            val today = DateUtil.dateKeyOf(System.currentTimeMillis())
            ps.color = 0xFF181D25.toInt(); ps.strokeWidth = 1.5f
            for (g in 1..3) { val gx = bx + bw * (g / 4f); c.drawLine(gx, t0 - s * 0.012f, gx, t0 + 6 * st + bh + s * 0.012f, ps) }
            var wok = 0; var wsp = 0
            for (i in 0..6) {
                val dk = DateUtil.addDays(selWeekMonKey, i); val ds = dayMap[dk]
                wok += ds?.slots?.count { it == PointStatus.OK } ?: 0
                wsp += ds?.slots?.count { it == PointStatus.SPOOF } ?: 0
                val y = t0 + i * st; val dn = DateUtil.parseKey(dk)?.third ?: 0
                weekRows[i].set(lx - s * 0.02f, y - s * 0.022f, bx + bw + s * 0.02f, y + s * 0.038f)
                if (dk == today) { pt.textAlign = Paint.Align.LEFT; pt.color = 0xFFF8FAFC.toInt(); pt.textSize = s * 0.030f; c.drawText("${DateUtil.WEEKDAYS_SHORT[i]} $dn", lx, y + bh * 0.85f, pt); pt.textAlign = Paint.Align.CENTER }
                else { pu.textAlign = Paint.Align.LEFT; pu.color = 0xFF94A3B8.toInt(); pu.textSize = s * 0.030f; c.drawText("${DateUtil.WEEKDAYS_SHORT[i]} $dn", lx, y + bh * 0.85f, pu); pu.textAlign = Paint.Align.CENTER }
                dSlots(c, bx, y, bw, bh, ds?.slots)
            }
            pu.color = 0xFF475569.toInt(); pu.textSize = s * 0.026f; val hy = t0 + 6 * st + bh + s * 0.048f
            arrayOf("00", "06", "12", "18", "24").forEachIndexed { i, lb -> c.drawText(lb, bx + bw * (i / 4f), hy, pu) }
            pu.color = 0xFF94A3B8.toInt(); pu.textSize = s * 0.032f; c.drawText("Чисто ~${(wok * 0.5f).roundToInt()}ч  ·  Подмена ~${(wsp * 0.5f).roundToInt()}ч", cx, s * 0.854f, pu)
        }

        private fun dMonth(c: Canvas, cx: Float, s: Float) {
            monthCells.clear()
            val dc = DateUtil.daysInMonth(selMonthYm); val fc = DateUtil.firstWeekdayIndex(selMonthYm); val rc = ((fc + dc + 6) / 7).coerceIn(5, 6)
            val cs = s * 0.077f; val x0 = cx - cs * 3f
            pu.color = 0xFF64748B.toInt(); pu.textSize = s * 0.026f
            for (col in 0..6) c.drawText(DateUtil.WEEKDAYS_SHORT[col], x0 + col * cs, s * 0.305f, pu)
            val rs = if (rc == 6) s * 0.068f else s * 0.077f; val cr = if (rc == 6) s * 0.027f else s * 0.029f; val y0 = if (rc == 6) s * 0.360f else s * 0.369f
            val today = DateUtil.dateKeyOf(System.currentTimeMillis()); val mp = selMonthYm.split("-"); val yr = mp[0].toInt(); val mo = mp[1].toInt()
            var spSlotsTot = 0; var grn = 0
            for (d in 1..dc) {
                val idx = fc + d - 1; val dx = x0 + (idx % 7) * cs; val dy = y0 + (idx / 7) * rs
                val dk = DateUtil.keyFromYmd(yr, mo, d); val ds = dayMap[dk]; val tier = ds?.tier ?: DayTier.EMPTY
                spSlotsTot += ds?.slots?.count { it == PointStatus.SPOOF } ?: 0; if (tier == DayTier.GREEN) grn++
                monthCells.add(RectF(dx - cs * 0.48f, dy - rs * 0.48f, dx + cs * 0.48f, dy + rs * 0.48f) to dk)
                val (fc2, tc2) = when (tier) {
                    DayTier.GREEN -> 0xFF133322.toInt() to 0xFF4ADE80.toInt()
                    DayTier.YELLOW -> 0xFF3A2B0E.toInt() to 0xFFFACC15.toInt()
                    DayTier.ORANGE -> 0xFF431E0C.toInt() to 0xFFFB923C.toInt()
                    DayTier.RED -> 0xFF3D1619.toInt() to 0xFFF87171.toInt()
                    DayTier.GRAY -> 0xFF1F242D.toInt() to 0xFF94A3B8.toInt()
                    DayTier.EMPTY -> 0 to 0xFF3F4752.toInt()
                }
                if (fc2 != 0) { pf.color = fc2; c.drawCircle(dx, dy, cr, pf) }
                if (dk == today) { ps.color = 0xFFF8FAFC.toInt(); ps.strokeWidth = 2.2f; c.drawCircle(dx, dy, cr, ps) }
                if (tier == DayTier.EMPTY && dk != today) { pu.color = tc2; pu.textSize = s * 0.028f; c.drawText("$d", dx, dy + s * 0.010f, pu) }
                else { pt.color = if (dk == today) 0xFFF8FAFC.toInt() else tc2; pt.textSize = s * 0.028f; c.drawText("$d", dx, dy + s * 0.010f, pt) }
            }
            val sh = spSlotsTot * 0.5f; val ss = if (sh < 10f && sh % 1f != 0f) String.format(Locale.US, "%.1f", sh) else "${sh.roundToInt()}"
            pu.color = 0xFF94A3B8.toInt(); pu.textSize = s * 0.031f; c.drawText("Подмена ~${ss} ч  ·  Чистых $grn дн.", cx, if (rc == 6) s * 0.835f else s * 0.810f, pu)
        }
    }
}
""")
print("GENERATE_OK")
