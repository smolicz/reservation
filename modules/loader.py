"""Builds the configured identity, notification and payment classes."""
from django.conf import settings
from django.utils.module_loading import import_string


def get_notifier():
    return import_string(settings.NOTIFIER_BACKEND)()


def get_identity():
    return import_string(settings.IDENTITY_BACKEND)()


def get_sms():
    return import_string(settings.SMS_BACKEND)()


def get_payments():
    return import_string(settings.PAYMENT_BACKEND)()
