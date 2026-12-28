CREATE TABLE IF NOT EXISTS customers (
    customer_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    do_not_call BOOLEAN DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS technicians (
    technician_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    specialty VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS visits (
    visit_id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customers(customer_id),
    appliance VARCHAR(100) NOT NULL,
    scheduled_date DATE NOT NULL,
    original_slot VARCHAR(20) NOT NULL,
    status VARCHAR(30) DEFAULT 'pending'
);

CREATE TABLE IF NOT EXISTS waiting_list (
    waitlist_id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customers(customer_id),
    appliance VARCHAR(100) NOT NULL,
    preferred_slot VARCHAR(20) NOT NULL,
    priority_order INT NOT NULL,
    status VARCHAR(20) DEFAULT 'waiting'
);

CREATE TABLE IF NOT EXISTS call_responses (
    response_id SERIAL PRIMARY KEY,
    visit_id INT NOT NULL REFERENCES visits(visit_id),
    key_pressed VARCHAR(20) NOT NULL,
    call_status VARCHAR(30) NOT NULL,
    responded_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS final_schedule (
    schedule_id SERIAL PRIMARY KEY,
    visit_id INT NOT NULL REFERENCES visits(visit_id),
    technician_id INT NOT NULL REFERENCES technicians(technician_id),
    scheduled_date DATE NOT NULL,
    time_slot VARCHAR(20) NOT NULL,
    source VARCHAR(20) DEFAULT 'original',
    -- Prevent double-booking the same technician in the same date and slot.
    UNIQUE (technician_id, scheduled_date, time_slot)
);
