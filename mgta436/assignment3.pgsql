CREATE TABLE employees (
    employee_id serial PRIMARY KEY,
    full_name VARCHAR NOT NULL,
    manager_id INT
);

INSERT INTO employees (employee_id, full_name, manager_id)
  VALUES
    (1, 'Michael North', NULL),
    (2, 'Megan Berry', 1),
    (3, 'Sarah Berry', 1),
    (4, 'Zoe Black', 1),
    (5, 'Tim James', 1),
    (6, 'Bella Tucker', 2),
    (7, 'Ryan Metcalfe', 2),
    (8, 'Max Mills', 2),
    (9, 'Benjamin Glover', 2),
    (10, 'Carolyn Henderson', 3),
    (11, 'Nicola Kelly', 3),
    (12, 'Alexandra Climo', 3),
    (13, 'Dominic King', 3),
    (14, 'Leonard Gray', 4),
    (15, 'Eric Rampling', 4),
    (16, 'Piers Paige', 7),
    (17, 'Ryan Henderson', 7),
    (18, 'Frank Tucker', 8),
    (19, 'Nathan Ferguson', 8),
    (20, 'Kevin Rampling', 10);

SELECT * FROM employees;


SELECT *
FROM employees AS A
JOIN employees AS B
ON A.manager_id = B.employee_id

--20a) employees who work under megan berry
SELECT *
FROM employees
WHERE manager_id = 2


WITH
    manager AS (
        SELECT* FROM employees
            WHERE employee_id =2),
    subordinates_1 AS (
         SELECT A.* FROM employees A
            JOIN manager B ON A.manager_id =B.employee_id),
    subordinates_2 AS (
        SELECT A.* FROM employees A
            JOIN manager B ON A.manager_id =B.employee_id)
    SELECT * FROM manager
      UNION
    SELECT * FROM subordinates_1
      UNION
    SELECT * FROM subordinates_2
    ORDER BY employee_id;




---NON-Recursive CTE
WITH
-- L0: Megan herself
L0 AS (
  SELECT employee_id, full_name, manager_id, 0 AS depth
  FROM employees
  WHERE full_name = 'Megan Berry'
),
-- L1: Direct reports of Megan
L1 AS (
  SELECT e.employee_id, e.full_name, e.manager_id, 1 AS depth
  FROM employees e
  JOIN L0 ON e.manager_id = L0.employee_id
),
-- L2: Reports of Megan's reports
L2 AS (
  SELECT e.employee_id, e.full_name, e.manager_id, 2 AS depth
  FROM employees e
  JOIN L1 ON e.manager_id = L1.employee_id
)
-- Stack the three levels together
SELECT * FROM L0
UNION ALL
SELECT * FROM L1
UNION ALL
SELECT * FROM L2
ORDER BY depth, full_name;


--SELFJOIN

-- Level 0: Megan
SELECT e0.employee_id, e0.full_name, e0.manager_id, 0 AS depth
FROM employees e0
WHERE e0.full_name = 'Megan Berry'

UNION ALL

-- Level 1: employees whose manager is Megan (e1.manager_id = e0.employee_id)
SELECT e1.employee_id, e1.full_name, e1.manager_id, 1 AS depth
FROM employees e0
JOIN employees e1
  ON e1.manager_id = e0.employee_id
WHERE e0.full_name = 'Megan Berry'

UNION ALL

-- Level 2: employees managed by someone who is managed by Megan
-- (e2.manager_id = e1.employee_id AND e1.manager_id = e0.employee_id)
SELECT e2.employee_id, e2.full_name, e2.manager_id, 2 AS depth
FROM employees e0
JOIN employees e1
  ON e1.manager_id = e0.employee_id
JOIN employees e2
  ON e2.manager_id = e1.employee_id
WHERE e0.full_name = 'Megan Berry'
ORDER BY depth, full_name;
