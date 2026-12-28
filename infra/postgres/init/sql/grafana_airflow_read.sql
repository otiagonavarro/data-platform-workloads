-- Leitura (somente) das execuções do Airflow para os dashboards do dag-dispatcher e do Airflow.
-- As tabelas do Airflow são criadas pelo `airflow db migrate`; em instalação nova este GRANT é
-- reaplicado por `make platform-ops-migrate` depois que o Airflow sobe.
GRANT CONNECT ON DATABASE airflow TO grafana_reader;
GRANT USAGE ON SCHEMA public TO grafana_reader;
DO $$
BEGIN
  IF to_regclass('public.dag_run') IS NOT NULL THEN
    GRANT SELECT ON public.dag_run, public.task_instance, public.dag TO grafana_reader;
  END IF;
END $$;
