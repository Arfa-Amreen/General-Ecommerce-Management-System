
-- ============================================================
-- PROJECT: GENERAL E-COMMERCE MANAGEMENT SYSTEM
-- FILE: 02_business_rules.sql
-- DATABASE: ORACLE 21c XE
-- SCHEMA: ECOMMERCE_USER
-- PURPOSE: IMPLEMENT BUSINESS RULES USING TRIGGERS
-- ============================================================


-- ============================================================
-- RULE 1 & 2:
-- A REVIEW CAN ONLY BE SUBMITTED FOR A DELIVERED ORDER.
-- The foreign key in REVIEWS already ensures that the product
-- belongs to the specified order.
-- Customer ownership will additionally be checked in Flask.
-- ============================================================

CREATE OR REPLACE TRIGGER TRG_REVIEW_DELIVERED_ORDER
BEFORE INSERT OR UPDATE ON REVIEWS
FOR EACH ROW
DECLARE
    V_ORDER_STATUS ORDERS.ORDER_STATUS%TYPE;
BEGIN
    SELECT ORDER_STATUS
    INTO V_ORDER_STATUS
    FROM ORDERS
    WHERE ORDER_ID = :NEW.ORDER_ID;

    IF V_ORDER_STATUS <> 'Delivered' THEN
        RAISE_APPLICATION_ERROR(
            -20001,
            'Reviews are allowed only after order delivery.'
        );
    END IF;
END;
/


-- ============================================================
-- RULE 3:
-- ORDERED QUANTITY CANNOT EXCEED AVAILABLE INVENTORY.
-- ============================================================

CREATE OR REPLACE TRIGGER TRG_CHECK_PRODUCT_STOCK
BEFORE INSERT OR UPDATE ON ORDER_DETAILS
FOR EACH ROW
DECLARE
    V_AVAILABLE_STOCK INVENTORY.QUANTITY%TYPE;
    V_REQUIRED_STOCK NUMBER;
BEGIN
    V_REQUIRED_STOCK := :NEW.QUANTITY;

    IF UPDATING THEN
        V_REQUIRED_STOCK := :NEW.QUANTITY - :OLD.QUANTITY;
    END IF;

    -- Check stock only when additional units are required.
    IF V_REQUIRED_STOCK > 0 THEN

        SELECT QUANTITY
        INTO V_AVAILABLE_STOCK
        FROM INVENTORY
        WHERE PRODUCT_ID = :NEW.PRODUCT_ID
        FOR UPDATE;

        IF V_REQUIRED_STOCK > V_AVAILABLE_STOCK THEN
            RAISE_APPLICATION_ERROR(
                -20002,
                'Insufficient stock! Available quantity: '
                || V_AVAILABLE_STOCK
            );
        END IF;

    END IF;

EXCEPTION
    WHEN NO_DATA_FOUND THEN
        RAISE_APPLICATION_ERROR(
            -20003,
            'Inventory record does not exist for this product.'
        );
END;
/


-- ============================================================
-- RULE 4 & 5:
-- AUTOMATICALLY UPDATE INVENTORY.
--
-- INSERT: Reduce stock.
-- UPDATE: Adjust stock according to quantity difference.
-- DELETE: Restore stock.
-- ============================================================

CREATE OR REPLACE TRIGGER TRG_UPDATE_INVENTORY_STOCK
AFTER INSERT OR UPDATE OR DELETE ON ORDER_DETAILS
FOR EACH ROW
BEGIN

    IF INSERTING THEN

        UPDATE INVENTORY
        SET QUANTITY = QUANTITY - :NEW.QUANTITY,
            LAST_UPDATED = CURRENT_TIMESTAMP
        WHERE PRODUCT_ID = :NEW.PRODUCT_ID;

    ELSIF UPDATING THEN

        UPDATE INVENTORY
        SET QUANTITY = QUANTITY + :OLD.QUANTITY - :NEW.QUANTITY,
            LAST_UPDATED = CURRENT_TIMESTAMP
        WHERE PRODUCT_ID = :NEW.PRODUCT_ID;

    ELSIF DELETING THEN

        UPDATE INVENTORY
        SET QUANTITY = QUANTITY + :OLD.QUANTITY,
            LAST_UPDATED = CURRENT_TIMESTAMP
        WHERE PRODUCT_ID = :OLD.PRODUCT_ID;

    END IF;

END;
/


-- ============================================================
-- PREVENT CHANGING THE ORDER OR PRODUCT OF AN EXISTING
-- ORDER DETAIL. This keeps inventory adjustments consistent.
-- ============================================================

CREATE OR REPLACE TRIGGER TRG_PROTECT_ORDER_DETAIL_KEYS
BEFORE UPDATE OF ORDER_ID, PRODUCT_ID ON ORDER_DETAILS
FOR EACH ROW
BEGIN
    RAISE_APPLICATION_ERROR(
        -20004,
        'Order ID and Product ID cannot be changed in an order detail.'
    );
END;
/


-- ============================================================
-- PREVENT DELETING ORDER DETAILS AFTER SHIPPING,
-- DELIVERY OR CANCELLATION.
-- ============================================================

CREATE OR REPLACE TRIGGER TRG_PROTECT_ORDER_DETAILS_DELETE
BEFORE DELETE ON ORDER_DETAILS
FOR EACH ROW
DECLARE
    V_ORDER_STATUS ORDERS.ORDER_STATUS%TYPE;
BEGIN

    SELECT ORDER_STATUS
    INTO V_ORDER_STATUS
    FROM ORDERS
    WHERE ORDER_ID = :OLD.ORDER_ID;

    IF V_ORDER_STATUS IN ('Shipped', 'Delivered', 'Cancelled') THEN
        RAISE_APPLICATION_ERROR(
            -20005,
            'Order details cannot be deleted after shipping, delivery or cancellation.'
        );
    END IF;

END;
/


-- ============================================================
-- RULE 6:
-- RETURNS ARE ALLOWED ONLY AFTER DELIVERY.
-- RETURN QUANTITY CANNOT EXCEED PURCHASED QUANTITY.
-- ============================================================

CREATE OR REPLACE TRIGGER TRG_VALIDATE_RETURN
BEFORE INSERT OR UPDATE ON RETURNS
FOR EACH ROW
DECLARE
    V_PURCHASED_QUANTITY ORDER_DETAILS.QUANTITY%TYPE;
    V_ORDER_STATUS ORDERS.ORDER_STATUS%TYPE;
BEGIN

    SELECT OD.QUANTITY, O.ORDER_STATUS
    INTO V_PURCHASED_QUANTITY, V_ORDER_STATUS
    FROM ORDER_DETAILS OD
    JOIN ORDERS O
        ON OD.ORDER_ID = O.ORDER_ID
    WHERE OD.ORDER_ID = :NEW.ORDER_ID
      AND OD.PRODUCT_ID = :NEW.PRODUCT_ID;

    IF V_ORDER_STATUS <> 'Delivered' THEN
        RAISE_APPLICATION_ERROR(
            -20006,
            'Returns are allowed only for delivered orders.'
        );
    END IF;

    IF :NEW.RETURN_QUANTITY > V_PURCHASED_QUANTITY THEN
        RAISE_APPLICATION_ERROR(
            -20007,
            'Return quantity cannot exceed purchased quantity.'
        );
    END IF;

END;
/


-- ============================================================
-- RULE 7:
-- COD PAYMENT CAN BE MARKED PAID ONLY AFTER BOTH THE
-- ORDER AND SHIPMENT HAVE BEEN DELIVERED.
-- ============================================================

CREATE OR REPLACE TRIGGER TRG_PAYMENT_AFTER_DELIVERY
BEFORE INSERT OR UPDATE ON PAYMENTS
FOR EACH ROW
DECLARE
    V_ORDER_STATUS ORDERS.ORDER_STATUS%TYPE;
    V_SHIPMENT_STATUS SHIPMENTS.SHIPMENT_STATUS%TYPE;
BEGIN

    IF :NEW.PAYMENT_STATUS = 'Paid' THEN

        BEGIN

            SELECT O.ORDER_STATUS, S.SHIPMENT_STATUS
            INTO V_ORDER_STATUS, V_SHIPMENT_STATUS
            FROM ORDERS O
            JOIN SHIPMENTS S
                ON O.ORDER_ID = S.ORDER_ID
            WHERE O.ORDER_ID = :NEW.ORDER_ID;

        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                RAISE_APPLICATION_ERROR(
                    -20008,
                    'Order and shipment must exist before payment can be marked Paid.'
                );
        END;

        IF V_ORDER_STATUS <> 'Delivered'
           OR V_SHIPMENT_STATUS <> 'Delivered' THEN

            RAISE_APPLICATION_ERROR(
                -20009,
                'COD payment can be marked Paid only after delivery.'
            );

        END IF;

        IF :NEW.PAYMENT_DATE IS NULL THEN
            :NEW.PAYMENT_DATE := CURRENT_TIMESTAMP;
        END IF;

    END IF;

END;
/


-- ============================================================
-- RULE 8:
-- ORDER STATUS VALIDATION.
--
-- 1. Cancelled orders cannot be reopened.
-- 2. Delivered orders cannot be moved to another status.
-- 3. An order cannot be cancelled after shipment.
-- 4. An order can only be marked Delivered if its shipment
--    has already been marked Delivered.
-- ============================================================

CREATE OR REPLACE TRIGGER TRG_VALIDATE_ORDER_STATUS
BEFORE UPDATE OF ORDER_STATUS ON ORDERS
FOR EACH ROW
DECLARE
    V_SHIPMENT_STATUS SHIPMENTS.SHIPMENT_STATUS%TYPE;
BEGIN

    IF :OLD.ORDER_STATUS = 'Cancelled'
       AND :NEW.ORDER_STATUS <> 'Cancelled' THEN

        RAISE_APPLICATION_ERROR(
            -20010,
            'A cancelled order cannot be reopened.'
        );

    END IF;

    IF :OLD.ORDER_STATUS = 'Delivered'
       AND :NEW.ORDER_STATUS <> 'Delivered' THEN

        RAISE_APPLICATION_ERROR(
            -20011,
            'A delivered order cannot be moved to another status.'
        );

    END IF;

    IF :NEW.ORDER_STATUS = 'Cancelled' THEN

        BEGIN

            SELECT SHIPMENT_STATUS
            INTO V_SHIPMENT_STATUS
            FROM SHIPMENTS
            WHERE ORDER_ID = :OLD.ORDER_ID;

            IF V_SHIPMENT_STATUS IN ('Shipped', 'In Transit', 'Delivered') THEN
                RAISE_APPLICATION_ERROR(
                    -20012,
                    'An order cannot be cancelled after shipment.'
                );
            END IF;

        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                NULL;
        END;

    END IF;

    IF :NEW.ORDER_STATUS = 'Delivered' THEN

        BEGIN

            SELECT SHIPMENT_STATUS
            INTO V_SHIPMENT_STATUS
            FROM SHIPMENTS
            WHERE ORDER_ID = :OLD.ORDER_ID;

            IF V_SHIPMENT_STATUS <> 'Delivered' THEN
                RAISE_APPLICATION_ERROR(
                    -20013,
                    'Shipment must be delivered before completing the order.'
                );
            END IF;

        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                RAISE_APPLICATION_ERROR(
                    -20014,
                    'A shipment record is required before order delivery.'
                );
        END;

    END IF;

END;
/


-- ============================================================
-- RESTORE INVENTORY WHEN AN ORDER IS CANCELLED.
-- This runs only when the order changes to Cancelled.
-- ============================================================

CREATE OR REPLACE TRIGGER TRG_RESTORE_CANCELLED_STOCK
AFTER UPDATE OF ORDER_STATUS ON ORDERS
FOR EACH ROW
BEGIN

    IF :NEW.ORDER_STATUS = 'Cancelled'
       AND :OLD.ORDER_STATUS <> 'Cancelled' THEN

        UPDATE INVENTORY I
        SET I.QUANTITY = I.QUANTITY + (
            SELECT NVL(SUM(OD.QUANTITY), 0)
            FROM ORDER_DETAILS OD
            WHERE OD.ORDER_ID = :NEW.ORDER_ID
              AND OD.PRODUCT_ID = I.PRODUCT_ID
        ),
        I.LAST_UPDATED = CURRENT_TIMESTAMP
        WHERE EXISTS (
            SELECT 1
            FROM ORDER_DETAILS OD
            WHERE OD.ORDER_ID = :NEW.ORDER_ID
              AND OD.PRODUCT_ID = I.PRODUCT_ID
        );

    END IF;

END;
/


-- ============================================================
-- END OF BUSINESS RULES
-- ============================================================

-- DISPLAY ALL CREATED BUSINESS RULE TRIGGERS

SELECT TRIGGER_NAME, STATUS
FROM USER_TRIGGERS
WHERE TRIGGER_NAME LIKE 'TRG_%'
ORDER BY TRIGGER_NAME;


CREATE OR REPLACE TRIGGER TRG_CHECK_PRODUCT_STOCK
BEFORE INSERT OR UPDATE ON ORDER_DETAILS
FOR EACH ROW
DECLARE
    V_AVAILABLE_STOCK INVENTORY.QUANTITY%TYPE;
    V_REQUIRED_STOCK NUMBER;
    V_ORDER_STATUS ORDERS.ORDER_STATUS%TYPE;
BEGIN
    SELECT ORDER_STATUS
    INTO V_ORDER_STATUS
    FROM ORDERS
    WHERE ORDER_ID = :NEW.ORDER_ID;

    IF V_ORDER_STATUS IN ('Shipped', 'Delivered', 'Cancelled') THEN
        RAISE_APPLICATION_ERROR(
            -20015,
            'Order details cannot be changed after shipping, delivery or cancellation.'
        );
    END IF;

    V_REQUIRED_STOCK := :NEW.QUANTITY;

    IF UPDATING THEN
        V_REQUIRED_STOCK := :NEW.QUANTITY - :OLD.QUANTITY;
    END IF;

    IF V_REQUIRED_STOCK > 0 THEN

        SELECT QUANTITY
        INTO V_AVAILABLE_STOCK
        FROM INVENTORY
        WHERE PRODUCT_ID = :NEW.PRODUCT_ID
        FOR UPDATE;

        IF V_REQUIRED_STOCK > V_AVAILABLE_STOCK THEN
            RAISE_APPLICATION_ERROR(
                -20002,
                'Insufficient stock! Available quantity: '
                || V_AVAILABLE_STOCK
            );
        END IF;

    END IF;

EXCEPTION
    WHEN NO_DATA_FOUND THEN
        RAISE_APPLICATION_ERROR(
            -20003,
            'Order or inventory record does not exist.'
        );
END;
/

-- FIX: Synchronize CUSTOMER_ID identity sequence
-- This ensures newly registered customers receive IDs
-- greater than the existing maximum CUSTOMER_ID.

ALTER TABLE CUSTOMERS
MODIFY CUSTOMER_ID
GENERATED BY DEFAULT AS IDENTITY
(START WITH LIMIT VALUE);