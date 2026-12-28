import os
import shutil
import zlib
import struct
import math
import subprocess


def wf(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def make_icon(path, sz=192):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = bytearray()
    c = sz / 2.0
    ro = sz * 0.46
    ri = sz * 0.39
    for y in range(sz):
        raw.append(0)
        for x in range(sz):
            d = math.hypot(x - c, y - c)
            if d > ro:
                raw.extend((0, 0, 0, 0))
            elif d >= ri:
                ang = math.degrees(math.atan2(y - c, x - c))
                if -120 <= ang <= 40:
                    raw.extend((34, 197, 94, 255))
                elif 50 <= ang <= 130:
                    raw.extend((239, 68, 68, 255))
                else:
                    raw.extend((48, 54, 64, 255))
            else:
                nx = (x - c) / ri
                ny = (y - c) / ri
                if math.hypot(nx, ny) < 0.17:
                    raw.extend((248, 250, 252, 255))
                elif abs(math.hypot(nx, ny) - 0.48) < 0.06 and (abs(nx) > 0.15 or abs(ny) > 0.15):
                    raw.extend((56, 189, 248, 255))
                else:
                    raw.extend((14, 16, 20, 255))

    def ch(t, d):
        return struct.pack("!I", len(d)) + t + d + struct.pack("!I", zlib.crc32(t + d) & 0xffffffff)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + ch(b"IHDR", struct.pack("!IIBBBBB", sz, sz, 8, 6, 0, 0, 0))
        + ch(b"IDAT", zlib.compress(bytes(raw), 9))
        + ch(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(png)


has_ks = subprocess.run(
    ["git", "ls-files", "--error-unmatch", "release.keystore"],
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
).returncode == 0
if not has_ks:
    open(".need_keystore_export", "w").close()
elif os.path.exists(".need_keystore_export"):
    os.remove(".need_keystore_export")

for d in ("app/src/main/java", "app/src/main/res"):
    if os.path.exists(d):
        shutil.rmtree(d)

wf("build.gradle.kts", """plugins {
    id("com.android.application") version "8.4.1" apply false
    id("org.jetbrains.kotlin.android") version "1.9.23" apply false
}
""")

wf("settings.gradle.kts", """pluginManagement {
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
        versionCode = 1
        versionName = "1.0.0"
    }

    signingConfigs {
        create("release") {
            storeFile = rootProject.file("release.keystore")
            storePassword = "123456"
            keyAlias = "watchkey"
            keyPassword = "123456"
            enableV1Signing = true
            enableV2Signing = true
            enableV3Signing = false
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("release")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    lint {
        checkReleaseBuilds = false
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.wear:wear:1.3.0")
    implementation("androidx.activity:activity-ktx:1.9.0")
    implementation("androidx.work:work-runtime-ktx:2.9.0")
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
wf(
    "app/src/main/res/values/strings.xml",
    '<?xml version="1.0" encoding="utf-8"?>\n<resources><string name="app_name">Логгер</string></resources>\n',
)

wf("app/src/main/AndroidManifest.xml", """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">

    <uses-feature android:name="android.hardware.type.watch" />

    <uses-permission android:name="android.permission.WAKE_LOCK" />
    <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
    <uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />
    <uses-permission android:name="android.permission.ACCESS_BACKGROUND_LOCATION" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_LOCATION" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />

    <application
        android:allowBackup="true"
        android:icon="@drawable/ic_launcher"
        android:label="@string/app_name">

        <uses-library
            android:name="com.google.android.wearable"
            android:required="false" />

        <meta-data
            android:name="com.google.android.wearable.standalone"
            android:value="true" />

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:launchMode="singleInstance"
            android:label="@string/app_name"
            android:theme="@android:style/Theme.DeviceDefault.NoActionBar">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>

        <service
            android:name="androidx.work.impl.foreground.SystemForegroundService"
            android:foregroundServiceType="location"
            tools:node="merge" />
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

data class LogEntry(
    val tMs: Long,
    val dateKey: String,
    val slot48: Int,
    val lat: Double,
    val lon: Double,
    val altM: Double,
    val accM: Float,
    val speedMs: Float,
    val bearing: Float,
    val batPct: Int,
    val status: PointStatus,
    val source: String
)

data class DaySummary(
    val dateKey: String,
    val ok: Int,
    val spoof: Int,
    val lowAcc: Int,
    val noFix: Int,
    val slots: Array<PointStatus?>,
    val tier: DayTier
)

object SpoofZone {
    const val SOUTH = 58.14697
    const val NORTH = 58.17196
    const val WEST = 38.98618
    const val EAST = 39.03219

    fun contains(lat: Double, lon: Double): Boolean {
        return !lat.isNaN() && !lon.isNaN() &&
            lat in SOUTH..NORTH && lon in WEST..EAST
    }
}

object GeoMath {
    fun distM(a1: Double, o1: Double, a2: Double, o2: Double): Double {
        val dA = Math.toRadians(a2 - a1)
        val dO = Math.toRadians(o2 - o1)
        val a = sin(dA / 2).pow(2) + cos(Math.toRadians(a1)) * cos(Math.toRadians(a2)) * sin(dO / 2).pow(2)
        return 12742000.0 * atan2(sqrt(a), sqrt(1 - a))
    }
}

object DateUtil {
    val MONTHS_NOM = arrayOf(
        "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
        "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
    )
    val MONTHS_SHORT = arrayOf(
        "янв", "фев", "мар", "апр", "май", "июн",
        "июл", "авг", "сен", "окт", "ноя", "дек"
    )
    val WEEKDAYS_SHORT = arrayOf("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс")

    fun dateKeyOf(ms: Long): String {
        val cal = Calendar.getInstance().apply { timeInMillis = ms }
        return String.format(
            Locale.US, "%04d-%02d-%02d",
            cal.get(Calendar.YEAR), cal.get(Calendar.MONTH) + 1, cal.get(Calendar.DAY_OF_MONTH)
        )
    }

    fun slot48Of(ms: Long): Int {
        val cal = Calendar.getInstance().apply { timeInMillis = ms }
        val mins = cal.get(Calendar.HOUR_OF_DAY) * 60 + cal.get(Calendar.MINUTE)
        return (mins / 30).coerceIn(0, 47)
    }

    fun parseKey(key: String): Triple<Int, Int, Int>? {
        val p = key.split("-")
        if (p.size != 3) return null
        val y = p[0].toIntOrNull() ?: return null
        val m = p[1].toIntOrNull() ?: return null
        val d = p[2].toIntOrNull() ?: return null
        return Triple(y, m, d)
    }

    fun keyFromYmd(y: Int, m1: Int, d: Int): String =
        String.format(Locale.US, "%04d-%02d-%02d", y, m1, d)

    fun formatDayTitle(key: String): String {
        val ymd = parseKey(key) ?: return key
        val curY = Calendar.getInstance().get(Calendar.YEAR)
        val mon = MONTHS_SHORT[(ymd.second - 1).coerceIn(0, 11)]
        return if (ymd.first == curY) "${ymd.third} $mon"
        else "${ymd.third} $mon ${ymd.first % 100}"
    }

    fun mondayKeyOf(key: String): String {
        val ymd = parseKey(key) ?: return key
        val cal = Calendar.getInstance().apply {
            firstDayOfWeek = Calendar.MONDAY
            set(ymd.first, ymd.second - 1, ymd.third, 12, 0, 0)
            set(Calendar.MILLISECOND, 0)
        }
        val dow = cal.get(Calendar.DAY_OF_WEEK)
        val back = (dow - Calendar.MONDAY + 7) % 7
        cal.add(Calendar.DAY_OF_YEAR, -back)
        return dateKeyOf(cal.timeInMillis)
    }

    fun addDays(key: String, delta: Int): String {
        val ymd = parseKey(key) ?: return key
        val cal = Calendar.getInstance().apply {
            set(ymd.first, ymd.second - 1, ymd.third, 12, 0, 0)
            set(Calendar.MILLISECOND, 0)
            add(Calendar.DAY_OF_YEAR, delta)
        }
        return dateKeyOf(cal.timeInMillis)
    }

    fun formatWeekRange(monKey: String): String {
        val sunKey = addDays(monKey, 6)
        val a = parseKey(monKey) ?: return monKey
        val b = parseKey(sunKey) ?: return sunKey
        val m1 = MONTHS_SHORT[(a.second - 1).coerceIn(0, 11)]
        val m2 = MONTHS_SHORT[(b.second - 1).coerceIn(0, 11)]
        return if (a.second == b.second) "${a.third}–${b.third} $m2"
        else "${a.third} $m1 – ${b.third} $m2"
    }

    fun formatMonthTitle(ym: String): String {
        val p = ym.split("-")
        if (p.size != 2) return ym
        val y = p[0].toIntOrNull() ?: return ym
        val m = (p[1].toIntOrNull() ?: 1).coerceIn(1, 12)
        return "${MONTHS_NOM[m - 1]} $y"
    }

    fun addMonths(ym: String, delta: Int): String {
        val p = ym.split("-")
        val y = p.getOrNull(0)?.toIntOrNull() ?: return ym
        val m = p.getOrNull(1)?.toIntOrNull() ?: return ym
        val cal = Calendar.getInstance().apply {
            set(y, m - 1, 1, 12, 0, 0)
            set(Calendar.MILLISECOND, 0)
            add(Calendar.MONTH, delta)
        }
        return String.format(Locale.US, "%04d-%02d", cal.get(Calendar.YEAR), cal.get(Calendar.MONTH) + 1)
    }

    fun daysInMonth(ym: String): Int {
        val p = ym.split("-")
        val y = p.getOrNull(0)?.toIntOrNull() ?: return 30
        val m = p.getOrNull(1)?.toIntOrNull() ?: return 30
        val cal = Calendar.getInstance().apply { set(y, m - 1, 1, 12, 0, 0) }
        return cal.getActualMaximum(Calendar.DAY_OF_MONTH)
    }

    fun firstWeekdayIndex(ym: String): Int {
        val p = ym.split("-")
        val y = p.getOrNull(0)?.toIntOrNull() ?: return 0
        val m = p.getOrNull(1)?.toIntOrNull() ?: return 0
        val cal = Calendar.getInstance().apply { set(y, m - 1, 1, 12, 0, 0) }
        return (cal.get(Calendar.DAY_OF_WEEK) - Calendar.MONDAY + 7) % 7
    }
}

object LogStore {
    private val lock = Any()
    @Volatile var onDataChanged: (() -> Unit)? = null

    fun csvFile(ctx: Context): File = File(ctx.filesDir, "points.csv")

    fun append(ctx: Context, e: LogEntry) {
        synchronized(lock) {
            val f = csvFile(ctx)
            if (!f.exists()) {
                f.writeText("t_ms,lat,lon,alt_m,acc_m,speed_ms,bearing,bat_pct,status,source\n")
            }
            val line = String.format(
                Locale.US,
                "%d,%.7f,%.7f,%.1f,%.1f,%.2f,%.1f,%d,%s,%s\n",
                e.tMs, e.lat, e.lon, e.altM, e.accM, e.speedMs, e.bearing, e.batPct, e.status.name, e.source
            )
            f.appendText(line)
        }
        onDataChanged?.invoke()
    }

    fun loadAll(ctx: Context): List<LogEntry> {
        synchronized(lock) {
            val f = csvFile(ctx)
            if (!f.exists()) return emptyList()
            val out = ArrayList<LogEntry>(512)
            f.forEachLine { line ->
                if (line.isBlank() || line.startsWith("t_ms")) return@forEachLine
                val p = line.split(",")
                if (p.size >= 9) {
                    try {
                        val t = p[0].toLong()
                        val st = PointStatus.valueOf(p[8].trim())
                        out.add(
                            LogEntry(
                                tMs = t,
                                dateKey = DateUtil.dateKeyOf(t),
                                slot48 = DateUtil.slot48Of(t),
                                lat = p[1].toDouble(),
                                lon = p[2].toDouble(),
                                altM = p[3].toDouble(),
                                accM = p[4].toFloat(),
                                speedMs = p[5].toFloat(),
                                bearing = p[6].toFloat(),
                                batPct = p[7].toInt(),
                                status = st,
                                source = p.getOrElse(9) { "AUTO" }.trim()
                            )
                        )
                    } catch (_: Exception) {
                    }
                }
            }
            out.sortBy { it.tMs }
            return out
        }
    }

    private fun slotPriority(s: PointStatus): Int = when (s) {
        PointStatus.SPOOF -> 4
        PointStatus.OK -> 3
        PointStatus.LOW_ACC -> 2
        PointStatus.NO_FIX -> 1
    }

    fun buildDaySummaries(entries: List<LogEntry>): Map<String, DaySummary> {
        val grouped = entries.groupBy { it.dateKey }
        val res = LinkedHashMap<String, DaySummary>(grouped.size)
        for ((k, list) in grouped) {
            var ok = 0
            var sp = 0
            var la = 0
            var nf = 0
            val slots = arrayOfNulls<PointStatus>(48)
            for (e in list) {
                when (e.status) {
                    PointStatus.OK -> ok++
                    PointStatus.SPOOF -> sp++
                    PointStatus.LOW_ACC -> la++
                    PointStatus.NO_FIX -> nf++
                }
                val cur = slots[e.slot48]
                if (cur == null || slotPriority(e.status) > slotPriority(cur)) {
                    slots[e.slot48] = e.status
                }
            }
            val tier = when {
                sp >= 11 -> DayTier.RED
                sp in 5..10 -> DayTier.ORANGE
                sp in 1..4 -> DayTier.YELLOW
                ok + la > 0 -> DayTier.GREEN
                nf > 0 -> DayTier.GRAY
                else -> DayTier.EMPTY
            }
            res[k] = DaySummary(k, ok, sp, la, nf, slots, tier)
        }
        return res
    }
}
""")

wf("app/src/main/java/com/rybinsk/yearlog/Sampler.kt", r"""package com.rybinsk.yearlog

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.os.*
import androidx.core.app.NotificationCompat
import androidx.work.*
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

object LocationSampler {
    @Volatile var isSamplingNow = false

    fun batteryPct(ctx: Context): Int {
        return try {
            val bm = ctx.getSystemService(Context.BATTERY_SERVICE) as BatteryManager
            bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY).coerceIn(0, 100)
        } catch (_: Exception) {
            -1
        }
    }

    fun hasFineLocation(ctx: Context): Boolean =
        ctx.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED

    fun hasBackgroundLocation(ctx: Context): Boolean =
        ctx.checkSelfPermission(Manifest.permission.ACCESS_BACKGROUND_LOCATION) == PackageManager.PERMISSION_GRANTED

    fun acquireAndLog(ctx: Context, source: String): LogEntry {
        isSamplingNow = true
        LogStore.onDataChanged?.invoke()
        try {
            val bat = batteryPct(ctx)
            val now = System.currentTimeMillis()
            if (!hasFineLocation(ctx)) {
                val e = noFixEntry(now, bat, source)
                LogStore.append(ctx, e)
                return e
            }

            val lm = ctx.getSystemService(Context.LOCATION_SERVICE) as LocationManager
            if (!lm.isProviderEnabled(LocationManager.GPS_PROVIDER)) {
                val e = noFixEntry(now, bat, source)
                LogStore.append(ctx, e)
                return e
            }

            try {
                val last = lm.getLastKnownLocation(LocationManager.GPS_PROVIDER)
                if (last != null) {
                    val ageNs = SystemClock.elapsedRealtimeNanos() - last.elapsedRealtimeNanos
                    if (ageNs in 0L..10_000_000_000L && (!last.hasAccuracy() || last.accuracy <= 60f || SpoofZone.contains(last.latitude, last.longitude))) {
                        val e = toEntry(last, bat, source)
                        LogStore.append(ctx, e)
                        return e
                    }
                }
            } catch (_: SecurityException) {
            }

            val latch = CountDownLatch(1)
            val mainHandler = Handler(Looper.getMainLooper())
            var bestLoc: Location? = null
            var acceptedLoc: Location? = null
            val lock = Any()

            val listener = object : LocationListener {
                override fun onLocationChanged(loc: Location) {
                    val ageNs = SystemClock.elapsedRealtimeNanos() - loc.elapsedRealtimeNanos
                    if (ageNs > 15_000_000_000L) return
                    synchronized(lock) {
                        val b = bestLoc
                        if (b == null || (loc.hasAccuracy() && (!b.hasAccuracy() || loc.accuracy < b.accuracy))) {
                            bestLoc = loc
                        }
                        if (SpoofZone.contains(loc.latitude, loc.longitude)) {
                            acceptedLoc = loc
                            latch.countDown()
                        } else if (loc.hasAccuracy() && loc.accuracy <= 60f) {
                            acceptedLoc = loc
                            latch.countDown()
                        }
                    }
                }

                override fun onProviderDisabled(provider: String) {}
                override fun onProviderEnabled(provider: String) {}
                @Deprecated("Deprecated in Java")
                override fun onStatusChanged(provider: String?, status: Int, extras: Bundle?) {}
            }

            mainHandler.post {
                try {
                    lm.requestLocationUpdates(LocationManager.GPS_PROVIDER, 1000L, 0f, listener, Looper.getMainLooper())
                } catch (_: SecurityException) {
                    latch.countDown()
                } catch (_: Exception) {
                    latch.countDown()
                }
            }

            try {
                latch.await(35L, TimeUnit.SECONDS)
            } catch (_: InterruptedException) {
            } finally {
                mainHandler.post {
                    try {
                        lm.removeUpdates(listener)
                    } catch (_: Exception) {
                    }
                }
            }

            val chosen = synchronized(lock) { acceptedLoc ?: bestLoc }
            val entry = if (chosen != null) toEntry(chosen, bat, source) else noFixEntry(System.currentTimeMillis(), bat, source)
            LogStore.append(ctx, entry)
            return entry
        } finally {
            isSamplingNow = false
            LogStore.onDataChanged?.invoke()
        }
    }

    private fun toEntry(loc: Location, bat: Int, source: String): LogEntry {
        val acc = if (loc.hasAccuracy()) loc.accuracy else 999f
        val status = when {
            SpoofZone.contains(loc.latitude, loc.longitude) -> PointStatus.SPOOF
            acc <= 100f -> PointStatus.OK
            else -> PointStatus.LOW_ACC
        }
        val t = System.currentTimeMillis()
        return LogEntry(
            tMs = t,
            dateKey = DateUtil.dateKeyOf(t),
            slot48 = DateUtil.slot48Of(t),
            lat = loc.latitude,
            lon = loc.longitude,
            altM = if (loc.hasAltitude()) loc.altitude else Double.NaN,
            accM = acc,
            speedMs = if (loc.hasSpeed()) loc.speed else 0f,
            bearing = if (loc.hasBearing()) loc.bearing else 0f,
            batPct = bat,
            status = status,
            source = source
        )
    }

    private fun noFixEntry(t: Long, bat: Int, source: String): LogEntry = LogEntry(
        tMs = t,
        dateKey = DateUtil.dateKeyOf(t),
        slot48 = DateUtil.slot48Of(t),
        lat = Double.NaN,
        lon = Double.NaN,
        altM = Double.NaN,
        accM = 999f,
        speedMs = 0f,
        bearing = 0f,
        batPct = bat,
        status = PointStatus.NO_FIX,
        source = source
    )
}

class SampleWorker(ctx: Context, params: WorkerParameters) : Worker(ctx, params) {
    override fun doWork(): Result {
        if (LocationSampler.hasFineLocation(applicationContext)) {
            try {
                setForegroundAsync(createForegroundInfo()).get(4, TimeUnit.SECONDS)
            } catch (_: Exception) {
            }
        }
        LocationSampler.acquireAndLog(applicationContext, "AUTO")
        if (ExportManager.needsDailyExport(applicationContext)) {
            ExportManager.exportAll(applicationContext)
        }
        return Result.success()
    }

    private fun createForegroundInfo(): ForegroundInfo {
        val nm = applicationContext.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val chId = "yearlog_gps"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            nm.createNotificationChannel(
                NotificationChannel(chId, "Фоновый замер GPS", NotificationManager.IMPORTANCE_LOW)
            )
        }
        val notif = NotificationCompat.Builder(applicationContext, chId)
            .setSmallIcon(R.drawable.ic_launcher)
            .setContentTitle("Логгер координат")
            .setContentText("Определение координат...")
            .setOngoing(true)
            .setSilent(true)
            .build()
        return ForegroundInfo(71, notif, ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION)
    }
}

object WorkScheduler {
    private const val WORK_NAME = "yearlog_periodic_30m"

    fun ensureScheduled(ctx: Context) {
        val req = PeriodicWorkRequestBuilder<SampleWorker>(30, TimeUnit.MINUTES, 15, TimeUnit.MINUTES)
            .build()
        WorkManager.getInstance(ctx).enqueueUniquePeriodicWork(
            WORK_NAME,
            ExistingPeriodicWorkPolicy.KEEP,
            req
        )
    }
}
""")

wf("app/src/main/java/com/rybinsk/yearlog/ExportManager.kt", r"""package com.rybinsk.yearlog

import android.content.ContentUris
import android.content.ContentValues
import android.content.Context
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import java.io.File
import java.text.SimpleDateFormat
import java.util.*
import kotlin.math.roundToInt

object ExportManager {
    private const val PREFS = "yearlog_prefs"
    private const val KEY_LAST_EXPORT_DAY = "last_export_day"

    private data class SpoofEpisode(val startMs: Long, val endMs: Long, val count: Int, val distM: Double)

    fun needsDailyExport(ctx: Context): Boolean {
        val today = DateUtil.dateKeyOf(System.currentTimeMillis())
        val last = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(KEY_LAST_EXPORT_DAY, "")
        return last != today && LogStore.csvFile(ctx).exists()
    }

    fun exportAll(ctx: Context): Pair<Boolean, String> {
        return try {
            val all = LogStore.loadAll(ctx)
            if (all.isEmpty()) return false to "Нет данных"

            val byMonth = all.groupBy { it.dateKey.substring(0, 7) }
            var filesCount = 0

            for ((ym, entries) in byMonth) {
                val clean = entries.filter { it.status == PointStatus.OK && !it.lat.isNaN() && !it.lon.isNaN() }
                if (clean.isNotEmpty()) {
                    writeToDownloads(ctx, "track_$ym.gpx", "application/gpx+xml", buildGpx("Track $ym", clean, breakOnGaps = false))
                    filesCount++
                }
                val spoof = entries.filter { it.status == PointStatus.SPOOF && !it.lat.isNaN() && !it.lon.isNaN() }
                if (spoof.isNotEmpty()) {
                    writeToDownloads(ctx, "spoof_$ym.gpx", "application/gpx+xml", buildGpx("Spoof $ym", spoof, breakOnGaps = true))
                    filesCount++
                }
                writeToDownloads(ctx, "stats_$ym.json", "application/json", buildStatsJson(ym, entries))
                filesCount++
            }

            val csvFile = LogStore.csvFile(ctx)
            if (csvFile.exists()) {
                writeToDownloads(ctx, "raw_log.csv", "text/csv", csvFile.readBytes())
                filesCount++
            }

            ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                .edit()
                .putString(KEY_LAST_EXPORT_DAY, DateUtil.dateKeyOf(System.currentTimeMillis()))
                .apply()

            true to "Сохранено файлов: $filesCount"
        } catch (e: Exception) {
            false to (e.message ?: "Ошибка экспорта")
        }
    }

    private fun buildGpx(name: String, pts: List<LogEntry>, breakOnGaps: Boolean): ByteArray {
        val df = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US).apply {
            timeZone = TimeZone.getTimeZone("UTC")
        }
        val sb = StringBuilder(pts.size * 140 + 512)
        sb.append("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n")
        sb.append("<gpx version=\"1.1\" creator=\"RybinskYearLog\" xmlns=\"http://www.topografix.com/GPX/1/1\">\n")

        for (p in pts) {
            sb.append(String.format(Locale.US, "<wpt lat=\"%.7f\" lon=\"%.7f\">", p.lat, p.lon))
            if (!p.altM.isNaN()) sb.append(String.format(Locale.US, "<ele>%.1f</ele>", p.altM))
            sb.append("<time>${df.format(Date(p.tMs))}</time>")
            sb.append("<name>${p.status.name}</name>")
            sb.append("</wpt>\n")
        }

        sb.append("<trk><name>$name</name><trkseg>\n")
        var prevT = -1L
        for (p in pts) {
            if (breakOnGaps && prevT > 0 && (p.tMs - prevT) > 75 * 60_000L) {
                sb.append("</trkseg><trkseg>\n")
            }
            sb.append(String.format(Locale.US, "<trkpt lat=\"%.7f\" lon=\"%.7f\">", p.lat, p.lon))
            if (!p.altM.isNaN()) sb.append(String.format(Locale.US, "<ele>%.1f</ele>", p.altM))
            sb.append("<time>${df.format(Date(p.tMs))}</time></trkpt>\n")
            prevT = p.tMs
        }
        sb.append("</trkseg></trk></gpx>\n")
        return sb.toString().toByteArray(Charsets.UTF_8)
    }

    private fun buildStatsJson(ym: String, entries: List<LogEntry>): ByteArray {
        val dfIso = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX", Locale.US)
        val ok = entries.count { it.status == PointStatus.OK }
        val sp = entries.count { it.status == PointStatus.SPOOF }
        val la = entries.count { it.status == PointStatus.LOW_ACC }
        val nf = entries.count { it.status == PointStatus.NO_FIX }

        val episodes = ArrayList<SpoofEpisode>()
        var epStart = 0L
        var epEnd = 0L
        var epCount = 0
        var epDist = 0.0
        var prevSp: LogEntry? = null

        for (e in entries) {
            if (e.status == PointStatus.SPOOF) {
                if (prevSp != null && (e.tMs - prevSp.tMs) <= 75 * 60_000L) {
                    epEnd = e.tMs
                    epCount++
                    if (!prevSp.lat.isNaN() && !e.lat.isNaN()) {
                        epDist += GeoMath.distM(prevSp.lat, prevSp.lon, e.lat, e.lon)
                    }
                } else {
                    if (epCount > 0) episodes.add(SpoofEpisode(epStart, epEnd, epCount, epDist))
                    epStart = e.tMs
                    epEnd = e.tMs
                    epCount = 1
                    epDist = 0.0
                }
                prevSp = e
            } else {
                if (epCount > 0) {
                    episodes.add(SpoofEpisode(epStart, epEnd, epCount, epDist))
                    epCount = 0
                }
                prevSp = null
            }
        }
        if (epCount > 0) episodes.add(SpoofEpisode(epStart, epEnd, epCount, epDist))

        val dayMap = LogStore.buildDaySummaries(entries)
        val sb = StringBuilder(4096)
        sb.append("{\n")
        sb.append("  \"month\": \"$ym\",\n")
        sb.append("  \"totals\": {\"ok\": $ok, \"spoof\": $sp, \"low_acc\": $la, \"no_fix\": $nf, \"est_spoof_hours\": ${String.format(Locale.US, "%.1f", sp * 0.5)}},\n")
        sb.append("  \"episodes\": [\n")
        episodes.forEachIndexed { idx, ep ->
            val durMin = ((ep.endMs - ep.startMs) / 60_000.0).roundToInt().coerceAtLeast(1)
            val spdKmh = if (ep.endMs > ep.startMs) (ep.distM / 1000.0) / ((ep.endMs - ep.startMs) / 3_600_000.0) else 0.0
            sb.append(
                String.format(
                    Locale.US,
                    "    {\"start\": \"%s\", \"end\": \"%s\", \"points\": %d, \"span_min\": %d, \"approx_kmh\": %.1f}%s\n",
                    dfIso.format(Date(ep.startMs)), dfIso.format(Date(ep.endMs)), ep.count, durMin, spdKmh,
                    if (idx < episodes.lastIndex) "," else ""
                )
            )
        }
        sb.append("  ],\n")
        sb.append("  \"daily\": [\n")
        val sortedDays = dayMap.values.sortedBy { it.dateKey }
        sortedDays.forEachIndexed { idx, d ->
            sb.append(
                "    {\"date\": \"${d.dateKey}\", \"ok\": ${d.ok}, \"spoof\": ${d.spoof}, \"low_acc\": ${d.lowAcc}, \"no_fix\": ${d.noFix}, \"tier\": \"${d.tier.name}\"}${if (idx < sortedDays.lastIndex) "," else ""}\n"
            )
        }
        sb.append("  ]\n")
        sb.append("}\n")
        return sb.toString().toByteArray(Charsets.UTF_8)
    }

    private fun writeToDownloads(ctx: Context, fileName: String, mime: String, bytes: ByteArray) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            val resolver = ctx.contentResolver
            val col = MediaStore.Downloads.EXTERNAL_CONTENT_URI
            val existingUri = resolver.query(
                col,
                arrayOf(MediaStore.MediaColumns._ID),
                "${MediaStore.MediaColumns.DISPLAY_NAME} = ? AND ${MediaStore.MediaColumns.RELATIVE_PATH} LIKE ?",
                arrayOf(fileName, "Download/GPS_Tracks%"),
                null
            )?.use { c ->
                if (c.moveToFirst()) ContentUris.withAppendedId(col, c.getLong(0)) else null
            }

            if (existingUri != null) {
                try {
                    resolver.openOutputStream(existingUri, "wt")?.use { it.write(bytes) }
                    return
                } catch (_: Exception) {
                    try {
                        resolver.delete(existingUri, null, null)
                    } catch (_: Exception) {
                    }
                }
            }

            val cv = ContentValues().apply {
                put(MediaStore.MediaColumns.DISPLAY_NAME, fileName)
                put(MediaStore.MediaColumns.MIME_TYPE, mime)
                put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/GPS_Tracks")
            }
            resolver.insert(col, cv)?.let { uri ->
                resolver.openOutputStream(uri, "wt")?.use { it.write(bytes) }
            }
        } else {
            val dir = File(ctx.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS), "GPS_Tracks").apply { mkdirs() }
            File(dir, fileName).writeBytes(bytes)
        }
    }
}
""")

wf("app/src/main/java/com/rybinsk/yearlog/MainActivity.kt", r"""package com.rybinsk.yearlog

import android.Manifest
import android.animation.Animator
import android.animation.AnimatorListenerAdapter
import android.animation.ValueAnimator
import android.content.Context
import android.content.Intent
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

    private var page = 0
    private var calMode = CalMode.DAY

    private var entries = emptyList<LogEntry>()
    private var dayMap = emptyMap<String, DaySummary>()
    private var dataDates = emptyList<String>()

    private var selDayKey = DateUtil.dateKeyOf(System.currentTimeMillis())
    private var selWeekMonKey = DateUtil.mondayKeyOf(selDayKey)
    private var selMonthYm = selDayKey.substring(0, 7)

    private var bat = 100
    private var lastBatCheck = 0L
    private val tFmt = SimpleDateFormat("HH:mm", Locale.getDefault())
    private lateinit var uiView: UIView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        uiView = UIView(this)
        setContentView(uiView)

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (page == 1) {
                    uiView.goToPage(0)
                } else {
                    finish()
                }
            }
        })

        LogStore.onDataChanged = {
            runOnUiThread {
                reloadData(keepSelection = true)
                uiView.invalidate()
            }
        }

        reloadData(keepSelection = false)
        WorkScheduler.ensureScheduled(this)
        requestBasePermissionsIfNeeded()
    }

    override fun onResume() {
        super.onResume()
        reloadData(keepSelection = true)
        WorkScheduler.ensureScheduled(this)
        uiView.requestFocus()
        uiView.invalidate()
    }

    override fun onDestroy() {
        LogStore.onDataChanged = null
        super.onDestroy()
    }

    @Deprecated("Deprecated in Java")
    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 101 && LocationSampler.hasFineLocation(this) && !LocationSampler.hasBackgroundLocation(this)) {
            try {
                requestPermissions(arrayOf(Manifest.permission.ACCESS_BACKGROUND_LOCATION), 102)
            } catch (_: Exception) {
            }
        }
        uiView.invalidate()
    }

    private fun reloadData(keepSelection: Boolean) {
        entries = LogStore.loadAll(this)
        dayMap = LogStore.buildDaySummaries(entries)
        dataDates = dayMap.keys.sorted()
        val today = DateUtil.dateKeyOf(System.currentTimeMillis())
        if (!keepSelection) {
            selDayKey = dataDates.lastOrNull() ?: today
            selWeekMonKey = DateUtil.mondayKeyOf(selDayKey)
            selMonthYm = selDayKey.substring(0, 7)
        }
    }

    private fun requestBasePermissionsIfNeeded() {
        val req = ArrayList<String>()
        if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
            req.add(Manifest.permission.ACCESS_FINE_LOCATION)
            req.add(Manifest.permission.ACCESS_COARSE_LOCATION)
        }
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            req.add(Manifest.permission.POST_NOTIFICATIONS)
        }
        if (req.isNotEmpty()) {
            requestPermissions(req.toTypedArray(), 101)
        }
    }

    private fun fixPermissionsFlow() {
        if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
            requestBasePermissionsIfNeeded()
            return
        }
        if (!LocationSampler.hasBackgroundLocation(this)) {
            try {
                requestPermissions(arrayOf(Manifest.permission.ACCESS_BACKGROUND_LOCATION), 102)
            } catch (_: Exception) {
                openAppSettings()
            }
            return
        }
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 103)
        }
    }

    private fun openAppSettings() {
        startActivity(
            Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", packageName, null))
        )
    }

    private fun permissionsOk(): Boolean {
        val notifOk = Build.VERSION.SDK_INT < 33 ||
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED
        return LocationSampler.hasFineLocation(this) && LocationSampler.hasBackgroundLocation(this) && notifOk
    }

    private fun permWarningText(): String {
        return when {
            !LocationSampler.hasFineLocation(this) -> "Нет доступа к GPS"
            !LocationSampler.hasBackgroundLocation(this) -> "Нужен фон: Всегда"
            else -> "Разрешить уведомления"
        }
    }

    private fun batPct(): Int {
        val now = System.currentTimeMillis()
        if (now - lastBatCheck > 30_000L) {
            lastBatCheck = now
            val bm = getSystemService(BATTERY_SERVICE) as BatteryManager
            val v = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
            if (v in 1..100) bat = v
        }
        return bat
    }

    private fun triggerManualSample() {
        if (LocationSampler.isSamplingNow) return
        if (!LocationSampler.hasFineLocation(this)) {
            fixPermissionsFlow()
            return
        }
        Toast.makeText(this, "Поиск GPS...", Toast.LENGTH_SHORT).show()
        Thread {
            val res = LocationSampler.acquireAndLog(applicationContext, "MANUAL")
            runOnUiThread {
                val msg = when (res.status) {
                    PointStatus.OK -> "OK (±${res.accM.roundToInt()} м)"
                    PointStatus.SPOOF -> "Подмена (лес)"
                    PointStatus.LOW_ACC -> "Неточно (±${res.accM.roundToInt()} м)"
                    PointStatus.NO_FIX -> "Нет GPS"
                }
                Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()
            }
        }.start()
    }

    private fun triggerExport() {
        Toast.makeText(this, "Экспорт...", Toast.LENGTH_SHORT).show()
        Thread {
            val (ok, msg) = ExportManager.exportAll(applicationContext)
            runOnUiThread {
                Toast.makeText(this, if (ok) "Готово: Download/GPS_Tracks" else msg, Toast.LENGTH_SHORT).show()
            }
        }.start()
    }

    private fun stepPeriod(dir: Int) {
        when (calMode) {
            CalMode.DAY -> {
                if (dataDates.isEmpty()) {
                    selDayKey = DateUtil.addDays(selDayKey, dir)
                } else if (dir < 0) {
                    val prev = dataDates.lastOrNull { it < selDayKey }
                    if (prev != null) selDayKey = prev
                } else {
                    val next = dataDates.firstOrNull { it > selDayKey }
                    if (next != null) selDayKey = next
                }
                selWeekMonKey = DateUtil.mondayKeyOf(selDayKey)
                selMonthYm = selDayKey.substring(0, 7)
            }
            CalMode.WEEK -> {
                val minMon = dataDates.firstOrNull()?.let { DateUtil.mondayKeyOf(it) } ?: selWeekMonKey
                val maxMon = DateUtil.mondayKeyOf(DateUtil.dateKeyOf(System.currentTimeMillis()))
                val cand = DateUtil.addDays(selWeekMonKey, dir * 7)
                if (cand in minMon..maxMon) selWeekMonKey = cand
            }
            CalMode.MONTH -> {
                val minYm = dataDates.firstOrNull()?.substring(0, 7) ?: selMonthYm
                val maxYm = DateUtil.dateKeyOf(System.currentTimeMillis()).substring(0, 7)
                val cand = DateUtil.addMonths(selMonthYm, dir)
                if (cand in minYm..maxYm) selMonthYm = cand
            }
        }
        uiView.invalidate()
    }

    private inner class UIView(ctx: Context) : View(ctx) {
        private val pf = Paint(Paint.ANTI_ALIAS_FLAG)
        private val ps = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            style = Paint.Style.STROKE
            strokeCap = Paint.Cap.ROUND
            strokeJoin = Paint.Join.ROUND
        }
        private val pt = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            textAlign = Paint.Align.CENTER
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
        }
        private val pu = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            textAlign = Paint.Align.CENTER
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.NORMAL)
        }

        private val sampleR = RectF()
        private val exportR = RectF()
        private val permR = RectF()
        private val tabDayR = RectF()
        private val tabWeekR = RectF()
        private val tabMonthR = RectF()
        private val prevR = RectF()
        private val nextR = RectF()
        private val weekRows = Array(7) { RectF() }
        private val monthCells = ArrayList<Pair<RectF, String>>(31)
        private val barRect = RectF()
        private val barClip = Path()

        private val slop = ViewConfiguration.get(ctx).scaledTouchSlop.toFloat().coerceAtLeast(14f)
        private var vt: VelocityTracker? = null
        private var anim: ValueAnimator? = null
        private var pendingCommit: (() -> Unit)? = null
        private var downX = 0f
        private var downY = 0f
        private var dragAxis = 0
        private var dragX = 0f
        private var rotaryAccum = 0f

        init {
            isFocusable = true
            isFocusableInTouchMode = true
        }

        fun goToPage(target: Int) {
            if (target == page || target !in 0..1) return
            cancelAnim()
            val to = if (target > page) -width.toFloat() else width.toFloat()
            animateDragX(dragX, to) {
                page = target
                dragX = 0f
                invalidate()
            }
        }

        private fun cancelAnim() {
            val c = pendingCommit
            pendingCommit = null
            anim?.cancel()
            anim = null
            c?.invoke()
        }

        private fun animateDragX(from: Float, to: Float, onEnd: () -> Unit) {
            anim?.cancel()
            pendingCommit = onEnd
            var cancelled = false
            anim = ValueAnimator.ofFloat(from, to).apply {
                duration = 190L
                interpolator = DecelerateInterpolator()
                addUpdateListener {
                    dragX = it.animatedValue as Float
                    invalidate()
                }
                addListener(object : AnimatorListenerAdapter() {
                    override fun onAnimationCancel(animation: Animator) { cancelled = true }
                    override fun onAnimationEnd(animation: Animator) {
                        if (!cancelled) {
                            val c = pendingCommit
                            pendingCommit = null
                            c?.invoke()
                        }
                    }
                })
                start()
            }
        }

        override fun onTouchEvent(e: MotionEvent): Boolean {
            if (vt == null) vt = VelocityTracker.obtain()
            vt?.addMovement(e)

            when (e.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    cancelAnim()
                    downX = e.x
                    downY = e.y
                    dragAxis = 0
                }
                MotionEvent.ACTION_MOVE -> {
                    val dx = e.x - downX
                    val dy = e.y - downY
                    if (dragAxis == 0) {
                        if (hypot(dx, dy) > slop) {
                            dragAxis = if (abs(dx) >= abs(dy)) 1 else 2
                        } else {
                            return true
                        }
                    }
                    if (dragAxis == 1) {
                        dragX = dx
                        if ((page == 0 && dx > 0) || (page == 1 && dx < 0)) dragX = dx * 0.28f
                        invalidate()
                    }
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    vt?.computeCurrentVelocity(1000)
                    val vx = vt?.xVelocity ?: 0f
                    vt?.recycle()
                    vt = null
                    if (e.actionMasked == MotionEvent.ACTION_UP && dragAxis == 0) {
                        onTap(e.x, e.y)
                    } else if (dragAxis == 1) {
                        val th = width * 0.22f
                        when {
                            page == 0 && (dragX < -th || vx < -550f) ->
                                animateDragX(dragX, -width.toFloat()) { page = 1; dragX = 0f; invalidate() }
                            page == 1 && (dragX > th || vx > 550f) ->
                                animateDragX(dragX, width.toFloat()) { page = 0; dragX = 0f; invalidate() }
                            else -> animateDragX(dragX, 0f) { dragX = 0f; invalidate() }
                        }
                    }
                    dragAxis = 0
                }
            }
            return true
        }

        override fun onGenericMotionEvent(e: MotionEvent): Boolean {
            if (e.action == MotionEvent.ACTION_SCROLL && e.isFromSource(InputDevice.SOURCE_ROTARY_ENCODER)) {
                val d = -e.getAxisValue(MotionEvent.AXIS_SCROLL)
                if (page == 1) {
                    rotaryAccum += d
                    if (abs(rotaryAccum) >= 0.45f) {
                        val dir = if (rotaryAccum > 0) 1 else -1
                        rotaryAccum = 0f
                        performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK)
                        stepPeriod(dir)
                    }
                    return true
                }
            }
            return super.onGenericMotionEvent(e)
        }

        private fun onTap(x: Float, y: Float) {
            if (page == 0) {
                when {
                    !permissionsOk() && permR.contains(x, y) -> fixPermissionsFlow()
                    sampleR.contains(x, y) -> triggerManualSample()
                    exportR.contains(x, y) -> triggerExport()
                }
            } else {
                when {
                    tabDayR.contains(x, y) -> { calMode = CalMode.DAY; invalidate() }
                    tabWeekR.contains(x, y) -> { calMode = CalMode.WEEK; invalidate() }
                    tabMonthR.contains(x, y) -> { calMode = CalMode.MONTH; invalidate() }
                    prevR.contains(x, y) -> stepPeriod(-1)
                    nextR.contains(x, y) -> stepPeriod(1)
                    calMode == CalMode.WEEK -> {
                        for (i in 0..6) {
                            if (weekRows[i].contains(x, y)) {
                                selDayKey = DateUtil.addDays(selWeekMonKey, i)
                                selMonthYm = selDayKey.substring(0, 7)
                                calMode = CalMode.DAY
                                invalidate()
                                break
                            }
                        }
                    }
                    calMode == CalMode.MONTH -> {
                        for ((r, key) in monthCells) {
                            if (r.contains(x, y)) {
                                selDayKey = key
                                selWeekMonKey = DateUtil.mondayKeyOf(key)
                                calMode = CalMode.DAY
                                invalidate()
                                break
                            }
                        }
                    }
                }
            }
        }

        override fun onDraw(c: Canvas) {
            c.drawColor(Color.BLACK)
            val s = min(width, height).toFloat()
            val cx = width / 2f
            val cy = height / 2f
            val wf = width.toFloat()

            if (abs(dragX) > 0.5f) {
                c.save(); c.translate(dragX, 0f)
                if (page == 0) drawHome(c, cx, cy, s) else drawCal(c, cx, cy, s)
                c.restore()

                if (dragX < 0 && page == 0) {
                    c.save(); c.translate(dragX + wf, 0f); drawCal(c, cx, cy, s); c.restore()
                } else if (dragX > 0 && page == 1) {
                    c.save(); c.translate(dragX - wf, 0f); drawHome(c, cx, cy, s); c.restore()
                }
                return
            }

            if (page == 0) drawHome(c, cx, cy, s) else drawCal(c, cx, cy, s)
        }

        private fun statusColor(st: PointStatus): Int = when (st) {
            PointStatus.OK -> 0xFF22C55E.toInt()
            PointStatus.SPOOF -> 0xFFEF4444.toInt()
            PointStatus.LOW_ACC -> 0xFFF59E0B.toInt()
            PointStatus.NO_FIX -> 0xFF475569.toInt()
        }

        private fun drawDots(c: Canvas, cx: Float, s: Float, act: Int) {
            val y = s * 0.935f
            val dx = s * 0.017f
            pf.color = if (act == 0) 0xFFF8FAFC.toInt() else 0xFF3F4752.toInt()
            c.drawCircle(cx - dx, y, if (act == 0) s * 0.008f else s * 0.0055f, pf)
            pf.color = if (act == 1) 0xFFF8FAFC.toInt() else 0xFF3F4752.toInt()
            c.drawCircle(cx + dx, y, if (act == 1) s * 0.008f else s * 0.0055f, pf)
        }

        private fun drawHome(c: Canvas, cx: Float, cy: Float, s: Float) {
            pu.color = 0xFF64748B.toInt()
            pu.textSize = s * 0.039f
            c.drawText("${tFmt.format(Date())} · ${batPct()}%", cx, s * 0.116f, pu)

            val last = entries.lastOrNull()
            if (last != null) {
                val label = when (last.status) {
                    PointStatus.OK -> "${tFmt.format(Date(last.tMs))}  ±${last.accM.roundToInt()} м"
                    PointStatus.SPOOF -> "${tFmt.format(Date(last.tMs))}  Подмена"
                    PointStatus.LOW_ACC -> "${tFmt.format(Date(last.tMs))}  ±${last.accM.roundToInt()} м"
                    PointStatus.NO_FIX -> "${tFmt.format(Date(last.tMs))}  Нет GPS"
                }
                pu.textSize = s * 0.039f
                val tw = pu.measureText(label)
                val dotX = cx - tw / 2f - s * 0.028f
                pf.color = statusColor(last.status)
                c.drawCircle(dotX, s * 0.180f, s * 0.009f, pf)
                pu.color = 0xFFCBD5E1.toInt()
                c.drawText(label, cx + s * 0.012f, s * 0.193f, pu)
            } else {
                pu.color = 0xFF64748B.toInt()
                pu.textSize = s * 0.039f
                c.drawText("Ожидание первого замера", cx, s * 0.193f, pu)
            }

            ps.color = 0xFF1E242E.toInt()
            ps.strokeWidth = 2f
            c.drawLine(cx - s * 0.25f, s * 0.240f, cx + s * 0.25f, s * 0.240f, ps)

            val todayKey = DateUtil.dateKeyOf(System.currentTimeMillis())
            val ts = dayMap[todayKey]
            val totalToday = (ts?.ok ?: 0) + (ts?.spoof ?: 0) + (ts?.lowAcc ?: 0) + (ts?.noFix ?: 0)

            pt.color = 0xFFF8FAFC.toInt()
            pt.textSize = s * 0.120f
            c.drawText("$totalToday", cx, s * 0.378f, pt)
            pu.color = 0xFF64748B.toInt()
            pu.textSize = s * 0.032f
            c.drawText("замеров сегодня", cx, s * 0.429f, pu)

            val c1 = cx - s * 0.225f
            val c3 = cx + s * 0.225f
            pt.textSize = s * 0.052f
            pu.textSize = s * 0.028f
            pu.color = 0xFF64748B.toInt()

            pt.color = 0xFF22C55E.toInt()
            c.drawText("${ts?.ok ?: 0}", c1, s * 0.528f, pt)
            c.drawText("Чисто", c1, s * 0.571f, pu)

            pt.color = 0xFFEF4444.toInt()
            c.drawText("${ts?.spoof ?: 0}", cx, s * 0.528f, pt)
            c.drawText("Подмена", cx, s * 0.571f, pu)

            pt.color = 0xFF94A3B8.toInt()
            c.drawText("${ts?.noFix ?: 0}", c3, s * 0.528f, pt)
            c.drawText("Нет GPS", c3, s * 0.571f, pu)

            if (!permissionsOk()) {
                permR.set(cx - s * 0.26f, s * 0.600f, cx + s * 0.26f, s * 0.658f)
                pf.color = 0xFF3D1619.toInt()
                c.drawRoundRect(permR, permR.height() / 2f, permR.height() / 2f, pf)
                pt.color = 0xFFF87171.toInt()
                pt.textSize = s * 0.031f
                c.drawText(permWarningText(), cx, permR.centerY() + s * 0.011f, pt)
            } else {
                permR.setEmpty()
                ps.color = 0xFF1E242E.toInt()
                ps.strokeWidth = 2f
                c.drawLine(cx - s * 0.29f, s * 0.618f, cx + s * 0.29f, s * 0.618f, ps)
            }

            val br = s * 0.067f
            val by = s * 0.734f
            val bx1 = cx - s * 0.146f
            val bx2 = cx + s * 0.146f
            sampleR.set(bx1 - br * 1.35f, by - br * 1.35f, bx1 + br * 1.35f, by + br * 1.95f)
            exportR.set(bx2 - br * 1.35f, by - br * 1.35f, bx2 + br * 1.35f, by + br * 1.95f)

            pf.color = if (LocationSampler.isSamplingNow) 0xFF14532D.toInt() else 0xFF16A34A.toInt()
            c.drawCircle(bx1, by, br, pf)
            ps.color = Color.WHITE
            ps.strokeWidth = s * 0.0055f
            val ir = br * 0.28f
            c.drawCircle(bx1, by, ir, ps)
            c.drawLine(bx1, by - br * 0.45f, bx1, by - ir, ps)
            c.drawLine(bx1, by + ir, bx1, by + br * 0.45f, ps)
            c.drawLine(bx1 - br * 0.45f, by, bx1 - ir, by, ps)
            c.drawLine(bx1 + ir, by, bx1 + br * 0.45f, by, ps)
            pf.color = Color.WHITE
            c.drawCircle(bx1, by, s * 0.0045f, pf)
            pu.color = 0xFF94A3B8.toInt()
            pu.textSize = s * 0.030f
            c.drawText(if (LocationSampler.isSamplingNow) "Поиск..." else "Замер", bx1, by + br + s * 0.045f, pu)

            pf.color = 0xFF1F242D.toInt()
            c.drawCircle(bx2, by, br, pf)
            ps.color = 0xFF38BDF8.toInt()
            c.drawLine(bx2, by - br * 0.38f, bx2, by + br * 0.16f, ps)
            c.drawLine(bx2 - br * 0.20f, by - br * 0.02f, bx2, by + br * 0.18f, ps)
            c.drawLine(bx2 + br * 0.20f, by - br * 0.02f, bx2, by + br * 0.18f, ps)
            c.drawLine(bx2 - br * 0.34f, by + br * 0.22f, bx2 - br * 0.34f, by + br * 0.38f, ps)
            c.drawLine(bx2 - br * 0.34f, by + br * 0.38f, bx2 + br * 0.34f, by + br * 0.38f, ps)
            c.drawLine(bx2 + br * 0.34f, by + br * 0.38f, bx2 + br * 0.34f, by + br * 0.22f, ps)
            c.drawText("Экспорт", bx2, by + br + s * 0.045f, pu)

            drawDots(c, cx, s, 0)
        }

        private fun drawChevron(c: Canvas, x: Float, y: Float, s: Float, right: Boolean) {
            ps.color = 0xFF64748B.toInt()
            ps.strokeWidth = s * 0.0055f
            val dx = if (right) -s * 0.014f else s * 0.014f
            val dy = s * 0.014f
            c.drawLine(x + dx, y - dy, x, y, ps)
            c.drawLine(x, y, x + dx, y + dy, ps)
        }

        private fun drawCal(c: Canvas, cx: Float, cy: Float, s: Float) {
            val tabY = s * 0.120f
            val x1 = cx - s * 0.182f
            val x2 = cx
            val x3 = cx + s * 0.182f
            tabDayR.set(x1 - s * 0.08f, s * 0.06f, x1 + s * 0.08f, s * 0.16f)
            tabWeekR.set(x2 - s * 0.09f, s * 0.06f, x2 + s * 0.09f, s * 0.16f)
            tabMonthR.set(x3 - s * 0.08f, s * 0.06f, x3 + s * 0.08f, s * 0.16f)

            fun drawTab(txt: String, tx: Float, active: Boolean) {
                if (active) {
                    pt.color = 0xFFF8FAFC.toInt()
                    pt.textSize = s * 0.032f
                    c.drawText(txt, tx, tabY, pt)
                    val hw = pt.measureText(txt) / 2f + s * 0.008f
                    ps.color = 0xFF38BDF8.toInt()
                    ps.strokeWidth = 3f
                    c.drawLine(tx - hw, tabY + s * 0.018f, tx + hw, tabY + s * 0.018f, ps)
                } else {
                    pu.color = 0xFF64748B.toInt()
                    pu.textSize = s * 0.032f
                    c.drawText(txt, tx, tabY, pu)
                }
            }

            drawTab("День", x1, calMode == CalMode.DAY)
            drawTab("Неделя", x2, calMode == CalMode.WEEK)
            drawTab("Месяц", x3, calMode == CalMode.MONTH)

            val navY = s * 0.217f
            val chevrOff = when (calMode) {
                CalMode.DAY -> s * 0.255f
                CalMode.WEEK -> s * 0.305f
                CalMode.MONTH -> s * 0.268f
            }
            drawChevron(c, cx - chevrOff, navY, s, right = false)
            drawChevron(c, cx + chevrOff, navY, s, right = true)
            prevR.set(cx - chevrOff - s * 0.08f, navY - s * 0.055f, cx - chevrOff + s * 0.08f, navY + s * 0.055f)
            nextR.set(cx + chevrOff - s * 0.08f, navY - s * 0.055f, cx + chevrOff + s * 0.08f, navY + s * 0.055f)

            val title = when (calMode) {
                CalMode.DAY -> DateUtil.formatDayTitle(selDayKey)
                CalMode.WEEK -> DateUtil.formatWeekRange(selWeekMonKey)
                CalMode.MONTH -> DateUtil.formatMonthTitle(selMonthYm)
            }
            pt.color = 0xFFF8FAFC.toInt()
            pt.textSize = if (calMode == CalMode.DAY) s * 0.054f else s * 0.047f
            c.drawText(title, cx, navY + s * 0.017f, pt)

            when (calMode) {
                CalMode.DAY -> drawDayBody(c, cx, s)
                CalMode.WEEK -> drawWeekBody(c, cx, s)
                CalMode.MONTH -> drawMonthBody(c, cx, s)
            }

            drawDots(c, cx, s, 1)
        }

        private fun drawTimelineSlots(c: Canvas, left: Float, top: Float, w: Float, h: Float, slots: Array<PointStatus?>?) {
            val rx = h / 2f
            barRect.set(left, top, left + w, top + h)
            pf.color = 0xFF1F242D.toInt()
            c.drawRoundRect(barRect, rx, rx, pf)
            if (slots == null) return

            barClip.reset()
            barClip.addRoundRect(barRect, rx, rx, Path.Direction.CW)
            c.save()
            c.clipPath(barClip)
            val sw = w / 48f
            for (i in 0 until 48) {
                val st = slots[i] ?: continue
                pf.color = statusColor(st)
                c.drawRect(left + i * sw, top, left + (i + 1) * sw + 0.5f, top + h, pf)
            }
            c.restore()
        }

        private fun drawDayBody(c: Canvas, cx: Float, s: Float) {
            val ds = dayMap[selDayKey]
            val bw = s * 0.794f
            val bx = cx - bw / 2f
            val by = s * 0.365f
            val bh = s * 0.026f
            drawTimelineSlots(c, bx, by, bw, bh, ds?.slots)

            val tickTop = by + bh + s * 0.008f
            val tickBot = tickTop + s * 0.013f
            val lblY = tickBot + s * 0.034f
            ps.color = 0xFF334155.toInt()
            ps.strokeWidth = 1.5f
            pu.color = 0xFF64748B.toInt()
            pu.textSize = s * 0.028f
            val labels = arrayOf("00", "06", "12", "18", "24")
            for (i in 0..4) {
                val tx = bx + bw * (i / 4f)
                c.drawLine(tx, tickTop, tx, tickBot, ps)
                val lx = when (i) { 0 -> tx + s * 0.010f; 4 -> tx - s * 0.010f; else -> tx }
                c.drawText(labels[i], lx, lblY, pu)
            }

            ps.color = 0xFF1E242E.toInt()
            ps.strokeWidth = 2f
            c.drawLine(cx - s * 0.31f, s * 0.506f, cx + s * 0.31f, s * 0.506f, ps)
            c.drawLine(cx - s * 0.31f, s * 0.670f, cx + s * 0.31f, s * 0.670f, ps)
            c.drawLine(cx, s * 0.523f, cx, s * 0.811f, ps)

            val lx = cx - s * 0.16f
            val rx = cx + s * 0.16f
            pu.color = 0xFF64748B.toInt()
            pu.textSize = s * 0.028f

            pt.color = 0xFF22C55E.toInt(); pt.textSize = s * 0.060f
            c.drawText("${ds?.ok ?: 0}", lx, s * 0.596f, pt)
            c.drawText("Чисто", lx, s * 0.640f, pu)

            val sp = ds?.spoof ?: 0
            val spHrs = sp * 0.5f
            val spLabel = if (sp == 0) "0" else {
                val hStr = if (spHrs % 1f == 0f) "${spHrs.toInt()}" else String.format(Locale.US, "%.1f", spHrs)
                "$sp · ~${hStr}ч"
            }
            pt.color = 0xFFEF4444.toInt(); pt.textSize = if (sp == 0) s * 0.060f else s * 0.050f
            c.drawText(spLabel, rx, s * 0.596f, pt)
            c.drawText("Подмена", rx, s * 0.640f, pu)

            pt.color = 0xFFF59E0B.toInt(); pt.textSize = s * 0.052f
            c.drawText("${ds?.lowAcc ?: 0}", lx, s * 0.747f, pt)
            c.drawText("Неточно", lx, s * 0.790f, pu)

            pt.color = 0xFF94A3B8.toInt(); pt.textSize = s * 0.052f
            c.drawText("${ds?.noFix ?: 0}", rx, s * 0.747f, pt)
            c.drawText("Нет GPS", rx, s * 0.790f, pu)
        }

        private fun drawWeekBody(c: Canvas, cx: Float, s: Float) {
            val lblX = cx - s * 0.341f
            val barX = cx - s * 0.208f
            val barW = s * 0.550f
            val barH = s * 0.017f
            val top0 = s * 0.305f
            val step = s * 0.068f
            val todayKey = DateUtil.dateKeyOf(System.currentTimeMillis())

            ps.color = 0xFF181D25.toInt()
            ps.strokeWidth = 1.5f
            for (g in 1..3) {
                val gx = barX + barW * (g / 4f)
                c.drawLine(gx, top0 - s * 0.012f, gx, top0 + 6 * step + barH + s * 0.012f, ps)
            }

            var weekOk = 0
            var weekSp = 0
            for (i in 0..6) {
                val dk = DateUtil.addDays(selWeekMonKey, i)
                val ds = dayMap[dk]
                weekOk += ds?.ok ?: 0
                weekSp += ds?.spoof ?: 0
                val y = top0 + i * step
                val ymd = DateUtil.parseKey(dk)
                val dNum = ymd?.third ?: 0
                val isToday = dk == todayKey

                weekRows[i].set(lblX - s * 0.02f, y - s * 0.022f, barX + barW + s * 0.02f, y + s * 0.038f)

                if (isToday) {
                    pt.textAlign = Paint.Align.LEFT
                    pt.color = 0xFFF8FAFC.toInt()
                    pt.textSize = s * 0.030f
                    c.drawText("${DateUtil.WEEKDAYS_SHORT[i]} $dNum", lblX, y + barH * 0.85f, pt)
                    pt.textAlign = Paint.Align.CENTER
                } else {
                    pu.textAlign = Paint.Align.LEFT
                    pu.color = 0xFF94A3B8.toInt()
                    pu.textSize = s * 0.030f
                    c.drawText("${DateUtil.WEEKDAYS_SHORT[i]} $dNum", lblX, y + barH * 0.85f, pu)
                    pu.textAlign = Paint.Align.CENTER
                }

                drawTimelineSlots(c, barX, y, barW, barH, ds?.slots)
            }

            pu.color = 0xFF475569.toInt()
            pu.textSize = s * 0.026f
            val hLblY = top0 + 6 * step + barH + s * 0.048f
            val lbls = arrayOf("00", "06", "12", "18", "24")
            for (i in 0..4) {
                val lx = barX + barW * (i / 4f)
                c.drawText(lbls[i], lx, hLblY, pu)
            }

            val okH = (weekOk * 0.5f).roundToInt()
            val spH = (weekSp * 0.5f).roundToInt()
            pu.color = 0xFF94A3B8.toInt()
            pu.textSize = s * 0.032f
            c.drawText("Чисто ~${okH}ч  ·  Подмена ~${spH}ч", cx, s * 0.854f, pu)
        }

        private fun drawMonthBody(c: Canvas, cx: Float, s: Float) {
            monthCells.clear()
            val daysCount = DateUtil.daysInMonth(selMonthYm)
            val firstCol = DateUtil.firstWeekdayIndex(selMonthYm)
            val rowsCount = ((firstCol + daysCount + 6) / 7).coerceIn(5, 6)

            val colStep = s * 0.077f
            val x0 = cx - colStep * 3f
            val hdrY = s * 0.305f

            pu.color = 0xFF64748B.toInt()
            pu.textSize = s * 0.026f
            for (col in 0..6) {
                c.drawText(DateUtil.WEEKDAYS_SHORT[col], x0 + col * colStep, hdrY, pu)
            }

            val rowStep = if (rowsCount == 6) s * 0.068f else s * 0.077f
            val cellR = if (rowsCount == 6) s * 0.027f else s * 0.029f
            val y0 = if (rowsCount == 6) s * 0.360f else s * 0.369f
            val todayKey = DateUtil.dateKeyOf(System.currentTimeMillis())

            val mp = selMonthYm.split("-")
            val yr = mp[0].toInt()
            val mo = mp[1].toInt()

            var spoofPtsTotal = 0
            var greenDays = 0

            for (d in 1..daysCount) {
                val idx = firstCol + (d - 1)
                val row = idx / 7
                val col = idx % 7
                val dx = x0 + col * colStep
                val dy = y0 + row * rowStep

                val dk = DateUtil.keyFromYmd(yr, mo, d)
                val ds = dayMap[dk]
                val tier = ds?.tier ?: DayTier.EMPTY
                spoofPtsTotal += ds?.spoof ?: 0
                if (tier == DayTier.GREEN) greenDays++

                val touchR = RectF(dx - colStep * 0.48f, dy - rowStep * 0.48f, dx + colStep * 0.48f, dy + rowStep * 0.48f)
                monthCells.add(touchR to dk)

                val fillCol: Int
                val txtCol: Int
                when (tier) {
                    DayTier.GREEN -> { fillCol = 0xFF133322.toInt(); txtCol = 0xFF4ADE80.toInt() }
                    DayTier.YELLOW -> { fillCol = 0xFF3A2B0E.toInt(); txtCol = 0xFFFACC15.toInt() }
                    DayTier.ORANGE -> { fillCol = 0xFF431E0C.toInt(); txtCol = 0xFFFB923C.toInt() }
                    DayTier.RED -> { fillCol = 0xFF3D1619.toInt(); txtCol = 0xFFF87171.toInt() }
                    DayTier.GRAY -> { fillCol = 0xFF1F242D.toInt(); txtCol = 0xFF94A3B8.toInt() }
                    DayTier.EMPTY -> { fillCol = 0; txtCol = 0xFF3F4752.toInt() }
                }

                if (fillCol != 0) {
                    pf.color = fillCol
                    c.drawCircle(dx, dy, cellR, pf)
                }
                if (dk == todayKey) {
                    ps.color = 0xFFF8FAFC.toInt()
                    ps.strokeWidth = 2.2f
                    c.drawCircle(dx, dy, cellR, ps)
                }

                if (tier == DayTier.EMPTY && dk != todayKey) {
                    pu.color = txtCol
                    pu.textSize = s * 0.028f
                    c.drawText("$d", dx, dy + s * 0.010f, pu)
                } else {
                    pt.color = if (dk == todayKey) 0xFFF8FAFC.toInt() else txtCol
                    pt.textSize = s * 0.028f
                    c.drawText("$d", dx, dy + s * 0.010f, pt)
                }
            }

            val spHrs = spoofPtsTotal * 0.5f
            val spStr = if (spHrs < 10f && spHrs % 1f != 0f) String.format(Locale.US, "%.1f", spHrs) else "${spHrs.roundToInt()}"
            pu.color = 0xFF94A3B8.toInt()
            pu.textSize = s * 0.031f
            val sumY = if (rowsCount == 6) s * 0.835f else s * 0.810f
            c.drawText("Подмена ~${spStr} ч  ·  Чистых $greenDays дн.", cx, sumY, pu)
        }
    }
}
