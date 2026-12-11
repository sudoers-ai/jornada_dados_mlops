-- Roda sozinho na primeira subida do container.
-- O banco principal (liga_sudoers_dw) e criado pelo proprio Docker.
-- Aqui nascem os outros dois:
--   liga_sudoers  o transacional, que serve de ORIGEM para a carga do DW
--   mlflow        onde o MLflow guarda experimentos, runs e versoes de modelo
CREATE DATABASE liga_sudoers OWNER sudoers;
CREATE DATABASE mlflow OWNER sudoers;
