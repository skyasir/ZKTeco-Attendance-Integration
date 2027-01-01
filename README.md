<p align="center">
  <img src="assets/icon.svg" alt="ZKTeco Checkin Sync" height="96">
</p>

# ZKTeco Checkin Sync

A Frappe HR app for biometric attendance. It does two jobs:

1. **ZKTeco sync:** pulls punches from ZKTeco / ZKBio Time devices into
   **Employee Checkin**.
2. **Attendance Reconciliation:** when check-ins arrive late for a day that auto
   attendance already marked **Absent**, it cancels that Absent so the day is
   re-marked from the check-ins.

The two parts work together. When a device goes offline, auto attendance keeps running
and marks everyone Absent. When the device comes back, the sync backfills the missing
punches, and reconciliation turns those Absents back into the right attendance. Nobody
has to fix the records by hand.

This app merges two earlier apps, [ZKTECHO-Attendance](https://github.com/Sandhuarsh/ZKTECHO-Attendance)
(`zkteco_checkins_sync`) and
[hrms_attendance_reconciliation](https://github.com/skyasir/hrms_attendance_reconciliation).
If your site has either of them installed, see [Upgrading from the separate apps](#upgrading-from-the-separate-apps).

## Screenshots

Recorded on a demo site with made-up data.

**ZKTeco Config:** device credentials, server and sync frequency
![ZKTeco Config](docs/screenshots/zkteco-config.png)

**Employee Checkins:** created from the device
![Employee Checkins created from the device](docs/screenshots/zkteco-checkins.png)

**Absent:** auto attendance marked Ravi Absent because his device had not synced
![Auto attendance marked Ravi Absent](docs/screenshots/reconcile-1-absent.png)

**Cancelled:** the late check-in arrives and the Absent is cancelled, with a comment saying why
![The Absent is cancelled with a comment](docs/screenshots/reconcile-2-cancelled.png)

**Re-marked:** the next auto attendance run marks him Present from the check-ins
![Re-marked Present from the check-ins](docs/screenshots/reconcile-3-re-marked.png)

## Install

Works with Frappe / Frappe HR v15 and v16. Frappe HR (`hrms`) is required.

```bash
bench get-app https://github.com/skyasir/ZKTeco-Attendance-Integration
bench --site <site> install-app zkteco_checkins_sync
```

---

# Part 1: ZKTeco sync

## Features

- **Scheduled sync:** every 10 seconds to 1 hour, set in ZKTeco Config.
- **Overlapping windows:** each run re-reads the last 2 minutes, so a punch on the
  boundary between two runs is never missed.
- **No duplicates:** the device's transaction id is stored in the check-in's Device ID
  and checked before insert. Re-pulls and overlaps are safe.
- **Retry when the device is down:** retries a failed fetch (3 times, 60 seconds apart
  by default). If the device stays down, the sync cursor is not moved, so the next run
  fetches the same window again and nothing is lost.
- **Pagination:** fetches every page of the window, not only the first 100 punches.
- **Backfill jobs:** at 00:00 it re-pulls all of yesterday, and at 14:00 it re-pulls today
  so far. Only missing punches are added.
- **Pull a date range by hand:** with optional filters for one employee or one shift type.
- **IN / OUT detection:** uses the device's punch state. When the device sends no
  direction (state 255), punches alternate IN, OUT, IN... through the day.
- **Logging:** every request is written to **Integration Log**. Errors go to **Error Log**.

## Prerequisites

- ZKBio Time software installed and running, with API access enabled
- The device connected to the network
- ZKBio Time superuser credentials
- Employee records whose **Attendance Device ID** matches the device's `emp_code`

## Setup

### 1. Check that the device can be reached

```bash
curl -X GET "http://[DEVICE_IP]:[PORT]/iclock/api/transactions/"
```

In ZKBio Time, **System Settings > Communication** shows the server IP and port
(usually 80).

### 2. ZKTeco Config

Open **ZKTeco Config** and fill in:

- **ZKTeco Superuser Credentials:** username and password
- **ZKTeco API Credentials:** server IP and port
- **Sync Frequency:** 10 seconds to 1 hour

Then:

1. Click **Register API token**. The token is generated and saved.
2. Click **Test Connection** and check the preview of today's transactions.
3. Tick **Enable Sync**.

Recommended frequency: 30 to 60 seconds for under 50 employees, 2 to 5 minutes for 50
to 200, and 5 to 15 minutes for more.

### 3. Retry settings

Under **Retry Mechanism (Device Unavailability)**:

- **Enable Retry on Failure** (on by default)
- **Max Retry Attempts** (default 3)
- **Retry Interval (seconds)** (default 60)

## Employee mapping

Each punch's `emp_code` is matched to an Employee in this order:

1. **Attendance Device ID**: the standard field on Employee, under *Attendance and
   Leave Details*
2. **Employee ID** (the Employee's name)
3. **User ID**

The first match wins. A punch with no match is skipped and written to the Error Log as
*ZKTeco Employee Mapping*.

Fill in Attendance Device ID for every employee who uses the device, with exactly the
value the device reports as `emp_code`.

## Pulling a date range

Use this to backfill after an outage. Click **Pull Transactions in Range** in ZKTeco
Config (under Test Connection). A dialog asks for:

- **From Date** and **To Date** (default: yesterday and today)
- **Employee** (optional): pull only this employee's punches
- **Shift Type** (optional): pull only employees on this shift, matched by their latest
  submitted Shift Assignment

Click **Pull**. The result shows how many punches were created, skipped as already
present, and failed. Punches already synced are skipped, so it is safe to run again.

## Other actions

- **Actions > Manual Sync:** runs the normal sync now.
- **Actions > Sync Status:** last sync time and status, failed attempts, check-ins in the
  last 24 hours, and whether the server and token are set.

## How a punch becomes a check-in

| ZKTeco field | Employee Checkin field |
|---|---|
| `emp_code` | `employee` (see Employee mapping) |
| `punch_time` | `time` |
| `punch_state` / `punch_state_display` | `log_type` (IN / OUT) |
| `terminal_alias` or `terminal_sn`, plus `(ZKTeco-<id>)` | `device_id` |
| latest submitted Shift Assignment | `shift` |

## Scheduler

The sync job is chosen from the sync frequency: every minute (at 60 seconds or less,
throttled to the frequency you set), every 5, 10, 15 or 30 minutes, or hourly. The daily
(00:00) and midday (14:00) backfill jobs run in every case. When the sync is disabled,
an hourly fallback job is registered, and it stops at once because sync is off.

The schedule is read from the hooks, which are cached. After changing the frequency or
enabling sync, run `bench --site <site> clear-cache` and `bench restart`.

## Troubleshooting

| Symptom | Check |
|---|---|
| Test Connection fails | Server IP and port, network and firewall, that ZKBio Time is running |
| Token registration fails | Username and password, superuser rights, that the API can be reached |
| Punches arrive but no check-ins are created | Attendance Device ID on the Employee; Error Log entries titled *ZKTeco Employee Mapping* |
| Gaps after an outage | Integration Log for *ZKTeco Device Unavailable*; pull the date range by hand |

Logs are titled *ZKTeco Sync*, *ZKTeco Fetch Error*, *ZKTeco Device Unavailable*,
*ZKTeco Daily Resync* and *ZKTeco Midday Resync*.

For faster lookups on large sites:

```sql
ALTER TABLE `tabEmployee Checkin` ADD INDEX `idx_employee_time` (`employee`, `time`);
ALTER TABLE `tabEmployee Checkin` ADD INDEX `idx_device_time` (`device_id`, `time`);
```

After restoring a backup, register the API token again.

---

# Part 2: Attendance Reconciliation

## The problem

A biometric device stops syncing for a day or two. Auto attendance keeps running, finds
no check-ins and marks everyone Absent. When the device syncs again, the missing
check-ins arrive, but hrms cannot create attendance over the existing Absent. It ticks
**Skip Auto Attendance** on those check-ins and never processes them again, so HR has to
correct every record by hand.

This happens whenever **Last Sync of Checkin** moves past a day before the device's data
for it has arrived. That is usually because **Automatically update Last Sync of
Checkin** is on in the Shift Type.

## What it does

Tick **HR Settings > Shift and Attendance > Reconcile Attendance with Late Check-ins**.
Then, when a check-in is saved with a shift for the first time (a new check-in from the
ZKTeco sync or any other source, or **Fetch Shift** on one that was saved off-shift, e.g.
after a backdated Shift Assignment):

1. if its shift has already been processed by auto attendance (the shift ended before
   the Shift Type's *Last Sync of Checkin*), and
2. that date has an **auto-marked** Absent for the employee,

the Absent is cancelled, with a comment naming the check-in. Cancelling unlinks any
check-ins the Absent had. The next auto attendance run (hourly, or **Mark Attendance**
on the Shift Type) re-marks the day from all of that date's check-ins, using the
standard hrms rules: Present, Half Day, Absent, late entry, early exit and overtime. No
attendance logic is copied.

Only auto-marked Absents are touched: no leave type, no attendance request, and either
linked check-ins or the hrms "missing Employee Checkins" comment. An Absent entered by
hand, a leave or an attendance request is never cancelled.

Frappe HR's "Unlinked logs" popup, which it shows whenever an Attendance with check-ins
is cancelled, is suppressed for these cancellations only; a manual run would otherwise
stack one popup per day. Cancelling an Attendance by hand still shows it.

If a cancellation fails, it is rolled back and written to the Error Log. The check-in is
still saved, so the biometric sync is never blocked. Cancellation ignores the syncing
user's permissions, so an API user that cannot cancel Attendance still triggers it.

The setting is off by default; with it off, hrms behaves exactly as before.

## When it runs

- **Cancelling the Absent:** immediately, the moment the late check-in is saved.
- **Re-marking the day:** on the next auto attendance run. hrms runs it **hourly** (the
  `hourly_long` scheduler job), so the day is corrected within about an hour. Click
  **Mark Attendance** on the Shift Type to do it at once. The bench scheduler must be
  running for the hourly job.

## Manual run

Two buttons, both asking for a date range (default: the last 30 days):

- **HR Settings > Shift and Attendance > Reconcile Late Check-ins**, under the checkbox:
  every Shift Type with auto attendance enabled, or one Shift Type if you pick it.
  Shifts whose auto attendance is not fully set up (no Process Attendance After or Last
  Sync of Checkin) are skipped and listed.
- **Shift Type > Reconcile Late Check-ins** (shown when Enable Auto Attendance is on):
  that shift only.

Both dialogs also take an optional **Employee**. It narrows the run to that employee, the
same way the dates do: only their Absents are cancelled and only their skipped check-ins
re-opened. Mark Attendance still runs for the whole shift, which only fills in
attendance that is missing.

For each shift, in one step it:

1. cancels auto-marked Absents on days in the range that have check-ins not linked to
   any attendance,
2. re-opens check-ins that hrms skipped because of that Absent, and
3. runs Mark Attendance for the shift, the same job the hourly scheduler runs, even when
   nothing was cancelled, so the day is re-marked at once. The date range only limits
   which Absents are cancelled; Mark Attendance itself covers the shift's usual window
   (Process Attendance After to Last Sync of Checkin), as the scheduler does.

This repairs days from **before** the setting was turned on, or from any time a
cancellation failed. It works whether or not the setting is ticked. Check-ins someone
skipped by hand stay skipped; only check-ins hrms itself skipped (it leaves a "Reason
for skipping auto attendance" comment) are re-opened. It needs permission to cancel
Attendance and to edit the Shift Types it covers.

A typical recovery after an outage: **ZKTeco Config > Pull Transactions in Range** for
the outage dates, then **HR Settings > Reconcile Late Check-ins** for the same dates.
Both are dialogs that take a date range and an optional Employee.

## Not covered

- There is no check for payroll already processed. A day can change from Absent to
  Present after the salary slip for that period was submitted.

---

## Upgrading from the separate apps

The app name stays `zkteco_checkins_sync`, so the ZKTeco Config settings, token and sync
history are kept.

**Site has both `zkteco_checkins_sync` and `hrms_attendance_reconciliation`:**

```bash
# point apps/zkteco_checkins_sync at this repo, then:
bench --site <site> migrate
bench --site <site> uninstall-app hrms_attendance_reconciliation
bench remove-app hrms_attendance_reconciliation
bench restart
```

The migrate moves the Attendance Reconciliation module over to `zkteco_checkins_sync`,
so uninstalling the old app afterwards keeps the HR Settings fields and the ticked
setting. Do the migrate first; uninstalling first deletes the fields. Between the two
steps both apps are active, so the Reconcile Late Check-ins button shows twice. That is
harmless.

**Site has only `hrms_attendance_reconciliation`:** uninstall it, install this app, then
tick **Reconcile Attendance with Late Check-ins** in HR Settings again.

**Site has only `zkteco_checkins_sync`:** update the app and run `bench --site <site> migrate`.

## Tests

The ZKTeco tests run with `bench --site <site> run-tests --app zkteco_checkins_sync`.

The reconciliation tests, including one where a ZKTeco punch re-marks an Absent day,
run against a live site that has a Company set up. Everything is rolled back.

```bash
cd <bench>/sites
../env/bin/python ../apps/zkteco_checkins_sync/tests/test_reconcile.py <site>
```

## License

MIT. Original ZKTeco sync by osama.ahmed@deliverydevs.com.

<!-- portfolio:start -->
---

<p align="center">
  <a href="https://yasirshaikh.in/?app=ZKTeco-Attendance-Integration">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://yasirshaikh.in/files/yasir-logo-on-dark.svg">
      <img src="https://yasirshaikh.in/files/yasir-logo.svg" alt="Yasir Shaikh" height="64">
    </picture>
  </a>
</p>

<p align="center">
  Built by <a href="https://yasirshaikh.in/">Yasir Shaikh</a>, ERPNext consultant and Frappe developer.<br>
  <a href="https://yasirshaikh.in/?app=ZKTeco-Attendance-Integration">See this app on my portfolio</a>
</p>
<!-- portfolio:end -->
