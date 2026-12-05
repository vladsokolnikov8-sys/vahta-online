-- Установка паролей: admin/admin, user/user
UPDATE users SET password_hash = '$2b$12$os0/iEEYfTXsc3YiYzWAleD6Tfe/CDoSSYsw5f0LkqhojQLTZN3Xe' WHERE login = 'admin';
UPDATE users SET password_hash = '$2b$12$azlPcMQwHI8cJkPO1Q0iduxSGdt3hSqNJ8GijfO7YXrZny.JsfJO6' WHERE login = 'user';
