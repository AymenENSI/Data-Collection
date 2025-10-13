-- postgres/init.sql
-- La base data_collection est déjà créée par POSTGRES_DB dans docker-compose
-- On crée juste la table
CREATE TABLE IF NOT EXISTS public.sensor_data (
    id SERIAL PRIMARY KEY,
    device_id INT,
    temperature FLOAT,
    humidity FLOAT,
    light FLOAT,
    gas FLOAT,
    date DATE DEFAULT CURRENT_DATE,
    hour TIME DEFAULT CURRENT_TIME
);