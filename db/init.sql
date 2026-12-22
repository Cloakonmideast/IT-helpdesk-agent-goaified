CREATE TABLE employees (
  id          text PRIMARY KEY,
  name        text NOT NULL,
  email       text NOT NULL,
  phone       text NOT NULL,
  department  text NOT NULL,
  role        text NOT NULL DEFAULT 'employee' CHECK (role IN ('employee','hr_admin')),
  manager_id  text REFERENCES employees(id)
);
CREATE TABLE leave_balances (
  employee_id text REFERENCES employees(id),
  leave_type  text NOT NULL,
  entitled    numeric NOT NULL,
  used        numeric NOT NULL,
  PRIMARY KEY (employee_id, leave_type)
);
CREATE TABLE assets (
  asset_tag   text PRIMARY KEY,
  employee_id text REFERENCES employees(id),
  kind        text NOT NULL,
  model       text NOT NULL,
  issued_on   date NOT NULL
);
CREATE TABLE tickets (
  id          serial PRIMARY KEY,
  employee_id text REFERENCES employees(id),
  category    text NOT NULL CHECK (category IN ('HR','IT')),
  summary     text NOT NULL,
  status      text NOT NULL DEFAULT 'open',
  created_at  timestamptz NOT NULL DEFAULT now()
);

-- All people below are fictional.
INSERT INTO employees VALUES
 ('E101','Asha Rao','asha.rao@acme.example','+91 90000 00101','Human Resources','hr_admin',NULL),
 ('E102','Vikram Shah','vikram.shah@acme.example','+91 90000 00102','Engineering','employee','E101'),
 ('E103','Meera Iyer','meera.iyer@acme.example','+91 90000 00103','Finance','employee','E101');
INSERT INTO leave_balances VALUES
 ('E101','casual',12,2),('E101','sick',10,1),('E101','earned',18,6),
 ('E102','casual',12,5),('E102','sick',10,2),('E102','earned',18,4),
 ('E103','casual',12,9),('E103','sick',10,0),('E103','earned',18,11);
INSERT INTO assets VALUES
 ('LT-0042','E102','laptop','ThinkPad T14','2025-07-01'),
 ('MN-0017','E102','monitor','Dell P2423','2025-07-01'),
 ('LT-0051','E103','laptop','MacBook Air M3','2026-01-12');

CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE policy_chunks (
  id        serial PRIMARY KEY,
  source    text NOT NULL,
  section   text NOT NULL,
  content   text NOT NULL,
  embedding vector(768) NOT NULL
);

CREATE ROLE helpdesk_app LOGIN PASSWORD 'app';  -- local demo only
GRANT SELECT ON employees, leave_balances, assets, tickets, policy_chunks TO helpdesk_app;
GRANT INSERT ON tickets TO helpdesk_app;
GRANT USAGE ON SEQUENCE tickets_id_seq TO helpdesk_app;
