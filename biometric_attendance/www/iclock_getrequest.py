import frappe
from biometric_attendance.biometric_attendance.adms_handler import handle_getrequest

no_cache = 1


def get_context(context):
    handle_getrequest()
