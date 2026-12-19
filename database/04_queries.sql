
-- ============================================================
-- PROJECT: GENERAL E-COMMERCE MANAGEMENT SYSTEM
-- FILE: 04_queries.sql
-- DATABASE: ORACLE DATABASE 21C XE
-- SCHEMA: ECOMMERCE_USER
--
-- PURPOSE:
-- Demonstrate SQL operations required for Database Lab.
--
-- CONTENT:
-- 1. Basic SELECT queries
-- 2. Filtering and sorting
-- 3. CRUD operations
-- 4. Aggregate functions
-- 5. GROUP BY and HAVING
-- 6. Subqueries
-- 7. Ten types of JOIN
-- 8. Practical e-commerce reports
-- ============================================================

SET DEFINE OFF;
SET SERVEROUTPUT ON;


-- ============================================================
-- SECTION 1: BASIC SELECT QUERIES
-- ============================================================

-- 1. Display all customers.

SELECT *
FROM CUSTOMERS;


-- 2. Display all products.

SELECT *
FROM PRODUCTS;


-- 3. Display selected customer information.

SELECT
    C.CUSTOMER_ID,
    C.FULL_NAME,
    C.EMAIL,
    A.ADDRESS_ID,
    A.STREET,
    A.CITY,
    A.PROVINCE
FROM CUSTOMERS C
INNER JOIN ADDRESSES A
    ON C.CUSTOMER_ID = A.CUSTOMER_ID;
-- 4. Display product names and prices.

SELECT PRODUCT_NAME, PRICE
FROM PRODUCTS;


-- 5. Display unique cities where customers live.

SELECT DISTINCT CITY
FROM ADDRESSES
ORDER BY CITY;


-- ============================================================
-- SECTION 2: FILTERING AND SORTING
-- ============================================================

-- 6. Products with a price greater than 5000 PKR.

SELECT PRODUCT_NAME, PRICE
FROM PRODUCTS
WHERE PRICE > 5000
ORDER BY PRICE DESC;


-- 7. Customers living in Lahore.

SELECT C.CUSTOMER_ID, C.FULL_NAME, A.CITY
FROM CUSTOMERS C
JOIN ADDRESSES A
    ON C.CUSTOMER_ID = A.CUSTOMER_ID
WHERE A.CITY = 'Lahore';


-- 8. Products within a price range.

SELECT PRODUCT_NAME, PRICE
FROM PRODUCTS
WHERE PRICE BETWEEN 2000 AND 10000
ORDER BY PRICE;


-- 9. Products whose names contain 'Wireless'.

SELECT PRODUCT_NAME, PRICE
FROM PRODUCTS
WHERE PRODUCT_NAME LIKE '%Wireless%';


-- 10. Orders having selected statuses.

SELECT ORDER_ID, CUSTOMER_ID, ORDER_STATUS
FROM ORDERS
WHERE ORDER_STATUS IN ('Delivered', 'Shipped', 'Processing');


-- 11. Customers whose names start with 'A'.

SELECT CUSTOMER_ID, FULL_NAME
FROM CUSTOMERS
WHERE FULL_NAME LIKE 'A%';


-- 12. Latest orders.

SELECT ORDER_ID, CUSTOMER_ID, ORDER_DATE, ORDER_STATUS
FROM ORDERS
ORDER BY ORDER_DATE DESC;


-- ============================================================
-- SECTION 3: CRUD OPERATIONS
-- CREATE, READ, UPDATE AND DELETE
--
-- IMPORTANT:
-- These are demonstration operations.
-- A SAVEPOINT and ROLLBACK are used so that the original
-- sample data remains unchanged after this section.
-- ============================================================

SAVEPOINT CRUD_DEMO;


-- CREATE: Insert a temporary customer.
INSERT INTO CUSTOMERS (
    CUSTOMER_ID,
    FULL_NAME,
    EMAIL,
    PHONE,
    PASSWORD_HASH
)
VALUES (
    999,
    'Demo Customer',
    'crud.demo@example.com',
    '03001234567',
    'DEMO_PASSWORD_HASH'
);

-- READ: Display the inserted customer.

SELECT CUSTOMER_ID, FULL_NAME, EMAIL
FROM CUSTOMERS
WHERE EMAIL = 'crud.demo@example.com';


-- UPDATE: Change the customer's phone number.

UPDATE CUSTOMERS
SET PHONE = '03111234567'
WHERE EMAIL = 'crud.demo@example.com';


-- READ: Verify the updated record.

SELECT CUSTOMER_ID, FULL_NAME, PHONE
FROM CUSTOMERS
WHERE EMAIL = 'crud.demo@example.com';


-- DELETE: Delete the temporary customer.

DELETE FROM CUSTOMERS
WHERE EMAIL = 'crud.demo@example.com';


-- READ: Confirm that the temporary record was deleted.

SELECT *
FROM CUSTOMERS
WHERE EMAIL = 'crud.demo@example.com';


-- Undo the demonstration operations.
-- Original sample data remains unchanged.

ROLLBACK TO CRUD_DEMO;

DBMS_OUTPUT.PUT_LINE('CRUD DEMONSTRATION COMPLETED.');


-- ============================================================
-- SECTION 4: AGGREGATE FUNCTIONS
-- COUNT, SUM, AVG, MIN AND MAX
-- ============================================================

-- 13. Total number of customers.

SELECT COUNT(*) AS TOTAL_CUSTOMERS
FROM CUSTOMERS;


-- 14. Total number of products.

SELECT COUNT(*) AS TOTAL_PRODUCTS
FROM PRODUCTS;


-- 15. Average product price.

SELECT ROUND(AVG(PRICE), 2) AS AVERAGE_PRODUCT_PRICE
FROM PRODUCTS;


-- 16. Highest product price.

SELECT MAX(PRICE) AS HIGHEST_PRODUCT_PRICE
FROM PRODUCTS;


-- 17. Lowest product price.

SELECT MIN(PRICE) AS LOWEST_PRODUCT_PRICE
FROM PRODUCTS;


-- 18. Total inventory quantity.

SELECT SUM(QUANTITY) AS TOTAL_AVAILABLE_STOCK
FROM INVENTORY;


-- 19. Total sales value of delivered orders.

SELECT SUM(P.AMOUNT) AS TOTAL_DELIVERED_ORDER_VALUE
FROM PAYMENTS P
JOIN ORDERS O
    ON P.ORDER_ID = O.ORDER_ID
WHERE O.ORDER_STATUS = 'Delivered';


-- ============================================================
-- SECTION 5: GROUP BY AND HAVING
-- ============================================================

-- 20. Count customers in each city.

SELECT CITY, COUNT(DISTINCT CUSTOMER_ID) AS TOTAL_CUSTOMERS
FROM ADDRESSES
GROUP BY CITY
ORDER BY TOTAL_CUSTOMERS DESC;


-- 21. Count orders according to their status.

SELECT ORDER_STATUS, COUNT(*) AS TOTAL_ORDERS
FROM ORDERS
GROUP BY ORDER_STATUS
ORDER BY TOTAL_ORDERS DESC;


-- 22. Average product price in each category.

SELECT
    C.CATEGORY_NAME,
    ROUND(AVG(P.PRICE), 2) AS AVERAGE_PRICE
FROM CATEGORIES C
JOIN PRODUCTS P
    ON C.CATEGORY_ID = P.CATEGORY_ID
GROUP BY C.CATEGORY_NAME
ORDER BY AVERAGE_PRICE DESC;


-- 23. Categories having more than three products.

SELECT
    C.CATEGORY_NAME,
    COUNT(P.PRODUCT_ID) AS TOTAL_PRODUCTS
FROM CATEGORIES C
JOIN PRODUCTS P
    ON C.CATEGORY_ID = P.CATEGORY_ID
GROUP BY C.CATEGORY_NAME
HAVING COUNT(P.PRODUCT_ID) > 3;


-- 24. Customers who have placed more than one order.

SELECT
    C.CUSTOMER_ID,
    C.FULL_NAME,
    COUNT(O.ORDER_ID) AS TOTAL_ORDERS
FROM CUSTOMERS C
JOIN ORDERS O
    ON C.CUSTOMER_ID = O.CUSTOMER_ID
GROUP BY C.CUSTOMER_ID, C.FULL_NAME
HAVING COUNT(O.ORDER_ID) > 1
ORDER BY TOTAL_ORDERS DESC;


-- ============================================================
-- SECTION 6: SUBQUERIES
-- ============================================================

-- 25. Products whose price is greater than the average price.

SELECT PRODUCT_ID, PRODUCT_NAME, PRICE
FROM PRODUCTS
WHERE PRICE > (
    SELECT AVG(PRICE)
    FROM PRODUCTS
)
ORDER BY PRICE DESC;


-- 26. Customers who have placed at least one order.
-- EXISTS subquery.

SELECT CUSTOMER_ID, FULL_NAME
FROM CUSTOMERS C
WHERE EXISTS (
    SELECT 1
    FROM ORDERS O
    WHERE O.CUSTOMER_ID = C.CUSTOMER_ID
);


-- 27. Products that have never been reviewed.
-- NOT EXISTS subquery.

SELECT PRODUCT_ID, PRODUCT_NAME
FROM PRODUCTS P
WHERE NOT EXISTS (
    SELECT 1
    FROM REVIEWS R
    WHERE R.PRODUCT_ID = P.PRODUCT_ID
);


-- 28. Orders whose payment amount is greater than
-- the average payment amount.

SELECT ORDER_ID, AMOUNT
FROM PAYMENTS
WHERE AMOUNT > (
    SELECT AVG(AMOUNT)
    FROM PAYMENTS
);


-- 29. Customers who have placed delivered orders.

SELECT CUSTOMER_ID, FULL_NAME
FROM CUSTOMERS
WHERE CUSTOMER_ID IN (
    SELECT CUSTOMER_ID
    FROM ORDERS
    WHERE ORDER_STATUS = 'Delivered'
);


-- 30. The most expensive product.

SELECT PRODUCT_NAME, PRICE
FROM PRODUCTS
WHERE PRICE = (
    SELECT MAX(PRICE)
    FROM PRODUCTS
);


-- ============================================================
-- SECTION 7: INNER JOIN
-- Returns only matching records from both tables.
-- ============================================================

-- 31. Display products with their category names.

SELECT
    P.PRODUCT_ID,
    P.PRODUCT_NAME,
    C.CATEGORY_NAME,
    P.PRICE
FROM PRODUCTS P
INNER JOIN CATEGORIES C
    ON P.CATEGORY_ID = C.CATEGORY_ID;


-- ============================================================
-- SECTION 8: LEFT OUTER JOIN
-- Returns all records from the left table.
-- ============================================================

-- 32. Display all customers and their orders.
-- Customers without orders are also displayed.

SELECT
    C.CUSTOMER_ID,
    C.FULL_NAME,
    O.ORDER_ID,
    O.ORDER_STATUS
FROM CUSTOMERS C
LEFT JOIN ORDERS O
    ON C.CUSTOMER_ID = O.CUSTOMER_ID
ORDER BY C.CUSTOMER_ID;


-- ============================================================
-- SECTION 9: RIGHT OUTER JOIN
-- Returns all records from the right table.
-- ============================================================

-- 33. Display all categories and their products.
-- Categories without products are also displayed.

SELECT
    C.CATEGORY_NAME,
    P.PRODUCT_NAME,
    P.PRICE
FROM PRODUCTS P
RIGHT JOIN CATEGORIES C
    ON P.CATEGORY_ID = C.CATEGORY_ID
ORDER BY C.CATEGORY_ID;


-- ============================================================
-- SECTION 10: FULL OUTER JOIN
-- Returns matching and non-matching records from both tables.
-- ============================================================

-- 34. Display all products and their reviews.
-- Products without reviews are also displayed.

SELECT
    P.PRODUCT_ID,
    P.PRODUCT_NAME,
    R.REVIEW_ID,
    R.RATING,
    R.COMMENT_TEXT
FROM PRODUCTS P
FULL OUTER JOIN REVIEWS R
    ON P.PRODUCT_ID = R.PRODUCT_ID;


-- ============================================================
-- SECTION 11: SELF JOIN
-- A table is joined with itself.
-- ============================================================

-- 35. Display parent categories and their child categories.

SELECT
    PARENT.CATEGORY_NAME AS PARENT_CATEGORY,
    CHILD.CATEGORY_NAME AS CHILD_CATEGORY
FROM CATEGORIES PARENT
JOIN CATEGORIES CHILD
    ON PARENT.CATEGORY_ID = CHILD.PARENT_CATEGORY_ID
ORDER BY PARENT.CATEGORY_NAME;


-- ============================================================
-- SECTION 12: CROSS JOIN
-- Returns Cartesian product of two tables.
-- ============================================================

-- 36. Display combinations of categories and tags.
-- Limited to 20 rows for demonstration.

SELECT
    C.CATEGORY_NAME,
    T.TAG_NAME
FROM CATEGORIES C
CROSS JOIN TAGS T
FETCH FIRST 20 ROWS ONLY;


-- ============================================================
-- SECTION 13: EQUI JOIN
-- Join using equality condition.
-- ============================================================

-- 37. Display customers with their orders.

SELECT
    C.FULL_NAME,
    O.ORDER_ID,
    O.ORDER_DATE,
    O.ORDER_STATUS
FROM CUSTOMERS C, ORDERS O
WHERE C.CUSTOMER_ID = O.CUSTOMER_ID;


-- ============================================================
-- SECTION 14: NON-EQUI JOIN
-- Join using a condition other than equality.
-- ============================================================

-- 38. Compare product prices.
-- Displays products that are more expensive than other products.
-- The inequality condition makes this a non-equi join.

SELECT
    P1.PRODUCT_NAME AS MORE_EXPENSIVE_PRODUCT,
    P1.PRICE AS HIGHER_PRICE,
    P2.PRODUCT_NAME AS LESS_EXPENSIVE_PRODUCT,
    P2.PRICE AS LOWER_PRICE
FROM PRODUCTS P1
JOIN PRODUCTS P2
    ON P1.PRICE > P2.PRICE
   AND P1.PRODUCT_ID < P2.PRODUCT_ID
FETCH FIRST 30 ROWS ONLY;


-- ============================================================
-- SECTION 15: NATURAL JOIN
-- Automatically joins tables using columns with the same name.
-- ============================================================

-- 39. Display products with their inventory information.
-- Both tables share PRODUCT_ID.

SELECT
    PRODUCT_ID,
    PRODUCT_NAME,
    PRICE,
    QUANTITY,
    REORDER_LEVEL
FROM PRODUCTS
NATURAL JOIN INVENTORY
ORDER BY PRODUCT_ID;


-- ============================================================
-- SECTION 16: MULTI-TABLE JOIN
-- Join three or more tables in one query.
-- ============================================================

-- 40. Complete order report:
-- Customer, address, order, product, quantity and payment.

SELECT
    O.ORDER_ID,
    C.FULL_NAME,
    A.CITY,
    O.ORDER_DATE,
    O.ORDER_STATUS,
    P.PRODUCT_NAME,
    OD.QUANTITY,
    OD.UNIT_PRICE,
    PAY.AMOUNT AS ORDER_AMOUNT,
    PAY.PAYMENT_STATUS
FROM ORDERS O
JOIN CUSTOMERS C
    ON O.CUSTOMER_ID = C.CUSTOMER_ID
JOIN ADDRESSES A
    ON O.ADDRESS_ID = A.ADDRESS_ID
   AND O.CUSTOMER_ID = A.CUSTOMER_ID
JOIN ORDER_DETAILS OD
    ON O.ORDER_ID = OD.ORDER_ID
JOIN PRODUCTS P
    ON OD.PRODUCT_ID = P.PRODUCT_ID
JOIN PAYMENTS PAY
    ON O.ORDER_ID = PAY.ORDER_ID
ORDER BY O.ORDER_ID;


-- ============================================================
-- SECTION 17: PRACTICAL E-COMMERCE REPORTS
-- ============================================================

-- 41. Top 10 most frequently ordered products.

SELECT
    P.PRODUCT_NAME,
    SUM(OD.QUANTITY) AS TOTAL_UNITS_SOLD
FROM PRODUCTS P
JOIN ORDER_DETAILS OD
    ON P.PRODUCT_ID = OD.PRODUCT_ID
JOIN ORDERS O
    ON OD.ORDER_ID = O.ORDER_ID
WHERE O.ORDER_STATUS <> 'Cancelled'
GROUP BY P.PRODUCT_ID, P.PRODUCT_NAME
ORDER BY TOTAL_UNITS_SOLD DESC
FETCH FIRST 10 ROWS ONLY;


-- 42. Products with low stock.

SELECT
    P.PRODUCT_NAME,
    I.QUANTITY,
    I.REORDER_LEVEL
FROM PRODUCTS P
JOIN INVENTORY I
    ON P.PRODUCT_ID = I.PRODUCT_ID
WHERE I.QUANTITY <= I.REORDER_LEVEL
ORDER BY I.QUANTITY;


-- 43. Customers with their total order value.

SELECT
    C.CUSTOMER_ID,
    C.FULL_NAME,
    COUNT(DISTINCT O.ORDER_ID) AS TOTAL_ORDERS,
    NVL(SUM(PAY.AMOUNT), 0) AS TOTAL_ORDER_VALUE
FROM CUSTOMERS C
LEFT JOIN ORDERS O
    ON C.CUSTOMER_ID = O.CUSTOMER_ID
LEFT JOIN PAYMENTS PAY
    ON O.ORDER_ID = PAY.ORDER_ID
GROUP BY C.CUSTOMER_ID, C.FULL_NAME
ORDER BY TOTAL_ORDER_VALUE DESC;


-- 44. Average customer rating for each product.

SELECT
    P.PRODUCT_NAME,
    ROUND(AVG(R.RATING), 2) AS AVERAGE_RATING,
    COUNT(R.REVIEW_ID) AS TOTAL_REVIEWS
FROM PRODUCTS P
LEFT JOIN REVIEWS R
    ON P.PRODUCT_ID = R.PRODUCT_ID
GROUP BY P.PRODUCT_ID, P.PRODUCT_NAME
ORDER BY AVERAGE_RATING DESC NULLS LAST;


-- 45. Display all return requests with customer details.

SELECT
    R.RETURN_ID,
    C.FULL_NAME,
    P.PRODUCT_NAME,
    R.RETURN_QUANTITY,
    R.RETURN_REASON,
    R.RETURN_STATUS
FROM RETURNS R
JOIN ORDERS O
    ON R.ORDER_ID = O.ORDER_ID
JOIN CUSTOMERS C
    ON O.CUSTOMER_ID = C.CUSTOMER_ID
JOIN PRODUCTS P
    ON R.PRODUCT_ID = P.PRODUCT_ID
ORDER BY R.REQUEST_DATE DESC;


-- ============================================================
-- END OF SQL QUERY DEMONSTRATIONS
-- ============================================================

PROMPT ============================================
PROMPT SQL QUERY DEMONSTRATIONS COMPLETED
PROMPT ============================================
