
-- ============================================================
-- PROJECT: GENERAL E-COMMERCE MANAGEMENT SYSTEM
-- FILE: 05_normalization.sql
-- DATABASE: ORACLE DATABASE 21C XE
-- SCHEMA: ECOMMERCE_USER
--
-- PURPOSE:
-- Document and validate normalization of the database.
--
-- NORMAL FORMS:
-- 1NF, 2NF, 3NF, BCNF AND 4NF
--
-- IMPORTANT:
-- This file does not modify or delete existing tables/data.
-- ============================================================

SET DEFINE OFF;
SET SERVEROUTPUT ON;


-- ============================================================
-- SECTION 1: FIRST NORMAL FORM (1NF)
-- ============================================================

/*
DEFINITION:
A relation is in 1NF if:
1. Every column contains atomic values.
2. There are no repeating groups.
3. Each record is uniquely identifiable.

APPLICATION IN OUR PROJECT:

CUSTOMERS:
Each customer has separate columns for name, email and phone.

PRODUCTS:
Each product has one product name, description and price.

ORDER_DETAILS:
Each row represents one product in a particular order.

PRODUCT_IMAGES:
Each image is stored as a separate record.

PRODUCT_TAGS:
Each product-tag association is stored as a separate record.

RESULT:
The database relations are designed to use atomic attributes
and avoid repeating groups.
*/


-- Demonstration: Products belonging to each order

SELECT
    ORDER_ID,
    PRODUCT_ID,
    QUANTITY,
    UNIT_PRICE
FROM ORDER_DETAILS
ORDER BY ORDER_ID, PRODUCT_ID;


-- ============================================================
-- SECTION 2: SECOND NORMAL FORM (2NF)
-- ============================================================

/*
DEFINITION:
A relation is in 2NF if:
1. It is already in 1NF.
2. Every non-key attribute depends on the entire candidate key.

APPLICATION IN OUR PROJECT:

ORDER_DETAILS has a composite primary key:

(ORDER_ID, PRODUCT_ID)

Its non-key attributes are:
QUANTITY
UNIT_PRICE

These describe the quantity and selling price of a particular
product in a particular order.

Product information such as PRODUCT_NAME and DESCRIPTION
is stored in PRODUCTS, not repeated in ORDER_DETAILS.

Order information such as ORDER_DATE and ORDER_STATUS
is stored in ORDERS.

RESULT:
The design avoids partial dependencies in ORDER_DETAILS.
*/


-- Demonstration: Order details with product information

SELECT
    OD.ORDER_ID,
    OD.PRODUCT_ID,
    P.PRODUCT_NAME,
    OD.QUANTITY,
    OD.UNIT_PRICE
FROM ORDER_DETAILS OD
JOIN PRODUCTS P
    ON OD.PRODUCT_ID = P.PRODUCT_ID
ORDER BY OD.ORDER_ID;


-- ============================================================
-- SECTION 3: THIRD NORMAL FORM (3NF)
-- ============================================================

/*
DEFINITION:
A relation is in 3NF if:
1. It is already in 2NF.
2. It has no transitive dependency of non-key attributes
   on a candidate key.

APPLICATION IN OUR PROJECT:

CUSTOMERS:
Customer details are maintained separately.

ADDRESSES:
Address information is stored separately and connected
to customers through CUSTOMER_ID.

PRODUCTS:
Product details are stored separately from supplier
and category descriptions.

SUPPLIERS:
Supplier information is maintained in its own relation.

CATEGORIES:
Category information is maintained separately.

ORDERS:
Customer order information is stored separately from
customer personal information.

PAYMENTS:
Payment information is stored separately from orders.

SHIPMENTS:
Shipment information is stored separately from orders.

RESULT:
The schema separates different business entities and
reduces unnecessary data duplication.
*/


-- Demonstration: Products, categories and suppliers

SELECT
    P.PRODUCT_ID,
    P.PRODUCT_NAME,
    P.PRICE,
    C.CATEGORY_NAME,
    S.SUPPLIER_NAME
FROM PRODUCTS P
JOIN CATEGORIES C
    ON P.CATEGORY_ID = C.CATEGORY_ID
JOIN SUPPLIERS S
    ON P.SUPPLIER_ID = S.SUPPLIER_ID
ORDER BY P.PRODUCT_ID;


-- Demonstration: Customers and their addresses

SELECT
    C.CUSTOMER_ID,
    C.FULL_NAME,
    A.ADDRESS_ID,
    A.STREET,
    A.CITY,
    A.PROVINCE
FROM CUSTOMERS C
JOIN ADDRESSES A
    ON C.CUSTOMER_ID = A.CUSTOMER_ID
ORDER BY C.CUSTOMER_ID;


-- ============================================================
-- SECTION 4: BOYCE-CODD NORMAL FORM (BCNF)
-- ============================================================

/*
DEFINITION:
A relation is in BCNF if, for every non-trivial functional
dependency X -> Y, X is a superkey.

APPLICATION IN OUR PROJECT:

Examples of declared candidate-key determinants:

CUSTOMERS:
CUSTOMER_ID -> customer attributes
EMAIL -> customer attributes

PRODUCTS:
PRODUCT_ID -> product attributes
SKU -> product attributes

CATEGORIES:
CATEGORY_ID -> category attributes
CATEGORY_NAME -> category attributes

TAGS:
TAG_ID -> tag attributes
TAG_NAME -> tag attributes

ORDER_DETAILS:
(ORDER_ID, PRODUCT_ID) -> QUANTITY, UNIT_PRICE

These examples rely on the declared primary-key and UNIQUE
constraints and the stated business assumptions.

A complete BCNF proof requires checking every functional
dependency, including any additional business dependencies.
*/


-- Display declared unique and primary-key constraints

SELECT
    TABLE_NAME,
    CONSTRAINT_NAME,
    CONSTRAINT_TYPE
FROM USER_CONSTRAINTS
WHERE CONSTRAINT_TYPE IN ('P', 'U')
  AND TABLE_NAME IN (
      'CUSTOMERS',
      'PRODUCTS',
      'CATEGORIES',
      'TAGS',
      'ORDER_DETAILS'
  )
ORDER BY TABLE_NAME, CONSTRAINT_TYPE;


-- ============================================================
-- SECTION 5: FOURTH NORMAL FORM (4NF)
-- ============================================================

/*
DEFINITION:
A relation is in 4NF if it is in BCNF and has no non-trivial
multivalued dependency unless its determinant is a superkey.

APPLICATION IN OUR PROJECT:

PRODUCT_IMAGES:
A product may have multiple independent images.

PRODUCT_TAGS:
A product may have multiple tags.
A tag may be associated with multiple products.

Images and tags are stored separately because they represent
independent multivalued facts about products.

This avoids combining independent repeating groups in one
relation.

RESULT:
The schema separates product images and product-tag
associations into independent relations.
*/


-- Demonstration: Product images

SELECT
    P.PRODUCT_NAME,
    PI.IMAGE_ID,
    PI.IMAGE_URL
FROM PRODUCTS P
JOIN PRODUCT_IMAGES PI
    ON P.PRODUCT_ID = PI.PRODUCT_ID
ORDER BY P.PRODUCT_ID;


-- Demonstration: Products and their tags

SELECT
    P.PRODUCT_NAME,
    T.TAG_NAME
FROM PRODUCTS P
JOIN PRODUCT_TAGS PT
    ON P.PRODUCT_ID = PT.PRODUCT_ID
JOIN TAGS T
    ON PT.TAG_ID = T.TAG_ID
ORDER BY P.PRODUCT_ID, T.TAG_NAME;


-- ============================================================
-- SECTION 6: NORMALIZATION VALIDATION
-- ============================================================

-- Check primary keys and unique constraints

SELECT
    TABLE_NAME,
    COUNT(*) AS KEY_CONSTRAINTS
FROM USER_CONSTRAINTS
WHERE CONSTRAINT_TYPE IN ('P', 'U')
  AND TABLE_NAME IN (
      'CUSTOMERS',
      'ADDRESSES',
      'CATEGORIES',
      'SUPPLIERS',
      'PRODUCTS',
      'INVENTORY',
      'ORDERS',
      'ORDER_DETAILS',
      'PAYMENTS',
      'SHIPMENTS',
      'REVIEWS',
      'RETURNS',
      'PRODUCT_IMAGES',
      'TAGS',
      'PRODUCT_TAGS'
  )
GROUP BY TABLE_NAME
ORDER BY TABLE_NAME;


-- Check foreign-key relationships

SELECT
    TABLE_NAME,
    CONSTRAINT_NAME,
    R_CONSTRAINT_NAME
FROM USER_CONSTRAINTS
WHERE CONSTRAINT_TYPE = 'R'
ORDER BY TABLE_NAME, CONSTRAINT_NAME;


-- Check all 15 project tables

SELECT
    TABLE_NAME
FROM USER_TABLES
WHERE TABLE_NAME IN (
    'CUSTOMERS',
    'ADDRESSES',
    'CATEGORIES',
    'SUPPLIERS',
    'PRODUCTS',
    'INVENTORY',
    'ORDERS',
    'ORDER_DETAILS',
    'PAYMENTS',
    'SHIPMENTS',
    'REVIEWS',
    'RETURNS',
    'PRODUCT_IMAGES',
    'TAGS',
    'PRODUCT_TAGS'
)
ORDER BY TABLE_NAME;


-- ============================================================
-- END OF NORMALIZATION DOCUMENTATION
-- ============================================================


SELECT
    COLUMN_ID,
    COLUMN_NAME,
    DATA_TYPE,
    DATA_LENGTH,
    NULLABLE
FROM USER_TAB_COLUMNS
WHERE TABLE_NAME = 'CUSTOMERS'
ORDER BY COLUMN_ID;



SELECT *
FROM USER_TAB_IDENTITY_COLS
WHERE TABLE_NAME = 'CUSTOMERS';

SELECT
    C.CONSTRAINT_NAME,
    C.CONSTRAINT_TYPE,
    CC.COLUMN_NAME
FROM USER_CONSTRAINTS C
JOIN USER_CONS_COLUMNS CC
    ON C.CONSTRAINT_NAME = CC.CONSTRAINT_NAME
WHERE C.TABLE_NAME = 'CUSTOMERS'
AND C.CONSTRAINT_TYPE IN ('P', 'U')
ORDER BY C.CONSTRAINT_TYPE, CC.POSITION;

SELECT
    CUSTOMER_ID,
    FULL_NAME,
    EMAIL,
    CASE
        WHEN PASSWORD_HASH IS NOT NULL
        THEN 'Password Hashed'
        ELSE 'Missing'
    END AS PASSWORD_STATUS
FROM CUSTOMERS
WHERE EMAIL = 'testcustomer2026@example.com';


SELECT
    (SELECT MAX(CUSTOMER_ID) FROM CUSTOMERS) AS MAX_CUSTOMER_ID,
    (SELECT COUNT(*) FROM CUSTOMERS) AS TOTAL_CUSTOMERS
FROM DUAL;

SELECT
    TABLE_NAME,
    COLUMN_NAME,
    GENERATION_TYPE,
    SEQUENCE_NAME
FROM USER_TAB_IDENTITY_COLS
WHERE TABLE_NAME = 'CUSTOMERS';


SELECT ISEQ$$_77036.NEXTVAL AS NEXT_CUSTOMER_ID
FROM DUAL;

ALTER TABLE CUSTOMERS
MODIFY CUSTOMER_ID
GENERATED BY DEFAULT AS IDENTITY
(START WITH LIMIT VALUE);

SELECT
    CUSTOMER_ID,
    FULL_NAME,
    EMAIL,
    PHONE,
    CASE
        WHEN PASSWORD_HASH IS NOT NULL THEN 'Password Hashed'
        ELSE 'Missing'
    END AS PASSWORD_STATUS,
    CREATED_AT
FROM CUSTOMERS;
WHERE EMAIL = 'shopease.test2026@example.com';



SELECT
    TABLE_NAME,
    COLUMN_NAME,
    DATA_TYPE
FROM USER_TAB_COLUMNS
WHERE TABLE_NAME IN (
    'PRODUCTS',
    'CATEGORIES',
    'INVENTORY',
    'PRODUCT_IMAGES'
)
ORDER BY TABLE_NAME, COLUMN_ID;