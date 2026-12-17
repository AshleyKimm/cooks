-- Food type taste letters changed so every letter is the first letter of its word: Sweet S -> Dessert D, and
-- saVory V -> Savory S. One statement, so each row is converted once (an old S becomes D, an old V becomes S).
UPDATE users
   SET food_type = CASE substr(food_type, 1, 1) WHEN 'S' THEN 'D' WHEN 'V' THEN 'S' END || substr(food_type, 2)
 WHERE food_type IS NOT NULL AND substr(food_type, 1, 1) IN ('S', 'V');
