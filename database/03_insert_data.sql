
/*
============================================================
PROJECT: GENERAL E-COMMERCE MANAGEMENT SYSTEM
FILE: 03_insert_data.sql
DATABASE: ORACLE DATABASE 21C XE
SCHEMA: ECOMMERCE_USER

PURPOSE:
Insert realistic sample data into all 15 tables.

TARGET:
50 customers, 65 addresses, 15 categories,
12 suppliers, 60 products, 100 orders,
and related records.
============================================================
*/
SET DEFINE OFF;
SET SERVEROUTPUT ON;

DECLARE

    -- CUSTOMER NAMES
    TYPE NAME_LIST IS VARRAY(60) OF VARCHAR2(100);

    V_CUSTOMERS NAME_LIST := NAME_LIST(
        'Ali Ahmed', 'Ayesha Khan', 'Usman Malik',
        'Fatima Sheikh', 'Hassan Raza', 'Zainab Ali',
        'Bilal Hussain', 'Mariam Iqbal', 'Hamza Tariq',
        'Sana Javed', 'Ahmad Farooq', 'Hira Aslam',
        'Saad Qureshi', 'Noor Fatima', 'Abdullah Shah',
        'Mahnoor Khalid', 'Omar Siddiqui', 'Iqra Yousaf',
        'Danish Akram', 'Laiba Noor', 'Talha Mehmood',
        'Eman Zahid', 'Fahad Mustafa', 'Khadija Ahmed',
        'Rizwan Butt', 'Amna Tariq', 'Muneeb Raza',
        'Maryam Saleem', 'Arslan Javed', 'Hafsa Ali',
        'Shehryar Khan', 'Anum Khalid', 'Waleed Asghar',
        'Mehwish Iqbal', 'Adeel Hussain', 'Sidra Nawaz',
        'Shahzaib Malik', 'Rabia Anwar', 'Taha Farooq',
        'Kinza Rauf', 'Imran Bashir', 'Aleena Shah',
        'Noman Tariq', 'Saira Ahmed', 'Zubair Hassan',
        'Areeba Khalid', 'Kamran Ali', 'Maham Raza',
        'Asad Mahmood', 'Dua Fatima'
    );

    V_CITIES SYS.ODCIVARCHAR2LIST := SYS.ODCIVARCHAR2LIST(
        'Lahore', 'Karachi', 'Islamabad', 'Rawalpindi',
        'Faisalabad', 'Multan', 'Sahiwal', 'Gujranwala',
        'Wazirabad', 'Sialkot', 'Peshawar', 'Quetta',
        'Hyderabad', 'Bahawalpur', 'Gujrat'
    );

    V_CATEGORIES SYS.ODCIVARCHAR2LIST := SYS.ODCIVARCHAR2LIST(
        'Electronics', 'Fashion', 'Home and Kitchen',
        'Books', 'Sports', 'Mobile Phones',
        'Laptops', 'Men Clothing', 'Women Clothing',
        'Footwear', 'Furniture', 'Cookware',
        'Educational Books', 'Fitness Equipment',
        'Accessories'
    );

    V_SUPPLIERS SYS.ODCIVARCHAR2LIST := SYS.ODCIVARCHAR2LIST(
        'TechWorld Distributors',
        'Pak Electronics Supply',
        'Fashion Hub Pakistan',
        'Style Avenue Suppliers',
        'Home Comfort Traders',
        'Kitchen Essentials Co',
        'Book Point Distributors',
        'Sports Gear Pakistan',
        'Digital Solutions Supply',
        'Urban Lifestyle Traders',
        'Prime Wholesale Pakistan',
        'Smart Shopping Suppliers'
    );

    V_PRODUCTS SYS.ODCIVARCHAR2LIST := SYS.ODCIVARCHAR2LIST(
        'Wireless Mouse', 'Mechanical Keyboard',
        'Bluetooth Headphones', 'USB Flash Drive 64GB',
        'Portable SSD 512GB', 'Laptop Stand',
        'Webcam HD', 'Power Bank 20000mAh',
        'Smart Watch', 'Wireless Earbuds',
        'Cotton T-Shirt', 'Denim Jeans',
        'Formal Shirt', 'Casual Hoodie',
        'Ladies Handbag', 'Summer Dress',
        'Running Shoes', 'Leather Wallet',
        'Womens Sandals', 'Mens Sneakers',
        'Electric Kettle', 'Nonstick Frying Pan',
        'Dinner Set', 'Blender Machine',
        'Storage Organizer', 'Office Chair',
        'Study Table', 'Table Lamp',
        'Bedsheet Set', 'Wall Clock',
        'Database Systems Book', 'Programming in Python',
        'Computer Networks Book', 'Operating Systems Book',
        'SQL Fundamentals', 'Web Development Guide',
        'Football', 'Cricket Bat',
        'Yoga Mat', 'Skipping Rope',
        'Dumbbell Set', 'Resistance Bands',
        'Mobile Phone Case', 'Screen Protector',
        'Fast Charging Cable', 'Bluetooth Speaker',
        'Laptop Backpack', 'Travel Bag',
        'Sunglasses', 'Water Bottle',
        'Wireless Charger', 'LED Desk Light',
        'External Hard Drive', 'Gaming Mouse Pad',
        'Smartphone Tripod', 'Fitness Tracker',
        'Portable Fan', 'Digital Thermometer',
        'Reusable Lunch Box', 'Electric Iron'
    );

    V_TAGS SYS.ODCIVARCHAR2LIST := SYS.ODCIVARCHAR2LIST(
        'Best Seller', 'New Arrival', 'Affordable',
        'Premium', 'Popular', 'Discounted',
        'Trending', 'Top Rated', 'Limited Stock',
        'Imported', 'Wireless', 'Portable',
        'Durable', 'Lightweight', 'Comfortable',
        'Office Use', 'Home Use', 'Student Choice',
        'Sports', 'Daily Use'
    );

    V_ID NUMBER;
    V_CUSTOMER_ID NUMBER;
    V_ADDRESS_ID NUMBER;
    V_PRODUCT_ID NUMBER;
    V_PRODUCT_ID_2 NUMBER;
    V_QUANTITY NUMBER;
    V_PRICE NUMBER(12,2);
    V_TOTAL NUMBER(12,2);

BEGIN

    DBMS_OUTPUT.PUT_LINE('STARTING SAMPLE DATA INSERTION...');


    -- =====================================================
    -- 1. CUSTOMERS: 50 RECORDS
    -- =====================================================

    FOR I IN 1..50 LOOP

        INSERT INTO CUSTOMERS (
            CUSTOMER_ID,
            FULL_NAME,
            EMAIL,
            PHONE,
            PASSWORD_HASH
        )
        VALUES (
            I,
            V_CUSTOMERS(I),
            'customer' || I || '@example.com',
            '0300' || LPAD(1000000 + I, 7, '0'),
            'DEMO_HASH_REPLACE_BEFORE_REAL_LOGIN'
        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('50 CUSTOMERS INSERTED');


    -- =====================================================
    -- 2. ADDRESSES: 65 RECORDS
    -- =====================================================

    FOR I IN 1..65 LOOP

        IF I <= 50 THEN
            V_CUSTOMER_ID := I;
        ELSE
            V_CUSTOMER_ID := I - 50;
        END IF;

        INSERT INTO ADDRESSES (
            ADDRESS_ID,
            CUSTOMER_ID,
            STREET,
            CITY,
            PROVINCE,
            POSTAL_CODE,
            COUNTRY
        )
        VALUES (
            I,
            V_CUSTOMER_ID,
            'House ' || (10 + I) || ', Street ' || (I + 2),
            V_CITIES(MOD(I - 1, 15) + 1),
            'Punjab',
            '54000',
            'Pakistan'
        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('65 ADDRESSES INSERTED');


    -- =====================================================
    -- 3. CATEGORIES: 15 RECORDS
    -- =====================================================

    FOR I IN 1..15 LOOP

        IF I <= 5 THEN

            INSERT INTO CATEGORIES (
                CATEGORY_ID,
                CATEGORY_NAME,
                PARENT_CATEGORY_ID
            )
            VALUES (
                I,
                V_CATEGORIES(I),
                NULL
            );

        ELSE

            INSERT INTO CATEGORIES (
                CATEGORY_ID,
                CATEGORY_NAME,
                PARENT_CATEGORY_ID
            )
            VALUES (
                I,
                V_CATEGORIES(I),
                MOD(I - 6, 5) + 1
            );

        END IF;

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('15 CATEGORIES INSERTED');


    -- =====================================================
    -- 4. SUPPLIERS: 12 RECORDS
    -- =====================================================

    FOR I IN 1..12 LOOP

        INSERT INTO SUPPLIERS (
            SUPPLIER_ID,
            SUPPLIER_NAME,
            EMAIL,
            PHONE,
            ADDRESS
        )
        VALUES (
            I,
            V_SUPPLIERS(I),
            'supplier' || I || '@example.com',
            '042' || LPAD(3000000 + I, 7, '0'),
            'Commercial Market, Lahore, Pakistan'
        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('12 SUPPLIERS INSERTED');


    -- =====================================================
    -- 5. PRODUCTS: 60 RECORDS
    -- =====================================================

    FOR I IN 1..60 LOOP

        INSERT INTO PRODUCTS (
            PRODUCT_ID,
            CATEGORY_ID,
            SUPPLIER_ID,
            SKU,
            PRODUCT_NAME,
            DESCRIPTION,
            PRICE
        )
        VALUES (
            I,
            MOD(I - 1, 15) + 1,
            MOD(I - 1, 12) + 1,
            'SKU-' || LPAD(I, 4, '0'),
            V_PRODUCTS(I),
            'Quality ' || V_PRODUCTS(I) ||
            ' suitable for everyday use.',
            500 + (I * 275)
        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('60 PRODUCTS INSERTED');


    -- =====================================================
    -- 6. INVENTORY: 60 RECORDS
    -- =====================================================

    FOR I IN 1..60 LOOP

        INSERT INTO INVENTORY (
            PRODUCT_ID,
            QUANTITY,
            REORDER_LEVEL
        )
        VALUES (
            I,
            100 + MOD(I * 7, 100),
            10 + MOD(I, 10)
        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('60 INVENTORY RECORDS INSERTED');


    -- =====================================================
    -- 7. PRODUCT IMAGES: 60 RECORDS
    -- =====================================================

    FOR I IN 1..60 LOOP

        INSERT INTO PRODUCT_IMAGES (
            PRODUCT_ID,
            IMAGE_URL
        )
        VALUES (
            I,
            'https://example.com/images/product_' ||
            I || '.jpg'
        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('60 PRODUCT IMAGES INSERTED');


    -- =====================================================
    -- 8. TAGS: 20 RECORDS
    -- =====================================================

    FOR I IN 1..20 LOOP

        INSERT INTO TAGS (
            TAG_ID,
            TAG_NAME
        )
        VALUES (
            I,
            V_TAGS(I)
        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('20 TAGS INSERTED');


    -- =====================================================
    -- 9. PRODUCT_TAGS: 120 RECORDS
    -- Each product receives two tags.
    -- =====================================================

    FOR I IN 1..60 LOOP

        INSERT INTO PRODUCT_TAGS (
            PRODUCT_ID,
            TAG_ID
        )
        VALUES (
            I,
            MOD(I - 1, 20) + 1
        );

        INSERT INTO PRODUCT_TAGS (
            PRODUCT_ID,
            TAG_ID
        )
        VALUES (
            I,
            MOD(I + 5, 20) + 1
        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('120 PRODUCT TAG RECORDS INSERTED');


    -- =====================================================
    -- 10. ORDERS: 100 RECORDS
    -- All orders are initially Pending.
    -- =====================================================

    FOR I IN 1..100 LOOP

        V_CUSTOMER_ID := MOD(I - 1, 50) + 1;

        IF V_CUSTOMER_ID <= 15 THEN
            V_ADDRESS_ID := 50 + V_CUSTOMER_ID;
        ELSE
            V_ADDRESS_ID := V_CUSTOMER_ID;
        END IF;

        INSERT INTO ORDERS (
            ORDER_ID,
            CUSTOMER_ID,
            ADDRESS_ID,
            ORDER_DATE,
            ORDER_STATUS
        )
        VALUES (
            I,
            V_CUSTOMER_ID,
            V_ADDRESS_ID,
            CURRENT_TIMESTAMP - NUMTODSINTERVAL(I, 'DAY'),
            'Pending'
        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('100 ORDERS INSERTED');


    -- =====================================================
    -- 11. ORDER_DETAILS: 200 RECORDS
    -- Each order contains two different products.
    --
    -- TRG_CHECK_PRODUCT_STOCK checks available stock.
    -- TRG_UPDATE_INVENTORY_STOCK automatically reduces it.
    -- =====================================================

    FOR I IN 1..100 LOOP

        V_PRODUCT_ID := MOD((I * 2) - 2, 60) + 1;
        V_PRODUCT_ID_2 := MOD((I * 2) - 1, 60) + 1;

        V_QUANTITY := MOD(I, 3) + 1;

        SELECT PRICE
        INTO V_PRICE
        FROM PRODUCTS
        WHERE PRODUCT_ID = V_PRODUCT_ID;

        INSERT INTO ORDER_DETAILS (
            ORDER_ID,
            PRODUCT_ID,
            QUANTITY,
            UNIT_PRICE
        )
        VALUES (
            I,
            V_PRODUCT_ID,
            V_QUANTITY,
            V_PRICE
        );


        V_QUANTITY := MOD(I + 1, 3) + 1;

        SELECT PRICE
        INTO V_PRICE
        FROM PRODUCTS
        WHERE PRODUCT_ID = V_PRODUCT_ID_2;

        INSERT INTO ORDER_DETAILS (
            ORDER_ID,
            PRODUCT_ID,
            QUANTITY,
            UNIT_PRICE
        )
        VALUES (
            I,
            V_PRODUCT_ID_2,
            V_QUANTITY,
            V_PRICE
        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('200 ORDER DETAILS INSERTED');


    -- =====================================================
    -- 12. SHIPMENTS: 100 RECORDS
    -- All shipments are initially Pending.
    -- =====================================================

    FOR I IN 1..100 LOOP

        INSERT INTO SHIPMENTS (
            ORDER_ID,
            CARRIER,
            TRACKING_NUMBER,
            SHIPMENT_STATUS
        )
        VALUES (
            I,
            CASE
                WHEN MOD(I, 3) = 0 THEN 'TCS'
                WHEN MOD(I, 3) = 1 THEN 'Leopards Courier'
                ELSE 'M&P Courier'
            END,
            'TRK-2026-' || LPAD(I, 5, '0'),
            'Pending'
        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('100 SHIPMENTS INSERTED');


    -- =====================================================
    -- 13. PAYMENTS: 100 RECORDS
    -- All payments initially Pending.
    -- =====================================================

    FOR I IN 1..100 LOOP

        SELECT SUM(QUANTITY * UNIT_PRICE)
        INTO V_TOTAL
        FROM ORDER_DETAILS
        WHERE ORDER_ID = I;

        INSERT INTO PAYMENTS (
            ORDER_ID,
            AMOUNT,
            PAYMENT_METHOD,
            PAYMENT_STATUS
        )
        VALUES (
            I,
            V_TOTAL,
            'COD',
            'Pending'
        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('100 PAYMENTS INSERTED');


    -- =====================================================
    -- 14. UPDATE SHIPMENT AND ORDER STATUSES
    --
    -- Orders 1-20: Delivered
    -- Orders 21-35: Shipped
    -- Orders 36-50: Processing
    -- Orders 51-70: Confirmed
    -- Orders 71-85: Pending
    -- Orders 86-100: Cancelled
    -- =====================================================


    -- DELIVERED ORDERS: 1-20

    UPDATE SHIPMENTS
    SET SHIPMENT_STATUS = 'Delivered',
        SHIPMENT_DATE = CURRENT_TIMESTAMP - INTERVAL '2' DAY,
        DELIVERY_DATE = CURRENT_TIMESTAMP - INTERVAL '1' DAY
    WHERE ORDER_ID BETWEEN 1 AND 20;

    UPDATE ORDERS
    SET ORDER_STATUS = 'Delivered'
    WHERE ORDER_ID BETWEEN 1 AND 20;


    -- SHIPPED ORDERS: 21-35

    UPDATE SHIPMENTS
    SET SHIPMENT_STATUS = 'Shipped',
        SHIPMENT_DATE = CURRENT_TIMESTAMP
    WHERE ORDER_ID BETWEEN 21 AND 35;

    UPDATE ORDERS
    SET ORDER_STATUS = 'Shipped'
    WHERE ORDER_ID BETWEEN 21 AND 35;


    -- PROCESSING ORDERS: 36-50

    UPDATE ORDERS
    SET ORDER_STATUS = 'Processing'
    WHERE ORDER_ID BETWEEN 36 AND 50;


    -- CONFIRMED ORDERS: 51-70

    UPDATE ORDERS
    SET ORDER_STATUS = 'Confirmed'
    WHERE ORDER_ID BETWEEN 51 AND 70;


    -- PENDING ORDERS: 71-85
    -- These are already Pending.


    -- CANCELLED ORDERS: 86-100
    -- First cancel order, which restores inventory.
    -- Then cancel the shipment.

    UPDATE ORDERS
    SET ORDER_STATUS = 'Cancelled'
    WHERE ORDER_ID BETWEEN 86 AND 100;

    UPDATE SHIPMENTS
    SET SHIPMENT_STATUS = 'Cancelled'
    WHERE ORDER_ID BETWEEN 86 AND 100;

    DBMS_OUTPUT.PUT_LINE('ORDER AND SHIPMENT STATUSES UPDATED');


    -- =====================================================
    -- 15. REVIEWS: 20 RECORDS
    -- Only delivered orders are reviewed.
    -- =====================================================

    FOR I IN 1..20 LOOP

        INSERT INTO REVIEWS (
            ORDER_ID,
            PRODUCT_ID,
            RATING,
            COMMENT_TEXT
        )
        VALUES (
            I,
            MOD((I * 2) - 2, 60) + 1,
            MOD(I, 5) + 1,
            CASE
                WHEN MOD(I, 3) = 0 THEN
                    'Excellent quality and fast delivery.'
                WHEN MOD(I, 3) = 1 THEN
                    'Good product and worth the price.'
                ELSE
                    'Satisfied with the purchase.'
            END
        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('20 REVIEWS INSERTED');


    -- =====================================================
    -- 16. RETURNS: 10 RECORDS
    -- Only delivered orders are used.
    -- Return quantity is one unit, within purchased quantity.
    -- =====================================================

    FOR I IN 1..10 LOOP

        INSERT INTO RETURNS (
            ORDER_ID,
            PRODUCT_ID,
            RETURN_QUANTITY,
            RETURN_REASON,
            RETURN_STATUS
        )
        VALUES (
            I,
            MOD((I * 2) - 2, 60) + 1,
            1,
            CASE
                WHEN MOD(I, 3) = 0 THEN
                    'Product received in damaged condition.'
                WHEN MOD(I, 3) = 1 THEN
                    'Product does not match expectations.'
                ELSE
                    'Incorrect size or specification.'
            END,
            CASE
                WHEN I <= 5 THEN 'Requested'
                WHEN I <= 8 THEN 'Approved'
                ELSE 'Completed'
            END
        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE('10 RETURNS INSERTED');


    -- =====================================================
    -- 17. MARK DELIVERED COD PAYMENTS AS PAID
    -- Payment trigger verifies delivery status.
    -- =====================================================

    UPDATE PAYMENTS
    SET PAYMENT_STATUS = 'Paid',
        PAYMENT_DATE = CURRENT_TIMESTAMP
    WHERE ORDER_ID BETWEEN 1 AND 20;

    DBMS_OUTPUT.PUT_LINE('20 COD PAYMENTS MARKED AS PAID');


    -- =====================================================
    -- COMMIT ALL SAMPLE DATA
    -- =====================================================

    COMMIT;

    DBMS_OUTPUT.PUT_LINE('====================================');
    DBMS_OUTPUT.PUT_LINE('SAMPLE DATA INSERTION COMPLETED');
    DBMS_OUTPUT.PUT_LINE('====================================');

EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK;
        DBMS_OUTPUT.PUT_LINE('ERROR: ' || SQLERRM);
        RAISE;

END;
/

--number of records in every table

SELECT 'CUSTOMERS' AS TABLE_NAME, COUNT(*) AS TOTAL FROM CUSTOMERS
UNION ALL
SELECT 'ADDRESSES', COUNT(*) FROM ADDRESSES
UNION ALL
SELECT 'CATEGORIES', COUNT(*) FROM CATEGORIES
UNION ALL
SELECT 'SUPPLIERS', COUNT(*) FROM SUPPLIERS
UNION ALL
SELECT 'PRODUCTS', COUNT(*) FROM PRODUCTS
UNION ALL
SELECT 'INVENTORY', COUNT(*) FROM INVENTORY
UNION ALL
SELECT 'ORDERS', COUNT(*) FROM ORDERS
UNION ALL
SELECT 'ORDER_DETAILS', COUNT(*) FROM ORDER_DETAILS
UNION ALL
SELECT 'PAYMENTS', COUNT(*) FROM PAYMENTS
UNION ALL
SELECT 'SHIPMENTS', COUNT(*) FROM SHIPMENTS
UNION ALL
SELECT 'REVIEWS', COUNT(*) FROM REVIEWS
UNION ALL
SELECT 'RETURNS', COUNT(*) FROM RETURNS
UNION ALL
SELECT 'PRODUCT_IMAGES', COUNT(*) FROM PRODUCT_IMAGES
UNION ALL
SELECT 'TAGS', COUNT(*) FROM TAGS
UNION ALL
SELECT 'PRODUCT_TAGS', COUNT(*) FROM PRODUCT_TAGS;


SELECT ORDER_STATUS, COUNT(*) AS TOTAL_ORDERS
FROM ORDERS
GROUP BY ORDER_STATUS
ORDER BY ORDER_STATUS;

SELECT PAYMENT_STATUS, COUNT(*) AS TOTAL_PAYMENTS
FROM PAYMENTS
GROUP BY PAYMENT_STATUS;