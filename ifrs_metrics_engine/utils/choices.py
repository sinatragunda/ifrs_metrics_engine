# Created by Sinatra Gunda
# Created at 19/11/2026 08:31
# Kindly contact me at @sinatragunda or treyviis@gmail.com
from enum import Enum

from django.db import models


class ACCESS_SCOPES(models.TextChoices):
    ADMIN = "ADMIN", "Admin"
    VIEWER = "VIEWER", "Viewer"
    EDITOR = "EDITOR", "Editor"
    READ_WRITE = "READ_WRITE", "Read Write"


class IFRS_STANDARD(models.TextChoices):
    IFRS_9 = "IFRS_9", "IFRS 9"
    IFRS_15 = "IFRS_15", "IFRS 15"
    IFRS_16 = "IFRS_16", "IFRS 16"
    IFRS_17 = "IFRS_17", "IFRS 17"


class INVITATION_STATUS(models.TextChoices):
    PENDING = "PENDING", "Pending"
    ACCEPTED = "ACCEPTED", "Accepted"
    EXPIRED = "EXPIRED", "Expired"
    REVOKED = "REVOKED", "Revoked"


class REPORTING_PERIOD_STATUS(models.TextChoices):
    OPEN = "OPEN", "Open"
    LOCKED = "LOCKED", "Locked"
    CLOSED = "CLOSED", "Closed"


class DATASET_VERSION_KIND(models.TextChoices):
    UPLOAD = "UPLOAD", "Upload"
    DERIVED = "DERIVED", "Derived"

class S3_BUCKET_TYPE(models.TextChoices):
    CLOUD_FARE = "cloud_fare", "Cloud Fare"
    CONTABO = "contabo", "Contabo"

class ANALYSIS_RUN_STATUS(models.TextChoices):
    QUEUED = "QUEUED", "Queued"
    RUNNING = "RUNNING", "Running"
    COMPLETE = "COMPLETE", "Complete"
    FAILED = "FAILED", "Failed"
    POSTED = "POSTED", "Posted"
    SUPERSEDED = "SUPERSEDED", "Superseded"
    REVERSED = "REVERSED", "Reversed"

class PROJECT_DATASET_ROLE(models.TextChoices):
    INPUT = "INPUT", "Input"

class POSTING_BATCH_STATUS(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    POSTED = "POSTED", "Posted"
    REVERSED = "REVERSED", "Reversed"


class IFRS_9_FORMATTING_TEMPLATES(models.TextChoices):
    LOAN_TAPE = "loan_tape", "Loan Tape"
    DEFAULT_HISTORY =  "default_history", "Default History"

class IFRS_16_FORMATTING_TEMPLATES(models.TextChoices):
    LEASES = "lease", "Leases"
