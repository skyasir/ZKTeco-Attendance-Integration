from . import __version__ as app_version  # noqa: F401

app_name = "zkteco_checkins_sync"
app_title = "ZKTeco Checkin Sync"
app_publisher = "Yasir Shaikh"
app_description = (
	"Pulls punches from ZKTeco / ZKBio Time devices into Employee Checkin, and re-marks "
	"auto attendance when those check-ins arrive late for a day already marked Absent."
)
app_email = "erp.yasirshaikh@gmail.com"
app_license = "mit"

# Apps
# ------------------

required_apps = ["hrms"]

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "zkteco_checkins_sync",
# 		"logo": "/assets/zkteco_checkins_sync/logo.png",
# 		"title": "ZKTeco Checkin Sync",
# 		"route": "/zkteco_checkins_sync",
# 		"has_permission": "zkteco_checkins_sync.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/zkteco_checkins_sync/css/zkteco_checkins_sync.css"
# app_include_js = "/assets/zkteco_checkins_sync/js/zkteco_checkins_sync.js"

# include js, css files in header of web template
# web_include_css = "/assets/zkteco_checkins_sync/css/zkteco_checkins_sync.css"
# web_include_js = "/assets/zkteco_checkins_sync/js/zkteco_checkins_sync.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "zkteco_checkins_sync/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# Reconcile Late Check-ins button and dialog (Attendance Reconciliation module)
doctype_js = {
	"Shift Type": "public/js/reconcile.js",
	"HR Settings": "public/js/reconcile.js",
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "zkteco_checkins_sync/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "zkteco_checkins_sync.utils.jinja_methods",
# 	"filters": "zkteco_checkins_sync.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "zkteco_checkins_sync.install.before_install"
after_install = "zkteco_checkins_sync.install.after_install"
after_migrate = "zkteco_checkins_sync.install.after_migrate"

# Uninstallation
# ------------

# before_uninstall = "zkteco_checkins_sync.uninstall.before_uninstall"
# after_uninstall = "zkteco_checkins_sync.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "zkteco_checkins_sync.utils.before_app_install"
# after_app_install = "zkteco_checkins_sync.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "zkteco_checkins_sync.utils.before_app_uninstall"
# after_app_uninstall = "zkteco_checkins_sync.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "zkteco_checkins_sync.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# Attendance Reconciliation: when a late check-in is saved with a shift, cancel the
# auto-marked Absent for that day so the next auto attendance run re-marks it.
doc_events = {
	"Employee Checkin": {
		"on_update": "zkteco_checkins_sync.attendance_reconciliation.reconcile.reconcile_late_checkin",
	},
}

# HR Settings checkbox and button for Attendance Reconciliation
fixtures = [
	{
		"doctype": "Custom Field",
		"filters": [
			[
				"name",
				"in",
				[
					"HR Settings-reconcile_attendance_with_late_checkins",
					"HR Settings-reconcile_late_checkins_now",
				],
			]
		],
	},
]

# Scheduled Tasks
# ---------------
# Hooks are loaded without a site, so the schedule cannot depend on ZKTeco Config.
# scheduled_sync runs every minute and syncs only when the Sync Frequency set in
# ZKTeco Config has passed since its last run. The daily (00:00) and midday (14:00)
# jobs re-pull yesterday and today so far, adding only the punches that are missing.

_config = "zkteco_checkins_sync.zkteco_checkin_sync.doctype.zkteco_config.zkteco_config"

scheduler_events = {
	"cron": {
		"* * * * *": [f"{_config}.scheduled_sync"],
		"0 0 * * *": [f"{_config}.daily_full_resync"],
		"0 14 * * *": [f"{_config}.midday_resync"],
	},
}

# Testing
# -------

# before_tests = "zkteco_checkins_sync.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "zkteco_checkins_sync.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "zkteco_checkins_sync.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["zkteco_checkins_sync.utils.before_request"]
# after_request = ["zkteco_checkins_sync.utils.after_request"]

# Job Events
# ----------
# before_job = ["zkteco_checkins_sync.utils.before_job"]
# after_job = ["zkteco_checkins_sync.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"zkteco_checkins_sync.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }
