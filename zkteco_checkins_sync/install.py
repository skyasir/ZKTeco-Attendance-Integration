import frappe

APP = "zkteco_checkins_sync"

# Attendance Reconciliation used to be its own app. Sites that had it keep the module
# under the old app name, and uninstalling that app would then delete the module's
# HR Settings fields. Claiming the module here first keeps them.
MODULES = ("ZKTeco Checkin Sync", "Attendance Reconciliation")


def after_install():
	claim_modules()


def after_migrate():
	claim_modules()


def claim_modules():
	for module in MODULES:
		app_name = frappe.db.get_value("Module Def", module, "app_name")
		if app_name is None:
			frappe.get_doc({"doctype": "Module Def", "module_name": module, "app_name": APP}).insert(
				ignore_permissions=True
			)
		elif app_name != APP:
			frappe.db.set_value("Module Def", module, "app_name", APP)
