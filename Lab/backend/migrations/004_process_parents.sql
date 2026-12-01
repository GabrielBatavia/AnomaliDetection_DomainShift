ALTER TABLE processes ADD COLUMN parent_pid INTEGER NULL;
ALTER TABLE processes ADD COLUMN parent_create_time REAL NULL;
