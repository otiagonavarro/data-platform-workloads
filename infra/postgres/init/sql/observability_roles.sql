-- Role do postgres-exporter (Prometheus): só as views de monitoramento (pg_monitor), sem acesso a dados.
SELECT format('CREATE ROLE postgres_exporter LOGIN PASSWORD %L', :'exp_pw')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'postgres_exporter') \gexec
GRANT pg_monitor TO postgres_exporter;
