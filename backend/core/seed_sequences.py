"""Keep PostgreSQL-generated IDs ahead of the explicit IDs used in the demo seed."""

# The table list is also used by migration 0007 and must remain stable.
ALIGN_DEMO_SEQUENCES = """
DO $$
DECLARE
    table_name text;
    sequence_name regclass;
    highest_id bigint;
    sequence_value bigint;
    sequence_called boolean;
BEGIN
    FOREACH table_name IN ARRAY ARRAY['exercises', 'pilgrims', 'programs', 'users']
    LOOP
        EXECUTE format('LOCK TABLE %I IN SHARE ROW EXCLUSIVE MODE', table_name);
        sequence_name := pg_get_serial_sequence(table_name, 'id')::regclass;
        IF sequence_name IS NULL THEN
            CONTINUE;
        END IF;
        EXECUTE format('SELECT max(id) FROM %I', table_name) INTO highest_id;
        EXECUTE format('SELECT last_value, is_called FROM %s', sequence_name)
            INTO sequence_value, sequence_called;
        IF sequence_called THEN
            sequence_value := sequence_value + 1;
        END IF;
        IF highest_id >= sequence_value THEN
            EXECUTE format('ALTER SEQUENCE %s RESTART WITH %s', sequence_name, highest_id + 1);
        END IF;
    END LOOP;
END;
$$
"""
