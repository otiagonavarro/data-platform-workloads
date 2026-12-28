-- Roles e banco operacional da plataforma (executado no banco postgres, como superuser).
SELECT format('CREATE ROLE dag_dispatcher LOGIN PASSWORD %L', :'disp_pw')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'dag_dispatcher') \gexec
SELECT format('CREATE ROLE grafana_reader LOGIN PASSWORD %L', :'graf_pw')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'grafana_reader') \gexec
SELECT 'CREATE DATABASE platform_ops OWNER dag_dispatcher'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'platform_ops') \gexec
