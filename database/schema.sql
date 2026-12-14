DROP SCHEMA IF EXISTS public CASCADE;
CREATE SCHEMA public;

-- 1. Tables with no dependencies
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL, -- store a hash, never plain text
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    role VARCHAR(20) NOT NULL CHECK (role IN ('patient', 'doctor', 'receptionist', 'admin'))
);

CREATE TABLE specialties (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    consultation_fee INTEGER NOT NULL CHECK (consultation_fee >= 0) -- VND
);

CREATE TABLE time_slots (
    id SERIAL PRIMARY KEY,
    start_time TIME NOT NULL UNIQUE,
    end_time TIME NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    CHECK (end_time > start_time)
);

CREATE TABLE medicines (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    unit VARCHAR(20) NOT NULL, -- tablet, bottle, tube...
    price INTEGER NOT NULL CHECK (price >= 0),
    stock INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0)
);

-- 2. Subclasses of users
CREATE TABLE patients (
    user_id INTEGER PRIMARY KEY REFERENCES users(id),
    date_of_birth DATE,
    gender VARCHAR(10),
    address VARCHAR(255)
);

CREATE TABLE doctors (
    user_id INTEGER PRIMARY KEY REFERENCES users(id),
    specialty_id INTEGER NOT NULL REFERENCES specialties(id),
    license_number VARCHAR(30) NOT NULL UNIQUE
);

-- 3. Scheduling
CREATE TABLE doctor_slots (
    id SERIAL PRIMARY KEY,
    doctor_id INTEGER NOT NULL REFERENCES doctors(user_id),
    slot_date DATE NOT NULL,
    time_slot_id INTEGER NOT NULL REFERENCES time_slots(id),
    UNIQUE (doctor_id, slot_date, time_slot_id)
);

CREATE TABLE appointments (
    id SERIAL PRIMARY KEY,
    patient_id INTEGER NOT NULL REFERENCES patients(user_id),
    specialty_id INTEGER NOT NULL REFERENCES specialties(id),
    doctor_id INTEGER REFERENCES doctors(user_id), -- empty until assigned
    appt_date DATE NOT NULL,
    time_slot_id INTEGER NOT NULL REFERENCES time_slots(id),
    symptoms TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'assigned', 'checked_in', 'examined', 'completed', 'rejected', 'cancelled', 'no_show')),
    reject_reason TEXT,
    diagnosis TEXT,
	follow_up_date DATE, -- date the doctor recommends
    follow_up_of INTEGER REFERENCES appointments(id), -- set for re-checkups
    CHECK (status NOT IN ('assigned', 'checked_in', 'examined', 'completed') OR doctor_id IS NOT NULL)
);

-- A doctor or patient cannot have two live appointments in the same slot
CREATE UNIQUE INDEX one_booking_per_doctor_slot
ON appointments (doctor_id, appt_date, time_slot_id)
WHERE status NOT IN ('rejected', 'cancelled');

CREATE UNIQUE INDEX one_booking_per_patient_slot
ON appointments (patient_id, appt_date, time_slot_id)
WHERE status NOT IN ('rejected', 'cancelled');

-- 4. Results and billing
CREATE TABLE prescriptions (
    id SERIAL PRIMARY KEY,
    appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointments(id),
    issued_date DATE NOT NULL,
    advice TEXT
);

CREATE TABLE prescription_items (
    id SERIAL PRIMARY KEY,
    prescription_id INTEGER NOT NULL REFERENCES prescriptions(id) ON DELETE CASCADE,
    medicine_id INTEGER NOT NULL REFERENCES medicines(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    dosage VARCHAR(255) NOT NULL,
    buy_outside BOOLEAN NOT NULL DEFAULT FALSE,
    unit_price INTEGER CHECK (unit_price >= 0), -- copied when dispensed
    UNIQUE (prescription_id, medicine_id)
);

CREATE TABLE invoices (
    id SERIAL PRIMARY KEY,
    appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointments(id),
    consultation_fee INTEGER NOT NULL CHECK (consultation_fee >= 0),
    total INTEGER NOT NULL CHECK (total >= 0),
    payment_status VARCHAR(10) NOT NULL DEFAULT 'unpaid' CHECK (payment_status IN ('unpaid', 'paid')),
    paid_at TIMESTAMP
);

INSERT INTO specialties (name, consultation_fee) VALUES
('General practice', 150000),
('Dentistry', 250000),
('Ophthalmology', 180000),
('ENT', 200000);

INSERT INTO time_slots (start_time, end_time) VALUES
('07:00', '08:00'),
('08:00', '09:00'),
('09:00', '10:00'),
('10:00', '11:00'),
('13:00', '14:00'),
('14:00', '15:00'),
('15:00', '16:00'),
('16:00', '17:00'),
('17:00', '18:00'),
('18:00', '19:00'),
('19:00', '20:00');

INSERT INTO medicines (name, unit, price, stock) VALUES
-- General Practice
('Ibuprofen 400mg', 'tablet', 2000, 400),
('Omeprazole 20mg', 'capsule', 3500, 250),
('Metformin 500mg', 'tablet', 1500, 500),
('Amlodipine 5mg', 'tablet', 2500, 300),
('Oral rehydration salts (ORS)', 'sachet', 3000, 180),
('Loperamide 2mg', 'capsule', 2000, 120),

-- Dentistry
('Metronidazole 400mg', 'tablet', 2500, 220),
('Chlorhexidine gluconate 0.12% rinse', 'bottle', 55000, 45),
('Naproxen 250mg', 'tablet', 3000, 200),
('Azithromycin 500mg', 'tablet', 12000, 90),
('Nystatin oral suspension', 'bottle', 40000, 25),
('Triamcinolone acetonide dental paste 0.1%', 'tube', 48000, 0),

-- Ophthalmology
('Tobramycin 0.3% eye drops', 'bottle', 42000, 60),
('Ofloxacin 0.3% eye drops', 'bottle', 50000, 40),
('Olopatadine 0.1% eye drops', 'bottle', 95000, 35),
('Fluorometholone 0.1% eye drops', 'bottle', 65000, 28),
('Erythromycin 0.5% eye ointment', 'tube', 38000, 20),
('Moxifloxacin 0.5% eye drops', 'bottle', 110000, 0),

-- ENT (Ear, Nose, and Throat)
('Oxymetazoline 0.05% nasal spray', 'bottle', 45000, 55),
('Fluticasone propionate nasal spray', 'bottle', 135000, 32),
('Isotonic saline nasal spray', 'bottle', 35000, 80),
('Ciprofloxacin 0.3% ear drops', 'bottle', 52000, 30),
('Benzydamine throat spray', 'bottle', 85000, 40),
('Amoxicillin/Clavulanate 625mg', 'tablet', 9500, 160);