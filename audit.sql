SELECT LIFESTAGE, PREMIUM_CUSTOMER,
       COUNT(*) AS lines,
       SUM(PROD_QTY) AS units,
       SUM(cents) AS sales_cents,
       COUNT(DISTINCT LYLTY_CARD_NBR) AS buyers
FROM selected_lines
GROUP BY LIFESTAGE, PREMIUM_CUSTOMER;
