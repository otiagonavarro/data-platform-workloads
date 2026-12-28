"""Assets (data-aware scheduling) que conectam as DAGs do lakehouse."""

from airflow.sdk import Asset

LANDING_CRM_EVENTS = Asset("iceberg://lakehouse/landing/crm_events")
LANDING_CRM_CDC = Asset("iceberg://lakehouse/landing/crm_cdc")
SOURCE_ALIGNED_CRM = Asset("iceberg://lakehouse/source_aligned/crm")
CONSUMER_ALIGNED_CRM = Asset("iceberg://lakehouse/consumer_aligned/crm")
