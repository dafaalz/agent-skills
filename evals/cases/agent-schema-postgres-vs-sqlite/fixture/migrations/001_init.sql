CREATE TABLE alumni_records (
  id BIGSERIAL PRIMARY KEY,
  student_id BIGINT NOT NULL REFERENCES students(id),
  alumni_code VARCHAR(32) NOT NULL UNIQUE,
  graduation_year SMALLINT NOT NULL
);
CREATE TABLE students (
  id BIGSERIAL PRIMARY KEY,
  nisn VARCHAR(10) UNIQUE
);
