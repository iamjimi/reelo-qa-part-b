SELECT ROUND(COALESCE(SUM(
    CASE o.currency
      WHEN 'USD' THEN o.amount
      WHEN 'HKD' THEN o.amount / 7.8
    END
), 0), 2) AS ai_revenue
FROM orders o
WHERE o.merchant_id = 101
  AND o.status = 'paid' AND o.is_test = 0
  AND o.created_at >= '2026-09-01 07:00'
  AND o.created_at <  '2026-10-01 07:00'
  AND EXISTS (SELECT 1 FROM attributions a
              WHERE a.order_id = o.order_id);
