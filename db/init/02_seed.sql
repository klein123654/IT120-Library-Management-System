-- Sample data so the system has something to show on first start.

INSERT INTO books (title, author, isbn, category, copies_total, copies_available) VALUES
  ('Noli Me Tángere',                      'José Rizal',              '9789710800166', 'Filipino Literature', 3, 2),
  ('El Filibusterismo',                    'José Rizal',              '9789710800173', 'Filipino Literature', 2, 2),
  ('Clean Code',                           'Robert C. Martin',        '9780132350884', 'Programming',         2, 1),
  ('Design Patterns',                      'Gamma, Helm, Johnson, Vlissides', '9780201633610', 'Programming', 1, 1),
  ('Docker Deep Dive',                     'Nigel Poulton',           '9781916585256', 'DevOps',              2, 1),
  ('Fluent Python',                        'Luciano Ramalho',         '9781492056355', 'Programming',         1, 1),
  ('Introduction to Algorithms',           'Cormen, Leiserson, Rivest, Stein', '9780262046305', 'Computer Science', 2, 2),
  ('Database System Concepts',             'Silberschatz, Korth, Sudarshan',   '9780078022159', 'Computer Science', 1, 1);

INSERT INTO members (full_name, email, phone) VALUES
  ('Maria Santos',     'maria.santos@example.com',   '0917 123 4567'),
  ('Juan dela Cruz',   'juan.delacruz@example.com',  '0918 234 5678'),
  ('Ana Reyes',        'ana.reyes@example.com',      '0919 345 6789'),
  ('Carlo Mendoza',    'carlo.mendoza@example.com',  '');

-- Two current loans and one overdue loan (copies_available above already accounts for them).
INSERT INTO loans (book_id, member_id, borrowed_on, due_on, returned_on) VALUES
  (1, 1, CURRENT_DATE - 3,  CURRENT_DATE + 11, NULL),
  (3, 2, CURRENT_DATE - 20, CURRENT_DATE - 6,  NULL),
  (5, 3, CURRENT_DATE - 1,  CURRENT_DATE + 13, NULL),
  (2, 1, CURRENT_DATE - 30, CURRENT_DATE - 16, CURRENT_DATE - 18);
