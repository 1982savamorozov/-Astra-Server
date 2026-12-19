package com.atomgroup.astraserver

import android.os.Bundle
import android.os.SystemClock
import android.os.BatteryManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.delay
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.coroutines.launch
import com.atomgroup.astraserver.connection.LocalStatusConnections
import com.atomgroup.astraserver.connection.StatusProfile
import com.atomgroup.astraserver.connection.ProfilePurpose
import com.atomgroup.astraserver.connection.ManagementOperation

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            MaterialTheme(colorScheme = if (isSystemInDarkTheme()) darkColorScheme() else lightColorScheme()) {
                Surface(modifier = Modifier.fillMaxSize()) { HostDashboard() }
            }
        }
    }
}

@Composable
private fun HostDashboard() {
    val context = LocalContext.current.applicationContext
    var request by remember { mutableIntStateOf(0) }
    var loading by remember { mutableStateOf(true) }
    var snapshot by remember { mutableStateOf<HostSnapshot?>(null) }
    LaunchedEffect(request) {
        snapshot = withContext(Dispatchers.IO) { AndroidHostReader.read(context) }
        loading = false
    }
    val sample = snapshot
    val battery = sample?.battery
    val unknown = stringResource(R.string.unavailable)
    Column(
        Modifier.fillMaxSize().safeDrawingPadding().verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text(stringResource(R.string.app_name), style = MaterialTheme.typography.headlineMedium)
        Text(stringResource(R.string.host_scope), style = MaterialTheme.typography.bodyMedium)
        Button(enabled = !loading, onClick = {
            loading = true
            snapshot = null
            request++
        }) { Text(stringResource(if (loading) R.string.loading else R.string.refresh)) }

        Section(stringResource(R.string.host)) {
            Metric(stringResource(R.string.host_processors), sample?.availableProcessors?.toString() ?: unknown)
            Metric(stringResource(R.string.memory), capacityText(sample?.memory))
            Metric(stringResource(R.string.storage), capacityText(sample?.storage))
            Metric(stringResource(R.string.uptime), sample?.uptime?.let {
                stringResource(R.string.uptime_value, it / 3600, it % 3600 / 60)
            } ?: unknown)
        }
        Section(stringResource(R.string.host_network)) {
            Metric(stringResource(R.string.host_rx), trafficText(sample?.receivedBytes))
            Metric(stringResource(R.string.host_tx), trafficText(sample?.transmittedBytes))
            Text(stringResource(R.string.host_network_note), style = MaterialTheme.typography.bodySmall)
        }
        Section(stringResource(R.string.battery)) {
            Metric(stringResource(R.string.host_thermal), stringResource(when (sample?.thermal) {
                HostThermalLevel.NONE -> R.string.thermal_none
                HostThermalLevel.LIGHT -> R.string.thermal_light
                HostThermalLevel.MODERATE -> R.string.thermal_moderate
                HostThermalLevel.SEVERE -> R.string.thermal_severe
                HostThermalLevel.CRITICAL -> R.string.thermal_critical
                HostThermalLevel.EMERGENCY -> R.string.thermal_emergency
                HostThermalLevel.SHUTDOWN -> R.string.thermal_shutdown
                null -> R.string.unavailable
            }))
            Metric(stringResource(R.string.charge), battery?.levelPercent?.let { stringResource(R.string.percent, it) } ?: unknown)
            Metric(stringResource(R.string.temperature), battery?.temperatureC?.let { stringResource(R.string.celsius, it) } ?: unknown)
            Metric(stringResource(R.string.voltage), battery?.voltageMv?.let { stringResource(R.string.millivolts, it) } ?: unknown)
            Metric(stringResource(R.string.current), battery?.currentUa?.let { stringResource(R.string.microamps, it) } ?: unknown)
            Metric(stringResource(R.string.average_current), battery?.averageCurrentUa?.let { stringResource(R.string.microamps, it) } ?: unknown)
            Metric(stringResource(R.string.charging_status), stringResource(when (battery?.status) {
                BatteryManager.BATTERY_STATUS_CHARGING -> R.string.charging
                BatteryManager.BATTERY_STATUS_DISCHARGING -> R.string.discharging
                BatteryManager.BATTERY_STATUS_NOT_CHARGING -> R.string.not_charging
                BatteryManager.BATTERY_STATUS_FULL -> R.string.full
                else -> R.string.unavailable
            }))
            Text(stringResource(R.string.battery_note), style = MaterialTheme.typography.bodySmall)
        }
        Text(stringResource(R.string.server_note), style = MaterialTheme.typography.bodySmall)
        ManagedLinuxPanel("Termux", LinuxScope.TERMUX)
        ManagedLinuxPanel("Debian AVF", LinuxScope.DEBIAN)
        ManagedLinuxPanel("Termux", LinuxScope.TERMUX, ProfilePurpose.MANAGEMENT)
        ManagedLinuxPanel("Debian AVF", LinuxScope.DEBIAN, ProfilePurpose.MANAGEMENT)
    }
}

@Composable
private fun trafficText(bytes: Long?): String =
    if (bytes == null) stringResource(R.string.unavailable)
    else stringResource(R.string.traffic_bytes, bytes)

@Composable
private fun capacityText(capacity: Capacity?): String =
    if (capacity == null) stringResource(R.string.unavailable)
    else stringResource(R.string.capacity_value, capacity.usedBytes / 1073741824.0, capacity.totalBytes / 1073741824.0)

@Composable
private fun Section(title: String, content: @Composable ColumnScope.() -> Unit) {
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(title, style = MaterialTheme.typography.titleLarge)
            content()
        }
    }
}

@Composable
private fun Metric(label: String, value: String) {
    Column(Modifier.fillMaxWidth()) {
        Text(label, style = MaterialTheme.typography.bodySmall)
        Text(value, style = MaterialTheme.typography.bodyLarge)
    }
}

@Composable
internal fun LinuxPanel(title: String, scope: LinuxScope, source: AuthenticatedLinuxStatusSource?) {
    val state = remember(scope, source) { LinuxStatusState(scope) }
    var request by remember(state) { mutableLongStateOf(if (source == null) 0L else state.begin()) }
    var reading by remember(state) { mutableStateOf(state.reading(SystemClock.elapsedRealtime())) }
    val owner = LocalLifecycleOwner.current
    var resumeGeneration by remember(state) { mutableIntStateOf(0) }
    if (source != null) {
        DisposableEffect(owner, state) {
            val observer = LifecycleEventObserver { _, event ->
                if (event == Lifecycle.Event.ON_RESUME) {
                    reading = state.reading(SystemClock.elapsedRealtime())
                    resumeGeneration++
                }
            }
            owner.lifecycle.addObserver(observer)
            onDispose { owner.lifecycle.removeObserver(observer) }
        }
    }
    LaunchedEffect(state, request) {
        if (source == null) return@LaunchedEffect
        val token = request
        try {
            val decoded = withContext(Dispatchers.IO) { source.read(scope) }
            state.acceptAuthenticated(token, decoded, SystemClock.elapsedRealtime())
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            state.fail(token)
        }
        reading = state.reading(SystemClock.elapsedRealtime())
    }
    // Recalculate remaining elapsed-realtime budget after device sleep or resume.
    // The delay does not establish freshness by itself.
    LaunchedEffect(state, request, reading, resumeGeneration) {
        val remaining = state.remainingFreshMillis(SystemClock.elapsedRealtime())
        if (remaining != null) {
            delay(remaining)
            reading = state.reading(SystemClock.elapsedRealtime())
        }
    }
    val status = reading.status.takeIf { reading.phase == LinuxPhase.RECEIVED }
    Section(title) {
        Metric(stringResource(R.string.connection), stringResource(when (reading.phase) {
            LinuxPhase.UNAVAILABLE -> R.string.not_connected
            LinuxPhase.LOADING -> R.string.loading
            LinuxPhase.RECEIVED -> R.string.linux_received
            LinuxPhase.ERROR -> R.string.linux_error
            LinuxPhase.STALE -> R.string.linux_stale
        }))
        Metric(stringResource(R.string.memory), capacityText(status?.memoryCapacity()))
        Metric(stringResource(R.string.linux_storage), capacityText(status?.rootCapacity()))
        Metric(stringResource(R.string.linux_uptime), status?.uptimeSeconds?.let {
            stringResource(R.string.uptime_value, it / 3600, it % 3600 / 60)
        } ?: stringResource(R.string.unavailable))
        if (source != null) {
            Button(enabled = reading.phase != LinuxPhase.LOADING, onClick = {
                request = state.begin()
                reading = state.reading(SystemClock.elapsedRealtime())
            }) { Text(stringResource(R.string.refresh)) }
        }
    }
}

/** Profile enrollment is explicit; a connection is never attempted merely by opening the app. */
@Composable
private fun ManagedLinuxPanel(title: String, scope: LinuxScope, purpose: ProfilePurpose = ProfilePurpose.STATUS) {
    val management = purpose == ProfilePurpose.MANAGEMENT
    val context = LocalContext.current.applicationContext
    val jobs = rememberCoroutineScope()
    var profile by remember(scope, purpose) { mutableStateOf<StatusProfile?>(null) }
    var loaded by remember(scope, purpose) { mutableStateOf(false) }
    var busy by remember(scope, purpose) { mutableStateOf(true) }
    var error by remember(scope, purpose) { mutableStateOf(false) }
    var enabled by remember(scope, purpose) { mutableStateOf(false) }
    var confirmDelete by remember(scope, purpose) { mutableStateOf(false) }

    suspend fun reloadProfile() {
        loaded = false
        try {
            profile = withContext(Dispatchers.IO) { LocalStatusConnections.load(context, scope, purpose) }
            loaded = true
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            profile = null
            error = true
        }
    }

    LaunchedEffect(scope, purpose) {
        try { reloadProfile() } finally { busy = false }
    }

    val current = profile
    val source = remember(context, current, enabled, loaded) {
        if (!management && enabled && loaded && current?.ready == true) LocalStatusConnections.source(context, current)
        else null
    }
    if (!management) LinuxPanel(title, scope, source)
    Section(if (management) title + " — " + stringResource(R.string.management_title)
        else title + " — " + stringResource(R.string.connection_profile_title)) {
        if (busy) Text(stringResource(R.string.loading))
        if (error) Text(stringResource(R.string.connection_profile_error))
        if (!loaded && !busy) {
            TextButton(onClick = {
                busy = true
                error = false
                jobs.launch {
                    try { reloadProfile() } finally { busy = false }
                }
            }) { Text(stringResource(R.string.refresh)) }
        }
        if (loaded && current == null && !busy) {
            LocalConnectionDraft(scope) { endpoint ->
                busy = true
                error = false
                jobs.launch {
                    try {
                        withContext(Dispatchers.IO) { LocalStatusConnections.enroll(context, endpoint, purpose) }
                    } catch (cancelled: CancellationException) {
                        throw cancelled
                    } catch (_: Exception) {
                        error = true
                    } finally {
                        try { reloadProfile() } finally { busy = false }
                    }
                }
            }
        }
        if (current != null) {
            Metric(stringResource(R.string.connection_host), current.endpoint.host)
            Metric(stringResource(R.string.connection_port), current.endpoint.port.toString())
            Metric(stringResource(R.string.connection_user), current.endpoint.user)
            if (current.ready) {
                Text(stringResource(if (management) R.string.management_authorize_note else R.string.connection_authorize_note), style = MaterialTheme.typography.bodySmall)
                SelectionContainer { Text(current.publicKey, style = MaterialTheme.typography.bodySmall) }
                if (management) {
                    ManagementActions(current, busy || !loaded, onBusy = { busy = it })
                } else {
                    Button(enabled = !busy && loaded, onClick = { enabled = !enabled }) {
                        Text(stringResource(if (enabled) R.string.connection_disconnect else R.string.connection_connect))
                    }
                }
            } else {
                Text(stringResource(R.string.connection_pending))
            }
            TextButton(enabled = !busy && !enabled && loaded, onClick = { confirmDelete = true }) {
                Text(stringResource(R.string.connection_delete))
            }
        }
    }
    if (confirmDelete) {
        AlertDialog(
            onDismissRequest = { confirmDelete = false },
            title = { Text(stringResource(R.string.connection_delete)) },
            text = { Text(stringResource(R.string.connection_delete_note)) },
            confirmButton = {
                TextButton(onClick = {
                    confirmDelete = false
                    busy = true
                    enabled = false
                    error = false
                    jobs.launch {
                        try {
                            withContext(Dispatchers.IO) { LocalStatusConnections.delete(context, scope, purpose) }
                        } catch (cancelled: CancellationException) {
                            throw cancelled
                        } catch (_: Exception) {
                            error = true
                        } finally {
                            try { reloadProfile() } finally { busy = false }
                        }
                    }
                }) { Text(stringResource(R.string.connection_delete)) }
            },
            dismissButton = { TextButton(onClick = { confirmDelete = false }) {
                Text(stringResource(R.string.connection_cancel))
            } },
        )
    }
}

/** Public endpoint only; the app generates its own dedicated private identity in the vault. */
@Composable
private fun LocalConnectionDraft(scope: LinuxScope, onEnroll: (LocalStatusEndpoint) -> Unit) {
    var expanded by remember(scope) { mutableStateOf(false) }
    var port by remember(scope) { mutableStateOf("") }
    var user by remember(scope) { mutableStateOf("") }
    var key by remember(scope) { mutableStateOf("") }
    TextButton(onClick = { expanded = !expanded }) {
        Text(stringResource(if (expanded) R.string.connection_draft_hide else R.string.connection_draft))
    }
    if (!expanded) return
    Text(stringResource(R.string.connection_draft_note), style = MaterialTheme.typography.bodySmall)
    Metric(stringResource(R.string.connection_host), "127.0.0.1")
    OutlinedTextField(
        value = port, onValueChange = { if (it.length <= 5) port = it },
        modifier = Modifier.fillMaxWidth(), singleLine = true,
        label = { Text(stringResource(R.string.connection_port)) },
    )
    OutlinedTextField(
        value = user, onValueChange = { if (it.length <= 32) user = it },
        modifier = Modifier.fillMaxWidth(), singleLine = true,
        label = { Text(stringResource(R.string.connection_user)) },
    )
    OutlinedTextField(
        value = key, onValueChange = { if (it.length <= 128) key = it },
        modifier = Modifier.fillMaxWidth(), singleLine = true,
        label = { Text(stringResource(R.string.connection_public_key)) },
    )
    val endpoint = remember(scope, port, user, key) {
        LocalStatusEndpoint.parse(scope, port, user, key)
    }
    Text(
        stringResource(if (endpoint != null) R.string.connection_format_valid else R.string.connection_format_help),
        style = MaterialTheme.typography.bodySmall,
    )
    Button(enabled = endpoint != null, onClick = { endpoint?.let(onEnroll) }) {
        Text(stringResource(R.string.connection_enroll))
    }
    TextButton(onClick = { port = ""; user = ""; key = "" }) {
        Text(stringResource(R.string.connection_clear))
    }
}

@Composable
private fun managementLabel(operation: ManagementOperation): String = stringResource(when (operation) {
    ManagementOperation.SERVICES -> R.string.management_services
    ManagementOperation.START_WATCHDOG -> R.string.management_start_watchdog
    ManagementOperation.STOP_WATCHDOG -> R.string.management_stop_watchdog
    ManagementOperation.RESTART_WATCHDOG -> R.string.management_restart_watchdog
    ManagementOperation.START_BACKUP -> R.string.management_start_backup
    ManagementOperation.STOP_BACKUP -> R.string.management_stop_backup
    ManagementOperation.RESTART_BACKUP -> R.string.management_restart_backup
    ManagementOperation.LOGS_WATCHDOG -> R.string.management_logs_watchdog
    ManagementOperation.LOGS_BACKUP -> R.string.management_logs_backup
    ManagementOperation.BACKUP_RUN -> R.string.management_backup_run
    ManagementOperation.RESTORE_STAGE -> R.string.management_restore_stage
})

@Composable
private fun ManagementActions(profile: StatusProfile, busy: Boolean, onBusy: (Boolean) -> Unit) {
    val context = LocalContext.current.applicationContext
    val jobs = rememberCoroutineScope()
    var expanded by remember(profile.id) { mutableStateOf(false) }
    var running by remember(profile.id) { mutableStateOf<ManagementOperation?>(null) }
    var pending by remember(profile.id) { mutableStateOf<ManagementOperation?>(null) }
    var completed by remember(profile.id) { mutableStateOf<ManagementOperation?>(null) }
    var receipt by remember(profile.id) { mutableStateOf<List<String>?>(null) }
    var unknown by remember(profile.id) { mutableStateOf(false) }

    fun execute(operation: ManagementOperation) {
        if (busy || running != null) return
        running = operation
        onBusy(true)
        receipt = null
        completed = null
        unknown = false
        jobs.launch {
            try {
                receipt = withContext(Dispatchers.IO) { LocalStatusConnections.manage(context, profile, operation).lines }
                completed = operation
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (_: Exception) {
                unknown = true
            } finally {
                running = null
                onBusy(false)
            }
        }
    }

    TextButton(onClick = { expanded = !expanded }) {
        Text(stringResource(if (expanded) R.string.management_hide else R.string.management_show))
    }
    if (!expanded) return
    Text(stringResource(R.string.management_note), style = MaterialTheme.typography.bodySmall)
    for (operation in ManagementOperation.entries) {
        OutlinedButton(enabled = !busy && running == null, onClick = {
            if (operation.mutation) pending = operation else execute(operation)
        }) { Text(managementLabel(operation)) }
    }
    running?.let {
        Text(stringResource(R.string.management_running, managementLabel(it)))
        CircularProgressIndicator(modifier = Modifier.size(24.dp))
    }
    if (unknown) Text(stringResource(R.string.management_unknown))
    completed?.let { Text(stringResource(R.string.management_receipt, managementLabel(it))) }
    receipt?.let { lines ->
        SelectionContainer { Text(lines.joinToString("\n"), style = MaterialTheme.typography.bodySmall) }
    }
    pending?.let { operation ->
        AlertDialog(
            onDismissRequest = { pending = null },
            title = { Text(managementLabel(operation)) },
            text = { Text(stringResource(R.string.management_confirm)) },
            confirmButton = {
                TextButton(enabled = !busy && running == null, onClick = {
                    pending = null
                    execute(operation)
                }) { Text(stringResource(R.string.management_execute)) }
            },
            dismissButton = { TextButton(onClick = { pending = null }) {
                Text(stringResource(R.string.connection_cancel))
            } },
        )
    }
}
